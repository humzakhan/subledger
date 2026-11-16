"""Same-list pair mining; frozen reservations are mandatory."""
import argparse
import json
import random
import re
from pathlib import Path
from experiments.opencat.episodes.build import SEED, digest
from experiments.opencat.eval.manifest import freeze, verify, sha256
from experiments.opencat.baselines.common import guard, query
from experiments.opencat.baselines.rerank import PREFIX, SUFFIX

def prompt(ep: dict, cat: dict) -> str:
    return PREFIX + f"<Instruct>: Given a business transaction, judge whether the category fits it\n<Query>: {query(ep)}\n<Document>: {cat['label']}: {cat['description']}" + SUFFIX

def mine(ep: dict):
    gold=next(c for c in ep['candidates'] if c['cat_id']==ep['gold_cat_id'])
    tokens=lambda s:set(re.findall(r'\w+',s.lower()))
    text=tokens(ep.get('text','')); gt=tokens(gold['label']+' '+gold['description'])
    rng=random.Random(digest('negative',ep['episode_id']))
    negatives=[c for c in ep['candidates'] if c!=gold]; rng.shuffle(negatives)
    hard=sorted(negatives,key=lambda c:len(tokens(c['label']+' '+c['description']) & (gt|text)),reverse=True)[:5]
    rest=[c for c in negatives if c not in hard]; rng.shuffle(rest)
    for c in [gold]+hard+rest[:max(0,7-len(hard))]:
        yield dict(episode_id=ep['episode_id'],prompt=prompt(ep,c),label=int(c['cat_id']==gold['cat_id']))

def main():
    p=argparse.ArgumentParser(); p.add_argument('--set',type=Path,required=True); p.add_argument('--reserved',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True); p.add_argument('--shard-size',type=int,default=10000); a=p.parse_args()
    folder=guard(a.set); verify(folder); reserved=json.loads(guard(a.reserved).read_text(encoding='utf-8'))
    if reserved['version']!=1 or a.shard_size<1: raise ValueError('Invalid reservations or shard size')
    agencies=set(reserved['agency_keys']); vendors=set(reserved['vendor_keys']); out=guard(a.out); out.mkdir(parents=True,exist_ok=False)
    count=0; handle=None
    try:
        with (folder/'episodes.jsonl').open(encoding='utf-8') as f:
            for line in f:
                e=json.loads(line)
                if e.get('split')!='train' or e['agency_key'] in agencies or e['vendor_key'] in vendors: raise ValueError('Reserved training identity')
                for pair in mine(e):
                    if count%a.shard_size==0:
                        if handle: handle.close()
                        handle=(out/f'pairs-{count//a.shard_size:05}.jsonl').open('x',encoding='utf-8')
                    handle.write(json.dumps(pair,ensure_ascii=False)+'\n'); count+=1
    finally:
        if handle: handle.close()
    (out/'provenance.json').write_text(json.dumps(dict(reserved_sha256=sha256(a.reserved),episodes_manifest_sha256=sha256(folder/'manifest.json'))),encoding='utf-8')
    freeze(out,SEED,'Training pairs; reserved agencies AND vendors excluded')
    print(json.dumps(dict(pairs=count,manifest_sha256=sha256(out/'manifest.json'))))

if __name__=='__main__': main()
