"""v7 step 1: aggregate ledger targets from labelled real WORK-SPLIT TRAIN rows (never dev/holdout).

Usage: python real_targets.py [--real-dir DIR] [--out PATH]
Joins labelled-v2.jsonl (category) with pair-rows.jsonl (dates, amounts) by id, keeping split == 'train' only.
Output holds aggregates only (quantiles/rates); no descriptors, names or per-row amounts.
Sign convention in the source: negative = money out (card purchases, cheque debits); positive = credit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

VERSION = 'v7-targets-1'
PAIR_CATS = {'Credit card payment', 'Internal transfer'}
PAIR_WINDOW_DAYS = 10
MIN_PAYEE_ROWS = 3
QPTS = [i * 5 for i in range(21)]  # 0,5,...,100
DEF_DIR = Path('F:/projects/finance-models-data/private/lab/v5/realfull')
DEF_OUT = Path('F:/projects/finance-models-data/private/lab/v7/ledger-targets.json')

_STRIP = re.compile(r'[\d#*]+')
_NONWORD = re.compile(r'[^A-Z&\s]')
_SPACE = re.compile(r'\s+')


def payee_key(desc: str) -> str:
    """Simple descriptor normalizer: uppercase, drop digits/#/*, punctuation, collapse spaces, first 2 tokens."""
    s = _STRIP.sub(' ', desc.upper())
    s = _NONWORD.sub(' ', s)
    return ' '.join(_SPACE.sub(' ', s).strip().split(' ')[:2]).strip()


