"""Matcher v3: observable features and identity/link/label publication guards.

Opaque row/account identifiers are retained for joins and equality, never learned
as categorical identities. Features contain no labels, link IDs or sample IDs.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from difflib import SequenceMatcher
from functools import lru_cache
import json
import re
import unicodedata

VERSION = 'matcher-pairs-6'


def norm(text: str) -> str:
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', text).casefold()))


def reference(row: dict) -> tuple[str, str]:
    return row['source'], row['row_id']


def pair_key(left: dict, right: dict) -> tuple:
    return tuple(sorted((reference(left), reference(right))))


def direction(amount: str) -> str:
    value = Decimal(amount)
    if not value.is_finite():
        raise ValueError('non-finite matcher amount')
    return 'debit' if value < 0 else 'credit' if value > 0 else 'zero'


@lru_cache(maxsize=64)
def bank_holidays(year: int) -> frozenset[date]:
    from realism_gates import _observed_holidays
    return frozenset(_observed_holidays(year))


def business_days(a: str, b: str) -> int:
    left, right = date.fromisoformat(a), date.fromisoformat(b)
    sign = 1 if left <= right else -1
    start, end = (left, right) if sign == 1 else (right, left)
    weeks, remainder = divmod((end - start).days, 7)
    weekdays = weeks * 5 + sum((start + timedelta(days=i)).weekday() < 5 for i in range(1, remainder + 1))
    holidays = sum(start < day <= end and day.weekday() < 5
                   for year in range(start.year, end.year + 1) for day in bank_holidays(year))
    return sign * (weekdays - holidays)


def merchant_words(text: str) -> tuple[str, ...]:
    """A visible billing-name key, with processor/refund boilerplate removed."""
    text = unicodedata.normalize('NFKC', text).upper()
    text = re.sub(r'^(?:SQ\s*\*|TST\*|PAYPAL\s*\*|AMZN\s+MKTP\s+CA\*|IC\*)\s*', '', text)
    text = re.sub(r'^(?:REFUND|RETOUR|CREDIT|REMBOURSEMENT)\s+', '', text)
    # Store/terminal fields are not merchant identities. A numbered company is.
    text = re.sub(r'(?:\s+#?\d+|#\d+)(?:\s|$).*$', '', text) if 'QUEBEC INC' not in text else text
    words = norm(text).split()
    return tuple(words[:2])


def features(pair: dict) -> dict:
    a, b = pair['left'], pair['right']
    x, y = Decimal(a['amount']), Decimal(b['amount'])
    da = a.get('posting_date') or a.get('transaction_date')
    db = b.get('posting_date') or b.get('transaction_date')
    lag = business_days(da, db) if da and db else 999
    ad, bd = norm(a['descriptor']), norm(b['descriptor'])
    aa, bb = set(ad.split()), set(bd.split())
    accounts_known = a.get('account') is not None and b.get('account') is not None
    ma, mb = merchant_words(a['descriptor']), merchant_words(b['descriptor'])
    merchant_match = bool(ma and mb and (ma == mb or (ma[0] == mb[0] and (len(ma) == 1 or len(mb) == 1))))
    refund_size = x < 0 < y and y <= -x
    refund_lag = bool(da and db and 0 <= (date.fromisoformat(db) - date.fromisoformat(da)).days <= 90)
    return {'absolute_amount_difference': float(abs(abs(x) - abs(y))),
            'absolute_amount_ratio': float(min(abs(x), abs(y)) / max(abs(x), abs(y))) if x or y else 1.,
            'currency_pair': str(a.get('currency')) + '|' + str(b.get('currency')),
            'source_pair': a['source'] + '|' + b['source'],
            'signed_amount_difference': float(abs(x - y)), 'amount_sum': float(abs(x + y)),
            'business_day_lag': lag, 'absolute_business_day_lag': abs(lag),
            'calendar_day_lag': (date.fromisoformat(db) - date.fromisoformat(da)).days if da and db else 999,
            'dates_known': bool(da and db),
            'descriptor_similarity': SequenceMatcher(None, ad, bd).ratio(),
            'descriptor_jaccard': len(aa & bb) / max(1, len(aa | bb)),
            'billing_merchant_match': merchant_match,
            'billing_merchant_similarity': SequenceMatcher(None, ' '.join(ma), ' '.join(mb)).ratio(),
            'refund_not_exceed_original': refund_size,
            'refund_lag_plausible': refund_lag,
            'refund_merchant_size_lag': merchant_match and refund_size and refund_lag,
            'refund_merchant_same_account': merchant_match and accounts_known and a['account'] == b['account'],
            'account_type_pair': a['account_type'] + '|' + b['account_type'],
            'accounts_known': accounts_known,
            'same_account': accounts_known and a['account'] == b['account'],
            'direction_pair': direction(a['amount']) + '|' + direction(b['amount']),
            'opposite_direction': x * y < 0,
            'currency_known': a.get('currency') is not None and b.get('currency') is not None,
            'same_currency': a.get('currency') == b.get('currency')}


def signature(left: dict, right: dict) -> tuple:
    return tuple(sorted(features({'left': left, 'right': right}).items()))


class PairGuard:
    """Fail closed on contradictions; deduplicate identical unordered row pairs."""
    def __init__(self) -> None:
        self.linked: set[tuple] = set()
        self.labels: dict[tuple, str] = {}
        self.feature_labels: dict[tuple, str] = {}
        self.rows: dict[tuple, str] = {}
        self.duplicates = 0

    def add_link(self, left: dict, right: dict) -> None:
        self.linked.add(pair_key(left, right))

    def accept(self, left: dict, right: dict, label: str) -> bool:
        if label not in {'positive', 'negative'}:
            raise ValueError('unknown matcher label')
        key = pair_key(left, right)
        if key[0] == key[1]:
            raise ValueError('matcher self pair')
        if len(self.labels) >= 300_000:
            raise ValueError('matcher pair bound')
        for row in (left, right):
            for field in ('row_id', 'source', 'account_type', 'descriptor', 'amount', 'direction'):
                if not isinstance(row.get(field), str):
                    raise ValueError('matcher row boundary missing ' + field)
            if row['direction'] != direction(row['amount']):
                raise ValueError('matcher direction contradicts signed amount')
            encoded = json.dumps(row, sort_keys=True, ensure_ascii=False)
            old = self.rows.setdefault(reference(row), encoded)
            if old != encoded:
                raise ValueError('row identity reused with different evidence')
        if label == 'negative' and key in self.linked:
            raise ValueError('negative includes a linked counterpart')
        if label == 'positive' and key not in self.linked:
            raise ValueError('positive has no registered link')
        old = self.labels.get(key)
        if old is not None:
            if old != label:
                raise ValueError('one row pair has contradictory labels')
            self.duplicates += 1
            return False
        feature_key = signature(left, right)
        old_feature_label = self.feature_labels.get(feature_key)
        if old_feature_label is not None and old_feature_label != label:
            raise ValueError('observable model features cannot distinguish pair labels')
        self.labels[key] = label
        self.feature_labels[feature_key] = label
        return True
