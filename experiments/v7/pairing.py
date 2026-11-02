"""v7 matcher candidates (plan D9): bounded, truth-blind generation, then labels from truth columns.

Per anchor row at most 5 candidates (nearest lag first). Bands:
  cross     opposite sign, different own account, |delta| <= max($1, 0.5%), lag <= 10 d
  reversal  same account, opposite sign, equal absolute amount, lag <= 10 d
  refund    same account, outflow anchor, inflow in [0.19, 1.005] x |anchor|, lag <= 10 d
  payout_fee same account, inflow anchor P, outflow F with F/P in [1.7%, 3.2%], lag <= 3 d
  chargeback same account, inflow anchor P, outflow C with C/P in [5%, 100%], lag <= 10 d
"""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date
from decimal import Decimal

PAIR_TYPES = ('card_payment', 'transfer', 'loc_draw', 'loc_repay', 'refund', 'reversal', 'payout_fee', 'chargeback')
MAX_PER_ROW = 5
SOFT_TYPES = frozenset({'refund', 'payout_fee', 'chargeback'})
SOFT_CAP = 3                   # same-account loose bands: at most 2 of the 5 slots per anchor row


def candidates(rows: list[dict]) -> tuple[list[dict], dict]:
    """rows: one ledger's exported rows (any order). Returns (pair records, {pair_type: [groups, reached]})."""
    order = sorted(range(len(rows)), key=lambda i: (rows[i]['posted_date'], rows[i]['row_id']))
    rows = [rows[i] for i in order]
    n = len(rows)
    amt = [float(r['amount']) for r in rows]
    day = [date.fromisoformat(r['posted_date']).toordinal() for r in rows]
    acct = [r['account_id'] for r in rows]
    srt = {1: sorted((abs(a), i) for i, a in enumerate(amt) if a > 0), -1: sorted((abs(a), i) for i, a in enumerate(amt) if a < 0)}
    keys = {s: [k for k, _ in v] for s, v in srt.items()}
    by: dict[tuple, tuple[list, list]] = defaultdict(lambda: ([], []))
    for i in range(n):
        if amt[i]:
            d, ix = by[(acct[i], 1 if amt[i] > 0 else -1)]
            d.append(day[i])
            ix.append(i)
    cand: list[dict] = [dict() for _ in range(n)]

    def add(i, j, lag, tie, t):
        e = cand[i].get(j)
        if e is None:
            cand[i][j] = [lag, tie, {t}]
        else:
            e[1] = min(e[1], tie)
            e[2].add(t)

    for i in range(n):
        a = amt[i]
        if not a:
            continue
        s = 1 if a > 0 else -1
        tol = max(1.0, .005 * abs(a)) + 1e-6
        lo, hi = bisect_left(keys[-s], abs(a) - tol), bisect_right(keys[-s], abs(a) + tol)
        for _, j in srt[-s][lo:hi]:
            lag = abs(day[i] - day[j])
            if lag > 10:
                continue
            if acct[i] != acct[j]:
                add(i, j, lag, abs(abs(a) - abs(amt[j])), 'cross')
            elif abs(abs(a) - abs(amt[j])) <= .005:
                add(i, j, lag, 0.0, 'reversal')
        days, idx = by[(acct[i], -s)] if (acct[i], -s) in by else ([], [])
        lo, hi = bisect_left(days, day[i] - 10), bisect_right(days, day[i] + 10)
        for j in idx[lo:hi]:
            lag = abs(day[i] - day[j])
            if s < 0:
                ratio = amt[j] / abs(a)
                if .19 <= ratio <= 1.005:
                    add(i, j, lag, abs(1 - ratio), 'refund')
            else:
                ratio = abs(amt[j]) / a
                if lag <= 3 and .017 <= ratio <= .032:
                    add(i, j, lag, abs(math.log(ratio / .025)), 'payout_fee')
                if .05 <= ratio <= 1.0:
                    add(i, j, lag, 1 - ratio, 'chargeback')
    chosen: dict[tuple, set] = {}
    for i in range(n):
        top, spill = [], defaultdict(int)
        for kv in sorted(cand[i].items(), key=lambda kv: (kv[1][0], kv[1][1], kv[0])):
            soft = kv[1][2] <= SOFT_TYPES                 # candidates produced only by the loose same-account bands
            if soft and spill['soft'] >= SOFT_CAP:
                continue
            spill['soft'] += soft
            top.append(kv)
            if len(top) == MAX_PER_ROW:
                break
        for j, (lag, tie, types) in top:
            k = (min(i, j), max(i, j))
            chosen.setdefault(k, set()).update(types)
    pairs = []
    for (i, j) in sorted(chosen):
        a, b = rows[i], rows[j]
        gi, gj = a['pair_group_id'], b['pair_group_id']
        label = bool(gi and gi == gj)
        decoy = bool(a['decoy_of'] or b['decoy_of'])
        pairs.append(dict(left=a['row_id'], right=b['row_id'], ledger_id=a['ledger_id'], label=label,
                          pair_type=a['pair_type'] if label else None, candidate_types=sorted(chosen[(i, j)]),
                          lag_days=day[j] - day[i], same_account=acct[i] == acct[j],
                          delta=str(Decimal(a['amount']) + Decimal(b['amount'])), decoy=decoy, hard_decoy=decoy and not label,
                          split=a['split']))
    reached = {(p['left'], p['right']) for p in pairs}
    recall: dict[str, list[int]] = {t: [0, 0] for t in PAIR_TYPES}
    groups = defaultdict(list)
    for r in rows:
        if r['pair_group_id']:
            groups[r['pair_group_id']].append(r)
    ia = {r['row_id']: k for k, r in enumerate(rows)}
    for g in groups.values():
        if len(g) == 2 and g[0]['pair_type'] in recall:
            t = g[0]['pair_type']
            recall[t][0] += 1
            l, r_ = sorted((ia[g[0]['row_id']], ia[g[1]['row_id']]))
            if (rows[l]['row_id'], rows[r_]['row_id']) in reached:
                recall[t][1] += 1
    return pairs, recall
