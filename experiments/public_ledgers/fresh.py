"""Cascade-calibration step 1: fresh Delaware test tier F (plan 2026-11-02-cascade-calibration D3).

Delaware source A rows with trans_dt in [2019-10-01, 2023-10-01), same endpoint/UA/parser/frozen label map/ledger rules as build.py.
F-new = payee_group never present in existing Delaware 2023-10+ parsed rows (any split) or DC parsed rows. Existing outputs are not touched.
Output: DATA/fresh/{raw,parsed,rows,ledger_features,ledgers.jsonl,receipt.json}.   Usage: python fresh.py build
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import sys
import time
import urllib.parse
from collections import Counter, defaultdict

import build as B
import download as D
import parse as P

FRESH = B.DATA / 'fresh'
START, END = '2019-10-01', '2023-10-01'
WINDOW_STARTS = ['2019-10-01', '2020-10-01', '2021-10-01', '2022-10-01']
PREFIX, TIER, SPLIT, LATER_FRESH = 'PF', 'F', 'F', False   # overridden by configure() for other tiers (F2); defaults = original F build
FROZEN_SHA = '6314e252ae2c287ef70aef82589996ee9df7aad7fb8749cbbbf4df5be183df4f'
SHARD = B.SHARD
CODE_VERSION = 'fresh-1'


def configure(start: str, end: str, out_dir: str, tier: str, split: str) -> None:
    """Re-target the build (used for F2). Ledger windows start Oct 1 of each year; the first window is nominal (partial).
    Later-fresh context: Delaware rows dated >= 2019-10-01 in the F tier (fresh/) also count as 'existing' for F-new."""
    global FRESH, START, END, WINDOW_STARTS, PREFIX, TIER, SPLIT, CODE_VERSION, LATER_FRESH
    from pathlib import Path
    FRESH, START, END, TIER, SPLIT = Path(out_dir), start, end, tier, split
    PREFIX, LATER_FRESH, CODE_VERSION = 'P' + tier, True, f'fresh-{tier.lower()}-1'
    y0 = int(start[:4]) - (0 if start[5:] >= '10-01' else 1)
    WINDOW_STARTS = [f'{y}-10-01' for y in range(y0, int(end[:4]) + 1) if f'{y}-10-01' < end]


def map_sha() -> str:
    sha = hashlib.sha256((B.HERE / 'label_map.yaml').read_bytes()).hexdigest()
    assert sha == FROZEN_SHA, sha
    return sha


def download() -> dict:
    s = D.SRC['A']
    out = FRESH / 'raw' / s['name']
    out.mkdir(parents=True, exist_ok=True)
    where = f"trans_dt >= '{START}T00:00:00' AND trans_dt < '{END}T00:00:00'"
    api_count = int(json.loads(D.get(s['base'] + '?' + urllib.parse.urlencode({'$select': 'count(*)', '$where': where})))[0]['count'])
    pages, total_bytes, rows = [], 0, 0
    for n, off in enumerate(range(0, api_count, s['page'])):
        q = {'$where': where, '$order': 'trans_dt, :id', '$limit': s['page'], '$offset': off}
        body = D.get(s['base'] + '?' + urllib.parse.urlencode(q))
        k = len(json.loads(body))
        if not k:
            break
        D._save(out, n, body, pages)
        total_bytes += len(body); rows += k
        assert total_bytes <= D.BYTE_CAP
    man = dict(source='A', name=s['name'], url=s['base'], window=[START, END], user_agent=D.UA, api_count=api_count, rows_downloaded=rows,
               bytes=total_bytes, pages=pages, retrieved=time.strftime('%Y-%m-%d %H:%M'))
    (out / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    print('download api_count', api_count, 'rows', rows, 'bytes', total_bytes, flush=True)
    return man


def window_of(date: str) -> int:
    return sum(date >= s for s in WINDOW_STARTS) - 1


def existing_context() -> tuple[set[str], set[str], set[str]]:
    """payee groups of existing A (2023-10+) and DC parsed rows (incl. rows later dropped as small units), and A-train mk2 keys."""
    groups_a, groups_b, atrain = set(), set(), set()
    for src, name in B.FILES.items():
        with (B.DATA / 'parsed' / f'{name}.jsonl').open(encoding='utf-8') as f:
            for line in f:
                d = json.loads(line)['raw_description']
                pg = B.payee_group(d)
                (groups_a if src == 'A' else groups_b).add(pg)
                if src == 'A' and B.split_of('A', pg) == 'train':
                    atrain.add(B.merchant_key_v2(d[:50]))
    if LATER_FRESH:   # F2: Delaware rows of the F tier (2019-10..2023-09) are also later than the target window
        with (B.DATA / 'fresh' / 'parsed' / 'delaware_state_cards.jsonl').open(encoding='utf-8') as f:
            for line in f:
                groups_a.add(B.payee_group(json.loads(line)['raw_description']))
    return groups_a, groups_b, atrain


def build() -> None:
    t0 = time.time()
    msha = map_sha()
    man = download()
    P.DATA = FRESH
    P.WINDOW = (START, (datetime.date.fromisoformat(END) - datetime.timedelta(days=1)).isoformat())
    (FRESH / 'parsed').mkdir(exist_ok=True)
    rep = P.parse_source('A')
    with (FRESH / 'parsed' / 'delaware_state_cards.jsonl').open(encoding='utf-8') as f:
        rows = [json.loads(l) for l in f]
    lm = B.LabelMap(B.HERE / 'label_map.yaml')
    assert lm.sha256 == FROZEN_SHA
    groups_a, groups_b, atrain = existing_context()
    ss = B.seen_sets(atrain)
    cache: dict[str, tuple] = {}
    for r in rows:
        d = r['raw_description']
        if d not in cache:
            cache[d] = (B.payee_group(d), B.merchant_key_v2(d[:50]))
        r['payee_group'], r['mk2'] = cache[d]
        cat = lm.category(d, r['payee_group'], r['src_label'])
        r['category'] = None if cat == 'U' else cat
        r['guide_mappable'] = cat != 'U'
        r['biz_class'] = 'operating_expense' if cat != 'U' else None
        r['seen_pm_syn'] = r['mk2'] in ss['pm']
        r['seen_pool'] = r['mk2'] in ss['pool']
        r['seen_atrain'] = r['mk2'] in ss['atrain']
        r['seen'] = r['seen_pm_syn'] or r['seen_pool'] or r['seen_atrain']
        r['f_new'] = r['payee_group'] not in groups_a and r['payee_group'] not in groups_b
    units = defaultdict(list)
    for r in rows:
        w = window_of(r['posted_date'])
        r['window'] = w
        units[(r['unit'], w)].append(r)
    ledgers, ledger_rows, dropped_rows, dropped_units, counter = [], [], 0, 0, 0
    for (unit, w) in sorted(units):
        rs = units[(unit, w)]
        if len(rs) < B.MIN_LEDGER:
            dropped_rows += len(rs); dropped_units += 1
            continue
        k = math.ceil(len(rs) / B.MAX_LEDGER)
        parts = defaultdict(list)
        for r in rs:
            parts[int(hashlib.sha256(B.feature_key(r['raw_description']).encode()).hexdigest(), 16) % k if k > 1 else 0].append(r)
        for sub in sorted(parts):
            lid = f'{PREFIX}{counter:05d}'
            counter += 1
            pr = parts[sub]
            ledgers.append(dict(ledger_id=lid, source='A', tier=TIER, unit=unit, window=w, window_start=WINDOW_STARTS[w], k=k, sub=sub,
                                rows=len(pr), f_new_rows=sum(r['f_new'] for r in pr), version='public-ledgers-fresh-1' if TIER == 'F' else f'public-ledgers-fresh-{TIER.lower()}-1'))
            for i, r in enumerate(pr):
                r['ledger_id'], r['account_id'], r['row_id'] = lid, f'{lid}-cc', f'{lid}:{i:06d}'
            ledger_rows.append(pr)
    print('ledgers', len(ledgers), 'dropped rows', dropped_rows, round(time.time() - t0), 's', flush=True)
    for d in ('rows', 'ledger_features'):
        (FRESH / d).mkdir(exist_ok=True)
        for old in (FRESH / d).glob('*.jsonl'):
            old.unlink()
    shard, in_shard, fr, ff, n_rows = 0, 0, None, None, 0
    for pr in ledger_rows:
        obs = [dict(ledger_id=r['ledger_id'], account_id=r['account_id'], account_type='credit_card', currency='USD',
                    posted_date=r['posted_date'], amount=r['amount'], raw_description=r['raw_description']) for r in pr]
        assert all(set(o) == B.OBSERVABLE for o in obs)
        feats = B.features(obs)
        if fr is None or in_shard >= SHARD:
            for fh in (fr, ff):
                if fh:
                    fh.close()
            fr = (FRESH / 'rows' / f'{shard:05d}.jsonl').open('w', encoding='utf-8', newline='\n')
            ff = (FRESH / 'ledger_features' / f'{shard:05d}.jsonl').open('w', encoding='utf-8', newline='\n')
            shard += 1; in_shard = 0
        for r, o, f in zip(pr, obs, feats):
            out = dict(o, row_id=r['row_id'], source='A', licence=r['licence'], src_row_hash=r['src_row_hash'], split=SPLIT, unit=r['unit'],
                       window=r['window'], category=r['category'], guide_mappable=r['guide_mappable'], biz_class=r['biz_class'],
                       src_label=r['src_label'], label_source=r['label_source'], payee_group=r['payee_group'], mk2=r['mk2'],
                       seen=r['seen'], seen_pm_syn=r['seen_pm_syn'], seen_pool=r['seen_pool'], seen_atrain=r['seen_atrain'],
                       m2_prior_sample=False, f_new=r['f_new'])
            fr.write(json.dumps(out, ensure_ascii=False, sort_keys=True) + '\n')
            ff.write(json.dumps(dict(f, ledger_id=r['ledger_id'], row_id=r['row_id']), sort_keys=True) + '\n')
        in_shard += len(pr); n_rows += len(pr)
    for fh in (fr, ff):
        if fh:
            fh.close()
    with (FRESH / 'ledgers.jsonl').open('w', encoding='utf-8', newline='\n') as f:
        for l in ledgers:
            f.write(json.dumps(l, sort_keys=True) + '\n')
    allrows = [r for pr in ledger_rows for r in pr]
    new = [r for r in allrows if r['f_new']]
    new_groups = {r['payee_group'] for r in new}
    assert not (new_groups & groups_a) and not (new_groups & groups_b), 'F-new group present in A/DC'
    assert map_sha() == msha
    receipt = dict(
        version=CODE_VERSION, built=time.strftime('%Y-%m-%d %H:%M'), feature_version=B.FEATURE_VERSION,
        label_map=dict(sha256=msha, version=lm.version, status=lm.status), windows=WINDOW_STARTS, max_ledger_rows=B.MAX_LEDGER,
        min_ledger_rows=B.MIN_LEDGER, rows_parsed=rep['kept'], parse_drops=rep['drops'], rows=n_rows,
        mappable_rows=sum(r['guide_mappable'] for r in allrows), ledgers=len(ledgers), dropped_small_unit_rows=dropped_rows,
        dropped_small_units=dropped_units, f_new_rows=len(new), f_new_mappable=sum(r['guide_mappable'] for r in new),
        f_new_payee_groups=len(new_groups), f_new_unseen_rows=sum(not r['seen'] for r in new),
        f_new_unseen_mappable=sum((not r['seen']) and r['guide_mappable'] for r in new),
        existing_context=dict(delaware_payee_groups=len(groups_a), dc_payee_groups=len(groups_b), atrain_mk2=len(atrain)),
        no_fnew_group_in_A_or_DC=True, category_rows_fnew=dict(Counter(r['category'] or 'U' for r in new)),
        inputs=dict(raw_manifest=hashlib.sha256((FRESH / 'raw' / 'delaware_state_cards' / 'manifest.json').read_bytes()).hexdigest(),
                    raw_pages={p['file']: p['sha256'] for p in man['pages']},
                    parsed=hashlib.sha256((FRESH / 'parsed' / 'delaware_state_cards.jsonl').read_bytes()).hexdigest(),
                    api_count=man['api_count'], retrieved=man['retrieved']),
        seen_note='seen identical to build.py: PM synthetic lookup U pools U A-train (mk2 of existing Delaware 2023-10+ train groups)',
        runtime_seconds=round(time.time() - t0))
    (FRESH / 'receipt.json').write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    print({k: v for k, v in receipt.items() if k not in ('inputs', 'category_rows_fnew')})


if __name__ == '__main__':
    if sys.argv[1:] == ['build']:
        build()
    elif sys.argv[1:2] == ['build'] and len(sys.argv) > 2:
        import argparse
        ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--start', required=True); ap.add_argument('--end', required=True)
        ap.add_argument('--out-dir', required=True); ap.add_argument('--tier-name', required=True); ap.add_argument('--split-label', required=True)
        a = ap.parse_args()
        configure(a.start, a.end, a.out_dir, a.tier_name, a.split_label)
        build()
    elif sys.argv[1:] == ['cascade']:
        from cascade_eval import cascade
        cascade()
    else:
        sys.exit('usage: python fresh.py build|cascade')
