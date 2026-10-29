"""CPU-only artifact evaluation for the 2026-10-29 fictional status report; never trains."""
import os
for key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '6'
os.environ['CUDA_VISIBLE_DEVICES'] = ''
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
import sys
from pathlib import Path
import json
import time
import importlib.metadata
import hashlib
import ast
import calendar
import datetime as dt
import types
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from finlab.bench.common import DEFAULT, verify, rows, read, sha
from finlab.bench.score import summarize
from matcher_contract import features, VERSION
import joblib
import numpy as np
from sklearn.metrics import precision_recall_fscore_support
from threadpoolctl import threadpool_limits

# Import only the two pure calendar functions: the containing module imports
# Unix-only fcntl for unrelated publication operations.
calendar_module = types.ModuleType('realism_gates')
calendar_module.dt, calendar_module.calendar = dt, calendar
tree = ast.parse((Path(__file__).parent / 'realism_gates.py').read_text(encoding='utf-8'))
tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('_observed_holidays', '_easter')]
exec(compile(tree, 'realism_gates-calendar-only', 'exec'), calendar_module.__dict__)
sys.modules['realism_gates'] = calendar_module

def main():
    start = time.perf_counter()
    base = Path('F:/projects/finance-models-data')
    artifact = base / 'models/local-categorizer-v45-20261029/categorizer.joblib'
    manifest = read(artifact.parent / 'manifest.json')
    assert sha(artifact) == manifest['model_sha256']
    verify(DEFAULT)
    data = list(rows(DEFAULT / 'cat.jsonl'))
    subset = read(Path(__file__).resolve().parents[2] / 'bench/subsets/cat-1k.json')
    assert sha(DEFAULT / 'cat.jsonl') == subset['parent_sha256']
    t = time.perf_counter()
    bundle = joblib.load(artifact)
    with threadpool_limits(limits=6):
        predicted = bundle['model'].predict(bundle['vector'].transform([json.loads(r['input'])['descriptor'] for r in data]))
    inference = time.perf_counter() - t
    items = [(r, {'l3':str(p), 'l2':bundle['l2'][p]}) for r,p in zip(data,predicted)]
    ids = set(subset['ids'])
    cat = {'artifact':str(artifact), 'sha256':sha(artifact), 'training_record':manifest,
           'inference_seconds':inference, 'full':summarize(items),
           'cat_1k':summarize([(r,p) for r,p in items if r['id'] in ids]),
           'wall_seconds':time.perf_counter()-t}
    print('categorizer', json.dumps({k:cat[k] for k in ('inference_seconds','full','cat_1k','wall_seconds')}), flush=True)
    t = time.perf_counter()
    root = base / 'synthetic/v3.1-full'
    artifact = root / 'models/matcher-v6.joblib'
    record = read(root / 'reports/smoke_match.json')
    assert sha(artifact) == record['model_artifact']['sha256']
    contract_bytes = (Path(__file__).parent / 'matcher_contract.py').read_bytes().replace(b'\r\n', b'\n')
    assert hashlib.sha256(contract_bytes).hexdigest() == record['provenance']['code_sha256']['matcher_contract.py']
    bundle = joblib.load(artifact)
    assert bundle['contract'] == VERSION
    matcher = {'artifact':str(artifact),'sha256':sha(artifact),'training_record':record,'splits':{}}
    for split in ('val','test','ood_test'):
        path = root / 'tasks/matcher' / (split+'.jsonl')
        assert sha(path) == record['provenance']['inputs'][split]
        data = list(rows(path))
        target = np.array([r['label']=='positive' for r in data])
        with threadpool_limits(limits=6):
            pred = bundle['model'].predict_proba(bundle['vectorizer'].transform([features(r) for r in data]), num_threads=6)[:,1] >= .5
        p,r,f,_ = precision_recall_fscore_support(target,pred,average='binary',zero_division=0)
        matcher['splits'][split] = {'n':len(data),'precision':float(p),'recall':float(r),'f1':float(f),
            'ci95':None, 'ci_note':'Existing matcher scorer does not compute confidence intervals.',
            'tp':int((pred & target).sum()),'fp':int((pred & ~target).sum()),'fn':int((~pred & target).sum())}
    matcher['wall_seconds'] = time.perf_counter()-t
    t = time.perf_counter()
    latest = base / 'models/categorizer-v3-lite-20261029'
    receipt = read(latest / 'bundle-manifest.json')
    for name, digest in receipt['files'].items():
        assert sha(latest / name) == digest, name
    import torch
    from transformers import AutoConfig, AutoModel, AutoTokenizer
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    sys.path.insert(0, str(latest))
    from categorizer_descriptor import normalize
    labels = read(latest / 'labels.json')
    l2 = read(latest / 'l2.json')
    selection = read(latest / 'selection.json')
    assert selection['winner']['weight'] == 1
    weights = latest / selection['winner']['name'] / 'weights.pt'
    net = AutoModel.from_config(AutoConfig.from_pretrained(latest / 'encoder-config', local_files_only=True)).cpu()
    head = torch.nn.Linear(net.config.hidden_size, len(labels)).cpu()
    state = torch.load(weights, map_location='cpu', weights_only=True)
    net.load_state_dict(state['encoder']); head.load_state_dict(state['head'])
    net.eval(); head.eval()
    tokenizer = AutoTokenizer.from_pretrained(latest / 'tokenizer', local_files_only=True)
    data = list(rows(DEFAULT / 'cat.jsonl'))
    predictions = []
    with torch.inference_mode():
        for i in range(0,len(data),32):
            batch = data[i:i+32]
            text = [json.loads(r['input'])['descriptor'] for r in batch]
            if selection['winner']['normalize']:
                text = [normalize(z) for z in text]
            tokens = tokenizer(['query: '+z for z in text],padding='max_length',truncation=True,max_length=64,return_tensors='pt')
            h = net(**tokens).last_hidden_state
            mask = tokens['attention_mask'].unsqueeze(-1)
            predictions.extend(head((h*mask).sum(1)/mask.sum(1)).argmax(-1).tolist())
    encoder_items = [(r,{'l3':labels[p],'l2':l2[labels[p]]}) for r,p in zip(data,predictions)]
    encoder = {'artifact':str(weights),'sha256':sha(weights),'selection_sha256':sha(latest/'selection.json'),
               'full':summarize(encoder_items),
               'cat_1k':summarize([(r,p) for r,p in encoder_items if r['id'] in ids]),
               'wall_seconds':time.perf_counter()-t}
    result = {'categorizer':cat,'matcher':matcher,'wall_seconds':time.perf_counter()-start,
              'latest_encoder':encoder,
              'versions':{k:importlib.metadata.version(k) for k in ('numpy','scipy','scikit-learn','joblib','lightgbm')},
              'source_sha256':sha(Path(__file__))}
    output = base / 'bench/cat-matcher-status-20261029.json'
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'matcher':matcher['splits'],'wall_seconds':result['wall_seconds'],'output':str(output)}),flush=True)

if __name__ == '__main__':
    main()
