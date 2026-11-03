"""Merge locally extracted transactions, keeping exact signed balance deltas."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import sys
import re
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_common import (ACCOUNTS, ROOT, SPLITS, VERSION, atomic_csv,
                           atomic_json, atomic_jsonl, code_hashes, dec, identity,
                           iso, read_json, read_jsonl, safe_error, sha)


def key(row: dict[str, Any]) -> tuple[str, Decimal]:
    return row['transaction_date'], dec(row['amount'])


def normalize_description(value: str) -> str:
    return ' '.join(value.casefold().split())


def pair_rows(pdf: list[dict[str, Any]], csv: list[dict[str, Any]]) -> dict[int, tuple[dict[str, Any], bool]]:
    """Full multiset agreement required; never silently discard an extra row.

    Exact descriptions disambiguate equal-date/equal-amount repeats. Remaining
    multiplicities pair in source order and explicitly retain ambiguity.
    """
    if Counter(map(key, pdf)) != Counter(map(key, csv)):
        raise ValueError('cycle_multiset_mismatch')
    groups: dict[tuple[str, Decimal], list[dict[str, Any]]] = defaultdict(list)
    for row in csv:
        groups[key(row)].append(row)
    repeated = Counter((key(row), normalize_description(row['description'])) for row in csv)
    paired = {}
    # Exact matches first, preventing an earlier unmatched description from
    # consuming a later row's unique exact description match.
    remaining = []
    for row in pdf:
        options = groups[key(row)]
        exact = [c for c in options if normalize_description(c['description']) ==
                 normalize_description(row['description'])]
        if exact:
            other = exact[0]
            paired[row['row_index']] = other, repeated[key(row), normalize_description(other['description'])] > 1
            options.remove(other)
        else:
            remaining.append(row)
    for row in remaining:
        options = groups[key(row)]
        ambiguous = len(options) > 1
        other = options.pop(0)
        paired[row['row_index']] = other, ambiguous
    return paired


def make_row(record: dict[str, Any], out: dict[str, Any], tx: dict[str, Any],
             csv_record: dict[str, Any] | None = None,
             csv_tx: dict[str, Any] | None = None, ambiguous: bool = False,
             account_alias: str | None = None) -> dict[str, Any]:
    source_account = record['bank'] + '-' + record['account']
    account = account_alias or source_account
    expected = ('card-debit-positive-credit-negative' if record['account'] == 'credit-card'
                else 'chequing-credit-positive-debit-negative-description-rule')
    if tx['sign_convention'] != expected:
        raise ValueError('sign_contract')
    amount = dec(tx['amount'])
    tx_date = iso(tx['transaction_date'])
    if tx_date is None or not isinstance(tx['description'], str) or len(tx['description']) > 8000:
        raise ValueError('transaction_contract')
    refs = [{'kind': record['kind'] + '_row', 'source_id': record['id'],
             'row_id': f'{record["id"]}:{tx["row_index"]}', 'row_index': tx['row_index'],
             'source_sha256': record['sha256']}]
    if csv_record is not None and csv_tx is not None:
        refs.append({'kind': 'csv_row', 'source_id': csv_record['id'],
                     'row_id': f'{csv_record["id"]}:{csv_tx["row_index"]}',
                     'row_index': csv_tx['row_index'], 'source_sha256': csv_record['sha256']})
    posted = iso(tx.get('posting_date'))
    posting_source = refs[0]['row_id'] if posted else None
    if posted is None and csv_tx is not None:
        posted = iso(csv_tx.get('posting_date'))
        posting_source = refs[-1]['row_id'] if posted else None
    return {'schema': VERSION, 'txn_id': identity(VERSION, source_account, refs[0]['row_id']),
            'account': account, 'account_type': record['account'],
            'posted_date': posted, 'txn_date': tx_date, 'sort_date': posted or tx_date,
            'date_basis': 'posted_date' if posted else 'txn_date',
            'posted_date_source_ref': posting_source,
            'raw_description': tx['description'], 'raw_amount': tx['raw_amount'],
            'amount': format(amount, 'f'), 'sign_convention': expected,
            'currency': tx.get('currency') or out['statement'].get('currency'),
            'foreign_currency': tx.get('foreign_currency', []),
            'cycle_id': out['statement']['statement_date'],
            'statement_id': record['id'] if record['kind'] == 'pdf' else None,
            'section_id': tx.get('section'), 'split': record['split'],
            'source_refs': refs, 'merge_ambiguous': ambiguous,
            'source_kind': tx.get('kind'), 'ledger_version': VERSION}


def section_identity(section: dict[str, Any]) -> str:
    """Canonical numeric identity stays local; only its opaque hash is retained."""
    value = section.get('account_number')
    if not isinstance(value, str):
        raise ValueError('section_account_missing')
    digits = re.sub(r'\D', '', value)
    if not digits:
        raise ValueError('section_account_missing')
    return identity('deposit-account-v1', digits)


def check_cycle(out: dict[str, Any], rows: list[dict[str, Any]]) -> int:
    sections = [s['id'] for s in out['account_sections']] or [None]
    for section in sections:
        def summary(field: str) -> Decimal | None:
            values = {dec(s['value']) for s in out['summary'] if s['field'] == field
                      and s.get('section') == section and s.get('value') is not None}
            if len(values) > 1:
                raise ValueError('conflicting_summary')
            return next(iter(values), None)
        opening = summary('opening_balance')
        if opening is None:
            opening = summary('previous_balance')
        closing = summary('closing_balance')
        selected = [r for r in rows if r['section_id'] == section] if section else rows
        if opening is None or closing is None or sum((dec(r['amount']) for r in selected), Decimal(0)) != closing - opening:
            raise ValueError('ledger_balance_assertion')
    return len(sections)


def build(root: Path) -> dict[str, Any]:
    manifest_hash = sha(root / 'manifest.jsonl')
    records = read_jsonl(root / 'manifest.jsonl')
    if len(records) > 1000 or len({r['id'] for r in records}) != len(records):
        raise ValueError('manifest_contract')
    groups: dict[tuple[str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    inputs = {}
    for record in records:
        if (not re.fullmatch('[0-9a-f]{12}', record['id']) or record['split'] not in SPLITS
                or record['bank'] + '-' + record['account'] not in ACCOUNTS
                or record['kind'] not in {'pdf', 'csv'}):
            raise ValueError('manifest_contract')
        path = root / 'extracted' / record['bank'] / record['account'] / (record['id'] + '.json')
        inputs[str(path.relative_to(root))] = sha(path)
        out = read_json(path)
        if any(out[k] != record[k] for k in ('id', 'bank', 'account', 'split')) or out['input_sha256'] != record['sha256']:
            raise ValueError('stale_extraction')
        cycle = out['statement']['statement_date']
        if cycle != (record.get('statement_date') or record.get('cycle_close')):
            raise ValueError('cycle_contract')
        iso(cycle)
        indices = [r['row_index'] for r in out['transactions']]
        if len(indices) != len(set(indices)) or len(indices) > 100000:
            raise ValueError('row_indices')
        groups[record['bank'] + '-' + record['account'], cycle].append((record, out))
    # Freeze account identity aliases from WORK metadata, before holdout use.
    identities = sorted({section_identity(section) for sources in groups.values()
                         for record, out in sources if record['split'] == 'work'
                         and record['account'] == 'chequing' for section in out['account_sections']})
    if len(identities) > 16:
        raise ValueError('deposit_account_limit')
    alias_map = {key: f'tangerine-chequing-{i:02d}' for i, key in enumerate(identities, 1)}
    aliases = ['amex-credit-card', 'tangerine-credit-card'] + (list(alias_map.values()) or ['tangerine-chequing'])
    ledgers: dict[str, list[dict[str, Any]]] = {a: [] for a in aliases}
    periods: dict[str, list[list[str]]] = defaultdict(list)
    assertions = []
    for (account, cycle), sources in sorted(groups.items()):
        pdfs = [(r, o) for r, o in sources if r['kind'] == 'pdf']
        csvs = [(r, o) for r, o in sources if r['kind'] == 'csv']
        if len(pdfs) > 1 or len(csvs) > 1 or len({r['split'] for r, _ in sources}) != 1:
            raise ValueError('cycle_sources')
        primary_record, primary = (pdfs or csvs)[0]
        section_aliases = {}
        for section in primary['account_sections']:
            if primary_record['account'] == 'chequing':
                identity = section_identity(section)
                if identity not in alias_map:
                    raise ValueError('unknown_account_alias')  # fail closed: aliases are frozen from work metadata
                section_aliases[section['id']] = alias_map[identity]
        pairs = pair_rows(primary['transactions'], csvs[0][1]['transactions']) if pdfs and csvs else {}
        rows = []
        for tx in primary['transactions']:
            partner, ambiguous = pairs.get(tx['row_index'], (None, False))
            rows.append(make_row(primary_record, primary, tx,
                                 csvs[0][0] if partner is not None else None, partner, ambiguous,
                                 section_aliases.get(tx.get('section'))))
        if pdfs:
            count = check_cycle(primary, rows)
            assertions.append({'statement_id': primary_record['id'], 'pass': True, 'sections': count})
        for row in rows:
            ledgers[row['account']].append(row)
        if pdfs:
            start, end = primary['statement'].get('period_start'), primary['statement'].get('period_end')
            if start and end:
                iso(start)
                iso(end)
                for alias in set(section_aliases.values()) or {account}:
                    periods[alias].append([start, end])
        if sum(len(values) for values in ledgers.values()) > 100000:
            raise ValueError('ledger_row_limit')
    if sha(root / 'manifest.jsonl') != manifest_hash or any(sha(root / p) != h for p, h in inputs.items()):
        raise ValueError('inputs_changed')
    report: dict[str, Any] = {'schema': VERSION, 'manifest_sha256': manifest_hash,
                              'code_sha256': code_hashes(), 'inputs': inputs,
                              'accounts': {}, 'assertions': assertions, 'outputs': {},
                              'coverage': dict(periods), 'section_account_aliases': alias_map}
    fields = ['txn_id', 'account', 'account_type', 'posted_date', 'txn_date', 'date_basis',
              'raw_description', 'raw_amount', 'amount', 'sign_convention', 'currency',
              'foreign_currency', 'cycle_id', 'statement_id', 'section_id', 'split',
              'source_refs', 'merge_ambiguous', 'source_kind']
    all_ids = set()
    for account, rows in ledgers.items():
        rows.sort(key=lambda r: (r['sort_date'], r['txn_date'], r['cycle_id'], r['txn_id']))
        if any(r['txn_id'] in all_ids for r in rows):
            raise ValueError('duplicate_transaction')
        all_ids.update(r['txn_id'] for r in rows)
        atomic_jsonl(root / 'ledger' / (account + '.jsonl'), rows)
        atomic_csv(root / 'ledger' / (account + '.csv'), rows, fields, {'raw_description', 'raw_amount'})
        counts = {'rows': len(rows), 'by_split': dict(Counter(r['split'] for r in rows)),
                  'merged': sum(len(r['source_refs']) == 2 for r in rows),
                  'pdf_only': sum(len(r['source_refs']) == 1 and r['source_refs'][0]['kind'] == 'pdf_row' for r in rows),
                  'csv_only': sum(len(r['source_refs']) == 1 and r['source_refs'][0]['kind'] == 'csv_row' for r in rows),
                  'merge_ambiguous': sum(r['merge_ambiguous'] for r in rows),
                  'posting_date_missing': sum(r['posted_date'] is None for r in rows)}
        report['accounts'][account] = counts
        for extension in ('csv', 'jsonl'):
            path = root / 'ledger' / (account + '.' + extension)
            report['outputs'][path.name] = sha(path)
        for split in SPLITS:
            print('ledger_rows', account, split, counts['by_split'].get(split, 0), sep='\t')
        for label in ('merged', 'pdf_only', 'csv_only', 'merge_ambiguous', 'posting_date_missing'):
            print(label, account, counts[label], sep='\t')
    atomic_json(root / 'ledger' / 'receipt.json', report)
    print('ledger_assertions', len(assertions), 'PASS', sum(a['sections'] for a in assertions), sep='\t')
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        build(args.root)
        return 0
    except Exception as exc:
        safe_error(exc, 'ledger')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
