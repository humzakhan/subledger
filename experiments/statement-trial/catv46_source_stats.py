from catv46_common import *
from collections import Counter,defaultdict
ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()];ns=[json.loads(x) for x in (OUT/'nonmerchant_parents.jsonl').open()];tax=taxonomy();counts=Counter();digital=Counter();tot=Counter()
for p in ps:counts[tax['l3'][p['l3']]['l2']]+=p['event_count'];tot[p['split']]+=p['event_count']
for p in ns:
 tot[p['split']]+=1
 if p.get('biller') or p.get('digital_service') or p.get('transit_service'):counts[tax['l3'][p['l3']]['l2']]+=1
 if p.get('digital_service'):digital[p['split'],p.get('direct_normalized_provider')]+=1
print('TOTAL',dict(tot),'MERCHANT',sum(counts.values()),'L2',dict(counts),'DIGITAL',dict(digital),flush=True)
