"""Explicitly fictional step-4 development exercise; never opens private roots."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_review
import categorize
import ledger
import localmodel
import match
import step4_report
from ledger_common import (atomic_csv, atomic_json, atomic_jsonl, identity,
                           load_ledgers, read_jsonl, safe_error)

SYNTHETIC = Path('/mnt/f/projects/finance-models-data/synthetic/real-extract-step4-dev')


def tx(index: int, day: str, description: str, amount: str, card: bool = True) -> dict[str, Any]:
    return {'row_index': index, 'transaction_date': day, 'posting_date': day,
            'description': description, 'amount': amount, 'raw_amount': amount,
            'currency': 'CAD', 'foreign_currency': [], 'section': None,
            'sign_convention': 'card-debit-positive-credit-negative' if card else
            'chequing-credit-positive-debit-negative-description-rule', 'kind': 'purchases'}


def fixture(root: Path) -> None:
    records = []
    def source(n: int, bank: str, account: str, kind: str, cycle: str, split: str,
               rows: list[dict[str, Any]], start: str, end: str) -> None:
        file_id = f'{n:012x}'
        record = {'id': file_id, 'bank': bank, 'account': account, 'kind': kind,
                  'split': split, 'sha256': identity('fictional', n),
                  'statement_date': cycle if kind == 'pdf' else None,
                  'cycle_close': cycle if kind == 'csv' else None,
                  'period_start': start, 'period_end': end}
        records.append(record)
        out = {'id': file_id, 'bank': bank, 'account': account, 'split': split,
               'input_sha256': record['sha256'], 'statement': {'statement_date': cycle,
               'period_start': start, 'period_end': end, 'currency': 'CAD'},
               'transactions': rows, 'account_sections': [], 'summary': []}
        if account == 'chequing':
            out['account_sections'] = [{'id': 'section-0', 'account_number': '000-000-111'},
                                       {'id': 'section-1', 'account_number': '000-000-222'}]
            for i, row in enumerate(rows):
                row['section'] = 'section-1' if i == len(rows) - 1 else 'section-0'
        if kind == 'pdf':
            for section in [s['id'] for s in out['account_sections']] or [None]:
                total = sum((Decimal(r['amount']) for r in rows if r['section'] == section), Decimal(0))
                out['summary'].extend([{'field': 'opening_balance', 'value': '1000.00', 'section': section},
                                      {'field': 'closing_balance', 'value': str(Decimal('1000.00') + total), 'section': section}])
        atomic_json(root / 'extracted' / bank / account / (file_id + '.json'), out)
    amex = [tx(0, '2026-01-01', 'POS ORBIT GROCER #12 FICTIONVILLE', '42.10'),
            tx(1, '2026-01-01', 'POS ORBIT GROCER #12 FICTIONVILLE', '42.10'),
            tx(2, '2026-01-02', 'PAYMENT RECEIVED', '-90.00'),
            tx(3, '2026-01-03', 'ORBIT GROCER REFUND', '-42.10'),
            tx(4, '2026-01-04', 'ANNUAL FEE', '12.00'),
            tx(5, '2026-01-05', 'CLOUDLARK SOFTWARE', '8.00')]
    source(1, 'amex', 'credit-card', 'pdf', '2026-01-31', 'work', amex, '2026-01-01', '2026-01-31')
    source(2, 'amex', 'credit-card', 'csv', '2026-01-31', 'work', [dict(t) for t in reversed(amex)], '2026-01-01', '2026-01-31')
    for n, month, split in ((3, '02', 'work'), (4, '03', 'work'), (5, '04', 'holdout')):
        source(n, 'amex', 'credit-card', 'csv', f'2026-{month}-28', split,
               [tx(0, f'2026-{month}-05', 'CLOUDLARK SOFTWARE', '8.00')],
               f'2026-{month}-01', f'2026-{month}-28')
    source(6, 'tangerine', 'credit-card', 'pdf', '2026-01-31', 'work',
           [tx(0, '2026-01-04', 'PAYMENT RECEIVED', '-70.00'),
            tx(1, '2026-01-07', 'NIMBUS CAFE', '11.10'),
            tx(2, '2026-01-08', 'NIMBUS CAFE REFUND', '-11.10'),
            tx(3, '2026-01-12', 'PAYMENT RECEIVED', '-33.00')], '2026-01-01', '2026-01-31')
    source(7, 'tangerine', 'chequing', 'pdf', '2026-01-31', 'work',
           [tx(0, '2026-01-01', 'BILL PAYMENT AMERICAN EXPRESS', '-90.00', False),
            tx(1, '2026-01-03', 'CREDIT CARD PAYMENT', '-70.00', False),
            tx(2, '2026-01-05', 'INTERNAL TRANSFER TO', '-23.00', False),
            tx(3, '2026-01-08', 'ATM WITHDRAWAL', '-10.00', False),
            tx(4, '2026-01-09', 'INTEREST PAID', '0.01', False)], '2026-01-01', '2026-01-31')
    source(8, 'tangerine', 'credit-card', 'pdf', '2025-12-31', 'work',
           [tx(0, '2025-12-02', 'PAYMENT RECEIVED', '-55.00')], '2025-12-01', '2025-12-31')
    source(9, 'amex', 'credit-card', 'csv', '2026-05-31', 'holdout',
           [tx(0, '2026-05-03', 'INTERNAL TRANSFER RECEIVED', '-23.00')], '2026-05-01', '2026-05-31')
    atomic_jsonl(root / 'manifest.jsonl', records)


def stub(texts: list[str], labels: list[str], *, structured: bool, prompt_variant: int) -> list[dict[str, str]]:
    result = []
    for value in texts:
        desc = json.loads(value)['description']
        if 'GROCER' in desc:
            merchant, category = 'Orbit Grocer', 'Groceries'
            if 'REFUND' in desc and prompt_variant:
                merchant, category = 'Orbit Foods', 'Other'
        elif 'SOFTWARE' in desc:
            merchant, category = 'Cloudlark', 'Subscriptions & software'
        else:
            merchant, category = 'Nimbus Cafe', 'Dining & coffee'
        result.append({'merchant_clean': merchant, 'category': category,
                       'confidence': 'high' if not ('REFUND' in desc and prompt_variant) else 'med'})
    return result


def exercise() -> None:
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='fictional-', dir=SYNTHETIC) as directory:
        root = Path(directory)
        fixture(root)
        report = ledger.build(root)
        rows = load_ledgers(root)
        assert report['accounts']['amex-credit-card']['merged'] == 6
        assert len(rows) == 20
        assert len(report['accounts']) == 4
        assert sorted(a['rows'] for name, a in report['accounts'].items() if name.startswith('tangerine-chequing')) == [1, 4]
        assert report['accounts']['amex-credit-card']['merge_ambiguous'] == 2
        assert all(a['pass'] for a in report['assertions'])
        # Extra source rows fail; identical repeated purchases stay separate.
        sample = [tx(0, '2026-01-01', 'FICTIONAL', '1.00')]
        try:
            ledger.pair_rows(sample, sample + [tx(1, '2026-01-01', 'FICTIONAL', '1.00')])
        except ValueError:
            pass
        else:
            raise AssertionError('extra_csv_not_rejected')
        # Conflicting summaries and changed signs fail rather than being fixed.
        try:
            ledger.check_cycle({'account_sections': [], 'summary': [
                {'field': 'opening_balance', 'value': '1.00'},
                {'field': 'closing_balance', 'value': '3.00'}]}, [{'amount': '1.00', 'section_id': None}])
        except ValueError:
            pass
        else:
            raise AssertionError('balance_not_rejected')
        report = categorize.run(root, classifier=stub, model_sha='fictional-stub', start_model=False)
        assert report['two_prompt']['agree'] == 8
        assert report['review']['low_confidence_work'] == 1
        values = read_jsonl(root / 'labels' / 'categories.jsonl')
        labels = {v['txn_id']: v for v in values}
        cloud = [labels[r['txn_id']] for r in rows if 'CLOUDLARK' in r['raw_description']]
        assert sum(v['is_recurring'] for v in cloud) == 3
        assert report['review']['holdout'] == 2
        isolated = [dict(rows[0], txn_id=f'fictional-recurring-{i}',
                         account='tangerine-chequing-01' if i < 2 else 'tangerine-chequing-02',
                         txn_date=f'2026-0{i + 1}-05') for i in range(3)]
        isolated_labels = {r['txn_id']: {'merchant_clean': 'Fictional Monthly Merchant',
                                        'category': 'Subscriptions & software', 'is_recurring': False}
                           for r in isolated}
        categorize.recurring(isolated, isolated_labels)
        assert not any(v['is_recurring'] for v in isolated_labels.values())
        matches = match.run(root)
        assert matches['counts']['payment']['matched'] == 2
        assert matches['counts']['payment']['out_of_coverage'] == 1
        assert matches['counts']['payment']['unmatched'] == 1
        assert matches['counts']['refund']['ambiguous'] == 2
        assert matches['counts']['refund']['matched'] == 1
        summary = root / 'fictional-summary.md'
        step4_report.render(root, summary)
        assert 'ORBIT' not in summary.read_text(encoding='utf-8')
        # Exercise exact transfer direction, lag boundary, currency guard.
        a = dict(rows[0], txn_id='fictional-a', account='tangerine-chequing',
                 account_type='chequing', amount='-7.00', posted_date='2026-01-01')
        b = dict(rows[0], txn_id='fictional-b', account='amex-credit-card',
                 account_type='credit-card', amount='-7.00', posted_date='2026-01-08')
        lab = {r['txn_id']: {'category': 'Internal transfer', 'merchant_clean': 'FICTIONAL TRANSFER', 'is_refund': False} for r in (a, b)}
        links, _ = match.find([a, b], lab, {})
        assert any(l['status'] == 'matched' and l['lag_days'] == 7 for l in links)
        b['posted_date'] = '2026-01-09'
        links, _ = match.find([a, b], lab, {})
        assert not any(l['status'] == 'matched' for l in links)
        b.update(posted_date='2026-01-08', currency='USD')
        links, _ = match.find([a, b], lab, {})
        assert not any(l['status'] == 'matched' for l in links)
        # Generic rules cover signs and protect utility BILL PAYMENT from the
        # card-payment shortcut. All merchant names here are invented.
        cases = [('PAYMENT RECEIVED', '-5.00', True, 'Credit card payment'),
                 ('PURCHASE INTEREST', '2.00', True, 'Fees & interest'),
                 ('MONTHLY SERVICE FEE', '2.00', False, 'Fees & interest'),
                 ('INTERAC E-TRANSFER TO FICTIONAL', '-5.00', False, 'Internal transfer'),
                 ('ATM WITHDRAWAL', '-5.00', False, 'Cash & ATM'),
                 ('PAYROLL FICTIONAL', '5.00', False, 'Income'),
                 ('BILL PAYMENT FICTIONAL WATER', '-5.00', False, None),
                 ('PAYMENT TO FICTIONAL RENT', '-5.00', False, None)]
        for desc, amount, card, expected in cases:
            row = {'raw_description': desc, 'amount': amount,
                   'account_type': 'credit-card' if card else 'chequing'}
            rule = categorize.rule(row)
            assert (rule[0] if rule else None) == expected
        # Review corrections and explicit holdout confirmations are independent.
        review = root / 'labels' / 'review.csv'
        with review.open(encoding='utf-8-sig', newline='') as stream:
            packet = list(csv.DictReader(stream))
        fields = list(packet[0])
        packet[0].update(corrected_category='Other', corrected_merchant='Fictional Revised', reviewed='yes')
        atomic_csv(review, packet, fields, set())
        result = apply_review.apply(root, review, 'fictional-reviewer')
        assert result['updated'] == 1 and not result['holdout_review_complete']
        held = root / 'labels' / 'review_holdout.csv'
        with held.open(encoding='utf-8-sig', newline='') as stream:
            packet = list(csv.DictReader(stream))
        for row in packet:
            row['reviewed'] = 'yes'
        atomic_csv(held, packet, list(packet[0]), set())
        result = apply_review.apply(root, held, 'fictional-reviewer')
        assert result['updated'] == 2 and result['holdout_review_complete']
        # CSV injection is escaped in Excel exports while JSON strings survive.
        attack = root / 'fictional-excel.csv'
        atomic_csv(attack, [{'description': '=FICTIONAL()', 'amount': '-1.00'}],
                   ['description', 'amount'], {'description'})
        with attack.open(encoding='utf-8-sig', newline='') as stream:
            escaped = next(csv.DictReader(stream))
        assert escaped['description'].startswith("'=") and escaped['amount'] == '-1.00'
    print('fictional_pipeline\tPASS')


def model_exercise() -> None:
    samples = [
        ('ORBIT GROCER #12 FICTIONVILLE', 'Groceries'),
        ('NIMBUS CAFE #04 FICTIONVILLE', 'Dining & coffee'),
        ('CLOUDLARK MONTHLY SOFTWARE', 'Subscriptions & software'),
        ('STARLING GAS STATION', 'Fuel'),
        ('MOONBEAM PHARMACY', 'Health & pharmacy'),
        ('FICTIONAL MUNICIPAL PROPERTY TAX', 'Government & taxes'),
        ('FICTIONAL INSURANCE PREMIUM', 'Insurance'),
        ('POS LANTERN AIRLINES FLIGHT', 'Travel'),
        ('ORBIT GROCER REFUND', 'Groceries'),
        ('FICTIONAL WATER UTILITY BILL', 'Utilities & telecom'),
        ('FICTIONAL CHARITY DONATION', 'Gifts & donations'),
        ('FICTIONAL UNIVERSITY TUITION', 'Education'),
        ('FICTIONAL CITY TRANSIT FARE', 'Transportation'),
        ('FICTIONAL CLOTHING STORE', 'Shopping & retail'),
        ('FICTIONAL HAIR SALON', 'Personal care'),
        ('FICTIONAL ACCOUNTING SERVICES', 'Professional services'),
    ]
    inputs = [json.dumps({'description': desc, 'sign': 'negative' if 'REFUND' in desc else 'positive',
                          'account_type': 'credit-card'}) for desc, _ in samples]
    correct = Counter()
    agreement = 0
    try:
        localmodel.start_server()
        for offset in range(0, len(inputs), 8):
            a = localmodel.classify(inputs[offset:offset + 8], categorize.CATEGORIES, structured=True, prompt_variant=0)
            b = localmodel.classify(inputs[offset:offset + 8], categorize.CATEGORIES, structured=True, prompt_variant=1)
            for i, (one, two) in enumerate(zip(a, b, strict=True), offset):
                correct['first'] += one['category'] == samples[i][1]
                correct['second'] += two['category'] == samples[i][1]
                agreement += one['category'] == two['category'] and categorize.merchant_key(one['merchant_clean']) == categorize.merchant_key(two['merchant_clean'])
    finally:
        localmodel.stop_server()
    print('fictional_model_schema\tPASS')
    print('fictional_model_categories', correct['first'], correct['second'], len(samples), sep='\t')
    print('fictional_model_agreement', agreement, len(samples), sep='\t')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', action='store_true')
    args = parser.parse_args()
    try:
        exercise()
        if args.model:
            model_exercise()
        return 0
    except Exception as exc:
        safe_error(exc, 'fictional_step4')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
