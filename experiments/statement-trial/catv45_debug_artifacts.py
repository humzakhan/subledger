from catv45_common import *
from catv45_rules import artifact,NEW_RULES
parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open())}
seen=set()
for path in (OUT/'data').glob('*/*.jsonl'):
 for line in path.open():
  r=json.loads(line)
  if artifact(r.get('merchant_name') or '') or artifact(r['descriptor']):
   key=r['place_id'] or r.get('merchant_name')
   if key not in seen:
    seen.add(key);p=parents.get(r['place_id'],{});print(json.dumps({'id':r['id'],'name':r.get('merchant_name'),'d':r['descriptor'],'city':p.get('city'),'region':p.get('region'),'split':r['split']},ensure_ascii=True),flush=True)
sel=json.loads((OUT/'reports/selection.json').read_text());print('MISSING RULES',sorted(set(NEW_RULES)-set(sel['veto_rules'])))
