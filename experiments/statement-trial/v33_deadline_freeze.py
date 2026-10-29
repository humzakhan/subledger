"""Final immutable-input checks and refreshed lineage after incremental text edits."""
import json,re,hashlib
from collections import Counter
from v33_deadline_build import ROOT,BASE,SPLITS,read,records,dump,Descriptors,defects,sha
from v33_deadline_labels import LINE,MONEY
from v33_deadline_policy import PATTERN
from v33_deadline_qa import bind

def main():
 policy=Descriptors(read(BASE/'plan.json')['seed']);receipt=read(ROOT/'reports/residual_filter.json');drops=Counter(receipt['drops']);n=0;rehashed=0;qa_changed=0;length=None
 def emit(batch,out):
  nonlocal length
  changed=[r for r,c in batch if c]
  if changed:
   if length is None:
    from v32_pilot_tasks import Length
    length=Length()
   texts=[length.tokenizer.apply_chat_template(r['messages'],tokenize=False,enable_thinking=False) for r in changed]
   lengths=length.tokenizer(texts,add_special_tokens=False,return_attention_mask=False,return_length=True)['length']
   for r,k in zip(changed,lengths):r.update(token_lengths={'4b':k,'9b':k},tokens=k,token_measurement='exact')
  for r,_ in batch:out.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
  batch.clear()
 for split in SPLITS:
  path=ROOT/'tasks/llm'/(split+'.jsonl')
  with path.with_suffix('.freeze.tmp').open('w') as out:
   batch=[]
   for row in records(path):
    user=row['messages'][1]['content'];reasons=defects(row,policy)
    if row['input_format']!='csv' and any(PATTERN.search(t) and MONEY.search(t) for _,t in LINE.findall(user)):reasons.add('opaque_fused_descriptor_in_native_input')
    if reasons:drops.update(reasons);drops['unique_examples']+=1;continue
    actual=hashlib.sha256(user.encode()).hexdigest();rehashed+=row['v33_lineage'].get('input_sha256')!=actual;row['v33_lineage']['input_sha256']=actual
    row['v33_lineage']['final_policy']='v33-deadline-filter-2'
    target=json.loads(row['messages'][-1]['content']);changed=bind(row,target)
    if changed:row['messages'][-1]['content']=json.dumps(target,ensure_ascii=False,separators=(',',':'));qa_changed+=1
    batch.append((row,changed));n+=1
    if len(batch)>=64:emit(batch,out)
   emit(batch,out)
  path.with_suffix('.freeze.tmp').replace(path)
 receipt.update(drops=dict(drops),retained_examples=n,lineage_hashes_refreshed=rehashed,qa_bindings_refreshed=qa_changed);dump(ROOT/'reports/residual_filter.json',receipt)
 dump(ROOT/'reports/final_source_hashes.json',{p.name:sha(p) for p in __import__('pathlib').Path(__file__).parent.glob('v33_deadline_*.py')})
 print(json.dumps({'final_freeze_retained':n,'cumulative_drops':dict(drops),'lineage_refreshed':rehashed}),flush=True)
if __name__=='__main__':main()
