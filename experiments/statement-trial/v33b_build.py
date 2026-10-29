"""v3.3b filter-only artifact, preserving exact parent messages/tokens."""
import os
os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import json,shutil
from collections import Counter,defaultdict
from pathlib import Path
from v33_deadline_build import BASE,SPLITS,records,read,dump,sha
from v33b_policy import violations,two_stores
SOURCE=BASE.parent/'v3.3a-full';ROOT=BASE.parent/'v3.3b-full'
def main():
 (ROOT/'reports').mkdir(parents=True,exist_ok=True)
 counts=Counter();drops=Counter();formats=Counter();tasks=Counter();cross=Counter();ids=defaultdict(list)
 for split in SPLITS:
  path=ROOT/'tasks/llm'/(split+'.jsonl');path.parent.mkdir(parents=True,exist_ok=True)
  with path.with_suffix('.tmp').open('w') as out:
   for row in records(SOURCE/'tasks/llm'/(split+'.jsonl')):
    counts['input_examples']+=1;bad=violations(row)
    if bad:
     counts['dropped_examples']+=1;drops.update(bad)
     for reason in bad:
      if len(ids[reason])<30:ids[reason].append(row['id'])
     continue
    out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');counts['retained_examples']+=1;formats[row['input_format']]+=1;tasks[row['task_type']]+=1;cross[(row['input_format'],row['task_type'])]+=1
  path.with_suffix('.tmp').replace(path)
  print(json.dumps({'phase':'filtered','split':split,**counts}),flush=True)
 matcher_drops=0;files={}
 for split in SPLITS:
  path=ROOT/'tasks/matcher'/(split+'.jsonl');path.parent.mkdir(parents=True,exist_ok=True);n=0
  with path.open('w') as out:
   for row in records(SOURCE/'tasks/matcher'/(split+'.jsonl')):
    if any(two_stores(row[s]['descriptor']) for s in ('left','right')):matcher_drops+=1;continue
    out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');n+=1
  files[split]=n
 for name in ('blocked_matcher_rows.json','empty_accounts.json','token_measurement.json'):
  shutil.copyfile(SOURCE/'reports'/name,ROOT/'reports'/name)
 receipt={**counts,'drop_classes':dict(drops),'drop_counts_overlap':True,'by_format':dict(formats),'by_task':dict(tasks),'by_format_and_task':[{ 'format':f,'task':t,'examples':n} for (f,t),n in sorted(cross.items())],'matcher_multiple_store_pairs_dropped':matcher_drops,'example_ids':dict(ids),'messages_unchanged':True,'exact_parent_tokens_reused':True,'parent_tasks_manifest_sha256':sha(SOURCE/'tasks/manifest.json'),'policy_sha256':sha(Path(__file__).with_name('v33b_policy.py'))}
 dump(ROOT/'reports/filter_receipt.json',receipt);dump(ROOT/'reports/patch_receipt.json',receipt);dump(ROOT/'reports/residual_filter.json',{'drops':{'unique_examples':0},'repairs':{},'retained_examples':counts['retained_examples']})
 matcher=read(SOURCE/'reports/matcher_filter.json');matcher['retained_pairs_by_split']=files;matcher['v33b_multiple_store_pairs_dropped']=matcher_drops;dump(ROOT/'reports/matcher_filter.json',matcher)
 dump(ROOT/'base_reference.json',{'parent':'F:/projects/finance-models-data/synthetic/v3.3a-full','media_source':'F:/projects/finance-models-data/synthetic/v3.2-full','filter_only':True,'messages_and_token_counts_unchanged':True})
 print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
