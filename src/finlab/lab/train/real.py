"""Tier-separated real-dev reporting and local legacy e5 inference."""
from __future__ import annotations
from pathlib import Path
from finlab.lab.data import digest, metadata
from finlab.lab.paths import data_root, check_path
from finlab.lab.evaluate import adapters
from finlab.lab.evaluate.taxonomy import L3_TO_REAL
from finlab.lab.evaluate.metrics import summarize, estimate

MAPPING_VERSION = 'taxonomy-v2-to-real-v0-1'


def map_fictional(rows: list[dict], unmapped: str) -> tuple[list[dict], dict]:
    if unmapped not in {'drop','other'}: raise ValueError('unmapped_policy')
    result = []; dropped = 0; fallback = 0
    for row in rows:
        label = row['gold']
        value = label if label in adapters.CATEGORIES else L3_TO_REAL.get(label)
        if value is None:
            if unmapped == 'drop': dropped += 1; continue
            value = 'Other'; fallback += 1
        result.append({**row,'gold':value})
    return result, {'version':MAPPING_VERSION,'crosswalk_sha256':digest(L3_TO_REAL),
                    'unmapped':unmapped,'input_rows':len(rows),'dropped_rows':dropped,'other_rows':fallback}


def dev_rows(spec: dict) -> tuple[list[dict],dict]:
    from . import registry_rows, normalized
    raw, manifest, _ = registry_rows(spec)
    if not manifest.get('split_receipt'): raise ValueError('frozen_real_split_required')
    data = [r for r in normalized(raw,manifest,'categorizer') if r['split']=='real-dev']
    return data, {'registry':manifest['sha256']}


def real_evaluation(rows: list[dict], training: list[dict], model, hashes: dict) -> dict:
    # Novelty is relative to actual sampled training rows, not previous dev rows.
    keys = {r.get('merchant_key') or adapters.legacy('categorize').merchant_key(r['raw_description']) for r in training}
    rows = [{**r,'seen_merchant':(r.get('merchant_key') or adapters.legacy('categorize').merchant_key(r['raw_description'])) in keys} for r in rows]
    predictions = model.predict(rows)
    def report(part: list[dict], pred: list[dict], baseline=None) -> dict:
        ids = {r['txn_id'] for r in part}
        scored = adapters.categorizer(part,[p for p in pred if p['txn_id'] in ids])
        base = adapters.categorizer(part,[p for p in baseline if p['txn_id'] in ids]) if baseline is not None else None
        value = summarize(scored,'categorizer',base)
        value['per_class_accuracy'] = {c:{'n':sum(r['gold']==c for r in scored),
            'accuracy':estimate([r for r in scored if r['gold']==c],'accuracy')} for c in adapters.CATEGORIES}
        new = [r for r in scored if not r['seen_merchant']]
        value['slices']['new_merchant'] = {'rows':len(new),'groups':len({r['group'] for r in new}),
            'accuracy':estimate(new,'accuracy'),'coverage_at_95':estimate(new,'coverage_at_95'),
            'metrics':{n:estimate(new,n) for n in ('accuracy','precision','coverage','coverage_at_95')}}
        return value
    gold = [r for r in rows if r['tier']=='gold' and r['eval_eligible'] is True]
    silver = [r for r in rows if r['tier']=='silver']
    if not gold: raise ValueError('gold_dev_required')
    # Freeze lookup history from training only; never learn evaluation labels.
    rules = adapters.legacy('categorize'); baseline = []; history = {}
    for row in training:
        key = rules.merchant_key(row['raw_description'])
        history.setdefault(key,set()).add(row['gold'])
    for row in rows:
        known = history.get(rules.merchant_key(row['raw_description']),set())
        p = (next(iter(known)),'lookup') if len(known)==1 else rules.rule(row)
        baseline.append({'txn_id':row['txn_id'],'category':p[0] if p else None,
                         'confidence':1. if p else 0.,'method':('lookup' if len(known)==1 else 'rule') if p else 'abstain'})
    primary = report(gold,predictions,baseline)
    legacy = ExistingE5.discover()
    baselines = {'no_ml':report(gold,baseline),'existing_e5':{'status':'skipped_absent'}}
    if legacy is not None:
        baselines['existing_e5'] = report(gold,legacy.predict(gold))
        baselines['existing_e5']['status'] = 'available'
        baselines['existing_e5']['artifact_sha256'] = legacy.receipt_sha
    return {'schema':'lab-evaluate-v1','component':'categorizer','split':'real-dev','fictional':False,
        'input_sha256':hashes,'n_by_tier':{'gold':len(gold),'silver':len(silver)},'results':primary,
        'silver_agreement':{'secondary':True,'gate_metric':False,**report(silver,predictions)},'baselines':baselines}


