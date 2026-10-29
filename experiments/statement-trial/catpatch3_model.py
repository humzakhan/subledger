"""Frozen local E5 encoder, deduplicated features and weighted logistic fallback."""
from __future__ import annotations
import os
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
import argparse,json,time,random,resource,importlib.metadata as md,warnings
from collections import Counter
from pathlib import Path
import numpy as np,joblib,torch
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from transformers import AutoTokenizer,AutoModel
from catpatch3_setup import ROOT,OLD,HERE,write,sha
from catpatch3_normalize import normalize,alias_keys
from catpatch2_build import lines

FIELDS=('amount_sign','amount_bucket','account_type')
THREADS=8

class Encoder:
    def __init__(self,device: str|None=None) -> None:
        torch.set_num_threads(THREADS)
        self.device=device or ('cuda' if torch.cuda.is_available() else 'cpu')
        path=ROOT/'models/multilingual-e5-small'
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
        self.model=AutoModel.from_pretrained(path,local_files_only=True,trust_remote_code=False).eval().to(self.device)
        self.texts=[];self.vectors=np.empty((0,384),np.float32);self.index={}
        self.encoding_seconds=0.;self.encoded=0
        if (ROOT/'cache/embeddings.npy').exists():
            meta=json.loads((ROOT/'cache/embedding-texts.json').read_text())
            expected=self.signature()
            if meta['signature']!=expected:raise ValueError('stale encoder cache')
            self.texts=meta['texts'];self.vectors=np.load(ROOT/'cache/embeddings.npy',allow_pickle=False)
            self.index={s:i for i,s in enumerate(self.texts)}

    @staticmethod
    def signature() -> dict:
        return {'model_sha':sha(ROOT/'models/multilingual-e5-small/model.safetensors'),'normalize_sha':sha(HERE/'catpatch2_frozen_normalize.py'),'prefix':'query: ','max_length':64,'pooling':'masked mean, L2 normalize float32'}

    def encode_raw(self,texts: list[str],batch_size: int=256) -> np.ndarray:
        if not texts:return np.empty((0,384),np.float32)
        chunks=[];start=time.monotonic()
        with torch.inference_mode():
            for offset in range(0,len(texts),batch_size):
                inp=self.tokenizer(['query: '+s for s in texts[offset:offset+batch_size]],padding=True,truncation=True,max_length=64,return_tensors='pt').to(self.device)
                out=self.model(**inp).last_hidden_state
                mask=inp['attention_mask'].unsqueeze(-1).to(out.dtype)
                pooled=(out*mask).sum(1)/mask.sum(1).clamp_min(1)
                chunks.append(torch.nn.functional.normalize(pooled,p=2,dim=1).cpu().numpy().astype(np.float32))
                if offset and offset%25600==0:print('embedded',offset,len(texts),'seconds',round(time.monotonic()-start,1),flush=True)
        self.encoding_seconds+=time.monotonic()-start;self.encoded+=len(texts)
        return np.concatenate(chunks)

    def ensure(self,texts: list[str]) -> None:
        new=sorted(set(texts)-self.index.keys())
        if len(self.texts)+len(new)>600_000:raise ValueError('unique descriptor cap')
        if not new:return
        print('encode new',len(new),'device',self.device,flush=True)
        vec=self.encode_raw(new)
        self.vectors=np.concatenate([self.vectors,vec]);self.texts.extend(new)
        self.index={s:i for i,s in enumerate(self.texts)}
        np.save(ROOT/'cache/embeddings.npy',self.vectors,allow_pickle=False)
        write(ROOT/'cache/embedding-texts.json',{'signature':self.signature(),'texts':self.texts})

    def vectors_for(self,texts: list[str]) -> np.ndarray:
        self.ensure(texts)
        return self.vectors[np.fromiter((self.index[s] for s in texts),dtype=np.int64,count=len(texts))]

def context(row: dict) -> dict:
    return {k:row[k] for k in FIELDS}

def infer(bundle: dict,data: list[dict],encoder: Encoder) -> tuple[np.ndarray,np.ndarray]:
    texts=[normalize(r['descriptor']) for r in data]
    v=encoder.vectors_for(texts)
    c=bundle['context_vectorizer'].transform([context(r) for r in data])
    x=np.concatenate([v*10.,c.astype(np.float32)],axis=1)
    with threadpool_limits(THREADS):probs=bundle['model'].predict_proba(x)
    return probs,bundle['model'].classes_

