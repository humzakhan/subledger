"""Bind QA answers to the final printed cells, including edited descriptors."""
import re,json
from functools import lru_cache
from v33_deadline_labels import csv_view,num
from v33_evidence import numeric_date
@lru_cache(maxsize=1)
def originals():
 from v33_deadline_build import BASE,SPLITS,records
 result={}
 for split in SPLITS:
  for r in records(BASE/'tasks/llm'/(split+'.jsonl')):
   if r.get('qa_template')==22:result[r['id']]=json.loads(r['messages'][-1]['content']).get('answer')
 return result

def bind(row,target):
 if target.get('answer') is None:return False
 user=row['messages'][1]['content'];q=user.split('Extract only this chunk')[0].lower();answer=target['answer'];before=json.dumps(answer,sort_keys=True);m=re.search(r'line (p\d+l\d+)',q);ref=m[1] if m else None
 txn=next((t for t in target.get('transactions') or [] if ref in t['evidence_refs']),None) if ref else None
 value=None;refs=[];binding=False;reason='not_printed_in_this_chunk'
 if 'original foreign currency' in q:
  binding=True;value=txn.get('original_currency') if txn else None;refs=txn['evidence_refs'] if value is not None else []
  old=originals().get(row['id'])
  if value is None and old and old.get('value') and re.search(r'\b'+re.escape(old['value'])+r'\b',user):value=old['value'];refs=old['evidence_refs']
 elif 'exact descriptor' in q and row['input_format']=='csv':
  binding=True;parsed=csv_view(user)
  if parsed:
   for rr,data,_ in parsed[-1]:
    if ref in rr:value=data.get('description') or data.get('Libellé');refs=rr;break
 elif txn:
  for words,key in [('posting date','posting_date'),('transaction date','transaction_date'),('account identifier','account'),('posted amount','amount')]:
   if words in q:binding=True;value=txn.get(key);refs=txn['evidence_refs'] if value is not None else [];break
 if binding:answer.update(value=value,reason=None if value is not None else reason,evidence_refs=refs)
 return before!=json.dumps(answer,sort_keys=True)
