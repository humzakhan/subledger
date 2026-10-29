"""Bounded local encoder experiment. No private inputs; no holdout model selection."""
from __future__ import annotations
import os
os.environ['OMP_NUM_THREADS']='2'
os.environ['MKL_NUM_THREADS']='2'
import hashlib, json, time, random, importlib.metadata, shutil
from pathlib import Path
import local_categorizer as v
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from huggingface_hub import model_info
import joblib

OUT=v.checked(v.DATA/'models/categorizer-encoder-v2-20261029',v.DATA/'models')
BASE=v.DATA/'models/local-categorizer-v45-20261029'
MODEL='intfloat/multilingual-e5-base'

def probabilities(net,head,tokens,device,batch=64):
    net.eval(); head.eval(); chunks=[]
    with torch.inference_mode():
        for i in range(0,len(tokens['input_ids']),batch):
            x={k:t[i:i+batch].to(device) for k,t in tokens.items()}
            with torch.autocast(device_type=device,dtype=torch.bfloat16,enabled=device=='cuda'):
                h=net(**x).last_hidden_state
                mask=x['attention_mask'].unsqueeze(-1)
                z=(h*mask).sum(1)/mask.sum(1)
                p=head(z).float().softmax(-1)
            chunks.append(p.cpu().numpy())
    return np.concatenate(chunks)

