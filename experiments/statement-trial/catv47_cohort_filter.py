"""Drop ambiguous cohort siblings; never invent labels to force consistency."""
from catv47_patch import *
def main():
 counts=json.loads((OUT/'reports/counts.json').read_text());actions=json.loads((OUT/'reports/actions.json').read_text());cohorts=collections.defaultdict(collections.Counter)
 for split in counts:
  for r in rows(OUT,split):
   if r.get('place_id') is not None:cohorts[r['category_cohort']][r['l3']]+=1
 conflicts={k:v for k,v in cohorts.items() if len(v)>1};canonical={k:('fast_food_restaurant' if k=='source:burger_restaurant' else v.most_common(1)[0][0]) for k,v in conflicts.items()};dropped={}
 for split in counts:
  path=OUT/'data'/split/'00000.jsonl';temp=path.with_suffix('.cohort-staging');n=0;labels=collections.Counter();removed=[]
  with path.open('rb') as source,temp.open('wb') as target:
   for line in source:
    r=json.loads(line);choice=canonical.get(r.get('category_cohort'))
    if r.get('place_id') is not None and choice and r['l3']!=choice:removed.append(r['id']);continue
    target.write(line);n+=1;labels[r['l3']]+=1
  temp.replace(path);counts[split]['after']=n;counts[split]['l3']=dict(labels)
  if removed:actions[split]['drop:ambiguous_source_cohort']=actions[split].get('drop:ambiguous_source_cohort',0)+len(removed)
  dropped[split]=removed
 dump(OUT/'reports/counts.json',counts);dump(OUT/'reports/actions.json',actions)
 receipt=OUT/'reports/cohort_consistency_filter.json'
 if conflicts or not receipt.exists():dump(receipt,{'conflicts':{k:dict(v) for k,v in conflicts.items()},'canonical':canonical,'dropped_ids':dropped,'policy':'Known burger QSR correction is authoritative; ambiguous conflicting siblings are dropped, never blanket-relabeled.'})
 print('COHORT_FILTER',{s:len(v) for s,v in dropped.items()},flush=True)
if __name__=='__main__':main()
