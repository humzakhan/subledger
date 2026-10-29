import json,sqlite3
from pathlib import Path
from collections import Counter,defaultdict
root=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.5')
for name in ('merchant_parents','nonmerchant_parents'):
 rows=[json.loads(x) for x in (root/(name+'.jsonl')).open()]
 print(name,len(rows),'first',json.dumps(rows[0],ensure_ascii=False))
 print('leaves',Counter(p['l3'] for p in rows).most_common())
 if name=='merchant_parents':
  print('source categories',Counter(str(p.get('source_category_labels')) for p in rows).most_common(30))
  for pat in ('auntie','body shop','merle','sephora','sears','cater','subway','chocolato','rouge','blinds','maxi','super c'):
   matches=[{k:p.get(k) for k in ('name','l3','source_category_labels','chain_id','country','region','city','audit_identity')} for p in rows if pat in p['name'].lower()]
   print(pat,len(matches),matches[:3])
db=sqlite3.connect('file:/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite?mode=ro',uri=True)
print('schema',db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE '%fts%' ").fetchall())
print('localities',db.execute('SELECT * FROM localities LIMIT 3').fetchall())
print('data first',next((root/'data/train').glob('*.jsonl')).open().readline())
print('Q6',[(r['id'],r['reason']) for r in json.loads((root/'reports/self_review.json').read_text())['unrealistic']])
