"""Exact-amount transfer / card-payment matcher (rc1 D3, D-012): no fitting, parameters below. Order-independent.

Rows need id, account, amount (bank perspective, signed string), date (ISO). Candidate pair: different accounts, opposite
sign, equal absolute amount, calendar lag <= max_lag_days. Two declared variants (repeated amounts make lag ties ambiguous):
  tiebreak: greedy one-to-one by (lag, earlier date of the two legs, sorted id pair).
  abstain:  a leg with >= 2 candidates at its minimal lag is ambiguous and gets no suggestion (nor does its partner);
            the remaining candidates are assigned as in `tiebreak`.
`match_order_dependent` is the superseded S1-proof behaviour (ties by input order); kept only to label old numbers.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from decimal import Decimal

VARIANTS = ('tiebreak', 'abstain')
PARAMS = {'rule': 'exact-amount', 'different_accounts': True, 'opposite_sign': True, 'exact_amount': True, 'max_lag_days': 5,
          'variants': {'tiebreak': 'greedy one-to-one by (lag, earlier leg date, sorted id pair)',
                       'abstain': 'legs with >=2 candidates at equal minimal lag (and their partners) get no suggestion; rest as tiebreak'},
          'order_independent': True, 'version': 'matcher-rule-2'}


def _candidates(rows: list[dict], max_lag_days: int) -> list[tuple[int, date, str, str]]:
    prep = []
    for r in rows:
        a = Decimal(str(r['amount']))
        if a:
            prep.append((r['id'], r['account'], a, date.fromisoformat(r['date'])))
    prep.sort(key=lambda t: (t[3], t[0]))
    out = []
    for i, (ia, aa, xa, da) in enumerate(prep):
        for ib, ab, xb, db in prep[i + 1:]:
            lag = (db - da).days
            if lag > max_lag_days:
                break
            if aa != ab and xa * xb < 0 and abs(xa) == abs(xb):
                lo, hi = sorted((ia, ib))
                out.append((lag, da, lo, hi))  # prep is date-sorted, so da is the earlier leg date
    return out


def _greedy(cands: list[tuple[int, date, str, str]]) -> list[tuple[str, str]]:
    used, out = set(), []
    for _lag, _d, a, b in sorted(cands):
        if a in used or b in used:
            continue
        used.update((a, b))
        out.append((a, b))
    return sorted(out)


def match(rows: list[dict], variant: str = 'tiebreak', max_lag_days: int = PARAMS['max_lag_days']) -> list[tuple[str, str]]:
    if variant not in VARIANTS:
        raise ValueError('unknown_variant')
    cands = _candidates(rows, max_lag_days)
    if variant == 'abstain':
        best: dict[str, int] = {}
        for lag, _d, a, b in cands:
            for leg in (a, b):
                best[leg] = min(best.get(leg, lag), lag)
        at_min = Counter()
        for lag, _d, a, b in cands:
            for leg in (a, b):
                if lag == best[leg]:
                    at_min[leg] += 1
        amb = {leg for leg, n in at_min.items() if n >= 2}
        cands = [c for c in cands if c[2] not in amb and c[3] not in amb]
    return _greedy(cands)


def match_order_dependent(rows: list[dict], max_lag_days: int = 5) -> list[tuple[str, str]]:
    """Superseded: lag ties keep input order after a stable date sort."""
    prep = []
    for r in rows:
        a = Decimal(str(r['amount']))
        if a:
            prep.append((r['id'], r['account'], a, date.fromisoformat(r['date'])))
    prep.sort(key=lambda t: t[3])
    cands = []
    for i, (ia, aa, xa, da) in enumerate(prep):
        for ib, ab, xb, db in prep[i + 1:]:
            lag = (db - da).days
            if lag > max_lag_days:
                break
            if aa != ab and xa * xb < 0 and abs(xa) == abs(xb):
                cands.append((lag, ia, ib))
    cands.sort(key=lambda t: t[0])
    used, out = set(), []
    for lag, a, b in cands:
        if a in used or b in used:
            continue
        used.update((a, b))
        out.append(tuple(sorted((a, b))))
    return sorted(out)
