"""Requested public sample comparison, with sampled pair indices recorded."""
import gzip
import hashlib
import json
import sqlite3
import time
from collections import Counter
from pathlib import Path
from decimal import Decimal
from experiments.opencat.prompt_version import correct,direction,receipt
from experiments.opencat.reranker import prompt

def main():
 root=Path('F:/projects/finance-models-data/opencat')
 counts=Counter()
 for line in (root/'edev-v1/select/episodes.jsonl').open(encoding='utf-8'):
  e=json.loads(line);counts['episodes']+=1;counts['negative']+=Decimal(e['amount'])<0;counts[direction(e['amount'])]+=1
  _,n=correct(prompt(e,e['candidates'][0]))
  if n!=0:raise ValueError('Corrected episode renderer changed under correction')
 # Snapshot of committed public source episodes already indexed by the builder.
 db=root/'s3-v2-negative-build/episodes.sqlite'
 pairs=[];indices=[];index=0;episodes={};checked={}
 with sqlite3.connect(db,timeout=5,isolation_level=None) as con:
  for shard in sorted((root/'mix-pilot-v1').glob('pairs-*.jsonl.gz')):
   with gzip.open(shard,'rt',encoding='utf-8') as stream:
    for line in stream:
     r=json.loads(line);eid=r['episode_id']
     if eid not in checked:
      deadline=time.monotonic()+3600
      while True:
       try:
        rows=con.execute('SELECT payload FROM episodes WHERE id=?',(eid,)).fetchall()
        break
       except sqlite3.OperationalError as error:
        if 'locked' not in str(error).lower() or time.monotonic()>deadline:raise
        time.sleep(1)
      checked[eid]=bool(rows and rows[0][0])
      if checked[eid]:episodes[eid]=json.loads(rows[0][0])
     if checked[eid]:pairs.append(r);indices.append(index)
     index+=1
     if len(pairs)==1000:break
   if len(pairs)==1000:break
  if len(pairs)!=1000:raise ValueError('Insufficient indexed public pairs')
 swaps=Counter()
 for r in pairs:
  ep=episodes[r['episode_id']];new,n=correct(r['prompt']);swaps[n]+=1
  if n!=1 or not any(new==prompt(ep,c) for c in ep['candidates']):raise ValueError('Pair correction differs from episode rerender')
 result=dict(**receipt(),select_counts=dict(counts),mix_pairs=1000,identical_rerenders=1000,swaps_per_prompt=dict(swaps),sample_pair_indices=indices,sample_episode_ids=sorted(episodes),sample_selection='first 1000 mix-order pairs with indexed public episodes at lookup time; exact indices recorded',index_queried_episodes=len(checked))
 (root/'prompt-v2-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in result.items() if k not in ('sample_pair_indices','sample_episode_ids')}),flush=True)

if __name__=='__main__':main()