def prepare() -> None:
    start=time.monotonic();counts=Counter();total=0
    for r in lines(ROOT/'tasks/categorizer/train.jsonl'):
        key=(normalize(r['descriptor']),*(r[k] for k in FIELDS),r['label'],bool(r.get('merchant_id')),r.get('brand_id') or '')
        counts[key]+=1;total+=1
    if len(counts)>1_500_000:raise ValueError('unique feature record cap')
    keys=sorted(counts);texts=sorted({k[0] for k in keys})
    print('train rows',total,'unique weighted records',len(keys),'descriptors',len(texts),flush=True)
    write(ROOT/'cache/train-records.json',{'fields':['normalized_descriptor',*FIELDS,'label','merchant','brand_id'],'rows':keys,'weights':[counts[k] for k in keys]})
    encoder=Encoder();encoder.ensure(texts)
    write(ROOT/'reports/preparation.json',{'source_rows':total,'unique_feature_label_records':len(keys),'unique_descriptors':len(texts),'encoding_seconds':encoder.encoding_seconds,'encoding_device':encoder.device,'wall_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024})

def train(control: bool=False,C: float=4.,name_override: str|None=None,max_iter: int=1000) -> None:
    start=time.monotonic();d=json.loads((ROOT/'cache/train-records.json').read_text());records=d['rows'];weights=np.array(d['weights'],float)
    ex=json.loads((ROOT/'holdout_exclusions.json').read_text());blocked=set(ex['alias_keys']);ids=set(ex['brand_ids'])
    keep=np.array([r[6] not in ids and not(alias_keys(r[0])&blocked) for r in records])
    if not control:
        write(ROOT/'cache/training-selection.json',{'record_indices':np.flatnonzero(keep).tolist(),'input_sha256':sha(ROOT/'cache/train-records.json'),'exclusions_sha256':sha(ROOT/'holdout_exclusions.json')})
    omitted=int(weights[~keep].sum());records=[r for r,k in zip(records,keep) if k];weights=weights[keep]
    encoder=Encoder();texts=[r[0] for r in records];v=encoder.vectors_for(texts)
    if control:
        # Same full effective population as the headline model. Expand integer
        # weights for an exact row-level merchant descriptor permutation.
        if int(weights.sum())>2_000_000:raise ValueError('shuffle expansion row cap')
        rng=np.random.default_rng(20261027);selection=np.repeat(np.arange(len(records)),weights.astype(np.int64))
        chosen=[records[i] for i in selection];v=v[selection];weights=np.ones(len(chosen))
        merchant=np.array([r[5] for r in chosen],bool);v[merchant]=v[rng.permutation(np.flatnonzero(merchant))]
        records=chosen
    cv=DictVectorizer(sparse=False,dtype=np.float32)
    ctx=cv.fit_transform([{k:r[i+1] for i,k in enumerate(FIELDS)} for r in records])
    x=np.concatenate([v*10.,ctx],axis=1);y=[r[4] for r in records]
    del v
    model=LogisticRegression(C=C,solver='lbfgs',max_iter=max_iter,tol=1e-4,random_state=128)
    with warnings.catch_warnings(record=True) as caught,threadpool_limits(THREADS):
        warnings.simplefilter('always');model.fit(x,y,sample_weight=weights)
    name=name_override or ('shuffle' if control else 'categorizer-v3')
    bundle={'contract':'catpatch3-e5-logistic-1','model':model,'context_vectorizer':cv,'encoder_signature':encoder.signature(),'C':C,'selection_sha256':sha(ROOT/'cache/training-selection.json')}
    dest=ROOT/'models'/f'{name}.joblib';joblib.dump(bundle,dest,compress=3)
    write(ROOT/'reports'/f'train_{name}.json',{'weighted_rows':int(weights.sum()),'records':len(records),'excluded_holdout_closure_rows':omitted,'control':control,'control_method':'same full effective training population, integer weights expanded and exact row-level merchant descriptor permutation; context/label fixed' if control else None,'C':C,'model_sha256':sha(dest),'wall_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'warnings':[str(w.message) for w in caught],'iterations':model.n_iter_.tolist(),'versions':{n:md.version(n) for n in ('torch','transformers','numpy','scikit-learn','scipy','joblib','huggingface_hub')}})
    print('saved',name,'records',len(records),'weighted',int(weights.sum()),'seconds',time.monotonic()-start,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','train','control']);p.add_argument('--C',type=float,default=4.);a=p.parse_args()
    if a.phase=='prepare':prepare()
    else:train(a.phase=='control',a.C)
