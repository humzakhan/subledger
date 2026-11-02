"""Observable-only whole-window ledger features, preserving input order.

No private inputs are discovered or loaded. Callers must project to OBSERVABLE.
Counterpart counts are candidates, never asserted matches.
"""
from __future__ import annotations

import math
import re
import statistics
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping

try:
    from .real_targets import payee_key
except ImportError:
    from real_targets import payee_key

VERSION = 'v7-features-2'
OBSERVABLE = frozenset(('ledger_id', 'account_id', 'account_type', 'currency',
                        'posted_date', 'amount', 'raw_description'))
CLUSTERS = {
    'processor': r'\b(STRIPE|SQUARE|MONERIS|SHOPIFY|PAYOUT)\b',
    'government': r'\b(CRA|REVENU|GST|HST|QST|CNESST|WSIB)\b',
    'payroll_provider': r'\b(ADP|WAGEPOINT|PAYWORKS|CERIDIAN|PAYROLL)\b',
    'etransfer': r'E[ -]?TRANSFER|INTERAC|VIREMENT',
    'cheque': r'\b(CHQ|CHEQUE|CHECK)\b',
}


# Channel/rail prefixes carry no payee identity; stripped before the shared payee_key() normalizer so that
# one vendor (or one e-transfer counterparty) forms one stream on synthetic and real rows alike.
_PREFIX = re.compile(
    r'^(?:(?:POS|DEBIT|INTERAC|DEBIT MEMO)\s+PURCHASE|ACHAT(?:\s+DEBIT|\s+INTERAC)?|PURCHASE|PREAUTH\s+DEBIT|PRE-AUTH\s+DEBIT|'
    r'BILL\s+PMT|PRELEVEMENT|PAIEMENT\s+FACTURE|REFUND|RETURN|REMBOURSEMENT|SEND\s+E-?TFR|ENVOI\s+VIR\s+INTERAC|'
    r'(?:INTERAC\s+)?E-?TRANSFER(?:\s+(?:SENT|RECEIVED|FROM|TO|AUTODEPOSIT))?|E-?TFR\s+AUTODEP|AUTODEPOSIT|DEP\s+AUTO\s+INTERAC|'
    r'DEPOT\s+AUTO(?:MATIQUE)?(?:\s+VIR\s+INTERAC)?|VIREMENT\s+INTERAC(?:\s+(?:RECU|ENVOYE))?|VIR\s+INTERAC(?:\s+(?:DE|A))?|'
    r'TRANSFER\s+(?:TO|FROM)|VIREMENT\s+(?:A|DE)|PAYROLL\s+PAYMENT|PAIE)\b\s*')
_RAIL = re.compile(r'^(?:SQ|TST|PAYPAL|GOOGLE|APPLE|AMZN|UBER|DD|SP|PF)\s?\*\s*')


def feature_key(desc: str) -> str:
    s = desc.upper().strip()
    for _ in range(2):
        s = _PREFIX.sub('', s, count=1)
        s = _RAIL.sub('', s, count=1)
    return payee_key(s) or payee_key(desc)


def _cv(values: list[float]) -> float:
    mean = statistics.fmean(values) if values else 0.0
    return statistics.pstdev(values) / mean if mean > 0 else 0.0


def features(rows: Iterable[Mapping[str, str]]) -> list[dict]:
    """Reject extra keys, including truth; compute context within each ledger.

    Months present counts observed calendar months only. Gaps use unique posting
    dates so same-day repeated postings do not manufacture zero-day cadence.
    Amount comparisons use Decimal; exported model statistics use floats.
    """
    data = []
    for row in rows:
        if set(row) != OBSERVABLE:
            raise ValueError('features requires exactly the seven observable columns')
        r = dict(row)
        if not isinstance(r['amount'], str):
            raise ValueError('amount must be a Decimal string')
        amount = Decimal(r['amount'])
        if not amount.is_finite():
            raise ValueError('amount must be finite')
        data.append((r, date.fromisoformat(r['posted_date']), amount))
    ledgers = defaultdict(list)
    for i, (r, _, _) in enumerate(data):
        ledgers[r['ledger_id']].append(i)
    output = [{} for _ in data]
    for indices in ledgers.values():
        groups = defaultdict(list)
        scale = statistics.median(float(abs(data[i][2])) for i in indices)
        cluster_mix = {k: sum(bool(re.search(pattern, data[i][0]['raw_description'], re.I))
                          for i in indices) / len(indices)
                   for k, pattern in CLUSTERS.items()}
        for i in indices:
            groups[feature_key(data[i][0]['raw_description'])].append(i)
        stats = {}
        for key, members in groups.items():
            ds = sorted({data[i][1] for i in members})
            gaps = [(b-a).days for a, b in zip(ds, ds[1:])]
            amounts = [float(abs(data[i][2])) for i in members]
            angles = [2*math.pi*(data[i][1].day-1)/31 for i in members]
            spread = 1-math.hypot(statistics.fmean(map(math.cos, angles)),
                                  statistics.fmean(map(math.sin, angles)))
            stats[key] = dict(payee_group=key, count=len(members),
                months_present=len({data[i][1].strftime('%Y-%m') for i in members}),
                gap_median=statistics.median(gaps) if gaps else 0,
                gap_cv=_cv(gaps), day_of_month_circular_spread=spread,
                amount_cv=_cv(amounts), amount_fixedness=1/(1+_cv(amounts)))
        keyed = {1: [], -1: []}
        for j in indices:
            sg = int(data[j][2] > 0) - int(data[j][2] < 0)
            if sg:
                keyed[sg].append((float(abs(data[j][2])), j))
        for v in keyed.values():
            v.sort()
        keys = {sg: [k for k, _ in v] for sg, v in keyed.items()}
        for i in indices:
            r, day, amount = data[i]
            lags = []
            sg = int(amount > 0) - int(amount < 0)
            if sg:
                tol = max(1.0, float(abs(amount)) * .005) + 1e-6
                lo = bisect_left(keys[-sg], float(abs(amount)) - tol)
                hi = bisect_right(keys[-sg], float(abs(amount)) + tol)
                for _, j in keyed[-sg][lo:hi]:
                    other, other_day, other_amount = data[j]
                    if (other['account_id'] != r['account_id'] and other['currency'] == r['currency'] and
                        abs((day-other_day).days) <= 10 and
                        abs(abs(amount)-abs(other_amount)) <= max(Decimal('1'), abs(amount)*Decimal('.005'))):
                        lags.append(abs((day-other_day).days))
            output[i] = dict(stats[feature_key(r['raw_description'])],
                amount_roundness=int(amount % Decimal('10') == 0), amount_log=math.log10(float(abs(amount))+1),
                amount_relative_size=float(abs(amount))/scale if scale else 0,
                sign=int(amount > 0)-int(amount < 0), account_type=r['account_type'],
                counterpart_count=len(lags), counterpart_min_lag=min(lags) if lags else None,
                **{'profile_'+k: v for k, v in cluster_mix.items()})
    return output
