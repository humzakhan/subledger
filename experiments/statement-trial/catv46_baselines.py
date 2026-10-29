"""Report-only train-only TF-IDF/logistic and true label-shuffle sanity fit."""
from __future__ import annotations
import json
import random
import resource
import time
import warnings
from collections import Counter
from catv46_common import *

def main() -> None:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.multiclass import OneVsRestClassifier
    from sklearn.metrics import accuracy_score
    if (OUT/'reports/baselines.json').exists():raise FileExistsError('final scoring already recorded')
    # Freeze data/code/config before fitting or final baseline inference.
    config={'train_cap':120000,'eval_cap_per_split':10000,'seed':SEED+31,
      'tfidf':{'analyzer':'char','ngram_range':[3,5],'max_features':20000,'min_df':3,'sublinear_tf':True},
      'logistic':{'C':1.0,'solver':'liblinear','max_iter':100,'tol':0.01,'random_state':SEED},
      'multiclass':'one_vs_rest','workers':1,'native_thread_cap':4,
      'inputs':'descriptor_norm only; no label/view/lookup/source/group/location/amount fields',
      'shuffle':'permute training labels only with fixed seed; same X and hyperparameters',
      'purpose':'sanity only; no serialized production model'}
    write(OUT/'reports/baseline_freeze.json',{'configuration':config,
      'data_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),
      'split_manifest_sha256':sha(OUT/'frozen_splits.json'),
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv46*.py')}})
    selected={};populations={};sample_hashes={};majority={}
    for s in SPLITS:
        rng=random.Random(SEED+31+SPLITS.index(s));pool=[];n=0;labels=Counter()
        cap=config['train_cap'] if s=='train' else config['eval_cap_per_split']
        for path in sorted((OUT/'data'/s).glob('*.jsonl')):
            for line in path.open(encoding='utf-8',buffering=1048576):
                r=json.loads(line);n+=1;labels[r['l3']]+=1
                v=(r['id'],r['descriptor_norm'],r['l3'])
                if len(pool)<cap:pool.append(v)
                elif (j:=rng.randrange(n))<cap:pool[j]=v
        selected[s]=pool;populations[s]=n
        sample_hashes[s]=hashlib.sha256(encode([v[0] for v in pool])).hexdigest()
        majority[s]={'l3':labels.most_common(1)[0][0] if labels else None,
          'rate':labels.most_common(1)[0][1]/n if n else None,'sample_n':len(pool),'population_n':n}
        print('sample',s,len(pool),'of',n,flush=True)
    t0=time.time()
    train=selected['train'];vector=TfidfVectorizer(analyzer='char',ngram_range=(3,5),
      max_features=20000,min_df=3,sublinear_tf=True,dtype=np.float32)
    X=vector.fit_transform([r[1] for r in train]);y=np.array([r[2] for r in train])
    tfidf_seconds=time.time()-t0
    def model():
        return OneVsRestClassifier(LogisticRegression(**config['logistic']),n_jobs=1)
    warnings_list=[];train_seconds={};models={}
    for name,labels in [('char_logistic',y),('label_shuffle',np.random.default_rng(SEED+99).permutation(y))]:
        start=time.time();clf=model()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');clf.fit(X,labels)
        warnings_list.extend({'model':name,'category':w.category.__name__,'message':str(w.message)} for w in caught)
        models[name]=clf;train_seconds[name]=time.time()-start
        print('fit',name,round(train_seconds[name],3),'seconds',flush=True)
    contract=taxonomy();result={};control={}
    predictions=[]
    for s in SPLITS[1:]:
        rows=selected[s]
        if not rows:result[s]={'n':0};continue
        xx=vector.transform([r[1] for r in rows]);truth=[r[2] for r in rows]
        p=models['char_logistic'].predict(xx);sp=models['label_shuffle'].predict(xx)
        predictions.extend({'id':row[0],'split':s,'truth':row[2],'prediction':str(h)} for row,h in zip(rows,p))
        d={'n':len(rows),'population_n':populations[s],'source':'fixed_seed_uniform_reservoir',
          'max_binomial_95_half_width':1.96*(.25/len(rows))**.5}
        for level in ['l1','l2','l3']:
            truthlevel=truth if level=='l3' else [contract['l3'][k][level] for k in truth]
            predlevel=p if level=='l3' else [contract['l3'][k][level] for k in p]
            d['accuracy_'+level]=float(accuracy_score(truthlevel,predlevel))
            level_counts=Counter(truthlevel);level_correct=Counter(t for t,predicted in zip(truthlevel,predlevel) if t==predicted)
            d['macro_'+level]=float(sum(level_correct[k]/n for k,n in level_counts.items())/len(level_counts))
        per=Counter(truth);correct=Counter(t for t,h in zip(truth,p) if t==h)
        d['macro_l3']=sum(correct[k]/n for k,n in per.items())/len(per)
        d['macro_l3_leaves']=len(per)
        result[s]=d;acc=float(accuracy_score(truth,sp))
        control[s]={'n':len(rows),'accuracy_l3':acc,'majority_rate':majority[s]['rate'],
          'macro_l3':float(sum(sum(t==h==k for t,h in zip(truth,sp))/count for k,count in per.items())/len(per)),
          'macro_l3_leaves':len(per),
          'target':2*majority[s]['rate'],'pass':acc<=2*majority[s]['rate'],
          'train_majority_rate':majority['train']['rate'],
          'also_passes_2x_train_majority':acc<=2*majority['train']['rate']}
    write(OUT/'reports/baselines.json',{'config':config,'sample_id_sha256':sample_hashes,
      'majority':majority,'char_logistic':result,'label_shuffle':control,'train_seconds':train_seconds,
      'tfidf_seconds':tfidf_seconds,'features':X.shape[1],'train_matrix_nnz':X.nnz,
      'warnings':warnings_list,'max_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
      'models_saved':False,'wall_seconds':time.time()-t0})
    with (OUT/'reports/baseline_predictions.jsonl').open('wb',buffering=1048576) as handle:
        for row in predictions:handle.write(encode(row))
    print('BASELINES COMPLETE',json.dumps({'char':result,'shuffle':control}),flush=True)

if __name__=='__main__':
    import sys
    if '--v4' in sys.argv:
        from catv46_common import OUT as V41
        OUT=V41/'comparison_v4'
        OUT.mkdir(exist_ok=True);(OUT/'reports').mkdir(exist_ok=True)
        # Read original data through a link, outputs remain in the new root.
        for name in ('data','frozen_splits.json'):
            p=OUT/name
            if not p.exists():p.symlink_to(V4/name,target_is_directory=name=='data')
        (OUT/'reports/shard_sha256.json').write_bytes((V4/'reports/shard_sha256.json').read_bytes())
        SEED=202610274
    main()
