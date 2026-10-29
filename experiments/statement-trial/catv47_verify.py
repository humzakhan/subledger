"""Run inherited readbacks against patched artifacts; failures stay visible."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='4'
import importlib,json,shutil,traceback,hashlib,collections
from pathlib import Path
from catv47_patch import BASE,OUT,rows,dump,SEED,AMOUNTS,ADMIN_NAMES,ADMIN,ALIASES
from places_lookup import norm_key
import catv46_common as common
common.OUT=OUT;common.NATIVE=Path('/home/humza/tickmark-train/categorizer-v4.7');common.NATIVE.mkdir(exist_ok=True)
# Inherited audit records are evidence inputs, never claimed as a new audit.
for name in ('audit','nonmerchant_parents.jsonl','sources.json'):
 p=OUT/name
 if not p.exists():p.symlink_to(BASE/name,target_is_directory=(name=='audit'))
for name in ('before_tokens.json','build.json','selection.json','event_allocation.json','llm_audit.json','v46_veto_ledger.json','corrections.json','self_review.json','preservation.json','regression_diagnosis.json','population_paired_measurement.json','training_label_counterfactual.json','reproducibility.json'):
 if (BASE/'reports'/name).exists():shutil.copy(BASE/'reports'/name,OUT/'reports'/name)
dump(OUT/'reports/inherited_inputs.json',{'purpose':'Historical evidence inputs copied from v4.6; these files are not fresh v4.7 measurements. Fresh gate execution is recorded separately in inherited_execution.json.','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE/'reports').glob('*.json') if (OUT/'reports'/p.name).exists()}})
prior_manifest=json.loads((OUT/'reports/shard_sha256.json').read_text()) if (OUT/'reports/shard_sha256.json').exists() else None
manifest={str(p.relative_to(OUT/'data')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'data').glob('*/*.jsonl')}
if '--resume' in __import__('sys').argv and prior_manifest!=manifest:raise ValueError('Cannot resume checks after shard changes')
dump(OUT/'reports/shard_sha256.json',manifest)
import sys
resume='--resume' in sys.argv
status=json.loads((OUT/'reports/inherited_execution.json').read_text()) if resume else {}
tickets=json.loads((OUT/'contracts/tickets.json').read_text());tickets['leaves']['furniture_and_home_store']={**tickets['leaves']['hardware_home_and_garden_store'],'min':'25','max':'650'};dump(OUT/'contracts/tickets.json',tickets)
import catv46_policy
catv46_policy.leaf_tickets=lambda:tickets
trans=json.loads((OUT/'contracts/transactable_categories.json').read_text());trans['taxonomy_leaves']['furniture_and_home_store']=trans['taxonomy_leaves']['hardware_home_and_garden_store'];dump(OUT/'contracts/transactable_categories.json',trans)
dump(OUT/'reports/self_review.json',{'sample_rows':0,'agent_read_complete':False,'local_model_read_complete':False,'per_split':{},'unrealistic':[],'unrealistic_rate':None,'reviewer':'Not rerun: user restricted reaudit to B2B cue cohort'})
dump(OUT/'reports/reproducibility.json',{'identical':False,'subset_counts':{},'first':{},'status':'Independent patch replay not yet measured; inherited rerender not applicable'})
ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());ranges['furniture_and_home_store']={'min':'25','max':'650'};dump(OUT/'contracts/amount_ranges.json',ranges)
from catv47_contracts import main as canonical_ranges
canonical_ranges()
# Do not allow the inherited audit to overwrite the new ungraded precision draw.
sample=(OUT/'reports/precision_sample.jsonl').read_bytes()
patch_counts=json.loads((OUT/'reports/counts.json').read_text())
for name in ('diagnostics','audit','extra_audit','new_gates','gates','baselines'):
 if resume and status.get(name,{}).get('status')=='EXECUTED':continue
 if name=='baselines' and status.get('extra_audit',{}).get('status')=='ERROR':
  status[name]={'status':'BLOCKED','reason':'Material structural readback guard failed'};dump(OUT/'reports/inherited_execution.json',status);continue
 try:
  m=importlib.import_module('catv46_'+name);m.OUT=OUT;m.NATIVE=common.NATIVE
  if name=='new_gates' and (OUT/'reports/audit_cache_bundle.tsv').exists():
   from catv47_cache_adapter import adapt
   adapt(m)
  m.main();status[name]={'status':'EXECUTED'}
 except Exception as e:status[name]={'status':'ERROR','error':str(e),'traceback':traceback.format_exc()}
 finally:(OUT/'reports/precision_sample.jsonl').write_bytes(sample)
 dump(OUT/'reports/inherited_execution.json',status)
# All inherited gates with measurements are retained, including failures.
gates={}
for name in ('v46_gates.json','v45_new_gates.json'):
 p=OUT/'reports'/name
 if p.exists():gates.update(json.loads(p.read_text()).get('gates',{}))
dump(OUT/'reports/precision_sample_receipt.json',{'seed':SEED,'rows':len(sample.splitlines()),'per_split':{s:min(50,c['after']) for s,c in patch_counts.items()},'sha256':hashlib.sha256(sample).hexdigest(),'judgments':'UNMEASURED'})
# Full exact text lookup fitted exclusively on retained train rows.
lookup_train=collections.defaultdict(collections.Counter)
for r in rows(OUT,'train'):lookup_train[r['descriptor_norm']][r['l3']]+=1
majority=collections.Counter(r['l3'] for r in rows(OUT,'train')).most_common(1)[0][0]
lookup={}
tax=json.loads((OUT/'contracts/taxonomy_v2.json').read_text())
for split in patch_counts:
 correct=collections.Counter();totals={k:collections.Counter() for k in ('l1','l2','l3')};hits={k:collections.Counter() for k in totals};n=0
 for r in rows(OUT,split):
  n+=1;c=lookup_train.get(r['descriptor_norm']);pred=c.most_common(1)[0][0] if c else majority
  for k in totals:
   truth=r[k];guess=pred if k=='l3' else tax['l3'][pred][k];totals[k][truth]+=1
   if truth==guess:correct[k]+=1;hits[k][truth]+=1
 lookup[split]={'n':n,**{'accuracy_'+k:correct[k]/n for k in totals},**{'macro_'+k:sum(hits[k][v]/num for v,num in totals[k].items())/len(totals[k]) for k in totals}}
dump(OUT/'reports/lookup.json',lookup)
# Re-evaluate inherited Q/R predicates with fresh readback measurements.
try:
 import inspect
 report=importlib.import_module('catv46_report');report.OUT=OUT
 text=inspect.getsource(report.main).split('    source_drops=')[0]+'    return g\n'
 exec(text,report.__dict__);gates.update(report.main())
except Exception as e:status['combined_predicates']={'status':'ERROR','error':str(e)}
dump(OUT/'reports/inherited_execution.json',status)
old=json.loads((BASE/'reports/quality.json').read_text())
for k in old.get('gates',old):
 if k not in gates:gates[k]={'pass':False,'status':'UNRESOLVED','value':'Inherited combined report unavailable; see inherited_execution.json. Historical values not reused as passes.'}
ca=json.loads((OUT/'contracts/canadian_admin_units.json').read_text());us=json.loads((OUT/'contracts/us_admin_units.json').read_text());provs=dict(zip(['10','11','12','13','24','35','46','47','48','59','60','61','62'],['NL','PE','NS','NB','QC','ON','MB','SK','AB','BC','YT','NT','NU']));official={('CA',provs[r['attributes']['PRUID']],norm_key(r['attributes']['CSDNAME'])) for r in ca['response']['features']}|{('US',r['USPS'],norm_key(r['NAME'])) for r in us['records']}
counts=patch_counts;dump(OUT/'reports/counts.json',counts);viol=collections.Counter();contradictions=collections.defaultdict(set);repeat={}
decisions=json.loads((OUT/'reports/identity_decisions.json').read_text());audit=json.loads((OUT/'reports/b2b_audit.json').read_text());identity_stats={}
parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open())}
for s in counts:
 c=collections.Counter()
 for r in rows(OUT,s):
  city=norm_key(r.get('city') or '')
  if city and (city in ADMIN_NAMES or ADMIN.search(city) or (r['country'],r['region'],city) in official):viol['city']+=1
  if city and '|' in r['descriptor'] and city not in norm_key(r['descriptor'].rsplit('|',1)[1]) and norm_key(r['descriptor'].rsplit('|',1)[1])!=norm_key(r.get('region') or ''):viol['city']+=1
  if r.get('merchant_name'):c[r['merchant_name'].casefold()]+=1
  p=parents.get(r.get('place_id'))
  if p:
   if decisions[str(p['id'])]['drop']:viol['name']+=1
   if str(p['id']) in audit and audit[str(p['id'])]['verdict'].get('consumer') is not True:viol['b2b']+=1
   if r['l3']!=decisions[str(p['id'])]['l3']:viol['leaf']+=1
   src=json.loads(p['source_category_labels'] or '{}').get('primary','') or 'unknown:'+str(p['id']);contradictions[(p.get('chain_id') or 'source',src)].add(r['l3'])
  if p and r['l3'] in AMOUNTS:
   lo,mode,hi=AMOUNTS[r['l3']]
   if not lo<=float(r['amount'])<=hi:viol['amount']+=1
 repeat[s]=max(c.values(),default=0)
conf={'|'.join(k):sorted(v) for k,v in contradictions.items() if len(v)>1};dump(OUT/'reports/contradictions.json',conf)
for k,ok,value in [('V47-1',not viol['name'],'Identity rejection receipt in identity_decisions.json'),('V47-2',not viol['city'],'City alias/exclusion policy applied; selected gazetteer coverage only'),('V47-3',not conf,conf),('V47-4',not viol['amount'],dict(viol)),('V47-5',not viol['b2b'],'Cue-only local audit; nonconsumer verdicts dropped'),('V47-6',max(repeat.values())<=5 and all(n/counts['test_fr_qc']['after']<=json.loads((OUT/'reports/train_merchant_l3.json').read_text()).get(k,0)/sum(json.loads((OUT/'reports/train_merchant_l3.json').read_text()).values())+.02+1/counts['test_fr_qc']['after'] for k,n in counts['test_fr_qc']['l3'].items()),repeat)]:gates[k]={'pass':ok,'status':'PASS' if ok else 'FAIL','value':value}
if (OUT/'reports/baselines.json').exists():
 measured=json.loads((OUT/'reports/baselines.json').read_text())['char_logistic'];refs={'test_fr_qc':.8626,'test_unseen_chain':.538011};comparison={s:{'current':measured[s]['accuracy_l3'],'v43_reference':v,'difference':measured[s]['accuracy_l3']-v} for s,v in refs.items()};gates['V46-9']={'pass':all(v['difference']>=-.01 for v in comparison.values()),'status':'PASS' if all(v['difference']>=-.01 for v in comparison.values()) else 'FAIL','value':comparison,'limitation':'Raw changed-population diagnostic; prior paired-population exception is historical and is not reused.'}
dump(OUT/'reports/gates.json',gates)
print('FINISHED',status,flush=True)











