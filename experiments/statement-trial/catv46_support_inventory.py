import json
from pathlib import Path
from collections import Counter
root=Path('/mnt/f/projects/finance-models-data/synthetic')
for version in ('categorizer-v4.3','categorizer-v4.5'):
 path=root/version/('merchant_parents.jsonl' if version.endswith('4.3') else 'candidates.jsonl')
 counts=Counter();items=[]
 for line in path.open():
  p=json.loads(line)
  if p['l3'] in ('event_venue','family_service','pediatric_clinic','rural_attraction','superstore'):
   counts[p['l3'],p['split']]+=1
   if p['split']=='train':items.append({k:p.get(k) for k in ('id','name','l3','source_category_labels')})
 print(version,dict(counts),items[:20])
