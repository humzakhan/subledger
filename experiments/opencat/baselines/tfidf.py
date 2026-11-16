"""Delaware train-agency AND train-vendor character TF-IDF/LR baseline."""
import json
from .common import DATA, parser, load, emit, metadata

def main():
    p = parser()
    a = p.parse_args()
    rows, done = load(a, 'tfidf')
    from experiments.opencat.data.build_edev import bucket
    from experiments.public_ledgers.build import LabelMap, payee_group
    from pathlib import Path
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    reserved = json.loads((DATA/'opencat/edev-v0/reserved.json').read_text(encoding='utf-8'))
    agencies = set(sum(reserved['dev_agency_units'].values(), []))
    vendors = set(reserved['dev_vendor_keys'])
    lm = LabelMap(Path('experiments/public_ledgers/label_map.yaml'))
    if lm.version != 'public-map-1' or not lm.status.startswith('FROZEN'): raise ValueError('Map not frozen')
    texts, labels = [], []
    with (DATA/'v7/public_ledgers/parsed/delaware_state_cards.jsonl').open(encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['source'] != 'A': raise ValueError('Non-Delaware row')
            key = payee_group(r['raw_description'])
            if r['unit'] in agencies or key in vendors or bucket('agency',r['unit']) >= 70 or bucket('vendor',key) >= 80: continue
            cat = lm.category(r['raw_description'],key,r['src_label'])
            if cat != 'U': texts.append(r['raw_description']); labels.append(cat)
    model = make_pipeline(TfidfVectorizer(analyzer='char', ngram_range=(3,5), min_df=2, max_features=200000), LogisticRegression(max_iter=300, solver='lbfgs', n_jobs=1))
    model.fit(texts,labels)
    classes = list(model[-1].classes_)
    skipped = 0
    with a.out.open('a',encoding='utf-8') as f:
        for ep in rows:
            if ep['taxonomy_kind'] not in ('canonical','renamed') or ep['taxonomy_id'] != 'guide23-v1': skipped+=1; continue
            if ep['episode_id'] in done: continue
            probs = model.predict_proba([ep['text']])[0]
            scores = {c['cat_id']: float(probs[classes.index(c['cat_id'])]) if c['cat_id'] in classes else 0.0 for c in ep['candidates']}
            total = sum(scores.values())
            if total <= 0: raise ValueError('No trained candidate')
            scores = {k:v/total for k,v in scores.items()}
            emit(f,ep,'tfidf',scores,max(scores.values()))
    metadata(a,dict(runner='tfidf.py',train_rows=len(texts),skipped=skipped,label_map_sha=lm.sha256))
    print(f'TFIDF train={len(texts)}, skipped native/unseen={skipped}',flush=True)

if __name__ == '__main__': main()
