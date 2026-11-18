"""Deterministic public episodes. Toronto input is owned exclusively by etest.build."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import random
import heapq
import tempfile
from collections import OrderedDict
from collections.abc import Iterable, Iterator
from collections import Counter, defaultdict
from decimal import Decimal
from experiments.opencat.prompt_version import direction, receipt as prompt_receipt
from pathlib import Path
import yaml
from experiments.opencat.baselines.common import guard
from experiments.opencat.eval.manifest import freeze, sha256
from experiments.opencat.map.build import Mapper, VendorKeys

SEED = 20261116
DATA = Path('F:/projects/finance-models-data/opencat')
TAX = Path(__file__).resolve().parents[1] / 'taxonomy'
NATIVE = dict(delaware='delaware-mcc', dc='dc-mcc', ct='ct-expcat', la='la-exptype', toronto='toronto-gl')

def digest(domain: str, key: str) -> str:
    return hashlib.sha256(f'{SEED}:{domain}:{key}'.encode()).hexdigest()

def bucket(domain: str, key: str) -> int:
    return int(digest(domain, key), 16) % 100

def agency_key(source: str, unit: str) -> str:
    return unit if source == 'delaware' else source + ':' + unit

def split(row: dict) -> str:
    a = bucket('agency', agency_key(row['source'], row['ledger_unit']))
    v = bucket('vendor', row['vendor_key'])
    return ('train' if a < 70 and v < 80 else 'select' if 70 <= a < 85 and v >= 80 else 'calib' if a >= 85 and v >= 80 else 'excluded')

def taxonomy(name: str) -> list[dict]:
    return yaml.safe_load((TAX / (name + '-v1.yaml')).read_text(encoding='utf-8'))['categories']

def enrich(rows: list[dict], keys: VendorKeys) -> list[dict]:
    for r in rows:
        r['vendor_key'] = keys.vendor_key(r['vendor_raw'])
        if not r['vendor_key']: raise ValueError('Empty vendor identity')
        r['ledger_id'] = r['source'] + ':' + r['ledger_unit']
    return sorted(rows, key=lambda r: (r['ledger_id'], r['date'], r['row_id']))

def episodes(rows: Iterable[dict], target: str, *, k: int = 0, subset: bool = False, unseen: bool = False, candidate_cap: int = 30):
    """Yield before updating history: same-date order is row_id, never future rows."""
    if not 2 <= candidate_cap <= 30: raise ValueError('Candidate cap must be 2..30')
    if not 0 <= k <= 8:
        raise ValueError('k must be 0..8')
    history = defaultdict(list)
    vendors = defaultdict(Counter)
    stats = defaultdict(lambda: [0, 0.0, 0.0])
    maps = {}
    previous_ledger = None
    for r in rows:
        if r['ledger_id'] != previous_ledger:
            history.clear(); vendors.clear(); stats.clear(); previous_ledger = r['ledger_id']
        source = r['source']
        name = NATIVE[source] if target == 'native' else target
        if name not in maps:
            maps[name] = taxonomy(name)
        cats = maps[name]
        gold = (next((str(c['cat_id']) for c in cats if c['label'] == r['native_label']), 'U') if target == 'native' else r['mapped'][target])
        if gold == 'U':
            continue
        lid = r['ledger_id']; vk = r['vendor_key']
        prior = history[lid]
        counts = vendors[lid, vk]
        n, mean, m2 = stats[lid]
        amount = float(Decimal(r['amount']))
        z = (amount-mean)/math.sqrt(m2/n) if n > 1 and m2 > 0 else 0.0
        memory = dict(memory_hit=bool(counts), memory_agreement=max(counts.values())/sum(counts.values()) if counts else 0.0,
                      vendor_seen_count=sum(counts.values()), amount_zscore=z)
        rng = random.Random(digest('episode', r['row_id'] + name))
        candidates = [dict(c, cat_id=str(c['cat_id'])) for c in cats]
        if subset and len(candidates) > 2:
            others = [c for c in candidates if c['cat_id'] != gold]
            candidates = [c for c in candidates if c['cat_id'] == gold] + rng.sample(others, rng.randint(1, min(candidate_cap-1, len(others))))
            rng.shuffle(candidates)
        ids = {c['cat_id'] for c in candidates}
        examples = [e for e in prior if e['gold_cat_id'] in ids][-k:] if k else []
        eid = digest('id', r['row_id'] + name + str(k))
        yield dict(episode_id=eid, ledger_id=lid, agency_key=agency_key(source,r['ledger_unit']), source=source,
                   jurisdiction=r['jurisdiction'], taxonomy_id=name+'-v1', taxonomy_kind='unseen' if unseen else 'native' if target == 'native' else 'canonical',
                   k=k, examples=examples, rename_of=None, vendor_key=vk, unseen_vendor=r.get('unseen_vendor',r.get('split') in ('select','calib')), candidates=candidates,
                   gold_cat_id=gold, tags=['public-proxy'], text=r['vendor_raw'], amount=r['amount'], date=r['date'],
                   direction=direction(r['amount']), memory=memory, split=r.get('split','test'))
        prior.append(dict(text=r['vendor_raw'], amount=r['amount'], date=r['date'], gold_cat_id=gold))
        # Bounded example history; vendor and amount summaries retain the full prefix.
        if len(prior)>256: del prior[0]
        counts[gold] += 1
        new_n = n+1; delta = amount-mean; new_mean = mean+delta/new_n
        stats[lid] = [new_n, new_mean, m2+delta*(amount-new_mean)]

def renamed(ep: dict) -> dict:
    return dict(ep, episode_id=ep['episode_id']+'-renamed', rename_of=ep['episode_id'], taxonomy_kind='renamed',
                candidates=[dict(c, label='Account: '+c['label'], description='Includes: '+c['description']) for c in ep['candidates']])

def write_set(out: Path, items, *, sealed: bool = False, provenance: dict | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=False)
    count = pairs = 0
    with (out/'episodes.jsonl').open('x',encoding='utf-8') as f:
        for e in items:
            f.write(json.dumps(e,ensure_ascii=False,allow_nan=False)+'\n'); count += 1; pairs += len(e['candidates'])
    (out/'provenance.json').write_text(json.dumps(dict(provenance or {}) | prompt_receipt(),indent=2),encoding='utf-8')
    freeze(out,SEED,'S2c public proxy episodes; source labels are not audited gold',sealed=sealed)
    return dict(episodes=count,pairs=pairs,manifest_sha256=sha256(out/'manifest.json'))

def load_public(sources: list[str], limit: int | None = None) -> tuple[list[dict],dict]:
    rows=[]; agencies=set(); vendors=set(); inputs={}
    keys=VendorKeys()
    for source in sources:
        if source not in ('delaware','dc','ct','la'): raise ValueError('Public train source required')
        path=guard(DATA/'norm'/(source+'.jsonl')); mapper=Mapper(source)
        inputs[source]=sha256(path)
        with path.open(encoding='utf-8') as f:
            for i,line in enumerate(f):
                if limit is not None and i >= limit: break
                r=json.loads(line)
                if r['source']!=source: raise ValueError('Unexpected normalized source')
                r['vendor_key']=keys.vendor_key(r['vendor_raw']); r['mapped']=mapper.apply(r['native_label'],r['vendor_raw'],r.get('native_label_2',''))
                if not r['vendor_key']: continue
                r['split']=split(r); rows.append(r)
                a=agency_key(source,r['ledger_unit'])
                if bucket('agency',a)>=70: agencies.add(a)
                if bucket('vendor',r['vendor_key'])>=80: vendors.add(r['vendor_key'])
    contracts={p.name:sha256(p) for p in TAX.glob('*-v1.yaml')}
    mapdir=TAX.parent/'map'
    contracts.update({p.name:sha256(p) for p in mapdir.glob('*-v*.yaml')})
    contracts['nsi-aliases-v1.json']=sha256(mapdir/'nsi-aliases-v1.json')
    contracts['mapper.py']=sha256(mapdir/'build.py')
    contracts['episode_builder.py']=sha256(Path(__file__))
    reserved=dict(version=1,seed=SEED,agency_keys=sorted(agencies),vendor_keys=sorted(vendors),inputs=inputs,contracts=contracts,
                  note='Delaware agency hash unchanged; vendor identities upgraded to S2b NSI keys')
    legacy=DATA/'edev-v0/reserved.json'
    if legacy.exists():
        old=json.loads(legacy.read_text(encoding='utf-8'))
        reserved['agency_keys']=sorted(set(reserved['agency_keys']) | {u for values in old['dev_agency_units'].values() for u in values})
        reserved['vendor_keys']=sorted(set(reserved['vendor_keys']) | set(old['dev_vendor_keys']))
        reserved['legacy_reserved_sha256']=sha256(legacy)
    # The legacy reserved union is an additional train exclusion, never a reassignment.
    for r in rows:
        if r['split']=='train' and (agency_key(r['source'],r['ledger_unit']) in reserved['agency_keys'] or r['vendor_key'] in reserved['vendor_keys']): r['split']='excluded'
    reserved['train_vendor_keys']=sorted({r['vendor_key'] for r in rows if r['split']=='train'})
    return enrich(rows,keys),reserved


class DiskRows:
    """One source pass, <=32 open writers, one ledger resident during iteration."""
    def __init__(self, sources: list[str], limit: int | None, directory: str):
        self.paths = {}; self.counts = Counter(); self.bytes = Counter()
        self.reserved = None
        sealed=DATA/'etest-reserved-hashes-v1.json'
        self.sealed=json.loads(sealed.read_text(encoding='utf-8')) if sealed.exists() else {}
        self.sealed_vendors=set(self.sealed.get('vendor_sha256',[])); self.sealed_agencies=set(self.sealed.get('agency_sha256',[]))
        handles = OrderedDict()
        keys = VendorKeys(); agencies=set(); vendors=set(); train_vendors=set(); inputs={}
        try:
            for source in sources:
                if source not in ('delaware','dc','ct','la'): raise ValueError('Public source required')
                path=guard(DATA/'norm'/(source+'.jsonl')); mapper=Mapper(source)
                # Hash while streaming: no second source scan.
                hasher=hashlib.sha256()
                with path.open('rb') as f:
                    for i,line in enumerate(f):
                        if limit is not None and i>=limit: break
                        hasher.update(line); r=json.loads(line)
                        if r['source']!=source: raise ValueError('Unexpected source')
                        r['vendor_key']=keys.vendor_key(r['vendor_raw'])
                        if not r['vendor_key']: continue
                        r['mapped']=mapper.apply(r['native_label'],r['vendor_raw'],r.get('native_label_2',''))
                        r['ledger_id']=source+':'+r['ledger_unit']; r['split']=split(r)
                        a=agency_key(source,r['ledger_unit'])
                        if bucket('agency',a)>=70: agencies.add(a)
                        if bucket('vendor',r['vendor_key'])>=80: vendors.add(r['vendor_key'])
                        lid=r['ledger_id']; shard=self.paths.setdefault(lid,Path(directory)/(digest('ledger',lid)+'.jsonl'))
                        if lid not in handles:
                            if len(handles)>=32: handles.popitem(last=False)[1].close()
                            handles[lid]=shard.open('a',encoding='utf-8')
                        handles.move_to_end(lid)
                        payload=json.dumps(r,ensure_ascii=False)+'\n'; handles[lid].write(payload)
                        self.counts[lid]+=1; self.bytes[lid]+=len(payload.encode('utf-8'))
                inputs[source]=dict(sha256=hasher.hexdigest(),scope='full' if limit is None else 'limited-prefix',limit=limit)
        finally:
            for f in handles.values(): f.close()
        legacy=DATA/'edev-v0/reserved.json'
        old=json.loads(legacy.read_text(encoding='utf-8')) if legacy.exists() else {}
        agencies.update(u for values in old.get('dev_agency_units',{}).values() for u in values)
        vendors.update(old.get('dev_vendor_keys',[]))
        self.agencies=agencies; self.vendors=vendors
        for r in self:
            if r['split']=='train': train_vendors.add(r['vendor_key'])
        contracts={str(p.relative_to(TAX.parent)):sha256(p) for p in list(TAX.glob('*-v1.yaml'))+list((TAX.parent/'map').glob('*-v*.yaml'))+[(TAX.parent/'map/nsi-aliases-v1.json'),(TAX.parent/'map/build.py'),Path(__file__)]}
        self.reserved=dict(version=1,seed=SEED,agency_keys=sorted(agencies),vendor_keys=sorted(vendors),train_vendor_keys=sorted(train_vendors),inputs=inputs,contracts=contracts)
        self.reserved['sealed_identity_hashes']=self.sealed
        if legacy.exists(): self.reserved['legacy_reserved_sha256']=sha256(legacy)
    def __iter__(self) -> Iterator[dict]:
        for lid,path in sorted(self.paths.items()):
            with path.open(encoding='utf-8') as f: rows=[json.loads(line) for line in f]
            rows.sort(key=lambda r:(r['date'],r['row_id']))
            for r in rows:
                if r['split']=='train' and (agency_key(r['source'],r['ledger_unit']) in self.agencies or r['vendor_key'] in self.vendors or hashlib.sha256(r['vendor_key'].encode()).hexdigest() in self.sealed_vendors or hashlib.sha256(agency_key(r['source'],r['ledger_unit']).encode()).hexdigest() in self.sealed_agencies): r['split']='excluded'
                yield r
            del rows

def main():
    from experiments.opencat.frozen import verify_frozen
    verify_frozen()
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--mode',choices=['train','edev'],required=True)
    p.add_argument('--sources',nargs='+',default=['delaware','dc','ct','la']); p.add_argument('--limit',type=int)
    p.add_argument('--full-corpus',action='store_true'); p.add_argument('--base-rows',type=int,default=320); p.add_argument('--native-candidate-cap',type=int,default=30); a=p.parse_args()
    if (a.limit is not None and a.limit<1) or a.base_rows < len(a.sources) or not 2<=a.native_candidate_cap<=30 or len(set(a.sources))!=len(a.sources): raise ValueError('Invalid row/candidate caps or duplicate sources')
    if a.full_corpus and not (DATA/'etest-reserved-hashes-v1.json').exists(): raise ValueError('Sealed identity reservations required')
    out=guard(a.out)
    temporary=tempfile.TemporaryDirectory(prefix='opencat-ledgers-')
    try:
        rows=DiskRows(a.sources,a.limit,temporary.name); reserved=rows.reserved
        out.mkdir(parents=True,exist_ok=False); (out/'reserved.json').write_text(json.dumps(reserved,indent=2),encoding='utf-8')
        report={}
        for s in (['train'] if a.mode=='train' else ['select','calib']):
            def generate():
                for target in ('guide23','schedc','t2125','native'):
                    for k in ([0,4] if a.mode=='edev' else [0,4,8]):
                        stream=episodes((r for r in rows if r['split']==s),target,k=k,subset=a.mode=='train' or target=='native',candidate_cap=a.native_candidate_cap)
                        selected=[]
                        # Reservoirs retain only the smallest seeded ranks per source.
                        reservoirs=defaultdict(list)
                        quota=a.base_rows//len(a.sources)
                        for e in stream:
                            if a.full_corpus:
                                if a.mode!='train': raise ValueError('Full corpus is train only')
                                yield e; yield renamed(e); continue
                            h=reservoirs[e['source']]; rank=-int(digest('sample',e['episode_id']),16)
                            if len(h)<quota: heapq.heappush(h,(rank,e['episode_id'],e))
                            elif rank>h[0][0]: heapq.heapreplace(h,(rank,e['episode_id'],e))
                        for source in a.sources: selected.extend(t[2] for t in sorted(reservoirs[source],reverse=True))
                        for e in selected:
                            yield e
                            yield renamed(e)
            report[s]=write_set(out/s,generate(),provenance=reserved)
        import psutil
        report['resources']=dict(peak_rss_bytes=psutil.Process().memory_info().peak_wset,largest_ledger_rows=max(rows.counts.values(),default=0),largest_ledger_bytes=max(rows.bytes.values(),default=0),ledger_count=len(rows.paths))
        (out/'build-receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report))
    finally:
        temporary.cleanup()

if __name__=='__main__': main()
