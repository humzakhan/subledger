"""Saved-output continuation diagnostics, separate from canonical field scoring."""
import json,re
from pathlib import Path
from collections import Counter,defaultdict
from pilot import RUN
from finlab.train import together as t
from pilot_summary import BENCH

def fieldmap(p):
 raw=p.get('raw_output','').strip()
 try: obj=json.loads(raw)
 except ValueError:
  try: obj,_=json.JSONDecoder().raw_decode(raw)
  except ValueError: obj={}
 if not isinstance(obj,dict): obj={}
 envelope=isinstance(obj.get('answer'),dict)
 return (obj['answer'] if envelope else obj),envelope

def tuples(m):
 rows=defaultdict(dict)
 for key,cell in m.items():
  match=re.fullmatch(r'accounts\.(\d+)\.transactions\.(\d+)\.(.+)',key)
  if match and isinstance(cell,dict): rows[(match[1],match[2])][match[3]]=cell.get('value')
 return Counter((a,c['date'],c['amount'],c['description']) for (a,i),c in rows.items() if all(c.get(k) is not None for k in ('date','amount','description')))

def main():
 selected={r['id'] for r in t.rows(RUN/'eval.jsonl')}
 rows=[r for r in t.rows(BENCH/'core300.jsonl') if r['id'] in selected and r['slice']['task']=='continuation']
 paths={'pilot1':BENCH/'runs/qwen3.5-4b-ft-core300.jsonl','pilot2':RUN.parent/'together-v52-pilot-20261029/eval.jsonl','v53':RUN/'eval.jsonl'}
 result={}
 for arm,path in paths.items():
  preds={r['id']:r for r in t.rows(path)}; counts=Counter(); details=[]
  for row in rows:
   gold=row['gold']['answer']; pred,envelope=fieldmap(preds[row['id']]); counts['items']+=1; counts['envelope_present']+=envelope
   descriptions={k:c['value'] for k,c in gold.items() if k.endswith('.description') and c.get('value') is not None}
   recovered={k:c.get('value') for k,c in pred.items() if k.endswith('.description') and isinstance(c,dict) and c.get('value') is not None}
   correct=sum(recovered.get(k)==v for k,v in descriptions.items())
   wrong=sum(v in descriptions.values() and descriptions.get(k)!=v for k,v in recovered.items())
   counts['correct_index_items']+=bool(descriptions) and correct==len(descriptions) and wrong==0
   counts['wrong_index_items']+=wrong>0; counts['no_recovered_description_items']+=not any(v in descriptions.values() for v in recovered.values())
   counts['correct_description_paths']+=correct; counts['expected_descriptions']+=len(descriptions)
   g,p=tuples(gold),tuples(pred); counts['gold_complete_rows']+=sum(g.values()); counts['missing_complete_rows']+=sum((g-p).values()); counts['spurious_complete_rows']+=sum((p-g).values()); counts['matched_complete_rows']+=sum((g&p).values())
   for k,c in gold.items():
    got=pred.get(k)
    if c.get('value') is not None and isinstance(got,dict) and got.get('value') is None:
     counts['populated_to_null']+=1; counts['populated_to_'+str(got.get('reason'))]+=1
    if c.get('reason')=='not_printed' and isinstance(got,dict) and got.get('reason')=='illegible': counts['not_printed_to_illegible']+=1
   details.append(dict(id=row['id'],envelope=envelope,correct_description_paths=correct,wrong_description_paths=wrong))
  result[arm]=dict(counts=counts,details=details)
 t.write(RUN/'continuation-diagnostics.json',result); t.write(RUN/'diagnosis-provenance.json',dict(code_sha256=t.digest(Path(__file__)),input_sha256={str(p):t.digest(p) for p in [BENCH/'core300.jsonl',*paths.values()]})); print(json.dumps({a:r['counts'] for a,r in result.items()},indent=2))
if __name__=='__main__':main()
