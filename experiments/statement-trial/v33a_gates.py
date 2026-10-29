"""v3.3a residual filters and policy gates, without input mutations."""
import json,hashlib,re
from collections import Counter,defaultdict
from pathlib import Path
from v33a_build import ROOT,SOURCE
from v33_deadline_build import BASE,SPLITS,read,records,dump,sha
from v33a_policy import input_descriptor_defects,package_uncertain,bad_descriptor,printed_period,printed_product,BOILER,TITLE,fold,LINE

def filter_remaining():
 receipt=read(ROOT/'reports/patch_receipt.json');drops=Counter(receipt.get('residual_drops',{}));n=0;formats=Counter()
 for split in SPLITS:
  path=ROOT/'tasks/llm'/(split+'.jsonl')
  with path.with_suffix('.safe.tmp').open('w') as out:
   for row in records(path):
    target=json.loads(row['messages'][-1]['content']);reasons=input_descriptor_defects(row)|package_uncertain(row,target)
    titles={fold(t) for _,t in LINE.findall(row['messages'][1]['content']) if TITLE.fullmatch(t.strip())}
    if len(titles)>1:reasons.add('multiple_statement_titles_without_safe_section_binding')
    if reasons:drops.update(reasons);drops['unique_examples']+=1;continue
    out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');n+=1;formats[row['input_format']]+=1
  path.with_suffix('.safe.tmp').replace(path)
 # Matcher descriptors are plain input too: apply the same drop policy.
 rows={};mdrops=Counter(receipt.get('matcher_descriptor_drops',{}))
 for split in SPLITS:
  rows[split]=[]
  for row in records(ROOT/'tasks/matcher'/(split+'.jsonl')):
   reasons={bad_descriptor(row[s]['descriptor']) for s in ('left','right')}-{None}
   if reasons:mdrops.update(reasons);mdrops['unique_pairs']+=1;continue
   rows[split].append(row)
 hard=sum(r.get('negative_hardness')=='hard' for rs in rows.values() for r in rs);positive=sum(r['label']=='positive' for rs in rows.values() for r in rs);easy=0;budget=max(0,hard-positive);files={}
 for split in SPLITS:
  count=0
  with (ROOT/'tasks/matcher'/(split+'.jsonl')).open('w') as out:
   for row in rows[split]:
    if row.get('negative_hardness')=='easy':
     if easy>=budget:mdrops['easy_trimmed_for_hard_share']+=1;continue
     easy+=1
    out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');count+=1
  files[split]=count
 matcher=read(ROOT/'reports/matcher_filter.json');matcher['v33a_descriptor_drops']=dict(mdrops);matcher['retained_pairs_by_split']=files;dump(ROOT/'reports/matcher_filter.json',matcher)
 receipt.update(final_retained_examples=n,final_by_format=dict(formats),residual_drops=dict(drops),matcher_descriptor_drops=dict(mdrops),final_policy_sha256=sha(Path(__file__).with_name('v33a_policy.py')));dump(ROOT/'reports/patch_receipt.json',receipt)
 initial=read(ROOT/'reports/filter_receipt.json');initial.update(retained_examples=n,dropped_examples=receipt['input_examples']-n);dump(ROOT/'reports/filter_receipt.json',initial)
 dump(ROOT/'reports/residual_filter.json',{'drops':dict(drops),'repairs':receipt['repairs'],'retained_examples':n})
 print(json.dumps({'phase':'v33a_safe_filter','retained':n,'formats':dict(formats),'drops':dict(drops),'matcher_drops':dict(mdrops)}),flush=True)

def audit_new():
 bad=Counter();examples=defaultdict(list);counts=Counter();formats=Counter()
 def fail(name,row,detail):
  bad[name]+=1
  if len(examples[name])<30:examples[name].append([row['id'],detail])
 for split in SPLITS:
  for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
   counts['llm']+=1;formats[row['input_format']]+=1;user=row['messages'][1]['content'];target=json.loads(row['messages'][-1]['content']);meta=target['metadata'];start,end,_=printed_period(user)
   for field,expected in [('period_start',start),('period_end',end)]:
    if meta.get(field) is not None and meta[field]!=expected:fail('unsupported_period',row,field)
    if meta.get(field) is None and expected is not None:fail('printed_period_but_null',row,field)
    if expected is None and meta.get(field) is None and not any(u['field']=='metadata.'+field and 'not_printed_as_a_range' in u['reason'] for u in target['unresolved']):fail('period_null_reason',row,field)
   for reason in input_descriptor_defects(row):fail('descriptor_v33a',row,reason)
   product,_=printed_product(user)
   if product and meta.get('product')!=product:fail('product_title_consistency',row,product)
   if meta.get('institution') and BOILER.search(meta['institution']):fail('boilerplate_institution',row,meta['institution'])
   for reason in package_uncertain(row,target):fail('package_capture_safety',row,reason)
 for split in SPLITS:
  for row in records(ROOT/'tasks/matcher'/(split+'.jsonl')):
   for side in ('left','right'):
    if reason:=bad_descriptor(row[side]['descriptor']):fail('descriptor_v33a',row,reason)
 names=['unsupported_period','printed_period_but_null','period_null_reason','descriptor_v33a','product_title_consistency','boilerplate_institution','package_capture_safety']
 result={'population':dict(counts),'by_format':dict(formats),'gates':{name:{'violations':bad[name],'pass':bad[name]==0,'examples':examples[name]} for name in names}}
 dump(ROOT/'reports/v33a_new_gates.json',result);print(json.dumps(result),flush=True)
 return result
if __name__=='__main__':filter_remaining();audit_new()
