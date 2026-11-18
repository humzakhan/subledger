"""Same-list pair mining; frozen reservations are mandatory."""
import argparse
import hashlib
import gzip
import io
from collections import Counter
from functools import lru_cache
import json
import random
import re
from pathlib import Path
from experiments.opencat.episodes.build import SEED, digest
from experiments.opencat.eval.manifest import freeze, sha256
from experiments.opencat.baselines.common import guard, query
from experiments.opencat.reranker import prompt
from experiments.opencat.prompt_version import receipt as prompt_receipt

@lru_cache(maxsize=8192)
def _tokens(text: str) -> frozenset[str]:
    return frozenset(re.findall(r'\w+',text.lower()))

def mine(ep: dict):
    gold=next(c for c in ep['candidates'] if c['cat_id']==ep['gold_cat_id'])
    tokens=_tokens
    text=tokens(ep.get('text','')); gt=tokens(gold['label']+' '+gold['description']); overlap=gt|text
    rng=random.Random(digest('negative',ep['episode_id']))
    negatives=[c for c in ep['candidates'] if c!=gold]; rng.shuffle(negatives)
    hard=sorted(negatives,key=lambda c:len(tokens(c['label']+' '+c['description']) & overlap),reverse=True)[:5]
    rest=[c for c in negatives if c not in hard]; rng.shuffle(rest)
    transaction=query(ep)
    for c in [gold]+hard+rest[:max(0,7-len(hard))]:
        yield dict(episode_id=ep['episode_id'],prompt=prompt(ep,c,transaction=transaction),label=int(c['cat_id']==gold['cat_id']))

def _check_training_inventory(folder: Path, manifest: dict) -> None:
    """Check small metadata now; episodes are hashed in the mining pass."""
    paths=list(folder.rglob('*'))
    expected={'episodes.jsonl','provenance.json','manifest.json'}
    if any(p.is_symlink() for p in paths) or {p.relative_to(folder).as_posix() for p in paths if p.is_file()}!=expected:
        raise ValueError('Unexpected training inventory')
    if manifest.get('version')!=1 or manifest.get('sealed') is not False or set(manifest['files'])!=expected-{'manifest.json'}:
        raise ValueError('Invalid training manifest')
    if manifest['files']['provenance.json']!={'sha256':sha256(folder/'provenance.json'),'rows':None}:
        raise ValueError('Training provenance changed')

def main():
    from experiments.opencat.frozen import verify_frozen
    verify_frozen()
    p=argparse.ArgumentParser(); p.add_argument('--set',type=Path,required=True); p.add_argument('--reserved',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True); p.add_argument('--shard-size',type=int,default=10000); p.add_argument('--gzip',action=argparse.BooleanOptionalAction,default=True); a=p.parse_args()
    folder=guard(a.set); manifest_path=folder/'manifest.json'; manifest_sha=sha256(manifest_path)
    manifest=json.loads(manifest_path.read_text(encoding='utf-8')); _check_training_inventory(folder,manifest)
    reserved_path=guard(a.reserved); reserved_sha=sha256(reserved_path); reserved=json.loads(reserved_path.read_text(encoding='utf-8'))
    prompt_path=Path(__file__).parents[1]/'reranker.py'; prompt_sha=sha256(prompt_path); builder_sha=sha256(Path(__file__))
    if reserved['version']!=1 or a.shard_size<1: raise ValueError('Invalid reservations or shard size')
    agencies=set(reserved['agency_keys']); vendors=set(reserved['vendor_keys']); out=guard(a.out)
    if out.is_relative_to(folder): raise ValueError('Output inside frozen training set')
    out.mkdir(parents=True,exist_ok=False)
    sealed=reserved.get('sealed_identity_hashes',{})
    sv=set(sealed.get('vendor_sha256',[])); sa=set(sealed.get('agency_sha256',[]))
    count=0; serialized_bytes=0; handle=None; strata=Counter(); input_hash=hashlib.sha256(); input_rows=0
    # NTFS compression is transparent to the immutable JSONL contract.
    import os, subprocess
    if os.name=='nt' and not a.gzip: subprocess.run(['compact.exe','/C','/I','/Q',str(out)],check=True,stdout=subprocess.DEVNULL)
    import shutil
    try:
        with (folder/'episodes.jsonl').open('rb') as f:
            for line in f:
                input_hash.update(line)
                if not line.strip(): continue
                input_rows+=1; e=json.loads(line.decode('utf-8'))
                if e.get('split')!='train' or e['agency_key'] in agencies or e['vendor_key'] in vendors or hashlib.sha256(e['vendor_key'].encode()).hexdigest() in sv or hashlib.sha256(e['agency_key'].encode()).hexdigest() in sa: raise ValueError('Reserved training identity')
                strata[e['source'],e['taxonomy_id'],e['k']]+=1
                for pair in mine(e):
                    if count%a.shard_size==0:
                        if count and count%1000000==0: print(json.dumps(dict(pairs_written=count)),flush=True)
                        if shutil.disk_usage(out).free<2*1024**3: raise OSError('Insufficient free space for pair build')
                        if handle: handle.close()
                        path=out/(f'pairs-{count//a.shard_size:05}.jsonl'+('.gz' if a.gzip else ''))
                        handle=io.TextIOWrapper(gzip.GzipFile(filename=path,mode='xb',compresslevel=1,mtime=0),encoding='utf-8') if a.gzip else path.open('x',encoding='utf-8')
                    payload=json.dumps(pair,ensure_ascii=False)+'\n'
                    handle.write(payload); serialized_bytes+=len(payload.encode('utf-8'))+(1 if os.name=='nt' else 0); count+=1
    finally:
        if handle: handle.close()
    if manifest['files']['episodes.jsonl']!={'sha256':input_hash.hexdigest(),'rows':input_rows}: raise ValueError('Training episode bytes changed')
    if sha256(manifest_path)!=manifest_sha or sha256(reserved_path)!=reserved_sha: raise ValueError('Training inputs changed')
    if sha256(prompt_path)!=prompt_sha or sha256(Path(__file__))!=builder_sha: raise ValueError('Pair builder changed')
    _check_training_inventory(folder,manifest)
    (out/'provenance.json').write_text(json.dumps(dict(prompt_receipt(),reserved_sha256=reserved_sha,episodes_manifest_sha256=manifest_sha,prompt_sha256=prompt_sha,builder_sha256=builder_sha)),encoding='utf-8')
    receipt=dict(prompt_receipt(),pairs=count,episodes_sha256=input_hash.hexdigest(),episodes_rows=input_rows,streaming_input_verified=True,reserved_version=reserved['version'],reserved_identity_violations=0,sealed_vendor_hashes=len(sv),sealed_agency_hashes=len(sa),episode_counts=[dict(source=s,taxonomy=t,k=k,episodes=n) for (s,t,k),n in sorted(strata.items())],compression='gzip-1' if a.gzip else 'none',pair_jsonl_bytes=serialized_bytes,pair_shard_bytes=sum(p.stat().st_size for p in out.glob('pairs-*.jsonl*')))
    (out/'build-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    freeze(out,SEED,'Training pairs; reserved agencies AND vendors excluded')
    print(json.dumps(dict(pairs=count,manifest_sha256=sha256(out/'manifest.json'))))

if __name__=='__main__': main()
