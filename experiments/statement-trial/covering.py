"""Pilot coverage at household/account levels, including the five strict pairs."""
from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Sequence

PERSONAS = ('student', 'salaried_family', 'freelancer', 'small_business', 'retiree', 'newcomer', 'cross_border')
HOUSEHOLD_AXES = {
    'persona': PERSONAS, 'language': ('EN', 'FR', 'bilingual'),
    'home_currency': ('CAD', 'USD'), 'account_mix': tuple(str(i) for i in range(6)),
    'history_bucket': ('6-12', '13-24', '25-36', '37-60'),
    'activity': ('quiet', 'ordinary', 'busy', 'very_busy'),
}
PRODUCTS = ('chequing', 'savings', 'credit_card', 'line_of_credit', 'heloc', 'business_chequing')
SYNTHETIC_FAMILIES = tuple(f'syn{i:02d}' for i in range(12))
REAL_FAMILIES = ('amex_cc', 'tangerine_cc', 'tangerine_chq')
ACCOUNT_AXES = {
    'product': PRODUCTS, 'layout_family': SYNTHETIC_FAMILIES + REAL_FAMILIES,
    'renderer': ('flow', 'ledger'), 'capture': ('none', 'scan', 'photo', 'fax', 'rotated'),
    'font': ('in-distribution', 'OOD'), 'csv_dialect': tuple(f'csv{i:02d}' for i in range(12)),
    'dialect_family': ('signed', 'columns', 'mixed'),
}
STRICT = (('language', 'product'), ('language', 'home_currency'), ('product', 'capture'),
          ('renderer', 'capture'), ('product', 'dialect_family'))
AXES = {**HOUSEHOLD_AXES, **ACCOUNT_AXES}


def coverage(households: Sequence[dict], accounts: Sequence[dict], axes: dict | None = None) -> dict:
    """Counts at native levels; cross-level pairs join each account to its owner."""
    axes = dict(sorted((axes or AXES).items()))
    h_axes = {k: v for k, v in axes.items() if k in HOUSEHOLD_AXES}
    a_axes = {k: v for k, v in axes.items() if k in ACCOUNT_AXES}
    owners = {h['hid']: h['assignment'] for h in households}
    hrows = list(owners.values())
    arows = [{k: a[k] for k in a_axes} for a in accounts]
    joined = [{**owners[a['household']], **a} for a in accounts]
    value_counts = {}
    invalid = []
    for key, values in axes.items():
        rows = hrows if key in h_axes else arows
        c = Counter(r[key] for r in rows)
        value_counts[key] = {v: c[v] for v in values}
        invalid.extend([key, v] for v in c if v not in values)
    under = [[a, v, count] for a, counts in value_counts.items() for v, count in counts.items() if count < 2]
    reports = {}
    strict_missing, other_missing = [], []
    for a, b in itertools.combinations(axes, 2):
        rows = hrows if a in h_axes and b in h_axes else arows if a in a_axes and b in a_axes else joined
        seen = {(r[a], r[b]) for r in rows}
        missing = [[a, x, b, y] for x in axes[a] for y in axes[b] if (x, y) not in seen]
        strict = (a, b) in STRICT or (b, a) in STRICT
        reports[f'{a}×{b}'] = {'expected': len(axes[a]) * len(axes[b]), 'missing': len(missing), 'strict': strict}
        (strict_missing if strict else other_missing).extend(missing)
    return {'passed': not under and not strict_missing and not invalid,
            'axis_counts': value_counts, 'underrepresented_values': under, 'invalid_values': invalid,
            'strict_pairs': [list(p) for p in STRICT], 'strict_missing': strict_missing,
            'other_uncovered_count': len(other_missing), 'other_uncovered_pairs': other_missing,
            'pairs': reports, 'levels': {'household': list(h_axes), 'account': list(a_axes)}}


def split_coverage(households: Sequence[dict], accounts: Sequence[dict], axes: dict) -> dict:
    """Small-split requirements concern diversity, not impossible full crosses.

    All six products, three dialect modes, both renderers, all capture modes,
    >=3 layout families and >=4 CSV dialects; household axes >=2 distinct values
    (bounded by their domain and sample size). Font intentionally follows OOD.
    """
    result = {}
    for split in ('train', 'val', 'test', 'ood_test'):
        hs = [h for h in households if h['split'] == split]
        ids = {h['hid'] for h in hs}
        aa = [a for a in accounts if a['household'] in ids]
        report = coverage(hs, aa, axes)
        requirements = {axis: min(2, len(values), len(hs)) for axis, values in axes.items() if axis in HOUSEHOLD_AXES}
        requirements.update(product=6, dialect_family=3, renderer=2, capture=5, layout_family=3, csv_dialect=4, font=1)
        observed = {axis: sum(n > 0 for n in counts.values()) for axis, counts in report['axis_counts'].items()}
        result[split] = {'axis_counts': report['axis_counts'], 'required_distinct': requirements,
                         'observed_distinct': observed, 'households': len(hs), 'accounts': len(aa),
                         'passed': all(observed[k] >= v for k, v in requirements.items())}
    return result
