"""Per-taxonomy train-only TF-IDF/LR on a bounded hash-stratified training mix."""
import json,time
from pathlib import Path
from collections import defaultdict
from .common import DATA,parser,load,emit,metadata,guard

def main():
    a=parser().parse_args(); rows,done=load(a,'tfidf'); start=time.monotonic()
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from experiments.opencat.eval.manifest import sha256
    pool=guard(DATA/'opencat/train-v1-sealed/train'); manifest=sha256(pool/'manifest.json')
    if manifest!='5355323cf61be8d8baf9f44f1f888b56af8b5dc272c68b6d53bdd30fdfc3e6d8': raise ValueError('Training manifest mismatch')
    import gzip,yaml
    from experiments.opencat.reranker import SUFFIX
    from experiments.opencat.eval.manifest import verify
    from experiments.opencat.frozen import EXPECTED_FREEZE_SHA256
    contracts=Path(__file__).parents[1]; frozen_path=contracts/'map/FROZEN.json'
    if sha256(frozen_path)!=EXPECTED_FREEZE_SHA256: raise ValueError('Freeze inventory mismatch')
    frozen=json.loads(frozen_path.read_text(encoding='utf-8'))
    # The broad verifier also hashes a prohibited legacy directory; check only used taxonomies.
    for target in ('guide23-v1','schedc-v1','t2125-v1'):
        relative='experiments/opencat/taxonomy/'+target+'.yaml'
        if sha256(contracts/'taxonomy'/(target+'.yaml'))!=frozen['sha256'][relative]: raise ValueError('Frozen taxonomy mismatch')
    mix=guard(DATA/'opencat/mix-pilot-v1'); verify(mix)
    texts=defaultdict(list); labels=defaultdict(list); seen=defaultdict(set); source_counts=defaultdict(int)
    targets={'guide23-v1','schedc-v1','t2125-v1'}
    lookup={t:{c['label']+': '+c['description']:c['cat_id'] for c in yaml.safe_load((Path(__file__).parents[1]/'taxonomy'/(t+'.yaml')).read_text(encoding='utf-8'))['categories']} for t in targets}
    for shard in sorted(mix.glob('pairs-*.jsonl.gz')):
        with gzip.open(shard,'rt',encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line); source,t,k,variant=row['stratum']
                if t not in targets or k!=0 or variant!='original' or row['label']!=1: continue
                transaction,document=row['prompt'].split('<Query>: ',1)[1].rsplit('\n<Document>: ',1)
                text=transaction.removeprefix('Descriptor: ').rsplit('\nAmount:',1)[0]
                label=lookup[t][document.removesuffix(SUFFIX)]
                key=(text,label)
                if key in seen[t]: continue
                seen[t].add(key); texts[t].append(text); labels[t].append(label); source_counts[source+':'+t]+=1
    models={}
    for t in sorted(targets):
        m=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=50000),LogisticRegression(max_iter=300,solver='lbfgs')); m.fit(texts[t],labels[t]); models[t]=m
        print(t,len(texts[t]),flush=True)
    with a.out.open('a',encoding='utf-8') as f:
        for e in rows:
            if e['taxonomy_id'] not in models or e['episode_id'] in done: continue
            m=models[e['taxonomy_id']]; probs=dict(zip(m[-1].classes_,m.predict_proba([e['text']])[0])); scores={c['cat_id']:float(probs.get(c['cat_id'],0)) for c in e['candidates']}; total=sum(scores.values())
            if total<=0: raise ValueError('No trained candidate')
            scores={k:v/total for k,v in scores.items()}; emit(f,e,'tfidf',scores,max(scores.values()))
    metadata(a,dict(runner='tfidf.py',seconds=time.monotonic()-start,train_manifest_sha256=manifest,train_counts={t:len(texts[t]) for t in targets},fit_iterations={t:int(models[t][-1].n_iter_.max()) for t in targets},max_fit_iterations=300,sampling='all distinct text/label original k0 canonical positives in hash-stratified shuffled pilot mix',mix_manifest_sha256=sha256(mix/'manifest.json'),train_source_taxonomy_counts=dict(source_counts),native_excluded=True))

if __name__=='__main__': main()
