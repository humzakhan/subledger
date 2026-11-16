import json,time,hashlib,ast
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from experiments.opencat.reranker import PREFIX,SUFFIX,prompt,encode,probabilities
from experiments.opencat.eval.manifest import verify,sha256
D=Path('F:/projects/finance-models-data/opencat'); out=D/'s2c-parity';out.mkdir(exist_ok=True)
torch.set_num_threads(8)
verify(D/'edev-v0/select')
rows=[]
with (D/'edev-v0/select/episodes.jsonl').open(encoding='utf8') as f:
 for line in f:
  e=json.loads(line)
  if e['k']==0 and e['taxonomy_id'].startswith('guide23'): rows.append(e)
  if len(rows)==300:break
(out/'ids.json').write_text(json.dumps([e['episode_id'] for e in rows]))
CONFIGS=[('0.6B','bf16',1,'A'),('0.6B','bf16',24,'A'),('0.6B','fp32',24,'A'),('0.6B','bf16',24,'B'),('4B','bf16',24,'A'),('0.6B','fp32',1,'A'),('0.6B','bf16',1,'B'),('0.6B','fp32',1,'B'),('0.6B','fp32',24,'B')]
for size,precision,batch,orientation in CONFIGS:
 tag=f'{size}-{precision}-{batch}-{orientation}'
 if (out/(tag+'.json')).exists(): continue
 path=D/'base'/('Qwen3-Reranker-'+size)
 tok=AutoTokenizer.from_pretrained(path,local_files_only=True,padding_side='left')
 model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.float32 if precision=='fp32' else torch.bfloat16,device_map='auto',attn_implementation='sdpa').eval()
 no,yes=[tok.convert_tokens_to_ids(t) for t in ('no','yes')]; results=[];start=time.monotonic()
 with torch.inference_mode():
  for e in rows:
   scores=[]
   for i in range(0,len(e['candidates']),batch):
    x=encode(tok,[prompt(e,c,orientation) for c in e['candidates'][i:i+batch]],1024).to(model.device)
    logits=model(**x,logits_to_keep=1).logits[:,-1,:]; scores+=probabilities(logits,no,yes).tolist()
   results.append(dict(episode_id=e['episode_id'],scores=scores,correct=e['candidates'][max(range(len(scores)),key=scores.__getitem__)]['cat_id']==e['gold_cat_id']))
 result=dict(tag=tag,n=len(results),top1=sum(r['correct'] for r in results)/len(results),seconds=time.monotonic()-start,no=no,yes=yes,results=results)
 (out/(tag+'.json')).write_text(json.dumps(result));print({k:v for k,v in result.items() if k!='results'},flush=True)
 del model;torch.cuda.empty_cache()
