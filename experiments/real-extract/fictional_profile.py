"""Fictional calibration development ledger/profile; never opens the private root."""
from __future__ import annotations

import calendar
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys
import tempfile
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile as calibration
import profile_check
from ledger_common import atomic_json, atomic_jsonl, identity, read_json, safe_error, sha

SYNTHETIC = Path('/mnt/f/projects/finance-models-data/synthetic/profile-fictional-v1')


def fixture(root: Path) -> None:
    records: list[dict[str, Any]] = []
    rows: dict[str, list[dict[str, Any]]] = {a: [] for a in
        ('amex-credit-card', 'tangerine-chequing-01', 'tangerine-chequing-02')}
    labels, matches = [], []
    inputs: dict[str, str] = {}
    aliases = {identity('deposit-account-v1', digits): alias for digits, alias in
               (('000111', 'tangerine-chequing-01'), ('000222', 'tangerine-chequing-02'))}
    def source(number: int, bank: str, account_type: str, year: int, month: int,
               split: str = 'work', kind: str = 'pdf') -> tuple[dict[str, Any], dict[str, Any]]:
        end = date(year, month, calendar.monthrange(year, month)[1])
        start = end.replace(day=1)
        record = {'id': f'{number:012x}', 'sha256': identity('fictional-input', number),
            'bank': bank, 'account': account_type, 'kind': kind, 'split': split,
            'statement_date': end.isoformat(), 'cycle_close': end.isoformat(), 'pages': 3}
        out: dict[str, Any] = {**{k: record[k] for k in ('id', 'bank', 'account', 'split')},
            'input_sha256': record['sha256'], 'statement': {'statement_date': end.isoformat(),
                'period_start': start.isoformat(), 'period_end': end.isoformat(), 'page_count': 3},
            'summary': [], 'transactions': [], 'account_sections': []}
        records.append(record)
        return record, out
    def add(record: dict[str, Any], out: dict[str, Any], account: str, n: int,
            description: str, amount: str, category: str, merchant: str,
            section: str | None = None, recurring: bool = False) -> dict[str, Any]:
        start = date.fromisoformat(out['statement']['period_start'])
        day = start + timedelta(days=n % 26)
        txn_id = identity('fictional-row', record['id'], account, len(out['transactions']))
        row = {'txn_id': txn_id, 'account': account, 'account_type': record['account'],
            'split': record['split'], 'amount': amount, 'raw_amount': amount,
            'txn_date': day.isoformat(), 'posted_date': (day + timedelta(days=1)).isoformat(),
            'raw_description': description, 'currency': 'CAD', 'source_kind': 'purchases',
            'foreign_currency': [{'currency': 'USD'}] if n % 7 == 0 else [],
            'cycle_id': out['statement']['statement_date'], 'statement_id': record['id'] if record['kind'] == 'pdf' else None,
            'section_id': section, 'source_refs': [{'source_id': record['id'], 'source_sha256': record['sha256'],
                                                 'row_index': len(out['transactions'])}]}
        rows[account].append(row)
        labels.append({'txn_id': txn_id, 'split': record['split'], 'category': category,
            'merchant_clean': merchant, 'is_refund': category == 'Groceries' and amount.startswith('-'),
            'is_fx': n % 7 == 0, 'is_recurring': recurring, 'method': 'fictional'})
        out['transactions'].append({'section': section, 'row_index': len(out['transactions'])})
        return row
    def save(record: dict[str, Any], out: dict[str, Any]) -> None:
        path = root / 'extracted' / record['bank'] / record['account'] / (record['id'] + '.json')
        atomic_json(path, out)
        inputs[path.relative_to(root).as_posix()] = sha(path)
    for index in range(24):
        year, month = 2022 + index // 12, index % 12 + 1
        record, out = source(index * 2 + 1, 'amex', 'credit-card', year, month,
                             kind='csv' if index % 5 == 0 else 'pdf')
        out['summary'] = [{'field': 'closing_balance', 'value': '150.00'},
                          {'field': 'minimum_payment', 'value': '15.00'}] if record['kind'] == 'pdf' else []
        for n in range(60):
            add(record, out, 'amex-credit-card', n, f'POS ORBIT GROCER #{n % 8:04d} FICTIONVILLE QC',
                f'{5 + n * 3 + index % 4}.25', 'Groceries', 'Orbit Grocer')
        add(record, out, 'amex-credit-card', 60, 'CLOUDLARK SOFTWARE', '10.00',
            'Subscriptions & software', 'Cloudlark', recurring=True)
        add(record, out, 'amex-credit-card', 0, 'PAYMENT RECEIVED', '-150.00',
            'Credit card payment', 'CARD PAYMENT')
        add(record, out, 'amex-credit-card', 2, 'ORBIT GROCER REFUND', '-8.25', 'Groceries', 'Orbit Grocer')
        save(record, out)
        record, out = source(index * 2 + 2, 'tangerine', 'chequing', year, month)
        out['account_sections'] = [{'id': 'section-01', 'account_number': '000-111'},
                                   {'id': 'section-02', 'account_number': '000-222'}]
        pair = []
        for suffix, amount in (('01', '-17.00'), ('02', '17.00')):
            pair.append(add(record, out, 'tangerine-chequing-' + suffix, 4,
                'INTERNAL TRANSFER', amount, 'Internal transfer', 'TRANSFER', section='section-' + suffix))
        matches.append({'match_id': identity('fictional-match', index), 'type': 'transfer',
                        'pair_ids': [r['txn_id'] for r in pair], 'cross_split': False, 'status': 'ambiguous'})
        save(record, out)
    record, out = source(99, 'amex', 'credit-card', 2024, 1, split='holdout')
    held = add(record, out, 'amex-credit-card', 0, 'HOLDOUT FICTIONAL NEVER FIT', '99999999.99', 'Other', 'Forbidden Holdout')
    save(record, out)
    # An unusable holdout extraction must never be opened by calibration.
    (root / 'extracted' / 'amex' / 'credit-card' / (record['id'] + '.json')).write_text('not json', encoding='utf-8')
    matches.append({'match_id': identity('fictional-cross-split'), 'type': 'refund',
                    'pair_ids': [held['txn_id'], rows['amex-credit-card'][0]['txn_id']], 'cross_split': True, 'status': 'ambiguous'})
    atomic_jsonl(root / 'manifest.jsonl', records)
    outputs = {}
    for account, batch in rows.items():
        path = root / 'ledger' / (account + '.jsonl')
        atomic_jsonl(path, batch)
        outputs[path.name] = sha(path)
    atomic_json(root / 'ledger' / 'receipt.json', {'manifest_sha256': sha(root / 'manifest.jsonl'),
        'accounts': dict.fromkeys(rows, {}), 'inputs': inputs, 'outputs': outputs,
        'section_account_aliases': aliases})
    atomic_jsonl(root / 'labels' / 'categories.jsonl', labels)
    atomic_jsonl(root / 'labels' / 'matches.jsonl', matches)


