from v33a_build import ROOT
from v33_deadline_build import records,SPLITS
from v33a_policy import LINE,DATE,printed_period,fold
import re,json
n=0
for split in SPLITS:
 for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
  if row['input_format']=='csv':continue
  user=row['messages'][1]['content'];lines=list(dict(LINE.findall(user)).items())
  if printed_period(user)[0] is not None:continue
  for i,(ref,text) in enumerate(lines):
   if len(DATE.findall(text))!=2:continue
   previous=' '.join(t for _,t in lines[max(0,i-2):i]);label=re.search(r'\bperiod\b|période|billing dates|statement dates|from.*to|du.*au',fold(previous))
   if label:print(row['id'],previous,text);n+=1
print('period_label_gaps',n)
