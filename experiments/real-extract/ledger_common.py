"""Private local ledger helpers. Console callers emit allowlisted aggregates only."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

ROOT = Path('/mnt/f/projects/finance-models-data/private/real-v1')
ACCOUNTS = ('amex-credit-card', 'tangerine-credit-card', 'tangerine-chequing')
SPLITS = ('work', 'holdout', 'fresh')  # `fresh`: post-holdout statements, scored once (docs/fresh-tests.md)
VERSION = 'real-ledger-v1'
MAX_ROWS = 100_000


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def identity(*parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def dec(value: str) -> Decimal:
    if not isinstance(value, str) or len(value) > 100:
        raise ValueError('decimal_string_required')
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError('nonfinite')
    return result


def iso(value: str | None) -> str | None:
    if value is None:
        return None
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError('date_contract')
    return value


def read_json(path: Path) -> dict[str, Any]:
    if path.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('file_limit')
    with path.open(encoding='utf-8') as stream:
        result = json.load(stream)
    if not isinstance(result, dict):
        raise ValueError('object_required')
    return result


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if path.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('file_limit')
    result = []
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict) or len(result) >= MAX_ROWS:
                    raise ValueError('row_limit')
                result.append(row)
    return result


def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    os.replace(temp, path)


def atomic_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8', newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
    os.replace(temp, path)


def excel_text(value: Any) -> str:
    """Protect Excel from formulas without modifying canonical JSONL strings."""
    text = str(value)
    if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')):
        return "'" + text
    return text


def atomic_csv(path: Path, rows: list[dict[str, Any]], fields: list[str],
               text_fields: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            output = {}
            for key in fields:
                value = row.get(key)
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
                if value is not None and key in text_fields:
                    value = excel_text(value)
                output[key] = value
            writer.writerow(output)
    os.replace(temp, path)


def load_ledgers(root: Path) -> list[dict[str, Any]]:
    receipt = read_json(root / 'ledger' / 'receipt.json')
    rows = []
    for account in ledger_accounts(root):
        path = root / 'ledger' / (account + '.jsonl')
        if receipt['outputs'][path.name] != sha(path):
            raise ValueError('ledger_hash')
        batch = read_jsonl(path)
        for row in batch:
            if row['account'] != account or row['split'] not in SPLITS:
                raise ValueError('ledger_contract')
            dec(row['amount'])
            iso(row['txn_date'])
            iso(row['posted_date'])
        rows.extend(batch)
    if len(rows) > MAX_ROWS or len({r['txn_id'] for r in rows}) != len(rows):
        raise ValueError('ledger_ids')
    return rows


def ledger_accounts(root: Path) -> list[str]:
    accounts = list(read_json(root / 'ledger' / 'receipt.json')['accounts'])
    if not 1 <= len(accounts) <= 20 or any(not re.fullmatch(
            r'amex-credit-card|tangerine-credit-card|tangerine-chequing(?:-[0-9]{2})?', a)
            for a in accounts):
        raise ValueError('account_alias_contract')
    return accounts


def safe_error(exc: Exception, item: str = 'step4') -> None:
    # No exception text, traceback, path, input or model response can escape.
    print(f'{type(exc).__name__}\t{item if re.fullmatch("[a-zA-Z0-9_-]{1,80}", item) else "step4"}')


def code_hashes() -> dict[str, str]:
    return {name: sha(Path(__file__).with_name(name)) for name in
            ('ledger_common.py', 'ledger.py', 'categorize.py', 'apply_review.py',
             'match.py', 'localmodel.py')}
