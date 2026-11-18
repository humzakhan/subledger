"""Derive same-list S3 negatives in immutable mix order (public training only)."""
import gzip
import hashlib
import json
import random
import sqlite3
from pathlib import Path
from experiments.opencat.episodes.build import DATA, SEED, digest
from experiments.opencat.eval.manifest import freeze, sha256, verify
from experiments.opencat.pairs.build import _tokens
from experiments.opencat.reranker import prompt
from experiments.opencat.prompt_version import correct, receipt


def main():
    mix=DATA/'mix-pilot-v1'; verify(mix)
    output=DATA/'s3-v2-negative-build'; output.mkdir(exist_ok=False)
    connection=sqlite3.connect(output/'episodes.sqlite')
    connection.execute('CREATE TABLE episodes (id TEXT PRIMARY KEY, payload TEXT)')
    wanted=set()
    for shard in sorted(mix.glob('pairs-*.jsonl.gz')):
        with gzip.open(shard,'rt',encoding='utf-8') as stream:
            for line in stream: wanted.add(json.loads(line)['episode_id'])
    connection.executemany('INSERT INTO episodes VALUES (?,NULL)',((eid,) for eid in wanted)); connection.commit()
    source=DATA/'train-v1-sealed/train'; manifest=json.loads((source/'manifest.json').read_text())
    provenance=json.loads((mix/'provenance.json').read_text())
    if sha256(source/'manifest.json')!=provenance['episodes_manifest_sha256']: raise ValueError('Episode binding mismatch')
    hasher=hashlib.sha256(); count=found=0
    with (source/'episodes.jsonl').open('rb') as stream:
        for line in stream:
            hasher.update(line); count+=1
            # episode_id is the first field in this frozen writer contract.
            eid=line.split(b'"',4)[3].decode('ascii')
            if eid in wanted:
                ep=json.loads(line)
                if ep['split']!='train': raise ValueError('Training only')
                connection.execute('UPDATE episodes SET payload=? WHERE id=?',(line.decode('utf-8'),eid)); found+=1
            if count%1000000==0:
                connection.commit(); print(json.dumps(dict(scanned=count,found=found,required=len(wanted))),flush=True)
    connection.commit()
    if manifest['files']['episodes.jsonl']!={'sha256':hasher.hexdigest(),'rows':count} or found!=len(wanted): raise ValueError('Input evidence mismatch')
    for mode in ('random','confusable'):
        out=DATA/('s3-v2-pairs-'+mode); out.mkdir(exist_ok=False)
        previous=None; group=[]; groups=pairs=0
        def derive(rows):
            nonlocal groups,pairs
            ep=json.loads(connection.execute('SELECT payload FROM episodes WHERE id=?',(rows[0]['episode_id'],)).fetchone()[0])
            gold=next(c for c in ep['candidates'] if c['cat_id']==ep['gold_cat_id'])
            negatives=[c for c in ep['candidates'] if c['cat_id']!=ep['gold_cat_id']]
            random.Random(digest('s3-'+mode,ep['episode_id'])).shuffle(negatives)
            if mode=='confusable':
                overlap=_tokens(ep.get('text','')) | _tokens(gold['label']+' '+gold['description'])
                negatives.sort(key=lambda c:len(_tokens(c['label']+' '+c['description']) & overlap),reverse=True)
            cats=[gold]+negatives[:len(rows)-1]
            if len(cats)!=len(rows): raise ValueError('Group size changed')
            if prompt(ep,gold)!=correct(rows[0]['prompt'])[0] or rows[0]['label']!=1: raise ValueError('Positive changed')
            groups+=1
            for old,cat in zip(rows,cats):
                pairs+=1
                yield json.dumps(dict(old,prompt=prompt(ep,cat)),ensure_ascii=False)+'\n'
        # Preserve shard boundaries and groups even when groups cross shards.
        handle=None
        try:
            for shard in sorted(mix.glob('pairs-*.jsonl.gz')):
                with gzip.open(shard,'rt',encoding='utf-8') as stream:
                    for line in stream:
                        row=json.loads(line)
                        if group and row['episode_id']!=previous:
                            for payload in derive(group):
                                handle.write(payload)
                            group=[]
                        if handle is None: handle=gzip.open(out/'pairs-00000.jsonl.gz','xt',encoding='utf-8',compresslevel=1)
                        group.append(row); previous=row['episode_id']
            if group:
                for payload in derive(group): handle.write(payload)
        finally:
            if handle: handle.close()
        (out/'provenance.json').write_text(json.dumps(dict(provenance,**receipt(),negative_mode=mode,input_mix_manifest_sha256=sha256(mix/'manifest.json'),derivation_sha256=sha256(Path(__file__)),pairs=pairs,groups=groups,seed=SEED),indent=2))
        freeze(out,SEED,'S3 derived same-list negatives bound to mix-pilot-v1')
        print(json.dumps(dict(mode=mode,pairs=pairs,groups=groups)),flush=True)
    connection.close()

if __name__=='__main__': main()
