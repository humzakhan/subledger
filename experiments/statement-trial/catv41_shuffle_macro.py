"""Complete missing v4 shuffled-control macro measurement with one identical capped fit."""
from catv41_common import *
from collections import Counter
import time

def main():
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.multiclass import OneVsRestClassifier
    seed=202610274;path=OUT/'comparison_v4/reports/baselines.json'
    baseline=json.loads(path.read_text());selected={};start=time.time()
    if all('macro_l3' in r for r in baseline['label_shuffle'].values()):raise RuntimeError('already measured')
    for s in SPLITS:
        rng=random.Random(seed+31+SPLITS.index(s));pool=[];n=0;cap=120000 if s=='train' else 10000
        for p in sorted((V4/'data'/s).glob('*.jsonl')):
            for line in p.open():
                r=json.loads(line);n+=1;v=(r['id'],r['descriptor_norm'],r['l3'])
                if len(pool)<cap:pool.append(v)
                elif (j:=rng.randrange(n))<cap:pool[j]=v
        digest=hashlib.sha256(encode([r[0] for r in pool])).hexdigest()
        if digest!=baseline['sample_id_sha256'][s]:raise ValueError('sample identity mismatch')
        selected[s]=pool
    train=selected['train'];vector=TfidfVectorizer(analyzer='char',ngram_range=(3,5),max_features=20000,min_df=3,sublinear_tf=True,dtype=np.float32)
    X=vector.fit_transform([r[1] for r in train]);y=np.array([r[2] for r in train])
    clf=OneVsRestClassifier(LogisticRegression(**baseline['config']['logistic']),n_jobs=1)
    clf.fit(X,np.random.default_rng(seed+99).permutation(y))
    for s in SPLITS[1:]:
        rows=selected[s];truth=[r[2] for r in rows];p=clf.predict(vector.transform([r[1] for r in rows]))
        per=Counter(truth);correct=Counter(t for t,h in zip(truth,p) if t==h)
        acc=sum(correct.values())/len(rows)
        if acc!=baseline['label_shuffle'][s]['accuracy_l3']:raise ValueError('control row accuracy changed')
        baseline['label_shuffle'][s].update(macro_l3=sum(correct[k]/n for k,n in per.items())/len(per),macro_l3_leaves=len(per))
    baseline['additional_shuffle_macro_completion']={'wall_seconds':time.time()-start,
      'reason':'one identical v4 capped control-only fit to complete missing macro metric; sample hashes and per-row scores exactly reproduced','models_saved':False}
    write(path,baseline);print('V4 SHUFFLE MACRO COMPLETE',baseline['label_shuffle'],flush=True)

if __name__=='__main__':main()
