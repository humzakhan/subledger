"""Bounded normalized-text TF-IDF/logistic training and descriptor shuffle control."""
from __future__ import annotations
import json,random,time,os,warnings,argparse,platform,resource
from pathlib import Path
from collections import Counter
import joblib,numpy as np,sklearn,scipy
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
from normalize import normalize
from catpatch2_build import ROOT,SEED,lines,HERE
from smoke_common import sha,write,process_rss_bytes

LIMIT=300_000

def features(row:dict) -> dict:
    return {k:row[k] for k in ('amount_sign','amount_bucket','account_type')}

def infer(bundle:dict,data:list[dict]) -> tuple[np.ndarray,np.ndarray]:
    x=hstack([bundle['text_vectorizer'].transform([normalize(r['descriptor']) for r in data]),bundle['context_vectorizer'].transform([features(r) for r in data])]).tocsr()
    probs=bundle['model'].predict_proba(x);idx=probs.argmax(axis=1)
    return bundle['model'].classes_[idx],probs[np.arange(len(data)),idx]

def main() -> None:
    p=argparse.ArgumentParser();p.add_argument('--control',action='store_true');a=p.parse_args();start=time.monotonic()
    data=[];rng=random.Random(SEED);n=0
    for n,row in enumerate(lines(ROOT/'tasks/categorizer/train.jsonl'),1):
        if len(data)<LIMIT:data.append(row)
        else:
            i=rng.randrange(n)
            if i<LIMIT:data[i]=row
    print('reservoir',n,len(data),flush=True)
    if a.control:
        idx=[i for i,r in enumerate(data) if r.get('merchant_id')]
        descriptors=[data[i]['descriptor'] for i in idx];random.Random(SEED).shuffle(descriptors)
        for i,s in zip(idx,descriptors):data[i]['descriptor']=s
    text=TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=30000,sublinear_tf=True)
    context=DictVectorizer()
    x=hstack([text.fit_transform([normalize(r['descriptor']) for r in data]),context.fit_transform([features(r) for r in data])]).tocsr()
    print('matrix',x.shape,x.nnz,'rss',process_rss_bytes(),flush=True)
    model=LogisticRegression(solver='saga',max_iter=150,tol=1e-3,random_state=128,C=4,n_jobs=1)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning);model.fit(x,[r['label'] for r in data])
    bundle={'contract':'catpatch2-normalized-tfidf-logistic-1','model':model,'text_vectorizer':text,'context_vectorizer':context,'normalize_sha256':sha(HERE/'normalize.py')}
    name='shuffle' if a.control else 'categorizer-v2';dest=ROOT/'models'/f'{name}.joblib';dest.parent.mkdir(exist_ok=True)
    joblib.dump(bundle,dest,compress=3)
    write(ROOT/'reports'/f'train_{name}.json',{'versions':{'python':platform.python_version(),'numpy':np.__version__,'sklearn':sklearn.__version__,'scipy':scipy.__version__,'joblib':joblib.__version__},'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'family':'char TF-IDF 3-5, 30000 features, min_df2, sublinear_tf; DictVectorizer sign/bucket/account; saga logistic C4 max_iter150 tol.001 seed128','sampling':{'method':'fixed-seed uniform streaming reservoir','seed':SEED,'available_rows':n,'used_rows':len(data),'cap':LIMIT,'reason':'bounded local memory/compute; same reservoir and settings for headline/control'},'control':a.control,'control_method':'uniform descriptor-string permutation over merchant rows of the fixed train reservoir only; contexts/labels unchanged; no lookup in control evaluation' if a.control else None,'sample_label_counts':Counter(r['label'] for r in data),'sample_brand_count':len({r['brand_id'] for r in data if r.get('brand_id')}),'wall_seconds':time.monotonic()-start,'rss_end_bytes':process_rss_bytes(),'warnings':[str(w.message) for w in caught],'model_sha256':sha(dest),'train_sha256':sha(ROOT/'tasks/categorizer/train.jsonl'),'code_sha256':sha(Path(__file__))})
    print('saved',dest,'seconds',time.monotonic()-start,flush=True)
if __name__=='__main__':main()

