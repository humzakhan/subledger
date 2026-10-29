from catv46_common import *
from collections import Counter
left={};right={}
for name,out in [('first',left),('repeat',right)]:
 for path in (OUT/'reproducibility'/name).glob('*/*.jsonl'):
  for line in path.open(buffering=1048576):
   r=json.loads(line);out[r['id']]=r
keys=Counter();examples=[]
for rid,r in left.items():
 if rid not in right:keys['missing_repeat']+=1;continue
 fields=[k for k in set(r)|set(right[rid]) if r.get(k)!=right[rid].get(k)]
 keys.update(fields)
 if fields and len(examples)<4:examples.append((rid,fields))
print('COUNTS',len(left),len(right),'DIFFERENCE_KEYS',dict(keys),'EXAMPLES',examples)
