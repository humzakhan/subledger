"""Apply official admin-unit lists as an additional deterministic drop-only filter."""
from catv47_patch import *
def main():
 ca=json.loads((OUT/'contracts/canadian_admin_units.json').read_text());us=json.loads((OUT/'contracts/us_admin_units.json').read_text());provs=dict(zip(['10','11','12','13','24','35','46','47','48','59','60','61','62'],['NL','PE','NS','NB','QC','ON','MB','SK','AB','BC','YT','NT','NU']))
 excluded={('CA',provs[r['attributes']['PRUID']],norm_key(r['attributes']['CSDNAME'])) for r in ca['response']['features']}
 excluded|={('US',r['USPS'],norm_key(r['NAME'])) for r in us['records']}
 tax=json.loads((OUT/'contracts/taxonomy_v2.json').read_text());originals={p['id']:p for p in map(json.loads,(BASE/'merchant_parents.jsonl').open())}
 counts=json.loads((OUT/'reports/counts.json').read_text());actions=json.loads((OUT/'reports/actions.json').read_text());samples={};train=collections.Counter()
 for split in ('val','train','test_unseen_city','test_unseen_chain','not_in_db_control','test_fr_qc'):
  pool=[];drop=collections.Counter()
  for r in rows(OUT,split):
   parent=originals.get(r.get('place_id'))
   if parent and not parent.get('source_category_labels'):
    leaf={'cafe':'coffee_shop','vehicle_service':'automotive_service'}.get(parent['l3'],parent['l3'])
    if r['l3']!=leaf:
     c=tax['l3'][leaf];r.update(l3=leaf,l2=c['l2'],l1=c['l1'],budget_view=c['budget'],bookkeeping_view=c['bookkeeping'],bookkeeping_rule_id=c['bookkeeping']['rule_id'],needs_context=c['bookkeeping']['needs_context']);drop['relabel:unknown_category_isolation']+=1
   name=norm_key(r.get('merchant_name') or '')
   parts=re.split(r'\b(?:and|et|with|featuring|since)\b',name,maxsplit=1)
   if r.get('place_id') is not None and len(parts)>1 and set(parts[0].split())&TYPES and len(parts[1].split())>1:drop['drop:connector_tagline']+=1;continue
   if (r['country'],r['region'],norm_key(r.get('city') or '')) in excluded:drop['drop:official_admin_city']+=1;continue
   pool.append(r)
  if split=='train':train.update(r['l3'] for r in pool if r.get('place_id') is not None)
  if split=='test_fr_qc':
   for _ in range(100):
    limits={k:max(1,math.floor((train[k]/sum(train.values())+.02)*len(pool))) for k in {r['l3'] for r in pool}};seen=collections.Counter();new=[]
    for r in pool:
     if seen[r['l3']]>=limits[r['l3']]:drop['drop:fr_qc_leaf_share_official_filter']+=1
     else:seen[r['l3']]+=1;new.append(r)
    if len(pool)==len(new):break
    pool=new
  dest=OUT/'data'/split/'00000.jsonl'
  with dest.open('w',encoding='utf-8') as f:
   for r in pool:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
  counts[split]['after']=len(pool);counts[split]['l3']=dict(collections.Counter(r['l3'] for r in pool));actions[split].update(drop)
  rng=random.Random(SEED+hashed(split));chosen=rng.sample(pool,min(100 if split=='val' else 50,len(pool)));samples[split]=chosen[:50]
  if split=='val':
   with (OUT/'reports/pilot_precision_sample.jsonl').open('w',encoding='utf-8') as f:
    for r in chosen:f.write(json.dumps(r,ensure_ascii=False)+'\n')
   dump(OUT/'reports/pilot_gates.json',{'rows':len(pool),'official_admin_units':len(excluded),'additional_drops':dict(drop),'precision':'UNMEASURED','scope':'final city-list pilot applied before other splits'})
 dump(OUT/'reports/train_merchant_l3.json',dict(train));dump(OUT/'reports/counts.json',counts);dump(OUT/'reports/actions.json',actions)
 with (OUT/'reports/precision_sample.jsonl').open('w',encoding='utf-8') as f:
  for split,rs in samples.items():
   for r in rs:r['path']=f'data/{split}/00000.jsonl';f.write(json.dumps(r,ensure_ascii=False)+'\n')
 print('OFFICIAL_CITY_FILTER', {s:counts[s]['after'] for s in counts},flush=True)
if __name__=='__main__':main()



