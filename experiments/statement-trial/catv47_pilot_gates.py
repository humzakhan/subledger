"""Bounded val-only checks; no precision judgments."""
from catv47_patch import *
def main():
 pool=list(rows(OUT,'val'));decisions=json.loads((OUT/'reports/identity_decisions.json').read_text());audit=json.loads((OUT/'reports/b2b_audit.json').read_text());bad=collections.Counter();repeat=collections.Counter();original={r['id'] for r in rows(BASE,'val')}
 for r in pool:
  pid=r.get('place_id');d=decisions.get(str(pid))
  if r['id'] not in original or r['split']!='val':bad['frozen_id_split']+=1
  if d and d['drop']:bad['name_or_identity']+=1
  if r.get('merchant_name'):repeat[norm_key(r['merchant_name'])]+=1
  if r['l3'] in ('cafe','vehicle_service'):bad['canonical_leaf']+=1
  if pid is not None and r['l3'] in AMOUNTS:
   lo,_,hi=AMOUNTS[r['l3']]
   if not Decimal(lo)<=Decimal(r['amount'])<=Decimal(hi):bad['amount']+=1
  if str(pid) in audit and audit[str(pid)]['verdict'].get('consumer') is not True:bad['nonconsumer']+=1
 old=json.loads((OUT/'reports/pilot_gates.json').read_text());old['gates']={k:{'pass':v==0,'violations':v} for k,v in {**{k:bad[k] for k in ('frozen_id_split','name_or_identity','canonical_leaf','amount','nonconsumer')},'identity_cap':sum(v>5 for v in repeat.values())}.items()};old['sample_rows']=len((OUT/'reports/pilot_precision_sample.jsonl').read_bytes().splitlines());dump(OUT/'reports/pilot_gates.json',old)
 print('PILOT_GATES',old['gates'],flush=True)
if __name__=='__main__':main()
