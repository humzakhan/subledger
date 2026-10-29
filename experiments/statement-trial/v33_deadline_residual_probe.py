from v33_deadline_build import ROOT,records,Descriptors,BASE,read
from v33_deadline_labels import LINE
import re,json
from decimal import Decimal
policy=Descriptors(read(BASE/'plan.json')['seed']);n=0
for row in records(ROOT/'tasks/llm/train.jsonl'):
 user=row['messages'][1]['content'];t=json.loads(row['messages'][-1]['content']);issues=[]
 if re.search(r'\bTRANSIT[:\s]+0{5}\b',user,re.I):issues.append('zero-transit')
 for x in t.get('transactions') or []:
  d=x.get('description') or '';a=Decimal(x.get('amount') or '0')
  if policy.bad(d):issues.append(('desc',d))
  if re.search(r'\bTRANSFER TO\b',d,re.I) and a>0 or re.search(r'\bTRANSFER FROM\b',d,re.I) and a<0:issues.append(('direction',d,str(a)))
 if issues:print(row['id'],row['input_format'],issues[:3]);n+=1
 if n>=8:break
