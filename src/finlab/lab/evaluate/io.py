"""Bounded input loading and repository-local legacy imports; no data discovery."""
from __future__ import annotations
import csv
import hashlib
import importlib.util
import json
import io
import sys
from pathlib import Path
from typing import Any
from finlab.lab.paths import check_path, check_split

REPO = Path(__file__).resolve().parents[4]
MAX_BYTES = 64 * 1024 * 1024
MAX_ROWS = 100_000


def legacy(name: str) -> Any:
    folder = REPO / 'experiments' / ('statement-trial' if name == 'eval_protocol' else 'real-extract')
    # Legacy sibling imports are local code only; none execute inference on import.
    # Append, and undo legacy self-inserts: real-extract/profile.py must not
    # shadow the stdlib profile module that torch imports later.
    before = [p for p in sys.path if p != str(folder)] + [str(folder)]
    sys.path[:] = before
    spec = importlib.util.spec_from_file_location('finlab_eval_' + name, folder / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.path[:] = before
    return module


class Inputs:
    def __init__(self, *, gate: bool = False) -> None:
        self.gate = gate
        self.hashes: dict[str, str] = {}

    def read(self, path: Path, role: str, *, csv_file: bool = False, obj: bool = False) -> Any:
        path = check_path(path, gate=self.gate)
        if path.stat().st_size > MAX_BYTES:
            raise ValueError('input_size_limit')
        data = path.read_bytes()
        self.hashes[role] = hashlib.sha256(data).hexdigest()
        text = data.decode('utf-8-sig')
        if obj:
            return json.loads(text)
        rows = list(csv.DictReader(io.StringIO(text))) if csv_file else [json.loads(x) for x in text.splitlines() if x.strip()]
        if len(rows) > MAX_ROWS or any(not isinstance(r, dict) for r in rows):
            raise ValueError('input_rows_contract')
        for row in rows:
            if 'split' in row:
                check_split(row['split'], gate=self.gate)
                if row['split'] != ('holdout' if self.gate else 'work'):
                    raise ValueError('mixed_split_refused')
        return rows


def unique(rows: list[dict], key: str) -> dict[str, dict]:
    result = {r[key]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate_input_identity')
    return result


def ledgers(root: Path, inputs: Inputs) -> list[dict]:
    receipt = inputs.read(root / 'ledger/receipt.json', 'ledger_receipt', obj=True)
    if not 1 <= len(receipt['accounts']) <= 20:
        raise ValueError('account_count_limit')
    result = []
    for index, account in enumerate(receipt['accounts']):
        if not isinstance(account, str) or not account.replace('-', '').isalnum():
            raise ValueError('account_contract')
        # A user-operated work-only export is required: refuse mixed ledger files.
        result.extend(inputs.read(root / 'ledger' / (account + '.jsonl'), f'ledger_{index}'))
    if len(result) > MAX_ROWS:
        raise ValueError('ledger_total_limit')
    if any(r.get('split') != ('holdout' if inputs.gate else 'work') for r in result):
        raise ValueError('ledger_split_required')
    unique(result, 'txn_id')
    return result


def statement(row: dict) -> str:
    return row.get('statement_id') or row['account'] + ':' + row['cycle_id']
