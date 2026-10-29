"""Pilot-3 controlled ablation; all artifacts are fictional and outside Git."""
from __future__ import annotations
import json, os, platform, sys
from collections import defaultdict
from pathlib import Path
os.environ.update(USE_TORCH='0',USE_TF='0',CUDA_VISIBLE_DEVICES='',TOKENIZERS_PARALLELISM='false')
from finlab.train import together as t
ROOT=Path('F:/projects/finance-models-data/training')
SOURCE=ROOT/'v52-20261029-r4'
OLD=ROOT/'together-v52-pilot-20261029'
RUN=ROOT/'together-v53-pilot-20261029'
TOKENIZER=Path(os.environ['TEMP'])/'finlab-together-research/4B'

def build(pairs: int=400) -> None:
 from transformers import AutoTokenizer
 t.require(pairs>=0,'Negative pairs')
 source=t.read(SOURCE/'manifest.json'); old=t.frozen(OLD)
 for name in ('train.jsonl','val.jsonl','source-rows.json'):
  t.require(t.digest(SOURCE/name)==source['files'][name],'Source changed')
 metadata=t.read(SOURCE/'source-rows.json'); prior=t.read(OLD/'source-rows.json')
 tok=AutoTokenizer.from_pretrained(TOKENIZER,local_files_only=True)
 RUN.mkdir(exist_ok=True)
 t.require(not any(e['action']=='launch-intent' for e in t.history(RUN)),'Cannot change launched slice')
 stats={}; files={}; sidecar=[]
 for split in ('train','val'):
  data=list(t.rows(SOURCE/f'{split}.jsonl')); provenance=[m for m in metadata if m['split']==split]
  prev=list(t.rows(OLD/f'{split}.pilot.jsonl')); pm=[m for m in prior if m['split']==split]
  t.require(len(prev)==len(pm) and len(data)==len(provenance),'Alignment mismatch')
  selected=[]; used={m['slice_source_index'] for m in pm}
  for row,m in zip(prev,pm):
   i=m['slice_source_index']; t.require(row==data[i],'Pilot-2 row mismatch')
   if m['kind']!='cat_full': selected.append((row,m))
  # Validation removes cat_full only; additional exposure belongs to training.
  if split=='train':
   for kind in ('continuation','full_extraction'):
    candidates=sorted((t.hashlib.sha256(f'20261029:{split}:{i}'.encode()).hexdigest(),i) for i,m in enumerate(provenance) if m['kind']==kind and i not in used)
    t.require(len(candidates)>=pairs,'Insufficient new rows')
    selected.extend((data[i],dict(provenance[i],slice_source_index=i)) for _,i in candidates[:pairs])
  mix=defaultdict(lambda:dict(rows=0,tokens=0)); lengths=[]
  path=RUN/f'{split}.pilot.jsonl'
  with path.open('wb') as out:
   for row,m in selected:
    ids=tok.apply_chat_template(row['messages'],tokenize=True,add_generation_prompt=False,enable_thinking=False)
    n=len(ids['input_ids'] if hasattr(ids,'keys') else ids); t.require(n<=16384,'Sequence overflow')
    mix[m['kind']]['rows']+=1; mix[m['kind']]['tokens']+=n; lengths.append(n)
    out.write(t.packed(row)+b'\n'); sidecar.append(m)
  stats[split]=dict(rows=len(lengths),tokens=sum(lengths),max=max(lengths),mix=dict(mix))
  files[path.name]=dict(sha256=t.digest(path),bytes=path.stat().st_size)
 stats['pilot']=stats['train']; t.write(RUN/'source-rows.json',sidecar)
 files['source-rows.json']=dict(sha256=t.digest(RUN/'source-rows.json'))
 manifest=dict(version='v53-pilot-1',fictional_attestation=True,max_seq_length=16384,packing=True,stats=stats,files=files,source_manifest_sha256=t.digest(SOURCE/'manifest.json'),pilot2_manifest_sha256=t.digest(OLD/'manifest.json'),python=platform.python_version(),bench_manifest_sha256=old['bench_manifest_sha256'],tokenizer_sha256=old['tokenizer_sha256'],added_train_pairs=pairs)
 t.write(RUN/'manifest.json',manifest)
 (RUN/'SHA256SUMS').write_text(t.digest(RUN/'manifest.json')+'  manifest.json\n',encoding='utf8')
 print(json.dumps(stats))
if __name__=='__main__': build(int(sys.argv[1]) if len(sys.argv)>1 else 400)