def quantiles(vals: list[float]) -> list[float] | None:
    if not vals:
        return None
    v = sorted(vals)
    out = []
    for p in QPTS:
        pos = (len(v) - 1) * p / 100
        lo, hi = math.floor(pos), math.ceil(pos)
        out.append(round(v[lo] + (v[hi] - v[lo]) * (pos - lo), 6))
    return out


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_train(real_dir: Path) -> list[dict]:
    lab = {}
    with (real_dir / 'labelled-v2.jsonl').open(encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                if r['split'] == 'train':
                    lab[r['id']] = r['gold']
    rows = []
    with (real_dir / 'pair-rows.jsonl').open(encoding='utf-8') as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r['split'] != 'train' or r['id'] not in lab:
                continue
            rows.append({'id': r['id'], 'account': r['account'], 'atype': r['account_type'],
                         'amt': Decimal(r['amount']), 'date': date.fromisoformat(r['date']),
                         'desc': r['raw_description'], 'gold': lab[r['id']]})
    return rows


def match_pairs(rows: list[dict]) -> list[int]:
    """Greedy nearest-date matching: equal |amount|, opposite sign, different account, within window. Returns lags."""
    by_amt = defaultdict(list)
    for r in rows:
        by_amt[abs(r['amt'])].append(r)
    used, lags, cands = set(), [], []
    for grp in by_amt.values():
        for a in grp:
            if a['amt'] <= 0:
                continue
            for b in grp:
                if b['amt'] < 0 and a['account'] != b['account']:
                    lag = abs((a['date'] - b['date']).days)
                    if lag <= PAIR_WINDOW_DAYS:
                        cands.append((lag, a['id'], b['id']))
    for lag, ia, ib in sorted(cands):
        if ia not in used and ib not in used:
            used.update((ia, ib))
            lags.append(lag)
    for r in rows:
        r['paired'] = r['id'] in used
    return lags


def circ_spread(days: list[int]) -> float:
    """1 - mean resultant length of day-of-month angles: 0 = same day, 1 = uniform."""
    ang = [2 * math.pi * (d - 1) / 31 for d in days]
    c, s = sum(map(math.cos, ang)) / len(ang), sum(map(math.sin, ang)) / len(ang)
    return 1 - math.hypot(c, s)


def cv(vals: list[float]) -> float | None:
    m = statistics.fmean(vals)
    return statistics.pstdev(vals) / m if m > 0 else None


def build(real_dir: Path) -> dict:
    rows = load_train(real_dir)
    n = len(rows)
    lags = match_pairs(rows)
    label_pair = [r['gold'] in PAIR_CATS for r in rows]
    in_pair = [lp or r['paired'] for lp, r in zip(label_pair, rows)]

    am = defaultdict(int)
    for r in rows:
        am[(r['account'], r['atype'], r['date'].strftime('%Y-%m'))] += 1
    per_type = defaultdict(list)
    for (_, t, _), c in am.items():
        per_type[t].append(c)
    rows_per_account_month = {}
    for t, v in sorted(per_type.items()):
        q = quantiles(v)
        rows_per_account_month[t] = {'n_account_months': len(v), 'p10': q[2], 'p50': q[10], 'p90': q[18]}

    card = [r for r in rows if r['atype'] == 'credit-card']
    refunds = [r for r in card if r['amt'] > 0 and r['gold'] != 'Credit card payment']

    groups = defaultdict(list)
    for r in rows:
        groups[payee_key(r['desc'])].append(r)
    gcv, acv, dom = [], [], []
    rec_rows = pay_rows = n_groups = n_rec = 0
    for k, g in groups.items():
        if not k or len(g) < MIN_PAYEE_ROWS:
            continue
        n_groups += 1
        pay_rows += len(g)
        ds = sorted(r['date'] for r in g)
        gaps = [(b - a).days for a, b in zip(ds, ds[1:])]
        x = cv(gaps)
        if x is not None:
            gcv.append(x)
        y = cv([float(abs(r['amt'])) for r in g])
        if y is not None:
            acv.append(y)
        dom.append(circ_spread([d.day for d in ds]))
        if len({d.strftime('%Y-%m') for d in ds}) >= 3 and 25 <= statistics.median(gaps) <= 35:
            n_rec += 1
            rec_rows += len(g)

    months = sorted({r['date'].strftime('%Y-%m') for r in rows})
    inputs = {f: sha256(real_dir / f) for f in ('labelled-v2.jsonl', 'pair-rows.jsonl')}
    return {
        'metadata': {'code_version': VERSION, 'split': 'train', 'row_count': n,
                     'n_accounts': len({r['account'] for r in rows}), 'n_months': len(months),
                     'month_range': [months[0], months[-1]], 'input_sha256': inputs, 'quantile_points_pct': QPTS},
        'fit': {
            'rows_per_account_month': rows_per_account_month,
            'own_account_pair_rate': {'any': round(sum(in_pair) / n, 6), 'label_only': round(sum(label_pair) / n, 6),
                                      'matched_only': round(sum(r['paired'] for r in rows) / n, 6),
                                      'n_matched_pairs': len(lags)},
            'pair_lag_days': {'n': len(lags), 'quantiles': quantiles([float(x) for x in lags])},
            'refund_rate': {'card_rows': len(card), 'refund_rows': len(refunds),
                            'rate': round(len(refunds) / len(card), 6) if card else None},
        },
        'heldout_check': {
            'min_payee_rows': MIN_PAYEE_ROWS, 'n_payee_groups': n_groups,
            'gap_cv': {'n': len(gcv), 'quantiles': quantiles(gcv)},
            'amount_cv': {'n': len(acv), 'quantiles': quantiles(acv)},
            'dom_circular_spread': {'n': len(dom), 'quantiles': quantiles(dom)},
            'share_rows_in_payees_ge3': round(pay_rows / n, 6),
            'share_rows_in_monthly_recurring': round(rec_rows / n, 6),
            'n_monthly_recurring_payees': n_rec,
        },
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--real-dir', type=Path, default=DEF_DIR)
    ap.add_argument('--out', type=Path, default=DEF_OUT)
    a = ap.parse_args()
    res = build(a.real_dir)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    m, f, h = res['metadata'], res['fit'], res['heldout_check']
    print(json.dumps({'rows': m['row_count'], 'accounts': m['n_accounts'], 'months': m['n_months'],
                      'rows_per_acct_month': f['rows_per_account_month'],
                      'pair_rate': f['own_account_pair_rate'], 'lag_n': f['pair_lag_days']['n'], 'refund': f['refund_rate'],
                      'groups': h['n_payee_groups'], 'share_ge3': h['share_rows_in_payees_ge3'],
                      'share_monthly': h['share_rows_in_monthly_recurring'], 'rec_payees': h['n_monthly_recurring_payees']}))
