import sqlite3,json,sys,importlib.metadata as md
from pathlib import Path
import yaml
db=sqlite3.connect('/home/humza/tickmark-train/places-build/places_v1.sqlite')
print(sys.version, {k:md.version(k) for k in ['scikit-learn','pyyaml','numpy','rapidfuzz']})
print(db.execute("select sql from sqlite_master where name in ('places','chains','localities','place_fts')").fetchall())
db.row_factory=sqlite3.Row
print('place',dict(db.execute('select * from places limit 1').fetchone()))
print('chain',[dict(x) for x in db.execute('select * from chains limit 2')])
root=Path('/mnt/f/projects/finance-models-data')
b=json.loads((root/'synthetic/v3.1-catpatch3/lookup_brands.json').read_text())
print('brands',str(b)[:2500])
t=yaml.safe_load(Path('/mnt/f/projects/fml-catv4-wt/docs/taxonomy/taxonomy_v2.yaml').read_text())
print('taxonomy keys',list(t), 'leaf',next(iter(t['l3'].items())))
print('crosswalk', {k:v for k,v in t.items() if 'cross' in k})
from collections import Counter,defaultdict
cnt=Counter(); examples=defaultdict(list)
for p in sorted((root/'synthetic/v3.1-full/tasks/categorizer').glob('*.jsonl')):
    for line in p.open():
        r=json.loads(line);cnt[r['label']]+=1
        if len(examples[r['label']])<8:examples[r['label']].append(r)
print('nonmerchant',json.dumps({k:{'count':cnt[k],'examples':v} for k,v in examples.items() if k in ['income','internal_transfer','credit_card_payment','cash_atm','government_taxes','fees_interest','other']},ensure_ascii=False))