def main():
    start=time.perf_counter(); torch.set_num_threads(2); torch.manual_seed(20261029); random.seed(20261029); np.random.seed(20261029)
    if not torch.cuda.is_available(): raise RuntimeError('CUDA required')
    OUT.mkdir(exist_ok=False)
    pool,meta=v.training_pool()
    ids=hashlib.sha256('\n'.join(r['id'] for r in pool).encode()).hexdigest()
    baseline=v.read(v.REPO/'bench/reports/local-categorizer-cat-1k.json')
    assert ids==baseline['training']['training_ids_sha256']
    release=meta['release']; labels=sorted({r['l3'] for r in pool}); index={x:i for i,x in enumerate(labels)}
    # Keep val separate from train and final holdout, including declared groups/text.
    trainkeys={k for r in pool for k in v.keys(r) if k[0]!='city'}; traintext={r['descriptor'].casefold() for r in pool}
    # City occurs across train/val by design; other declared identity keys are excluded.
    val=[]; rng=random.Random(20261029); eligible=0
    for r in v.source_rows('val',release):
        if r['l3'] not in index or v.keys(r)&trainkeys or r['descriptor'].casefold() in traintext: continue
        eligible+=1
        if len(val)<6000: val.append(r)
        elif (j:=rng.randrange(eligible))<6000: val[j]=r
    if not val: raise ValueError('empty independent val')
    info=model_info(MODEL); revision=info.sha
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=revision)
    net=AutoModel.from_pretrained(MODEL,revision=revision).cuda()
    head=torch.nn.Linear(net.config.hidden_size,len(labels)).cuda()
    params=sum(p.numel() for p in net.parameters())+sum(p.numel() for p in head.parameters())
    if params>300_000_000: raise ValueError('model too large')
    def tokenize(data): return tokenizer(['query: '+r['descriptor'] for r in data],padding='max_length',truncation=True,max_length=64,return_tensors='pt')
    tokens=tokenize(pool); vt=tokenize(val); y=torch.tensor([index[r['l3']] for r in pool]); vy=np.array([index[r['l3']] for r in val])
    optimizer=torch.optim.AdamW([{'params':net.parameters(),'lr':2e-5},{'params':head.parameters(),'lr':1e-3}],weight_decay=.01)
    best=-1; stale=0; history=[]; fit=time.perf_counter()
    for epoch in range(4):
        net.train(); head.train(); loss_sum=0
        order=torch.randperm(len(pool))
        for step,i in enumerate(order.split(64)):
            if time.perf_counter()-fit>5400: raise TimeoutError('90 minute fit bound exceeded')
            x={k:t[i].cuda() for k,t in tokens.items()}; optimizer.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16):
                h=net(**x).last_hidden_state; mask=x['attention_mask'].unsqueeze(-1)
                logits=head((h*mask).sum(1)/mask.sum(1)); loss=torch.nn.functional.cross_entropy(logits,y[i].cuda())
            loss.backward(); torch.nn.utils.clip_grad_norm_(list(net.parameters())+list(head.parameters()),1); optimizer.step(); loss_sum+=loss.item()
            if step%300==0: print('epoch',epoch+1,'step',step,'loss',loss.item(),flush=True)
        vp=probabilities(net,head,vt,'cuda'); accuracy=float((vp.argmax(1)==vy).mean())
        history.append({'epoch':epoch+1,'val_accuracy':accuracy,'loss':loss_sum/(step+1)})
        print(history[-1],flush=True)
        if accuracy>best:
            best=accuracy; stale=0
            torch.save({'encoder':net.state_dict(),'head':head.state_dict()},OUT/'weights.pt')
        else: stale+=1
        if stale>=2: break
    fit_seconds=time.perf_counter()-fit
    state=torch.load(OUT/'weights.pt',weights_only=True); net.load_state_dict(state['encoder']); head.load_state_dict(state['head'])
    del optimizer
    torch.cuda.empty_cache()
    # Only hash-bound locally authored v0 pickle is loaded.
    assert v.sha(BASE/'categorizer.joblib')==baseline['model_sha256']
    bundle=joblib.load(BASE/'categorizer.joblib')
    def v0(text):
        p=bundle['model'].predict_proba(bundle['vector'].transform(text)); result=np.zeros((len(text),len(labels)))
        for j,k in enumerate(bundle['model'].classes_): result[:,index[k]]=p[:,j]
        return result/result.sum(1,keepdims=True)
    vp=probabilities(net,head,vt,'cuda'); bp=v0([r['descriptor'] for r in val])
    selection=[{'encoder_weight':w,'accuracy':float(((w*vp+(1-w)*bp).argmax(1)==vy).mean())} for w in [1,.75,.5,.25,0]]
    weight=max(selection,key=lambda x:x['accuracy'])['encoder_weight']
    v.dump(OUT/'labels.json',labels); v.dump(OUT/'l2.json',bundle['l2']); shutil.copy2(BASE/'categorizer.joblib',OUT/'v0.joblib'); shutil.copy2(Path(__file__),OUT/'run_source.py'); tokenizer.save_pretrained(OUT/'tokenizer'); net.config.save_pretrained(OUT/'encoder-config')
    manifest={'model':MODEL,'revision':revision,'license':'MIT','license_source':'https://huggingface.co/intfloat/multilingual-e5-base','parameters':params,'training_ids_sha256':ids,'training':baseline['training'],'val_n':len(val),'val_eligible':eligible,'val_ids_sha256':hashlib.sha256('\n'.join(r['id'] for r in val).encode()).hexdigest(),'val_shards':{k:z for k,z in release['shards'].items() if k.startswith('val/')},'history':history,'selection':selection,'encoder_weight':weight,'fit_seconds':fit_seconds,'configuration':{'epochs_max':4,'batch':64,'max_length':64,'precision':'bf16','encoder_lr':2e-5,'head_lr':1e-3,'seed':20261029,'threads':2,'processes':1},'code_sha256':v.sha(Path(__file__)), 'scorer_sha256':v.sha(v.REPO/'src/finlab/bench/score.py'), 'subset_sha256':v.sha(v.SUBSET), 'versions':{k:importlib.metadata.version(k) for k in ['torch','transformers','scikit-learn','numpy','huggingface-hub']}}
    import categorizer_cascade as cascade
    cascade_state=cascade.prepare(val, labels, vp*weight+bp*(1-weight), vy, OUT)
    manifest['cascade']=cascade_state['manifest']
    manifest['artifact_hashes']={str(p.relative_to(OUT)):v.sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()}
    manifest['artifact_sha256']=hashlib.sha256(json.dumps(manifest['artifact_hashes'],sort_keys=True).encode()).hexdigest()
    v.dump(OUT/'manifest.json',manifest) # Freeze selection before final cohort inference.
    data=v.cohort(); text=[json.loads(r['input'])['descriptor'] for r in data]; bt=tokenizer(['query: '+t for t in text],padding='max_length',truncation=True,max_length=64,return_tensors='pt')
    torch.cuda.synchronize(); t=time.perf_counter(); bt=tokenizer(['query: '+z for z in text],padding='max_length',truncation=True,max_length=64,return_tensors='pt'); gp=probabilities(net,head,bt,'cuda'); bprob=v0(text); torch.cuda.synchronize(); gpu_seconds=time.perf_counter()-t
    net.cpu(); head.cpu(); probabilities(net,head,{k:z[:64] for k,z in bt.items()},'cpu')
    t=time.perf_counter(); bt=tokenizer(['query: '+z for z in text],padding='max_length',truncation=True,max_length=64,return_tensors='pt'); cp=probabilities(net,head,bt,'cpu'); v0(text); cpu_seconds=time.perf_counter()-t
    cascade_result=cascade.evaluate(cascade_state, data, text, weight*gp+(1-weight)*bprob, OUT)
    pred=(weight*gp+(1-weight)*bprob).argmax(1)
    items=[(r,{'l3':labels[int(p)],'l2':bundle['l2'][labels[int(p)]]}) for r,p in zip(data,pred)]
    result={'cascade':cascade_result,'manifest':manifest,'all':v.summarize(items),'slices':{s:v.summarize([(r,p) for r,p in items if r['slice']['split']==s]) for s in sorted({r['slice']['split'] for r in data})},'gpu_rows_s':1000/gpu_seconds,'cpu_rows_s':1000/cpu_seconds,'cpu_gpu_argmax_agreement':float((cp.argmax(1)==gp.argmax(1)).mean()),'coverage':1,'abstention':0,'wall_seconds':time.perf_counter()-start,'energy_method':'Estimate only: GPU phase assumed 300W GPU + 65W CPU, CPU inference 65W; excludes downloads, idle and setup.'}
    result['estimated_energy_wh']=(result['wall_seconds']-cpu_seconds)*365/3600+cpu_seconds*65/3600
    v.dump(OUT/'result.json',result); v.dump(v.REPO/'bench/reports/categorizer-encoder-v2-cat-1k.json',result)
    cascade.seal(OUT)
    print('DONE', OUT, flush=True)
if __name__=='__main__': main()

