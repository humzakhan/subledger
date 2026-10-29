"""Redraw affected amounts while retaining v4.6 purpose and delivery limits."""
from catv47_patch import *
from catv46_policy import amount_cap
from catv46_amounts import DELIVERY_MINIMUM

def apply(r:dict,p:dict,ranges:dict)->None:
 lo,mode,hi=AMOUNTS[r['l3']]
 if r['l3']!='furniture_and_home_store':hi=min(hi,float(amount_cap({**p,'l3':r['l3']},ranges)))
 hi=min(hi,float(ranges[r['l3']]['max']));lo=max(lo,float(ranges[r['l3']]['min']),float(r.get('delivery_minimum') or 0))
 platform=next((key for key in DELIVERY_MINIMUM if key in (r.get('processor') or '').upper()),None)
 if platform:lo=max(lo,float(DELIVERY_MINIMUM[platform][r['currency']]))
 if lo>hi:raise ValueError(('infeasible ticket',r['id'],lo,hi))
 rng=random.Random(hashed(str(SEED)+r['id']));cents=round(rng.triangular(lo*100,hi*100,max(lo,min(mode,hi))*100))
 r.update(amount=format(Decimal(cents)/100,'.2f'),ticket_min=format(Decimal(str(lo)),'.2f'),ticket_max=format(Decimal(str(hi)),'.2f'),ticket_contract='catv47-triangular-1',amount_origin='fictional_catv47_per_leaf')

def main():
 parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open())};ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());ranges['furniture_and_home_store']={'min':'25','max':'650'};dump(OUT/'contracts/amount_ranges.json',ranges)
 for p in parents.values():
  alias=ALIASES.get((p['country'],p['region'],norm_key(p.get('city') or '')))
  if alias:p['v47_original_city']=p['city'];p['city']=alias;p['city_evidence']='user-specified postal alias; frozen split unchanged'
 with (OUT/'merchant_parents.jsonl').open('w',encoding='utf-8') as f:
  for p in parents.values():f.write(json.dumps(p,ensure_ascii=False)+'\n')
 sample_paths=[OUT/'reports/precision_sample.jsonl',OUT/'reports/pilot_precision_sample.jsonl'];samples={str(path):[json.loads(line) for line in path.open(encoding='utf-8')] for path in sample_paths};selected={r['id']:r for values in samples.values() for r in values};updated={}
 for split in json.loads((OUT/'reports/counts.json').read_text()):
  path=OUT/'data'/split/'00000.jsonl';temp=path.with_suffix('.staging')
  with temp.open('w',encoding='utf-8') as f:
   for r in rows(OUT,split):
    if r.get('place_id') is not None and r['l3'] in AMOUNTS:apply(r,parents[r['place_id']],ranges)
    f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
    if r['id'] in selected:updated[r['id']]=r
  temp.replace(path)
 for path,values in samples.items():
  with Path(path).open('w',encoding='utf-8') as f:
   for old in values:
    if old['id'] not in updated:continue
    r=dict(updated[old['id']]);r.update({k:v for k,v in old.items() if k=='path'});f.write(json.dumps(r,ensure_ascii=False)+'\n')
 print('AMOUNTS corrected to inherited purpose/range/delivery intersections',flush=True)
if __name__=='__main__':main()




