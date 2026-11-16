"""Only authorized reader of Toronto rows; emits counts and hashes only."""
import argparse
import json
from pathlib import Path
from experiments.opencat.baselines.common import guard
from experiments.opencat.episodes.build import DATA, SEED, NATIVE, enrich, episodes, renamed, taxonomy, write_set, digest
from experiments.opencat.map.build import Mapper, VendorKeys, normalize_name
from experiments.opencat.eval.manifest import sha256

def overlap_count(native: list[dict], train_lists: list[list[dict]]) -> tuple[int,int]:
    labels={normalize_name(c['label']) for c in native}
    return max((len(labels & {normalize_name(c['label']) for c in cats}) for cats in train_lists),default=0),len(labels)

def build(source: Path, out: Path, *, fixture: bool = False, cap: int = 200, reserved: Path | None = None):
    """Never disclose exceptions containing source content to the CLI."""
    if not 1<=cap<=200: raise ValueError('Invalid cap')
    if fixture:
        source=guard(source)
        if source.name!='fictional-toronto.jsonl': raise ValueError('Named fictional fixture required')
    elif source.resolve() != (DATA/'etest-src/toronto.jsonl').resolve(): raise ValueError('Unexpected sealed source')
    if 'private' in [part.lower() for part in source.resolve().parts] or source.is_symlink(): raise ValueError('Protected source')
    out=guard(out)
    if not fixture and reserved is None: raise ValueError('Frozen training reservations required')
    train_keys=set(json.loads(guard(reserved).read_text(encoding='utf-8'))['train_vendor_keys']) if reserved else set()
    keys=VendorKeys(); mapper=Mapper('toronto')
    # Require the independently audited v2 map; never silently fall back to v1.
    if not fixture and not str(mapper.data.get('version','')).endswith('v2'): raise ValueError('Toronto v2 map required')
    rows=[]; matched=0
    with source.open(encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['source']!='toronto': raise ValueError('Unexpected source')
            if not keys.vendor_key(r['vendor_raw']): continue
            matched+=normalize_name(r['vendor_raw']) in keys.index
            r['mapped']=mapper.apply(r['native_label']); rows.append(r)
    rows=enrich(rows,keys)
    for r in rows: r['unseen_vendor']=r['vendor_key'] not in train_keys
    native=taxonomy(NATIVE['toronto'])
    overlap,total=overlap_count(native,[taxonomy(n) for n in ['guide23','schedc','t2125']+[NATIVE[s] for s in ('delaware','dc','ct','la')]])
    na=overlap>total/2
    out.mkdir(parents=True,exist_ok=False)
    canonical=[]; all_eps=[]
    for target in ('guide23','schedc','t2125','native'):
        for k in (0,4):
            selected=sorted(episodes(rows,target,k=k,unseen=target=='native' and not na),key=lambda e:digest('test-sample',e['episode_id']))[:cap]
            if target!='native' and k==0: canonical.extend(selected)
            for ep in selected:
                if target=='native' and na: ep['tags'].append('unseen-taxonomy-NA')
                all_eps.extend([ep,renamed(ep)])
    provenance=dict(input_sha256=sha256(source),rows=len(rows),nsi_matched_rows=matched,nsi_total_rows=len(rows),overlap_labels=overlap,native_labels=total,unseen_taxonomy_na=na,fixture=fixture)
    report=dict(main=write_set(out/'full',all_eps,sealed=True,provenance=provenance),baseline=write_set(out/'baseline',canonical[:3000],sealed=True,provenance=provenance),**provenance)
    (out/'receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,default=DATA/'etest-src/toronto.jsonl'); p.add_argument('--out',type=Path,default=DATA/'etest-v1'); p.add_argument('--fixture',action='store_true'); p.add_argument('--reserved',type=Path); a=p.parse_args()
    try: result=build(a.source,a.out,fixture=a.fixture,reserved=a.reserved)
    except Exception:
        print(json.dumps({'failed':1})); raise SystemExit(1) from None
    print(json.dumps(result))

if __name__=='__main__': main()
