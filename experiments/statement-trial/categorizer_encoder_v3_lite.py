"""One oracle-free round: validation ablations, then one final cohort score."""
from __future__ import annotations

import os
os.environ['OMP_NUM_THREADS'] = '2'
os.environ['MKL_NUM_THREADS'] = '2'
import hashlib
import json
import random
import shutil
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from transformers import AutoConfig, AutoModel, AutoTokenizer

import local_categorizer as v
import categorizer_cascade as cascade
from categorizer_encoder import probabilities
from categorizer_descriptor import normalize, augment, VERSION

OUT = v.checked(v.DATA/'models/categorizer-v3-lite-20261029', v.DATA/'models')
V1 = cascade.V1
SEED = 20261029


def digest(rows: list[dict]) -> str:
    return hashlib.sha256('\n'.join(r['id'] for r in rows).encode()).hexdigest()


def main() -> None:
    started = time.perf_counter()
    torch.set_num_threads(2)
    if not torch.cuda.is_available():
        raise RuntimeError('local CUDA required')
    OUT.mkdir(exist_ok=False)
    # Verify every v1 packaged byte before using local joblib/config/weights.
    receipt = v.read(V1/'bundle-manifest.json')
    if hashlib.sha256(json.dumps(receipt['files'], sort_keys=True).encode()).hexdigest() != receipt['sha256']:
        raise ValueError('v1 receipt digest mismatch')
    for name, sha in receipt['files'].items():
        if v.sha(v.checked(V1/name, V1)) != sha:
            raise ValueError('v1 artifact mismatch: '+name)
    if v.sha(V1/'manifest.json') != receipt['frozen_selection_manifest_sha256']:
        raise ValueError('v1 manifest mismatch')
    old = v.read(V1/'manifest.json')
    pool, meta = v.training_pool()
    if digest(pool) != old['training_ids_sha256']:
        raise ValueError('TRAIN changed')
    labels = v.read(V1/'labels.json'); index = {k:i for i,k in enumerate(labels)}
    l2 = v.read(V1/'l2.json'); parents = sorted({l2[k] for k in labels})
    parent_index = {k:i for i,k in enumerate(parents)}
    keys = {k for r in pool for k in v.keys(r) if k[0] != 'city'}
    texts = {r['descriptor'].casefold() for r in pool}
    val = []; eligible = 0; rng = random.Random(SEED)
    for r in v.source_rows('val', meta['release']):
        if r['l3'] not in index or v.keys(r)&keys or r['descriptor'].casefold() in texts:
            continue
        eligible += 1
        if len(val) < 6000:
            val.append(r)
        elif (j := rng.randrange(eligible)) < 6000:
            val[j] = r
    if digest(val) != old['val_ids_sha256']:
        raise ValueError('VAL changed')
    tokenizer = AutoTokenizer.from_pretrained(V1/'tokenizer', local_files_only=True)
    config = AutoConfig.from_pretrained(V1/'encoder-config', local_files_only=True)
    bundle = joblib.load(V1/'v0.joblib')
    def base(text: list[str]) -> np.ndarray:
        p = bundle['model'].predict_proba(bundle['vector'].transform(text))
        result = np.zeros((len(text),len(labels)))
        for j, k in enumerate(bundle['model'].classes_):
            result[:,index[k]] = p[:,j]
        return result/result.sum(1,keepdims=True)
    def tokens(text: list[str], norm: bool) -> dict:
        return tokenizer(['query: '+(normalize(t) if norm else t) for t in text],
                         padding='max_length', truncation=True, max_length=64, return_tensors='pt')
    y = torch.tensor([index[r['l3']] for r in pool])
    y2 = torch.tensor([parent_index[l2[r['l3']]] for r in pool])
    vy = np.array([index[r['l3']] for r in val])
    raw = [r['descriptor'] for r in pool]; vr = [r['descriptor'] for r in val]
    # Existing TF-IDF remains raw on both TRAIN and inference; cleanup applies
    # consistently to the newly trained encoder, with raw blend documented.
    bp = base(vr)
    runs = []
    configs = [('full',True,True,True), ('no-normalization',False,True,True),
               ('no-augmentation',True,False,True), ('no-hierarchy-smoothing',True,True,False)]
    for name, norm, noise, hierarchy in configs:
        torch.manual_seed(SEED); random.seed(SEED); np.random.seed(SEED)
        directory = OUT/name; directory.mkdir()
        net = AutoModel.from_pretrained(old['model'], revision=old['revision'], local_files_only=True).cuda()
        head = torch.nn.Linear(config.hidden_size,len(labels)).cuda()
        parent = torch.nn.Linear(config.hidden_size,len(parents)).cuda()
        parameters = list(net.parameters())+list(head.parameters())+list(parent.parameters())
        optimizer = torch.optim.AdamW([{'params':net.parameters(),'lr':2e-5},
                                      {'params':list(head.parameters())+list(parent.parameters()),'lr':1e-3}],weight_decay=.01)
        vt = tokens(vr,norm); best = -1.; stale = 0; history = []; fit = time.perf_counter()
        for epoch in range(4):
            arng = random.Random(SEED+epoch)
            # Clean first, then corrupt: normalization must not erase training noise.
            epoch_text = [normalize(t) if norm else t for t in raw]
            if noise:
                epoch_text = [augment(t,arng) for t in epoch_text]
            tt = tokens(epoch_text,False)
            net.train(); head.train(); parent.train(); loss_sum = 0.
            for step, ids in enumerate(torch.randperm(len(pool)).split(64)):
                if time.perf_counter()-fit > 5400:
                    raise TimeoutError('90 minute per-fit bound')
                x = {k:t[ids].cuda() for k,t in tt.items()}
                optimizer.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16):
                    h = net(**x).last_hidden_state; mask = x['attention_mask'].unsqueeze(-1)
                    z = (h*mask).sum(1)/mask.sum(1)
                    loss = torch.nn.functional.cross_entropy(head(z),y[ids].cuda(),label_smoothing=.05 if hierarchy else 0.)
                    if hierarchy:
                        loss += .3*torch.nn.functional.cross_entropy(parent(z),y2[ids].cuda(),label_smoothing=.05)
                loss.backward(); torch.nn.utils.clip_grad_norm_(parameters,1); optimizer.step()
                loss_sum += loss.item()
            vp = probabilities(net,head,vt,'cuda')
            acc = float((vp.argmax(1)==vy).mean())
            history.append({'epoch':epoch+1,'accuracy':acc,'loss':loss_sum/(step+1)})
            print(name,history[-1],flush=True)
            if acc > best:
                best = acc; stale = 0
                torch.save({'encoder':net.state_dict(),'head':head.state_dict(),'parent':parent.state_dict()},directory/'weights.pt')
            else:
                stale += 1
            if stale >= 2:
                break
        state = torch.load(directory/'weights.pt',weights_only=True)
        net.load_state_dict(state['encoder']); head.load_state_dict(state['head'])
        vp = probabilities(net,head,vt,'cuda')
        selection = [{'weight':w,'accuracy':float(((w*vp+(1-w)*bp).argmax(1)==vy).mean())} for w in [1,.75,.5,.25,0]]
        chosen = max(selection,key=lambda r:r['accuracy'])
        np.save(directory/'val.npy',vp)
        run = {'name':name,'normalize':norm,'augmentation':noise,'hierarchy_smoothing':hierarchy,
               'history':history,'selection':selection,**chosen,'fit_seconds':time.perf_counter()-fit}
        runs.append(run); v.dump(directory/'run.json',run)
        del optimizer, parameters, net, head, parent, state
        torch.cuda.empty_cache()
    winner = max(runs,key=lambda r:r['accuracy'])
    p = winner['weight']*np.load(OUT/winner['name']/'val.npy')+(1-winner['weight'])*bp
    temperatures = np.exp(np.linspace(np.log(.05),np.log(10),401))
    losses = [-np.log(np.clip(cascade.calibrated(p,t)[np.arange(len(vy)),vy],1e-12,1)).mean() for t in temperatures]
    temperature = float(temperatures[int(np.argmin(losses))])
    conf = cascade.calibrated(p,temperature).max(1)
    threshold = float(np.sort(conf)[len(val)-int(np.ceil(.9*len(val)))])
    cm = {'winner':winner['name'],'temperature':temperature,'threshold':threshold,
          'target_val_coverage':.9,'actual_val_coverage':float((conf>=threshold).mean()),
          'temperature_method':'401 log-spaced .05..10, minimum validation NLL','tie_rule':'confidence >= threshold'}
    tokenizer.save_pretrained(OUT/'tokenizer'); config.save_pretrained(OUT/'encoder-config')
    shutil.copy2(V1/'v0.joblib',OUT/'v0.joblib')
    for name in ['categorizer_encoder_v3_lite.py','categorizer_descriptor.py','categorizer_encoder.py','categorizer_cascade.py','local_categorizer.py']:
        shutil.copy2(Path(__file__).with_name(name),OUT/name)
    v.dump(OUT/'labels.json',labels); v.dump(OUT/'l2.json',l2)
    manifest = {'model':old['model'],'revision':old['revision'],'normalizer_version':VERSION,
                'train_ids_sha256':digest(pool),'val_ids_sha256':digest(val),'training':old['training'],
                'runs':runs,'winner':winner,'cascade':cm,'seed':SEED,'max_epochs':4,'batch':64,
                'threads':2,'processes':1,'blend_input':'raw TF-IDF; selected encoder normalization',
                'scorer_sha256':v.sha(v.REPO/'src/finlab/bench/score.py'),'subset_sha256':v.sha(v.SUBSET)}
    v.dump(OUT/'selection.json',manifest)  # Frozen before any final predictions.
    net = AutoModel.from_config(config).cuda(); head = torch.nn.Linear(config.hidden_size,len(labels)).cuda()
    state = torch.load(OUT/winner['name']/'weights.pt',weights_only=True)
    net.load_state_dict(state['encoder']); head.load_state_dict(state['head']); del state
    data = v.cohort(); text = [json.loads(r['input'])['descriptor'] for r in data]
    ep = probabilities(net,head,tokens(text,winner['normalize']),'cuda')
    final = winner['weight']*ep+(1-winner['weight'])*base(text)
    net.cpu(); head.cpu()
    probabilities(net,head,tokens(text[:64],winner['normalize']),'cpu')
    t = time.perf_counter()
    cp = probabilities(net,head,tokens(text,winner['normalize']),'cpu'); base(text)
    cpu_seconds = time.perf_counter()-t
    items = [(r,{'l3':labels[int(i)],'l2':l2[labels[int(i)]]}) for r,i in zip(data,final.argmax(1))]
    result = {'all':v.summarize(items),
              'slices':{s:v.summarize([(r,p) for r,p in items if r['slice']['split']==s]) for s in sorted({r['slice']['split'] for r in data})},
              'cpu_rows_s':len(data)/cpu_seconds,'cpu_gpu_argmax_agreement':float((cp.argmax(1)==ep.argmax(1)).mean()),
              'cascade':cascade.evaluate({'manifest':cm,'labels':labels},data,text,final,OUT),
              'wall_seconds':time.perf_counter()-started}
    v.dump(OUT/'result.json',result)
    cascade.seal(OUT)
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
