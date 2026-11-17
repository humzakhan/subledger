"""Bounded hash reservoirs of intact groups, with nested globally shuffled releases."""
import argparse, gzip, hashlib, heapq, json, sqlite3, time, zlib
from collections import Counter, defaultdict
from pathlib import Path
import psutil
from experiments.opencat.baselines.common import guard
from experiments.opencat.eval.manifest import sha256, freeze

SEED = 20261116

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path('F:/projects/finance-models-data/opencat')); p.add_argument('--quota',type=int,default=29000); a=p.parse_args()
    if a.quota<1: raise ValueError('Positive quota required')
    root=guard(a.root); pairs=root/'pairs-v1'; episodes=root/'train-v1-sealed/train'; start=time.monotonic(); peak=0
    def sample_rss():
        nonlocal peak
        peak=max(peak,psutil.Process().memory_info().rss)
    pm=sha256(pairs/'manifest.json'); em=json.loads((episodes/'manifest.json').read_text()); provenance=json.loads((pairs/'provenance.json').read_text())
    if pm!='d51a87d72f61335010a95c5c6ec5311a1860dbd461f222ea7237a35a1277657c' or sha256(episodes/'manifest.json')!=provenance['episodes_manifest_sha256']: raise ValueError('Input manifest mismatch')
    work=root/'mix-build-v1'; work.mkdir(exist_ok=False); heaps=defaultdict(list); available=Counter(); h=hashlib.sha256(); n=0
    with (episodes/'episodes.jsonl').open('rb') as f:
        for line in f:
            h.update(line); e=json.loads(line); n+=1
            s=(e['source'],e['taxonomy_id'],e['k'],'renamed' if e['rename_of'] else 'original'); available[s]+=1
            eid=e['episode_id']; priority=int.from_bytes(hashlib.sha256(f'{SEED}:select:{eid}'.encode()).digest()[:8],'big'); heap=heaps[s]; item=(-priority,eid)
            if len(heap)<a.quota: heapq.heappush(heap,item)
            elif item>heap[0]: heapq.heapreplace(heap,item)
            if n%1000000==0: sample_rss(); print('episodes',n,flush=True)
    if em['files']['episodes.jsonl']!={'sha256':h.hexdigest(),'rows':n}: raise ValueError('Episode stream mismatch')
    selected={eid:s for s,heap in heaps.items() for _,eid in heap}; del heaps
    db=sqlite3.connect(work/'groups.sqlite'); db.execute('PRAGMA cache_size=-32768'); db.execute('CREATE TABLE groups (ordering TEXT PRIMARY KEY, stratum TEXT, pairs INTEGER, payload BLOB)'); db.commit()
    group=[]; previous=None; input_pairs=0; found=0
    def store():
        nonlocal found
        if not group: return
        s=selected.pop(previous); rows=[json.loads(x) for x in group]
        if not 1<=len(rows)<=8 or sum(r['label'] for r in rows)!=1: raise ValueError('Broken episode group')
        for r in rows: r['stratum']=list(s)
        payload=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
        order=hashlib.sha256(f'{SEED}:shuffle:{previous}'.encode()).hexdigest()
        db.execute('INSERT INTO groups VALUES (?,?,?,?)',(order,json.dumps(s),len(rows),zlib.compress(payload,1))); found+=1
        if found%10000==0: db.commit(); sample_rss()
    manifest=json.loads((pairs/'manifest.json').read_text())
    for i,name in enumerate(sorted(k for k in manifest['files'] if k.startswith('pairs-'))):
        path=pairs/name
        if sha256(path)!=manifest['files'][name]['sha256']: raise ValueError('Pair shard hash mismatch')
        with gzip.open(path,'rb') as f:
            for line in f:
                # Stable miner serialization places episode_id first. Parse only selected rows.
                eid=line.split(b'"',4)[3].decode(); input_pairs+=1
                if eid!=previous:
                    store(); group=[]; previous=eid
                if eid in selected: group.append(line)
        if i%1000==0: print('pair shards',i,'selected groups',found,flush=True)
    store(); db.commit()
    if selected or input_pairs!=300582774: raise ValueError('Missing selected groups or pair count mismatch')
    outputs=[]
    for name in ('mix-full-v1','mix-pilot-v1'):
        out=root/name; out.mkdir(exist_ok=False); outputs.append(dict(path=out,count=0,groups=0,counts=Counter(),handle=None,shard=0))
    for order,s,count,blob in db.execute('SELECT * FROM groups ORDER BY ordering'):
        payload=zlib.decompress(blob); stratum=tuple(json.loads(s))
        for o in outputs:
            if o['path'].name=='mix-pilot-v1' and o['count']>=2000000: continue
            if o['handle'] is None or o['count']//10000>=o['shard']:
                if o['handle']: o['handle'].close()
                o['handle']=gzip.GzipFile(filename=o['path']/f"pairs-{o['shard']:05}.jsonl.gz",mode='xb',compresslevel=1,mtime=0); o['shard']+=1
            o['handle'].write(payload); o['count']+=count; o['groups']+=1; o['counts'][stratum]+=count
    sample_rss()
    for o in outputs:
        if o['handle']: o['handle'].close()
        prov=provenance|dict(input_pairs_manifest_sha256=pm,seed=SEED,group_quota_per_stratum=a.quota,selection='lowest sha256 seed:select:episode_id 64-bit priorities',ordering='sha256 seed:shuffle:episode_id',nested_prefix_pairs=2000000)
        (o['path']/'provenance.json').write_text(json.dumps(prov,indent=2))
        receipt=dict(pairs=o['count'],groups=o['groups'],wall_seconds=time.monotonic()-start,peak_rss_bytes=peak,strata=[dict(stratum=list(s),available_groups=available[s],selected_groups=min(available[s],a.quota),actual_pairs=o['counts'][s]) for s in sorted(available)])
        (o['path']/'build-receipt.json').write_text(json.dumps(receipt,indent=2)); freeze(o['path'],SEED,'S2d intact hash-stratified groups; nested pilot prefix'); print(o['path'].name,o['count'],sha256(o['path']/'manifest.json'),flush=True)
    db.close()

if __name__=='__main__': main()

