"""New-seed ungraded draws, using the v4.6 merchant-only sampling population."""
from catv47_patch import *
def main():
 parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open())};selected={};pop={};pilot=[];physical_train=collections.Counter()
 for split in ('train','val','test_unseen_city','test_unseen_chain','not_in_db_control','test_fr_qc'):
  rng=random.Random(SEED+hashed(split));pool=[];n=0;cap=100 if split=='val' else 50
  for r in rows(OUT,split):
   if split=='train' and r.get('place_id') is not None:physical_train[r['l3']]+=1
   if not (r.get('place_id') is not None or r.get('digital_service') or r.get('transit_service') or r.get('biller')):continue
   n+=1
   if len(pool)<cap:pool.append(r)
   elif (j:=rng.randrange(n))<cap:pool[j]=r
  assert len(pool)==cap,(split,n,cap)
  for r in pool:
   r['data_path']=f'data/{split}/00000.jsonl';r['path']=r.get('acceptance_path')
   p=parents.get(r.get('place_id'))
   if p:r.update(source_categories=json.loads(p['source_category_labels']) if p.get('source_category_labels') else None,original_l3=p.get('original_l3'),specific_evidence=p.get('specific_evidence'))
  if split=='val':pilot=pool;pool=random.Random(SEED+hashed('val-final')).sample(pool,50)
  selected[split]=pool;pop[split]=n
 for name,values in [('precision_sample.jsonl',[r for values in selected.values() for r in values]),('pilot_precision_sample.jsonl',pilot)]:
  with (OUT/'reports'/name).open('w',encoding='utf-8') as f:
   for r in values:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
 dump(OUT/'reports/train_merchant_l3.json',dict(physical_train))
 receipt={'seed':SEED,'rows':300,'per_split':{s:len(v) for s,v in selected.items()},'population':pop,'sampling':'uniform merchant-event reservoir; same eligibility as v4.6; val final is uniform nested draw from 100-row pilot','sha256':hashlib.sha256((OUT/'reports/precision_sample.jsonl').read_bytes()).hexdigest(),'judgments':'UNMEASURED; no implementation self-grading'};dump(OUT/'reports/precision_sample_receipt.json',receipt)
 if (OUT/'reports/gates.json').exists():
  g=json.loads((OUT/'reports/gates.json').read_text());qc=json.loads((OUT/'reports/counts.json').read_text())['test_fr_qc'];near=all(n/qc['after']<=physical_train[k]/sum(physical_train.values())+.02+1/qc['after'] for k,n in qc['l3'].items())
  if 'V47-6' in g:
   ok=max(g['V47-6']['value'].values())<=5 and near;g['V47-6'].update(pass_=ok);g['V47-6'].pop('pass_',None);g['V47-6']['pass']=ok;g['V47-6']['status']='PASS' if ok else 'FAIL'
  g['R6b']={'pass':False,'status':'pending independent review','target':'WRONG <=2%, MINOR <=3%','value':receipt};dump(OUT/'reports/gates.json',g)
 if (OUT/'reports/precision_audit.json').exists():
  a=json.loads((OUT/'reports/precision_audit.json').read_text());a['sample_sha256']=receipt['sha256'];dump(OUT/'reports/precision_audit.json',a)
 print('UNGRaded samples: 100 val, 300 total, 50 per split; seed',SEED,flush=True)
if __name__=='__main__':main()

