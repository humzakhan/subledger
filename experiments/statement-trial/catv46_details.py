import json
from pathlib import Path
r=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.5')
for x in (r/'merchant_parents.jsonl').open():
 p=json.loads(x)
 if p['l3'] in ('event_venue','family_service','rural_attraction','pediatric_clinic','superstore'):print({k:p[k] for k in ('name','l3','source_category_labels')})
print(json.loads((r/'contracts/consumer_billers.json').read_text()))
print('chain map keys',json.loads((r/'contracts/chain_map.json').read_text()).keys())
print('mapping sample',list(json.loads(Path('/mnt/f/projects/finance-models-data/reference/places/taxonomy_mapping.json').read_text())['overture'].items())[:3])
