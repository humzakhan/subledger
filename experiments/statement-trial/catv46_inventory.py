import sys,json,sqlite3
from pathlib import Path
from collections import Counter
r=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.5'); ps=[json.loads(x) for x in (r/'merchant_parents.jsonl').open()]
for s in ['train','val','test_unseen_city','test_unseen_chain','not_in_db_control','test_fr_qc']:
 pool=[p for p in ps if p['split']==s];print(s,'parents',len(pool),'names',len({p['norm_key'] for p in pool}),'chains',len({p['chain_id'] for p in pool if p['chain_id']}))
db=sqlite3.connect('file:/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite?mode=ro',uri=True)
print('indexes',db.execute("SELECT name,sql FROM sqlite_master WHERE type='index' AND tbl_name='places'").fetchall())
print('locality counts',db.execute('select count(*) from localities').fetchone())
t=json.loads((r/'contracts/taxonomy_v2.json').read_text())
print('possible leaves',[(k,v['l2']) for k,v in t['l3'].items() if any(x in k for x in ('cater','furn','dessert','family','rural','event','cloud','superstore','pediatric','appliance','electronic','primary_care','software','child','attraction'))])
print('top names',Counter(p['name'] for p in ps).most_common(25))
print('nonmerchant generic',next(json.loads(x) for x in (r/'nonmerchant_parents.jsonl').open() if not any(json.loads(x).get(k) for k in ('biller','digital_service','transit_service'))))
