from v33_deadline_build import records
from v33a_build import SOURCE
from v33a_policy import bad_descriptor,PREFIX,words
n=0
for r in records(SOURCE/'tasks/matcher/train.jsonl'):
 for s in ('left','right'):
  d=r[s]['descriptor'];issue=bad_descriptor(d)
  if issue:
   print(issue,d,[w for w in words(d) if w in PREFIX]);n+=1
 if n>=10:break
