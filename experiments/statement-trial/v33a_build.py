"""v3.3a incremental label patch and conservative input filtering."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import json,hashlib,shutil,time
from pathlib import Path
from collections import Counter
from v33_deadline_build import BASE,SPLITS,records,read,dump,sha
from v33a_policy import fix,input_descriptor_defects,package_uncertain,BOILER
SOURCE=BASE.parent/'v3.3-full';ROOT=BASE.parent/'v3.3a-full'

def main():
 ROOT.mkdir(exist_ok=True);(ROOT/'reports').mkdir(exist_ok=True);(ROOT/'tasks/llm').mkdir(parents=True,exist_ok=True)
 from v32_pilot_tasks import Length
 length=Length();oldtoken=read(SOURCE/'reports/token_measurement.json')
 if not oldtoken['identical_complete_tokenizer_backend_and_template']:raise ValueError('distinct tokenizers require separate counts')
 counts=Counter();drops=Counter();repairs=Counter();formats=Counter();seen={}
 for split in SPLITS:
  path=ROOT/'tasks/llm'/(split+'.jsonl');batch=[]
  with path.with_suffix('.tmp').open('w') as out:
   def emit():
    if not batch:return
    texts=[length.tokenizer.apply_chat_template(r['messages'],tokenize=False,enable_thinking=False) for r in batch]
    lengths=length.tokenizer(texts,add_special_tokens=False,return_attention_mask=False,return_length=True)['length']
    for row,n in zip(batch,lengths):
     row.update(token_lengths={'4b':n,'9b':n},tokens=n,token_measurement='exact');out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
    batch.clear()
   for row in records(SOURCE/'tasks/llm'/(split+'.jsonl')):
    counts['input_examples']+=1;reasons=input_descriptor_defects(row);old= row['messages'][-1]['content'];oldtarget=json.loads(old)
    if oldtarget['metadata'].get('institution') and BOILER.search(oldtarget['metadata']['institution']):reasons.add('boilerplate_institution_not_safely_repaired')
    if reasons:drops.update(reasons);counts['dropped_examples']+=1;continue
    target,changes=fix(row);reasons=package_uncertain(row,target)
    if reasons:drops.update(reasons);counts['dropped_examples']+=1;continue
    key=hashlib.sha256(json.dumps(row['messages'][:-1],sort_keys=True).encode()).hexdigest();label=hashlib.sha256(row['messages'][-1]['content'].encode()).hexdigest()
    if key in seen and seen[key]!=label:drops['conflicting_identical_input']+=1;counts['dropped_examples']+=1;continue
    seen[key]=label;repairs.update(changes);counts['changed_targets']+=old!=row['messages'][-1]['content'];counts['retained_examples']+=1;formats[row['input_format']]+=1
    row['v33a_lineage']={'parent_version':'v3.3-full','parent_target_sha256':hashlib.sha256(old.encode()).hexdigest(),'input_sha256':hashlib.sha256(row['messages'][1]['content'].encode()).hexdigest(),'policy':'v33a-literal-period-descriptor-1'}
    batch.append(row)
    if len(batch)>=64:emit()
    if counts['input_examples']%2000==0:print(json.dumps({'phase':'v33a_patch',**counts,'formats':dict(formats)}),flush=True)
   emit()
  path.with_suffix('.tmp').replace(path)
  print(json.dumps({'phase':'split_complete','split':split,**counts,'formats':dict(formats)}),flush=True)
 (ROOT/'tasks/matcher').mkdir(exist_ok=True)
 for split in SPLITS:shutil.copyfile(SOURCE/'tasks/matcher'/(split+'.jsonl'),ROOT/'tasks/matcher'/(split+'.jsonl'))
 for name in ('matcher_filter.json','blocked_matcher_rows.json','empty_accounts.json'):
  shutil.copyfile(SOURCE/'reports'/name,ROOT/'reports'/name)
 dump(ROOT/'reports/patch_receipt.json',{**counts,'drop_classes':dict(drops),'drop_counts_overlap':True,'repairs':dict(repairs),'by_format':dict(formats),'source':'v3.3-full','source_tasks_manifest_sha256':sha(SOURCE/'tasks/manifest.json'),'policy_sha256':sha(Path(__file__).with_name('v33a_policy.py'))})
 dump(ROOT/'reports/filter_receipt.json',{'input_examples':counts['input_examples'],'retained_examples':counts['retained_examples'],'dropped_examples':counts['dropped_examples'],'drop_classes':dict(drops)})
 dump(ROOT/'reports/residual_filter.json',{'drops':{'unique_examples':0},'repairs':dict(repairs),'retained_examples':counts['retained_examples']})
 dump(ROOT/'reports/token_measurement.json',{**oldtoken,'exact_examples':counts['retained_examples'],'unmeasured_examples':0,'source':'all retained v3.3a chats retokenized locally'})
 dump(ROOT/'base_reference.json',{'schema':'v33a-overlay-1','parent':'F:/projects/finance-models-data/synthetic/v3.3-full','media_source':'F:/projects/finance-models-data/synthetic/v3.2-full','inputs_unchanged':True,'no_rendering_or_ocr':True})
 print(json.dumps({'phase':'patch_complete',**counts,'formats':dict(formats),'drops':dict(drops),'repairs':dict(repairs)}),flush=True)
if __name__=='__main__':main()
