from catv46_common import *
from catv46_policy import source_category
from collections import Counter
ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()]
print('MARKET',[(p['id'],p['name'],source_category(p),p['audit_identity']) for p in ps if p['l3']=='market'])
c=Counter()
for path in (OUT/'data/test_unseen_city').glob('*.jsonl'):
 for line in path.open(buffering=1048576):
  r=json.loads(line)
  if r.get('subscription_provider'):key=norm_key(r['subscription_provider'])
  elif r.get('biller'):key=norm_key(r['biller_name'])
  elif r.get('fare_operator'):key='transit:'+r['fare_operator']
  else:key=norm_key(r.get('merchant_name') or '')
  if key:c[key]+=1
print('PAYEES',c.most_common(4))
