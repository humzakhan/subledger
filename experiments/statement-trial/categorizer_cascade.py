"""Validation-only blend selection and temperature calibration; frozen holdout masks."""
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
import torch
import joblib
from transformers import AutoConfig, AutoModel, AutoTokenizer
import local_categorizer as v
from categorizer_encoder import probabilities

V1 = v.DATA / 'models/categorizer-encoder-20261029'

def seal(out: Path) -> None:
    hashes = {str(p.relative_to(out)): v.sha(p) for p in sorted(out.rglob('*'))
              if p.is_file() and p.name != 'bundle-manifest.json'}
    v.dump(out/'bundle-manifest.json', {'files': hashes, 'sha256': hashlib.sha256(
        json.dumps(hashes, sort_keys=True).encode()).hexdigest()})

def old_probabilities(text: list[str], labels: list[str]) -> np.ndarray:
    receipt = v.read(V1/'bundle-manifest.json')
    # V1's final packaging receipt uses a relative-path hash map.
    hashes = receipt.get('files', receipt.get('artifact_hashes', {}))
    if not hashes:
        raise ValueError('missing v1 hash map')
    if hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest() != receipt['sha256']:
        raise ValueError('v1 bundle digest mismatch')
    if v.sha(V1/'manifest.json') != receipt['frozen_selection_manifest_sha256']:
        raise ValueError('v1 selection manifest mismatch')
    for name, digest in hashes.items():
        if v.sha(v.checked(V1/name, V1)) != digest:
            raise ValueError('v1 artifact mismatch: '+name)
    manifest = v.read(V1/'manifest.json')
    if v.read(V1/'labels.json') != labels:
        raise ValueError('v1/v2 label order mismatch')
    net = AutoModel.from_config(AutoConfig.from_pretrained(V1/'encoder-config')).cuda()
    head = torch.nn.Linear(net.config.hidden_size, len(labels)).cuda()
    state = torch.load(V1/'weights.pt', weights_only=True)
    net.load_state_dict(state['encoder']); head.load_state_dict(state['head'])
    tokenizer = AutoTokenizer.from_pretrained(V1/'tokenizer', local_files_only=True)
    tokens = tokenizer(['query: '+t for t in text], padding='max_length', truncation=True,
                       max_length=64, return_tensors='pt')
    ep = probabilities(net, head, tokens, 'cuda')
    bundle = joblib.load(V1/'v0.joblib')
    bp = bundle['model'].predict_proba(bundle['vector'].transform(text))
    index = {label: i for i, label in enumerate(labels)}
    aligned = np.zeros_like(ep)
    for j, label in enumerate(bundle['model'].classes_):
        aligned[:, index[label]] = bp[:, j]
    aligned /= aligned.sum(1, keepdims=True)
    w = manifest['encoder_weight']
    return w*ep+(1-w)*aligned

def calibrated(p: np.ndarray, temperature: float) -> np.ndarray:
    z = np.log(np.clip(p, 1e-12, 1))/temperature
    z -= z.max(1, keepdims=True)
    e = np.exp(z)
    return e/e.sum(1, keepdims=True)

def prepare(val: list[dict], labels: list[str], p2: np.ndarray,
            y: np.ndarray, out: Path) -> dict:
    val_hash = hashlib.sha256('\n'.join(r['id'] for r in val).encode()).hexdigest()
    if val_hash != v.read(V1/'manifest.json')['val_ids_sha256']:
        raise ValueError('v1/v2 validation reservoir mismatch')
    for name in ['categorizer_cascade.py', 'categorizer_encoder.py', 'local_categorizer.py']:
        shutil.copy2(Path(__file__).with_name(name), out/name)
    p1 = old_probabilities([r['descriptor'] for r in val], labels)
    accuracies = {'v1': float((p1.argmax(1)==y).mean()),
                  'v2': float((p2.argmax(1)==y).mean())}
    winner = max(accuracies, key=accuracies.get)  # ties retain v1
    p = p1 if winner == 'v1' else p2
    # Bounded, deterministic scalar NLL search on validation only.
    temperatures = np.exp(np.linspace(np.log(.05), np.log(10), 401))
    losses = [-np.log(np.clip(calibrated(p, t)[np.arange(len(y)), y],1e-12,1)).mean()
              for t in temperatures]
    temperature = float(temperatures[int(np.argmin(losses))])
    confidence = calibrated(p, temperature).max(1)
    threshold = float(np.sort(confidence)[len(val)-int(np.ceil(.9*len(val)))])
    manifest = {'winner': winner, 'val_accuracy': accuracies, 'temperature': temperature,
                'temperature_method': '401 log-spaced values .05..10; min validation NLL',
                'threshold': threshold, 'target_val_coverage': .9,
                'actual_val_coverage': float((confidence>=threshold).mean()),
                'tie_rule': 'confidence >= threshold; ties retained',
                'v1_receipt_sha256': v.sha(V1/'bundle-manifest.json')}
    v.dump(out/'cascade-selection.json', manifest)
    np.savez_compressed(out/'validation-probabilities.npz', v1=p1, v2=p2, y=y)
    return {'manifest': manifest, 'labels': labels}

def evaluate(state: dict, data: list[dict], text: list[str], p2: np.ndarray,
             out: Path) -> dict:
    m = state['manifest']; labels = state['labels']
    p = old_probabilities(text, labels) if m['winner']=='v1' else p2
    p = calibrated(p, m['temperature']); confidence = p.max(1)
    correct = np.array([labels[i]==r['gold']['l3'] for i,r in zip(p.argmax(1),data)])
    order = np.argsort(-confidence, kind='stable')
    curve = []
    # Exact ranked coverage is descriptive; never used to set operational threshold.
    for coverage in [1,.95,.9,.85,.8,.7]:
        n = int(round(len(data)*coverage)); keep = np.zeros(len(data),dtype=bool)
        keep[order[:n]] = True
        name = 'deferred-ranked-'+str(int(coverage*100))+'.json'
        v.dump(out/name, [r['id'] for r,k in zip(data,keep) if not k])
        curve.append({'coverage': coverage, 'accuracy': float(correct[keep].mean()),
                      'deferred_share': float((~keep).mean()),
                      'descriptive_threshold': float(confidence[order[n-1]]), 'ids_file': name})
    keep = confidence>=m['threshold']
    v.dump(out/'deferred-val90.json', [r['id'] for r,k in zip(data,keep) if not k])
    v.dump(out/'holdout-predictions.json', [{'id':r['id'],'prediction':labels[int(i)],
           'confidence':float(c)} for r,i,c in zip(data,p.argmax(1),confidence)])
    result = {'selection': m, 'curve': curve, 'operational': {
        'coverage':float(keep.mean()), 'accuracy':float(correct[keep].mean()) if keep.any() else None,
        'deferred_share':float((~keep).mean()), 'ids_file':'deferred-val90.json'},
        'rank_ties': 'stable frozen cohort order; ranked curve is descriptive only'}
    v.dump(out/'cascade-result.json', result)
    return result
