from collections import Counter
from v33a_build import SOURCE
from v33_deadline_build import records,SPLITS
from v33a_policy import PREFIX,words,csv_view
counts=Counter()
for split in SPLITS:
 for row in records(SOURCE/'tasks/llm'/(split+'.jsonl')):
  if row['input_format']!='csv':continue
  parsed=csv_view(row['messages'][1]['content'])
  if parsed:
   for _,data,_ in parsed[-1]:counts.update(w for w in words(data.get('description') or data.get('Libellé') or '') if w in PREFIX)
print(counts.most_common(50))
