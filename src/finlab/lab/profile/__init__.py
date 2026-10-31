"""Bounded, aggregate-only transaction profiles (contract v1)."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
import json
import math
from pathlib import Path
import re
from typing import Any

from finlab.lab.paths import check_path
from finlab.lab.review import CATEGORIES, merchant_key

K = 5
MAX_ROWS = 100_000
MAX_BYTES = 64 * 1024 * 1024
CODES = frozenset(('AB BC MB NB NL NS NT NU ON PE QC SK YT AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY AS GU MP PR VI').split())
PREFIXES = ('SQ *', 'TST*', 'PAYPAL *', 'AMZN', 'SP *', 'UBER', 'DOORDASH', 'STRIPE')
ACCOUNTS = frozenset(('card', 'credit-card', 'checking', 'chequing', 'savings', 'credit', 'credit_card', 'debit', 'investment', 'loan', 'unknown'))


@dataclass(frozen=True)
class Row:
    description: str
    amount: Decimal
    day: date
    account: str
    category: str
    merchant: str


def read_rows(path: Path) -> list[Row]:
    """Fail closed with content-free errors; bound bytes, rows and field sizes."""
    rows = []
    total = 0
    with check_path(path).open('rb') as stream:
        while line := stream.readline(65_537):
            total += len(line)
            if len(line) > 65_536 or total > MAX_BYTES or len(rows) >= MAX_ROWS:
                raise ValueError('input_limit')
            try:
                value = json.loads(line)
                desc = value['raw_description']
                raw_amount = value['amount']
                if not isinstance(desc, str) or not 1 <= len(desc) <= 512:
                    raise ValueError
                if not isinstance(raw_amount, str) or len(raw_amount) > 40:
                    raise ValueError
                amount = Decimal(raw_amount)
                if not amount.is_finite() or amount.as_tuple().exponent < -12 or amount.as_tuple().exponent > 15 or abs(amount) > Decimal('1e15'):
                    raise ValueError
                day = date.fromisoformat(value['txn_date'])
                account = value.get('account_type', 'unknown')
                category = value.get('gold', value.get('category', 'Unknown'))
                key = value.get('merchant_key') or merchant_key(desc)
                if not isinstance(key, str) or not 1 <= len(key) <= 512:
                    raise ValueError
                if value.get('split', 'work') != 'work':
                    raise ValueError
                rows.append(Row(desc, amount, day,
                                account if account in ACCOUNTS else 'unknown',
                                category if category in CATEGORIES else 'Unknown', key))
            except (ValueError, TypeError, KeyError, InvalidOperation, AttributeError):
                raise ValueError('invalid_input_row') from None
    if len(rows) < 2 * K:
        raise ValueError('insufficient_rows')
    return rows


def histogram(counts: Counter[str]) -> dict[str, int]:
    # No suppression total: avoid revealing a lone omitted bucket by subtraction.
    return {key: count for key, count in sorted(counts.items()) if count >= K}


def rate(hits: int, total: int) -> float | None:
    # Also suppress the complement, preventing recovery of rare negatives.
    return round(hits / total, 6) if hits >= K and total - hits >= K else None


def quantiles(values: list[Decimal]) -> dict[str, str]:
    values = sorted(values)
    if len(values) < 2 * K:
        return {}
    result = {}
    with localcontext() as ctx:
        ctx.prec = 60
        for label, fraction in [('q10', Decimal('.1')), ('q25', Decimal('.25')),
                                ('q50', Decimal('.5')), ('q75', Decimal('.75')),
                                ('q90', Decimal('.9'))]:
            index = int((len(values) - 1) * fraction)
            # Require five observations on each side of an exported quantile.
            if index + 1 < K or len(values) - index < K:
                continue
            v = values[index]
            rounded = v.quantize(Decimal(1).scaleb(v.adjusted() - 1)) if v else Decimal(0)
            result[label] = str(rounded)
    return result


def account_kind(account: str) -> str:
    """Canonical aggregate families, without account identities."""
    if account in ('card', 'credit', 'credit_card', 'credit-card'):
        return 'card'
    if account in ('checking', 'chequing', 'debit'):
        return 'chequing'
    return account if account == 'savings' else 'unknown'


def descriptor_profiles(rows: list[Row]) -> dict[str, Any]:
    """Bounded histograms with k suppression; width and share suppress complements."""
    groups: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        groups[account_kind(row.account)].append(row.description)
    result = {}
    for account in ('card', 'chequing', 'savings', 'unknown'):
        descriptions = groups[account]
        lengths = Counter(len(d) for d in descriptions)
        maximum = max(lengths, default=0)
        share = rate(lengths[maximum], len(descriptions))
        result[account] = {
            'length': histogram(Counter(str(min(len(d), 80)) for d in descriptions)),
            'tokens': histogram(Counter(str(min(len(d.split()), 32)) for d in descriptions)),
            'column_width': maximum if share is not None and maximum <= 80 else None,
            'truncation_share': share if maximum <= 80 else None,
        }
    return result


def build(rows: list[Row], *, private: bool = False) -> dict[str, Any]:
    n = len(rows)
    lengths: Counter[str] = Counter()
    tokens: Counter[str] = Counter()
    shapes: Counter[str] = Counter()
    categories: Counter[str] = Counter()
    directions: Counter[str] = Counter()
    months: Counter[str] = Counter()
    amounts: dict[str, list[Decimal]] = defaultdict(list)
    merchants: dict[str, list[Row]] = defaultdict(list)
    accounts: dict[str, list[int]] = defaultdict(list)
    prefixes = Counter({p: 0 for p in PREFIXES})
    province = accent = digits = upper = letters = token_total = 0
    for row in rows:
        desc = row.description
        ts = desc.split()
        lengths[str(len(desc))] += 1
        tokens[str(len(ts))] += 1
        # Whitespace token ngrams, document frequency, 1..3. Punctuation is
        # retained only from an ASCII allowlist; no Unicode identity survives.
        shaped = [''.join('A' if c.isalpha() else '9' if c.isdigit()
                          else c if c in '*-./:#&()_+,' else '?' for c in t) for t in ts]
        for size in (1, 2, 3):
            shapes.update(set(' '.join(shaped[i:i + size])
                              for i in range(len(shaped) - size + 1)))
        letters += sum(c.isalpha() for c in desc)
        upper += sum(c.isupper() for c in desc)
        digits += sum(any(c.isdigit() for c in t) for t in ts)
        token_total += len(ts)
        province += int(bool(ts) and ts[-1].upper() in CODES)
        accent += int(any(c in 'àâçéèêëîïôùûüÿœÀÂÇÉÈÊËÎÏÔÙÛÜŸŒ' for c in desc))
        for prefix in PREFIXES:
            prefixes[prefix] += int(desc.upper().startswith(prefix))
        categories[row.category] += 1
        amounts[row.category].append(abs(row.amount))
        directions['negative' if row.amount < 0 else 'positive' if row.amount > 0 else 'zero'] += 1
        months[f'{row.account}/{row.day:%Y-%m}'] += 1
        merchants[row.merchant].append(row)
        accounts[row.account].append(len(desc))
    repeat = Counter()
    recurring = 0
    comparisons = 0
    for group in merchants.values():
        count = len(group)
        repeat['1' if count == 1 else '2-4' if count < 5 else '5-9' if count < 10 else '10+'] += 1
        ordered = sorted(group, key=lambda r: r.day)
        recurring_indices = set()
        for i, row in enumerate(ordered):
            for j in range(i - 1, -1, -1):
                comparisons += 1
                if comparisons > 2_000_000:
                    raise ValueError('recurrence_pair_limit')
                other = ordered[j]
                delta = (row.day - other.day).days
                if delta > 35:
                    break
                if delta >= 25 and row.account == other.account and row.amount * other.amount > 0 and abs(row.amount - other.amount) <= max(Decimal('1'), abs(other.amount) * Decimal('.05')):
                    recurring_indices.update((i, j))
        recurring += len(recurring_indices)
    ranked = sorted((len(g) for g in merchants.values()), reverse=True)
    truncation = {}
    for account, ls in accounts.items():
        frequencies = Counter(ls)
        modal = max(frequencies, key=lambda x: (frequencies[x], x))
        truncation[account] = rate(frequencies[modal], len(ls)) if modal == max(ls) else None
    return {'contract': 'finlab.profile.v1', 'private': private, 'k': K,
            'account_descriptors': descriptor_profiles(rows),
            'histograms': {'length': histogram(lengths), 'tokens': histogram(tokens),
                           'shape_ngrams': histogram(shapes), 'category': histogram(categories),
                           'direction': histogram(directions), 'month_account': histogram(months),
                           'merchant_repeat': histogram(repeat)},
            'rates': {'uppercase': rate(upper, letters) if sum(any(c.isupper() for c in r.description) for r in rows) >= K and sum(any(c.islower() for c in r.description) for r in rows) >= K else None,
                      'digit_token': rate(digits, token_total) if sum(any(c.isdigit() for c in r.description) for r in rows) >= K and sum(not any(c.isdigit() for c in r.description) for r in rows) >= K else None,
                      'province_suffix': rate(province, n), 'french_accent': rate(accent, n),
                      'recurrence': rate(recurring, n),
                      'singleton_merchants': rate(repeat['1'], len(merchants)),
                      **{f'processor/{p}': rate(c, n) for p, c in prefixes.items()},
                      **{f'top_{k}_rows': rate(sum(ranked[:k]), n) for k in (1, 5, 10, 20) if len(ranked) >= k},
                      **{f'truncation/{a}': v for a, v in truncation.items()}},
            'amount_quantiles': {c: quantiles(v) for c, v in amounts.items() if len(v) >= 2 * K}}


def compare(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    if a.get('contract') != 'finlab.profile.v1' or b.get('contract') != a['contract']:
        raise ValueError('profile_contract')
    distances = []
    for feature in sorted(set(a['histograms']) | set(b['histograms'])):
        x, y = a['histograms'].get(feature, {}), b['histograms'].get(feature, {})
        sx, sy = sum(x.values()), sum(y.values())
        if not sx or not sy:
            continue
        js = 0.0
        for key in set(x) | set(y):
            p, q = x.get(key, 0) / sx, y.get(key, 0) / sy
            m = (p + q) / 2
            js += sum(v * math.log2(v / m) / 2 for v in (p, q) if v)
        distances.append({'feature': feature, 'metric': 'JS_bits', 'distance': js})
    for key in sorted(set(a['rates']) & set(b['rates'])):
        x, y = a['rates'][key], b['rates'][key]
        if x is not None and y is not None:
            distances.append({'feature': key, 'metric': 'absolute_rate_delta', 'distance': abs(x - y)})
    for category in sorted(set(a['amount_quantiles']) & set(b['amount_quantiles'])):
        for q in sorted(set(a['amount_quantiles'][category]) & set(b['amount_quantiles'][category])):
            x, y = (Decimal(v['amount_quantiles'][category][q]) for v in (a, b))
            distances.append({'feature': f'amount/{category}/{q}', 'metric': 'relative_quantile_delta',
                              'distance': float(abs(x - y) / max(abs(x), abs(y), Decimal('.01')))})
    return {'features': distances, 'top_gaps': sorted(distances, key=lambda v: v['distance'], reverse=True)[:10]}
