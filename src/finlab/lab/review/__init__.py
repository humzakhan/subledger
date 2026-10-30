"""Local, explicit human review of work-only category queues."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import re
import tempfile
import unicodedata

from finlab.lab.paths import check_path

# Copied from experiments/real-extract/categorize.py (taxonomy-v0).
CATEGORIES = ['Income', 'Internal transfer', 'Credit card payment', 'Groceries',
              'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail',
              'Housing', 'Utilities & telecom', 'Subscriptions & software',
              'Entertainment', 'Travel', 'Health & pharmacy', 'Personal care',
              'Education', 'Insurance', 'Fees & interest', 'Government & taxes',
              'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other']
RANK = {'low': 0, 'med': 1, 'high': 2}
MAX_BYTES = 32 * 1024 * 1024


def merchant_key(value: str) -> str:
    # Same normalization as categorize.merchant_key; experiments is not a package.
    folded = ''.join(c for c in unicodedata.normalize('NFKD', value.casefold())
                     if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^\w]+', ' ', folded).split())


def records(data: bytes) -> list[list[bytes]]:
    """Split CSV into raw field tokens, retaining delimiters and record endings."""
    result: list[list[bytes]] = []
    fields: list[bytes] = []
    start = index = 0
    quoted = False
    while index < len(data):
        char = data[index]
        if char == 34:
            if quoted and index + 1 < len(data) and data[index + 1] == 34:
                index += 2
                continue
            quoted = not quoted
        if not quoted and char in (44, 10, 13):
            fields.append(data[start:index])
            if char == 44:
                fields.append(b',')
            else:
                end = index + 1
                if char == 13 and end < len(data) and data[end] == 10:
                    end += 1
                fields.append(data[index:end])
                result.append(fields)
                fields = []
                index = end - 1
            start = index + 1
        index += 1
    if quoted:
        raise ValueError('csv_quotes')
    if fields or start < len(data):
        fields.extend([data[start:], b''])
        result.append(fields)
    return result


def encoded(value: str) -> bytes:
    stream = io.StringIO(newline='')
    csv.writer(stream, lineterminator='\r\n').writerow([value])
    return stream.getvalue()[:-2].encode('utf-8')


class Queue:
    def __init__(self, path: Path):
        self.path = check_path(path)
        with self.path.open('rb') as stream:
            self.original = stream.read(MAX_BYTES + 1)
        if len(self.original) > MAX_BYTES:
            raise ValueError('queue_size')
        self.bom = b'\xef\xbb\xbf' if self.original.startswith(b'\xef\xbb\xbf') else b''
        self.raw = records(self.original[len(self.bom):])
        reader = csv.DictReader(io.StringIO(self.original.decode('utf-8-sig'), newline=''), strict=True)
        self.fields = list(reader.fieldnames or [])
        required = {'txn_id', 'account', 'split', 'merchant_clean', 'category', 'confidence',
                    'raw_description', 'amount', 'txn_date', 'corrected_category',
                    'corrected_merchant', 'reviewed', 'reviewer'}
        if not required.issubset(self.fields) or len(set(self.fields)) != len(self.fields):
            raise ValueError('queue_columns')
        self.rows = list(reader)
        if len(self.rows) > 100000 or len(self.raw) != len(self.rows) + 1:
            raise ValueError('queue_rows')
        seen: set[str] = set()
        for row in self.rows:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('queue_shape')
            if row['split'] != 'work':
                raise ValueError('queue_split')
            if row['txn_id'] in seen or not row['txn_id']:
                raise ValueError('queue_identity')
            seen.add(row['txn_id'])
            if (row['category'] not in [*CATEGORIES, ''] or row['confidence'] not in RANK
                    or row['reviewed'].strip().casefold() not in {'', 'yes', 'no'}
                    or row['corrected_category'] and row['corrected_category'] not in CATEGORIES):
                raise ValueError('queue_contract')
            if row['reviewed'].strip().casefold() == 'no' and (row['corrected_category'] or row['corrected_merchant']):
                raise ValueError('queue_conflict')
            merchant = row['corrected_merchant']
            if len(merchant) > 1 and merchant[0] == "'" and merchant[1] in '=+-@\t\r\n':
                merchant = merchant[1:]
            if len(merchant.strip()) > 120:
                raise ValueError('queue_merchant')
        if any(len(record) != 2 * len(self.fields) for record in self.raw):
            raise ValueError('queue_tokens')
        self.backup: Path | None = None
        self.skipped: set[str] = set()

    def groups(self) -> list[list[int]]:
        grouped: dict[str, list[int]] = {}
        for index, row in enumerate(self.rows):
            if row['reviewed'].strip().casefold() != 'yes':
                grouped.setdefault(merchant_key(row['merchant_clean']), []).append(index)
        return sorted(grouped.values(), key=lambda ids: (
            min(RANK[self.rows[i]['confidence']] for i in ids), -len(ids), ids[0]))

    def stats(self) -> dict[str, int]:
        total_groups = len({merchant_key(r['merchant_clean']) for r in self.rows})
        pending = len(self.groups())
        return {'reviewed': sum(r['reviewed'].strip().casefold() == 'yes' for r in self.rows),
                'total': len(self.rows), 'groups_reviewed': total_groups - pending,
                'groups_total': total_groups, 'groups_left': pending}

    def save(self, ids: list[int], category: str | None) -> None:
        if not ids or len(ids) != len(set(ids)) or any(type(i) is not int or not 0 <= i < len(self.rows) for i in ids):
            raise ValueError('decision_rows')
        if category is not None and category not in CATEGORIES:
            raise ValueError('decision_category')
        check_path(self.path)
        if self.path.read_bytes() != self.original:
            raise ValueError('queue_changed_restart')
        raw = [list(record) for record in self.raw]
        changes: dict[int, dict[str, str]] = {}
        for index in ids:
            row = self.rows[index]
            if not (category or row['corrected_category'] or row['category']):
                raise ValueError('blind_review_requires_category')
            if row['reviewed'].strip().casefold() == 'yes':
                raise ValueError('already_reviewed')
            changes[index] = {'corrected_category': category or row['corrected_category'] or row['category'],
                              'reviewed': 'yes', 'reviewer': 'user'}
            for field, value in changes[index].items():
                raw[index + 1][2 * self.fields.index(field)] = encoded(value)
        content = self.bom + b''.join(b''.join(record) for record in raw)
        if self.backup is None:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            backup = check_path(self.path.with_name(self.path.name + '.' + stamp + '.bak'))
            with backup.open('xb') as stream:
                stream.write(self.original)
                stream.flush()
                os.fsync(stream.fileno())
            self.backup = backup
        descriptor, name = tempfile.mkstemp(prefix='.review-', suffix='.tmp', dir=self.path.parent)
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            if self.path.read_bytes() != self.original:
                raise ValueError('queue_changed_restart')
            os.replace(name, self.path)
        finally:
            Path(name).unlink(missing_ok=True)
        self.original, self.raw = content, raw
        for index, values in changes.items():
            self.rows[index].update(values)
