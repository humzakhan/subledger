"""Normalize remaining matcher plain text, retaining genuine pair identities."""
import json
from collections import Counter
from v33_deadline_build import ROOT,BASE,SPLITS,records,read,dump,Descriptors
from v33_deadline_labels import fix_description
from matcher_contract import signature

def main():
 policy=Descriptors(read(BASE/'plan.json')['seed']);rows={};positives=set();counts=Counter()
 for split in SPLITS:
  rows[split]=[]
  for r in records(ROOT/'tasks/matcher'/(split+'.jsonl')):
   for side in ('left','right'):
    old=r[side]['descriptor'];r[side]['descriptor']=fix_description(old,r[side]['amount'],policy.repair);counts['changed_descriptors']+=old!=r[side]['descriptor']
   if r['label']=='positive':positives.add(signature(r['left'],r['right']))
   rows[split].append(r)
 for split in SPLITS:
  kept=[]
  for r in rows[split]:
   if r['label']=='negative' and signature(r['left'],r['right']) in positives:counts['conflicting_negatives_dropped']+=1
   else:kept.append(r)
  rows[split]=kept
 hard=sum(r.get('negative_hardness')=='hard' for rs in rows.values() for r in rs);positive=sum(r['label']=='positive' for rs in rows.values() for r in rs);budget=max(0,hard-positive);easy=0;files={}
 for split in SPLITS:
  n=0
  with (ROOT/'tasks/matcher'/(split+'.jsonl')).open('w') as out:
   for r in rows[split]:
    if r.get('negative_hardness')=='easy':
     if easy>=budget:counts['easy_dropped_for_hard_share']+=1;continue
     easy+=1
    out.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n');n+=1
  files[split]=n
 receipt=read(ROOT/'reports/matcher_filter.json');receipt['retained_pairs_by_split']=files;receipt['final_text_repair']=dict(counts);dump(ROOT/'reports/matcher_filter.json',receipt);print(dict(counts),flush=True)
if __name__=='__main__':main()