def exercise() -> None:
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='fictional-', dir=SYNTHETIC) as directory:
        root = Path(directory)
        fixture(root)
        counts = calibration.fit(root)
        profile_check.check(root)
        original = read_json(root / 'profiles' / 'amex-credit-card.json')
        failures = 0
        for mutation in ('digits', 'raw_string', 'unknown_field', 'small_count'):
            altered = deepcopy(original)
            entry = altered['descriptor_grammar']['token_ngrams']['unigram'][0]
            if mutation == 'digits':
                entry['shape'] = '999'
            elif mutation == 'raw_string':
                entry['shape'] = 'FICTIONAL RAW MERCHANT'
            elif mutation == 'unknown_field':
                altered['raw_description'] = 'Fictional raw text'
            else:
                altered['amounts']['round_amount_rate']['observations'] = 19
            try:
                profile_check.check_profile(altered)
            except AssertionError:
                failures += 1
            else:
                raise AssertionError('fictional_guard')
        receipt = read_json(root / 'profiles' / '_receipt.json')
        held_source = next(r['id'] for r in calibration.jsonl(root / 'manifest.jsonl') if r['split'] == 'holdout')
        receipt['statement_ids'].append(held_source)
        try:
            profile_check.check_receipt(root, receipt)
        except AssertionError:
            failures += 1
        else:
            raise AssertionError('fictional_receipt_guard')
        data = calibration.work_inputs(root)
        # Change holdout content to unusable field types, keeping only its
        # split and opaque identity metadata. WORK profiles must be identical.
        ledger_path = root / 'ledger' / 'amex-credit-card.jsonl'
        changed_rows = list(calibration.jsonl(ledger_path))
        for row in changed_rows:
            if row['split'] == 'holdout':
                row.update({'amount': {'fictional': True}, 'raw_description': None, 'txn_date': 'invalid'})
        atomic_jsonl(ledger_path, changed_rows)
        ledger_receipt_path = root / 'ledger' / 'receipt.json'
        ledger_receipt = read_json(ledger_receipt_path)
        ledger_receipt['outputs'][ledger_path.name] = sha(ledger_path)
        atomic_json(ledger_receipt_path, ledger_receipt)
        label_path = root / 'labels' / 'categories.jsonl'
        changed_labels = list(calibration.jsonl(label_path))
        for label in changed_labels:
            if label['split'] == 'holdout':
                label.update({'category': 'INVALID', 'merchant_clean': None})
        atomic_jsonl(label_path, changed_labels)
        work_profile = calibration.fit_account(calibration.work_inputs(root), 'amex-credit-card')
        if work_profile != original or not all(fitted and prior for fitted, prior in counts.values()):
            raise AssertionError('fictional_fit')
        # A WORK row that references holdout must fail even with fresh hashes.
        changed_rows[0]['source_refs'][0]['source_id'] = held_source
        atomic_jsonl(ledger_path, changed_rows)
        ledger_receipt['outputs'][ledger_path.name] = sha(ledger_path)
        atomic_json(ledger_receipt_path, ledger_receipt)
        try:
            calibration.work_inputs(root)
        except ValueError:
            failures += 1
        else:
            raise AssertionError('fictional_work_source_guard')
        for signs in original['amounts']['by_category_sign'].values():
            for components in signs.values():
                if any(c['log_mean']['source'] == 'fitted' for c in components):
                    if not all(c['log_mean']['observations'] >= 20 for c in components):
                        raise AssertionError('fictional_component')
        print('fictional_guards', failures, 'PASS', sep='\t')
        print('fictional_profile\tPASS')


if __name__ == '__main__':
    try:
        exercise()
    except Exception as exc:
        location = exc.__traceback__
        while location is not None and location.tb_next is not None:
            location = location.tb_next
        item = 'fictional_profile' if location is None else f'fictional_{location.tb_frame.f_code.co_name}_{location.tb_lineno}'
        safe_error(exc, item)
        print('fictional_profile\tFAIL')
        raise SystemExit(1)
