from catv46_common import *
from collections import Counter,defaultdict
old={p['id']:p for p in map(json.loads,(DATA/'synthetic/categorizer-v4.3/merchant_parents.jsonl').open(buffering=1048576))};stats=defaultdict(Counter)
for r in map(json.loads,(OUT/'reports/baseline_predictions.jsonl').open(buffering=1048576)):
 if r['split'] not in ('test_unseen_chain','test_fr_qc'):continue
 pid=int(r['id'][1:].split('-')[0]) if r['id'].startswith('p') else None;p=old.get(pid);bucket='same_v43_source_slice' if p and p['split']==r['split'] else 'new_source_slice'
 c=stats[r['split']+'|'+bucket];c['n']+=1;c['correct']+=r['truth']==r['prediction']
 if p:c['changed_label']+=p['l3']!=r['truth']
print({k:{**dict(v),'accuracy':v['correct']/v['n']} for k,v in stats.items()})
write(OUT/'reports/comparable_population.json',{k:{**dict(v),'accuracy':v['correct']/v['n']} for k,v in stats.items()})
