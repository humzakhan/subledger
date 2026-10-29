from v33_deadline_build import ROOT,BASE,records,SPLITS
from v33_deadline_labels import LINE,DATE
import json,re
ids={'h00047-a1-s011-capture-48886b6fe6-full_extraction-0':0,'h00769-a0-s001-capture-8fa5124221-full_extraction-3':6,'h00812-a1-s006-capture-371647e772-full_extraction-0':0}
for split in SPLITS:
 for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
  if row['id'] not in ids:continue
  t=json.loads(row['messages'][-1]['content']);x=t['transactions'][ids[row['id']]];lines=dict(LINE.findall(row['messages'][1]['content']));print(row['id'],x)
  for ref in x['evidence_refs']:
   p,l=map(int,re.findall(r'\d+',ref))
   for d in (-1,0,1,2):print(f'p{p}l{l+d}',lines.get(f'p{p}l{l+d}'))
