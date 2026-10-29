"""Counts-only account section inventory; never returns account identities."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
import sys
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_common import ACCOUNTS, ROOT, read_json, read_jsonl, safe_error


def inventory(root: Path) -> None:
    accounts = defaultdict(set)
    sections = defaultdict(int)
    row_counts = defaultdict(int)
    products = defaultdict(set)
    digit_accounts = defaultdict(set)
    identity_rows = defaultdict(int)
    for record in read_jsonl(root / 'manifest.jsonl'):
        if record['split'] != 'work' or record['kind'] != 'pdf':
            continue
        alias = record['bank'] + '-' + record['account']
        if alias not in ACCOUNTS:
            raise ValueError('account_contract')
        out = read_json(root / 'extracted' / record['bank'] / record['account'] / (record['id'] + '.json'))
        for section in out.get('account_sections', []):
            value = section.get('account_number')
            if value:
                accounts[alias].add(value)
                digits = re.sub(r'\D', '', value)
                if digits:
                    digit_accounts[alias].add(digits)
                    identity_rows[alias, digits] += sum(t.get('section') == section['id'] for t in out['transactions'])
            product = section.get('product', '').casefold()
            fixed_product = 'savings' if 'saving' in product else 'chequing' if 'chequing' in product else 'other'
            products[alias].add(fixed_product)
            row_counts[alias, fixed_product] += sum(t.get('section') == section['id'] for t in out['transactions'])
            sections[alias] += 1
    for alias in ACCOUNTS:
        print('work_account_sections', alias, sections[alias], 'distinct_printed_accounts', len(accounts[alias]), sep='\t')
        print('work_digit_account_identities', alias, len(digit_accounts[alias]), sep='\t')
        for i, total in enumerate(sorted(identity_rows[a, d] for a, d in identity_rows if a == alias), 1):
            print('work_account_identity_rows', alias, i, total, sep='\t')
        for product in sorted(products[alias]):
            print('work_section_rows', alias, product, row_counts[alias, product], sep='\t')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--fictional-check', action='store_true')
    args = parser.parse_args()
    try:
        if args.fictional_check:
            import tempfile
            import fictional_step4
            fictional_step4.SYNTHETIC.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=fictional_step4.SYNTHETIC) as d:
                fictional_step4.fixture(Path(d))
                inventory(Path(d))
        else:
            inventory(args.root)
        return 0
    except Exception as exc:
        safe_error(exc, 'account_inventory')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
