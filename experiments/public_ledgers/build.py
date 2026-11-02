"""Steps 4-5: apply the label map, build D4 ledgers, freeze D7 splits, compute seen/unseen, run ledger_features.

Reads  DATA/parsed/*.jsonl (parse.py) and label_map.yaml.   No household data is read.
Writes DATA/ (same layout as v7/full): ledgers.jsonl, rows/NNNNN.jsonl, ledger_features/NNNNN.jsonl, receipt.json,
       plus audit/ (payee-group listings for the map review).
Splits (frozen by hash, independent of any model):
  A  payee group = pools.canon_key(raw[:50]); sha256('v7-public-split-1:A:'+key) % 100 -> <80 train, <90 dev, else test
  B  (DC) sha256('v7-public-split-1:B:'+key) % 100 -> <5 dc_audit1, <10 dc_audit2, else test_dc
Ledgers: (source, unit, 12-month window from 2023-10-01); >15k rows -> k sub-ledgers by sha256(feature_key) mod k; <50 rows dropped.
Usage: python build.py            (full build; map status is whatever label_map.yaml says, the receipt records its sha256)
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for sub in ('v7', 'v6', 'v5'):
    sys.path.insert(0, str(ROOT / 'experiments' / sub))
sys.path.insert(0, str(ROOT / 'src'))

import yaml  # noqa: E402

import pools  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402
from ledger_features import OBSERVABLE, VERSION as FEATURE_VERSION, feature_key, features  # noqa: E402

DATA = Path('F:/projects/finance-models-data/v7/public_ledgers')
V6 = Path('F:/projects/finance-models-data/v6/pilot50k-m2/rows.jsonl')
CACHE = Path('F:/projects/finance-models-data/v7/cache')
SPLIT_SALT = 'v7-public-split-1'
WINDOW_STARTS = ['2023-10-01', '2024-10-01', '2025-10-01']
MAX_LEDGER = 15000
MIN_LEDGER = 50
SHARD = 250_000
FILES = {'A': 'delaware_state_cards', 'B': 'dc_purchase_cards'}
OBS = ('ledger_id', 'account_id', 'account_type', 'currency', 'posted_date', 'amount', 'raw_description')


def h100(prefix: str, key: str) -> int:
    return int(hashlib.sha256(f'{SPLIT_SALT}:{prefix}:{key}'.encode()).hexdigest()[:8], 16) % 100


def comp(label: str) -> str:
    return re.sub(r'[^A-Z0-9]', '', label.upper())


def payee_group(desc: str) -> str:
    return pools.canon_key(desc[:50]) or desc[:50].upper()


def split_of(source: str, key: str) -> str:
    h = h100(source, key)
    if source == 'A':
        return 'train' if h < 80 else 'dev' if h < 90 else 'test'
    return 'dc_audit1' if h < 5 else 'dc_audit2' if h < 10 else 'test_dc'


class LabelMap:
    def __init__(self, path: Path):
        raw = path.read_bytes()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        d = yaml.safe_load(raw)
        self.version, self.status = d['version'], d['status']
        self.by_label = {comp(lab): cat for cat, labs in d['categories'].items() for lab in labs}
        self.key_over = {k: v['category'] for k, v in d['key_overrides'].items() if v['category'] != 'keep'}
        self.fam = [(re.compile(f['pattern']), f['category']) for f in d['family_overrides']]

    def category(self, desc: str, key: str, label: str, use_overrides: bool = True) -> str:
        if use_overrides:
            if key in self.key_over:
                return self.key_over[key]
            up = desc.upper()
            for rx, cat in self.fam:
                if rx.search(up):
                    return cat
        return self.by_label.get(comp(label), 'U')


def window_of(date: str) -> int:
    return sum(date >= s for s in WINDOW_STARTS) - 1


def seen_sets(atrain_keys: set[str]) -> dict[str, set[str]]:
    """merchant_key_v2 (descriptor truncated to 50 chars) sets. Household lookup keys are deliberately NOT included (step 7)."""
    pm = defaultdict(set)  # PM synthetic-tier lookup: keys with a single category among v6 synthetic train rows
    with V6.open(encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['split'] == 'train':
                pm[merchant_key_v2(r['raw_description'][:50])].add(r['category'])
    pm_keys = {k for k, v in pm.items() if k and len(v) == 1}
    pool = set()
    for p in sorted(CACHE.glob('ov_*.json')):
        for row in json.loads(p.read_text(encoding='utf-8')):
            pool.add(merchant_key_v2(row[1][:50]))
    for ents in pools.lexicon().values():
        for e in ents:
            pool.add(merchant_key_v2(e['name'][:50]))
            for a in e.get('aliases', []):
                pool.add(merchant_key_v2(a[:50]))
    pool.discard('')
    return dict(pm=pm_keys, pool=pool, atrain=atrain_keys)


def main() -> None:
    t0 = time.time()
    lm = LabelMap(HERE / 'label_map.yaml')
    DATA.mkdir(parents=True, exist_ok=True)
    rows_by_source = {}
    for s, name in FILES.items():
        with (DATA / 'parsed' / f'{name}.jsonl').open(encoding='utf-8') as f:
            rows_by_source[s] = [json.loads(l) for l in f]
    # ---- derived keys, labels, splits
    mk2_cache: dict[str, str] = {}
    pg_cache: dict[str, str] = {}
    for s, rows in rows_by_source.items():
        for r in rows:
            d = r['raw_description']
            if d not in pg_cache:
                pg_cache[d] = payee_group(d)
                mk2_cache[d] = merchant_key_v2(d[:50])
            r['payee_group'], r['mk2'] = pg_cache[d], mk2_cache[d]
            r['split'] = split_of(s, r['payee_group'])
            cat = lm.category(d, r['payee_group'], r['src_label'])
            r['category'] = None if cat == 'U' else cat
            r['guide_mappable'] = cat != 'U'
            r['biz_class'] = 'operating_expense' if cat != 'U' else None
            r['category_pure_map'] = lm.category(d, r['payee_group'], r['src_label'], use_overrides=False)
            r['m2_prior_sample'] = bool(s == 'A' and r['split'] == 'train' and h100('A-m2', r['payee_group']) < 15)
    atrain_mk2 = {r['mk2'] for r in rows_by_source['A'] if r['split'] == 'train'}
    ss = seen_sets(atrain_mk2)
    print('seen sets', {k: len(v) for k, v in ss.items()}, round(time.time() - t0), 's', flush=True)
    for s, rows in rows_by_source.items():
        for r in rows:
            r['seen_pm_syn'] = r['mk2'] in ss['pm']
            r['seen_pool'] = r['mk2'] in ss['pool']
            r['seen_atrain'] = r['mk2'] in ss['atrain']
            r['seen'] = r['seen_pm_syn'] or r['seen_pool'] or r['seen_atrain']

    # ---- ledgers
    units = defaultdict(list)
    for s, rows in rows_by_source.items():
        for r in rows:
            w = window_of(r['posted_date'])
            r['window'] = w
            units[(s, r['unit'], w)].append(r)
    ledgers, dropped_rows, dropped_units, ledger_rows = [], 0, 0, []
    counter = 0
    for (s, unit, w) in sorted(units):
        rs = units[(s, unit, w)]
        if len(rs) < MIN_LEDGER:
            dropped_rows += len(rs); dropped_units += 1
            continue
        k = math.ceil(len(rs) / MAX_LEDGER)
        parts = defaultdict(list)
        for r in rs:
            parts[int(hashlib.sha256(feature_key(r['raw_description']).encode()).hexdigest(), 16) % k if k > 1 else 0].append(r)
        for sub in sorted(parts):
            lid = f'P{s}{counter:05d}'
            counter += 1
            pr = parts[sub]
            ledgers.append(dict(ledger_id=lid, source=s, unit=unit, window=w, window_start=WINDOW_STARTS[w], k=k, sub=sub,
                                rows=len(pr), split_counts=dict(Counter(r['split'] for r in pr)), version='public-ledgers-1'))
            for i, r in enumerate(pr):
                r['ledger_id'] = lid
                r['account_id'] = f'{lid}-cc'
                r['row_id'] = f'{lid}:{i:06d}'
            ledger_rows.append(pr)
    print('ledgers', len(ledgers), 'dropped rows', dropped_rows, round(time.time() - t0), 's', flush=True)

    # ---- features + write (rows are written ledger by ledger; shards of ~250k rows)
    for d in ('rows', 'ledger_features'):
        (DATA / d).mkdir(exist_ok=True)
        for old in (DATA / d).glob('*.jsonl'):
            old.unlink()
    shard, in_shard, fr, ff = 0, 0, None, None
    n_rows = 0
    split_hash = hashlib.sha256()
    for pr in ledger_rows:
        obs = [dict(ledger_id=r['ledger_id'], account_id=r['account_id'], account_type='credit_card', currency='USD',
                    posted_date=r['posted_date'], amount=r['amount'], raw_description=r['raw_description']) for r in pr]
        assert all(set(o) == OBSERVABLE for o in obs)
        feats = features(obs)
        if fr is None or in_shard >= SHARD:
            for fh in (fr, ff):
                if fh:
                    fh.close()
            fr = (DATA / 'rows' / f'{shard:05d}.jsonl').open('w', encoding='utf-8', newline='\n')
            ff = (DATA / 'ledger_features' / f'{shard:05d}.jsonl').open('w', encoding='utf-8', newline='\n')
            shard += 1; in_shard = 0
        for r, o, f in zip(pr, obs, feats):
            out = dict(o, account_type='credit_card', row_id=r['row_id'], source=r['source'], licence=r['licence'],
                       src_row_hash=r['src_row_hash'], split=r['split'], unit=r['unit'], window=r['window'],
                       category=r['category'], guide_mappable=r['guide_mappable'], biz_class=r['biz_class'],
                       src_label=r['src_label'], label_source=r['label_source'], payee_group=r['payee_group'], mk2=r['mk2'],
                       seen=r['seen'], seen_pm_syn=r['seen_pm_syn'], seen_pool=r['seen_pool'], seen_atrain=r['seen_atrain'],
                       m2_prior_sample=r['m2_prior_sample'])
            fr.write(json.dumps(out, ensure_ascii=False, sort_keys=True) + '\n')
            ff.write(json.dumps(dict(f, ledger_id=r['ledger_id'], row_id=r['row_id']), sort_keys=True) + '\n')
            split_hash.update(f"{r['src_row_hash']}:{r['split']}\n".encode())
        in_shard += len(pr); n_rows += len(pr)
    for fh in (fr, ff):
        if fh:
            fh.close()
    with (DATA / 'ledgers.jsonl').open('w', encoding='utf-8', newline='\n') as f:
        for l in ledgers:
            f.write(json.dumps(l, sort_keys=True) + '\n')
    print('features written', n_rows, round(time.time() - t0), 's', flush=True)

    # ---- receipt
    allrows = [r for pr in ledger_rows for r in pr]
    groups_by_split = defaultdict(set)
    for r in allrows:
        groups_by_split[r['split']].add(r['payee_group'])
    a_groups = [groups_by_split[s] for s in ('train', 'dev', 'test')]
    overlap_a = len(a_groups[0] & a_groups[1]) + len(a_groups[0] & a_groups[2]) + len(a_groups[1] & a_groups[2])
    dc_groups = [groups_by_split[s] for s in ('dc_audit1', 'dc_audit2', 'test_dc')]
    overlap_dc = len(dc_groups[0] & dc_groups[1]) + len(dc_groups[0] & dc_groups[2]) + len(dc_groups[1] & dc_groups[2])
    # splits are keyed by hash(payee_group): a hash-sorted group list pins the assignment
    gh = hashlib.sha256()
    for s in ('A', 'B'):
        for k in sorted({r['payee_group'] for r in allrows if r['source'] == s}):
            gh.update(f'{s}:{k}:{split_of(s, k)}\n'.encode())
    buckets = Counter(); bucket_rows = Counter()
    for l in ledgers:
        per_month = l['rows'] / 12
        b = '<100' if per_month < 100 else '100-1k' if per_month <= 1000 else '>1k'
        buckets[(l['source'], b)] += 1; bucket_rows[(l['source'], b)] += l['rows']
    sizes = [l['rows'] for l in ledgers]
    receipt = dict(
        version='public-ledgers-1', built=time.strftime('%Y-%m-%d %H:%M'), feature_version=FEATURE_VERSION,
        label_map=dict(path='experiments/public_ledgers/label_map.yaml', sha256=lm.sha256, version=lm.version, status=lm.status),
        windows=WINDOW_STARTS, max_ledger_rows=MAX_LEDGER, min_ledger_rows=MIN_LEDGER,
        rows_parsed={s: len(r) for s, r in rows_by_source.items()}, rows_in_ledgers=n_rows,
        dropped_small_unit_rows=dropped_rows, dropped_small_units=dropped_units,
        ledgers=dict(total=len(ledgers), by_source=dict(Counter(l['source'] for l in ledgers)), split_ledgers=sum(l['k'] > 1 for l in ledgers),
                     rows_min=min(sizes), rows_median=sorted(sizes)[len(sizes) // 2], rows_max=max(sizes),
                     over_cap=sum(x > MAX_LEDGER for x in sizes)),
        size_buckets={f'{s}:{b}': dict(ledgers=buckets[(s, b)], rows=bucket_rows[(s, b)]) for (s, b) in sorted(buckets)},
        split_rows=dict(Counter(r['split'] for r in allrows)),
        split_payee_groups={k: len(v) for k, v in groups_by_split.items()},
        payee_group_overlap=dict(A=overlap_a, DC=overlap_dc),
        split_hash_rows=split_hash.hexdigest(), split_hash_groups=gh.hexdigest(),
        category_rows=dict(Counter(r['category'] or 'U' for r in allrows)),
        mappable_share={s: round(sum(r['guide_mappable'] for r in allrows if r['source'] == s) / max(1, sum(r['source'] == s for r in allrows)), 4) for s in 'AB'},
        mappable_share_pure_map={s: round(sum(r['category_pure_map'] != 'U' for r in allrows if r['source'] == s) / max(1, sum(r['source'] == s for r in allrows)), 4) for s in 'AB'},
        seen_share={f'{s}:{sp}': round(sum(r['seen'] for r in allrows if r['source'] == s and r['split'] == sp) / max(1, sum(r['source'] == s and r['split'] == sp for r in allrows)), 4)
                    for s, sp in (('A', 'dev'), ('A', 'test'), ('B', 'test_dc'))},
        seen_note='seen = PM synthetic lookup U pools (lexicon+Overture) U A-train, all as merchant_key_v2(desc[:50]); household PM lookup keys are NOT included (needs household rows; step 7)',
        m2_prior_sample_rows=sum(r['m2_prior_sample'] for r in allrows),
        runtime_seconds=round(time.time() - t0))
    (DATA / 'receipt.json').write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