class ExistingE5:
    """Read locally sealed v3-lite bundles; no imports of legacy training scripts."""
    def __init__(self, root: Path):
        from . import file_sha
        self.root = check_path(root)
        receipt = metadata(root/'bundle-manifest.json')
        hashes = receipt['files']
        if not hashes or digest_legacy(hashes) != receipt['sha256']: raise ValueError('existing_bundle_receipt')
        for name, sha in hashes.items():
            path = check_path(root/name)
            if not path.is_relative_to(self.root) or file_sha(path)!=sha: raise ValueError('existing_bundle_hash')
        self.receipt_sha = file_sha(root/'bundle-manifest.json')
        self.selection = metadata(root/'selection.json'); self.labels = metadata(root/'labels.json')
        self.files = hashes
        required = {'selection.json','labels.json','v0.joblib',self.selection['winner']['name']+'/weights.pt'}
        # Bundles sealed on Windows record backslash separators.
        if not required <= {k.replace('\\','/') for k in hashes}: raise ValueError('existing_bundle_missing_hash')

    @classmethod
    def discover(cls):
        folder = check_path(data_root()/'models')
        candidates = sorted(folder.glob('categorizer-v3-lite-*')) if folder.is_dir() else []
        return cls(candidates[-1]) if candidates else None

    def predict(self, rows: list[dict]) -> list[dict]:
        import joblib
        import numpy as np
        import torch
        from transformers import AutoConfig, AutoModel, AutoTokenizer
        from .trainers import REPO
        import importlib.util
        spec = importlib.util.spec_from_file_location('lab_descriptor',REPO/'experiments/statement-trial/categorizer_descriptor.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        torch.set_num_threads(2)
        winner = self.selection['winner']; root = self.root
        config = AutoConfig.from_pretrained(root/'encoder-config',local_files_only=True,trust_remote_code=False)
        net = AutoModel.from_config(config,trust_remote_code=False).eval()
        head = torch.nn.Linear(config.hidden_size,len(self.labels)).eval()
        state = torch.load(root/winner['name']/'weights.pt',map_location='cpu',weights_only=True)
        net.load_state_dict(state['encoder']); head.load_state_dict(state['head'])
        tokenizer = AutoTokenizer.from_pretrained(root/'tokenizer',local_files_only=True,trust_remote_code=False)
        bundle = joblib.load(root/'v0.joblib'); result = []
        with torch.inference_mode():
            for offset in range(0,len(rows),64):
                part = rows[offset:offset+64]; text = [r['raw_description'] for r in part]
                encoded = [module.normalize(t) if winner['normalize'] else t for t in text]
                tokens = tokenizer(['query: '+t for t in encoded],padding='max_length',truncation=True,max_length=64,return_tensors='pt')
                out = net(**tokens).last_hidden_state; mask = tokens['attention_mask'].unsqueeze(-1)
                vectors = (out*mask).sum(1)/mask.sum(1)
                ep = head(vectors).softmax(-1).numpy()
                bp = bundle['model'].predict_proba(bundle['vector'].transform(text)); aligned = np.zeros_like(ep)
                for j,label in enumerate(bundle['model'].classes_): aligned[:,self.labels.index(label)] = bp[:,j]
                aligned /= aligned.sum(1,keepdims=True)
                probs = winner['weight']*ep+(1-winner['weight'])*aligned
                z = np.log(np.clip(probs,1e-12,1))/self.selection['cascade']['temperature']
                z -= z.max(1,keepdims=True); probs = np.exp(z); probs /= probs.sum(1,keepdims=True)
                for row,p in zip(part,probs):
                    confidence = float(p.max()); label = self.labels[int(p.argmax())]
                    result.append({'txn_id':row['txn_id'],'category':L3_TO_REAL.get(label) if confidence>=self.selection['cascade']['threshold'] else None,'confidence':confidence})
        return result


def digest_legacy(value: dict) -> str:
    import hashlib, json
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
