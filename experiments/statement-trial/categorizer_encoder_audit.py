"""Read-only fictional v0 gas/apparel diagnosis; run before encoder selection."""
import local_categorizer as v
import joblib,json
from collections import Counter
assert v.sha(v.DATA/'models/local-categorizer-v45-20261029/categorizer.joblib') == v.read(v.REPO/'bench/reports/local-categorizer-cat-1k.json')['model_sha256']
b=joblib.load(v.DATA/'models/local-categorizer-v45-20261029/categorizer.joblib')
d=v.cohort(); pred=b['model'].predict(b['vector'].transform([json.loads(r['input'])['descriptor'] for r in d]))
bad=[r for r,p in zip(d,pred) if r['gold']['l3']=='gas_station' and 'apparel' in p.lower()]
print('errors',len(bad)); print([(r['id'],r['input'],r['gold']) for r in bad[:5]])
print('gas gold labels',Counter(r['gold']['l3'] for r in d if 'gas' in r['gold']['l3']))
pool,meta=v.training_pool()
import hashlib
identity=hashlib.sha256('\n'.join(r['id'] for r in pool).encode()).hexdigest()
assert identity==v.read(v.REPO/'bench/reports/local-categorizer-cat-1k.json')['training']['training_ids_sha256']
print('identity',identity,'labels',Counter(r['l3'] for r in pool).most_common(8))
for word in ['valero','tom thumb']:
 print(word,Counter(r['l3'] for r in pool if word in r['descriptor'].lower()))
features=b['vector'].get_feature_names_out()
for r in bad[:5]:
 x=b['vector'].transform([json.loads(r['input'])['descriptor']]); p=b['model'].predict(x)[0]; est=b['model'].estimators_[list(b['model'].classes_).index(p)]; vals=x.multiply(est.coef_).tocoo(); top=sorted(zip(vals.data,vals.col),reverse=True)[:8]
 print(json.loads(r['input'])['descriptor'],p,[(features[i],round(float(z),3)) for z,i in top])
