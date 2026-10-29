from v33a_build import ROOT
from v33_deadline_build import records
from v33a_policy import csv_view
for r in records(ROOT/'tasks/llm/ood_test.jsonl'):
 u=r['messages'][1]['content']
 if 'THEATRE HARBOUR BAY' in u:
  print(r['id'])
  p=csv_view(u)
  if p:
   for _,d,_ in p[-1]:
    if 'THEATRE HARBOUR BAY' in str(d):print(d.get('description') or d.get('Libellé'))
