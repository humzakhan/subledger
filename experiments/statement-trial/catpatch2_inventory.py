from pathlib import Path
import json,collections,yaml
root=Path('/mnt/f/projects/finance-models-data/synthetic')
nsi=json.loads((root/'v3.1-catpatch2/nsi-raw.json').read_text())
for p in nsi:
    items=p['data']['items']; eligible=[x for x in items if any(isinstance(i,str) and (i in ('001','ca','us') or i.startswith(('ca-','us-'))) for i in x.get('locationSet',{}).get('include',[]))]
    if eligible: print(p['path'],len(eligible))
print('IDENTITIES',list(map(json.loads,(root/'v3.1-catpatch1/reports/identity_map.jsonl').read_text().splitlines()))[:2])
print('CUES',yaml.safe_load(Path('/mnt/f/projects/finance-models-lab/experiments/statement-trial/merchant_lexicon.yaml').read_text(encoding='utf-8-sig'))['cues'])
print('INV',len(json.loads((root/'v3.1-catpatch1/reports/inventory.json').read_text())['merchants']))
print('ROWS',next(json.loads(l) for l in (root/'v3.1-catpatch1/tasks/categorizer/train.jsonl').open() if 'name_tier' in l))
print('CARD',(root/'v3.1-catpatch2/sources/external-README.md').read_text()[1800:4300])

