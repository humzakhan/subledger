"""Published fictional facts for the independent realism checker adapters.

No thresholds or checker arithmetic live here. Decimal values are JSON strings.
No private calibration bounds, sampled parameters or profile values are emitted.
"""
from __future__ import annotations

import calendar
import statistics
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

VERSION = 'world-gate-inputs-2'
DEBT = {'credit_card', 'line_of_credit', 'heloc'}


def decorate_rows(house: Any) -> None:
    """Unambiguous semantic tags, preserving the canonical ledger kind."""
    accounts = {a['id']: a for a in house.accounts}
    for row in house.rows:
        row['income_type'] = ('payroll' if row['kind'] == 'payroll' else
                              'benefit' if row['kind'] == 'benefit' else
                              'tax_refund' if row['kind'] == 'tax_refund' else None)
        row['activity_type'] = ('merchant_purchase' if row['kind'] == 'purchase' else
                                'debt_draw' if row['kind'] == 'draw' else row['kind'])
        row['purchase_type'] = ('injected_fixture' if row.get('injected') else 'merchant') if row['kind'] == 'purchase' else None
        row['amount_sample_scope'] = 'ordinary_merchant_purchase' if row['purchase_type'] == 'merchant' else None
        row['posting_date_basis'] = 'bank_posted'
        row['posting_sequence'] = row['id']
        if row['kind'] in {'housing', 'subscription'}:
            row['recurring_series_id'] = row['account'] + ':' + row['kind']
            row['recurring_expected_period'] = 'calendar_month'
            row['recurring_anchor_day'] = min(28, house.start.day + (8 if row['kind'] == 'subscription' else 3))
            row['recurring_base_date'] = row.get('scheduled_date', row['trans_date'])
        else:
            row['recurring_series_id'] = None
        if row['kind'] == 'interest':
            account = accounts[row['account']]
            row['interest_apr_fraction'] = str(Decimal(row['interest_apr']) / 100)
            row['interest_charge'] = row['amount'].removeprefix('-') if account['product'] in DEBT else '0'
    by_id = {r['id']: r for r in house.rows}
    for link in house.links:
        if link['kind'] in {'refund', 'chargeback'}:
            original, returned = (by_id[x] for x in link['txn_ids'])
            returned['original_purchase_id'] = original['id'] if original['kind'] == 'purchase' else None
            returned['reversal_of_row_id'] = original['id']
            returned['refund_classification'] = link['refund_mode']
        if link['kind'] == 'duplicate':
            link['duplicate_of_row_id'], link['duplicate_row_id'] = link['txn_ids']
    for pair in house.matcher_pairs:
        pair['negative_hardness'] = 'hard' if pair['label'] == 'negative' and pair['hard'] else 'easy' if pair['label'] == 'negative' else None


def publish(house: Any, root: Path, dump: Callable, jsonl: Callable, money: Callable) -> None:
    """Publish source-backed account months, daily balances, cycles and metrics."""
    months, days, cycles = [], [], []
    for account in house.accounts:
        rows = house.by_account[account['id']]
        opened, closed = (date.fromisoformat(account[k]) for k in ('open_date', 'close_date'))
        balance = account['opening']
        index = 0
        cursor = opened
        while cursor <= closed:
            ids = []
            while index < len(rows) and rows[index]['post_date'] <= cursor.isoformat():
                balance = rows[index]['balance']
                ids.append(rows[index]['id'])
                index += 1
            opening_edges = [e for e in account['edge_ids'] if e != 'CARD-LIMIT-BREACH']
            days.append({'account': account['id'], 'date': cursor.isoformat(), 'currency': account['currency'],
                         'closing_balance': balance, 'txn_ids': ids, 'edge_ids': opening_edges if cursor == opened else []})
            month_end = date(cursor.year, cursor.month, calendar.monthrange(cursor.year, cursor.month)[1])
            if cursor == min(month_end, closed):
                # Base income denominator is capacity, including accounts with
                # no direct payroll; raw observed payroll is published separately.
                month = cursor.isoformat()[:7]
                income = sum((Decimal(r['amount']) for r in rows if r['post_date'][:7] == month and r['income_type']), Decimal(0))
                monthly = next((b['income'] for b in house.monthly_budgets if b['month'][:7] == month), str(house.monthly_income))
                equivalent = money(Decimal(monthly) * Decimal(account['income_fx_rate']), account['currency'])
                selected = [r for r in rows if r['post_date'][:7] == month]
                record = {'id': account['id'] + ':' + month, 'account': account['id'], 'month': month,
                          'currency': account['currency'], 'monthly_income_equivalent': equivalent,
                          'observed_income': money(income, account['currency']), 'closing_balance': balance,
                          'close_date': cursor.isoformat(), 'credit_limit': account['credit_limit'],
                          'edge_ids': sorted({e for r in selected for e in r['edge_ids']} | (set(opening_edges) if cursor.month == opened.month and cursor.year == opened.year else set())),
                          'txn_ids': [r['id'] for r in selected]}
                if account['product'] in DEBT:
                    record.update(closing_owed_balance=balance, available_credit=money(max(Decimal(0), Decimal(account['credit_limit']) - Decimal(balance)), account['currency']))
                months.append(record)
            cursor += timedelta(days=1)
        if account['product'] not in DEBT:
            continue
        for cut in house.cuts:
            if cut['account'] != account['id'] or cut['duplicate'] or cut['overlap']:
                continue
            start, end = (date.fromisoformat(cut[k]) for k in ('period_start', 'period_end'))
            due = end + timedelta(days=21)
            owed = max(Decimal(0), Decimal(cut['closing']))
            minimum = min(owed, max(Decimal(account['minimum_floor']), owed * Decimal(account['minimum_percent'])))
            minimum = Decimal(money(minimum, account['currency']))
            payments = [r for r in rows if r['kind'] == 'card_payment' and end.isoformat() < r['post_date'] <= due.isoformat() and Decimal(r['amount']) > 0]
            paid = sum((Decimal(r['amount']) for r in payments), Decimal(0))
            outcome = ('not_observed' if due > closed else 'no_balance' if not owed else
                       'full' if paid >= owed else 'minimum_only' if paid == minimum else 'missed' if not paid else 'partial')
            interest = [r for r in rows if r['kind'] == 'interest' and start.isoformat() <= r['post_date'] <= end.isoformat()]
            cycles.append({'id': cut['id'], 'account': account['id'], 'currency': account['currency'],
                           'period_start': start.isoformat(), 'period_end': end.isoformat(), 'due_date': due.isoformat(),
                           'closing_owed_balance': cut['closing'], 'credit_limit': account['credit_limit'],
                           'available_credit': money(max(Decimal(0), Decimal(account['credit_limit']) - Decimal(cut['closing'])), account['currency']),
                           'minimum_due': money(minimum, account['currency']), 'minimum_floor': account['minimum_floor'],
                           'minimum_percent': account['minimum_percent'], 'minimum_rule': 'max_floor_percent_capped_at_nonnegative_owed',
                           'payment_outcome': outcome, 'payment_row_ids': [r['id'] for r in payments],
                           'payments_by_due': money(paid, account['currency']), 'outcome_observed': due <= closed,
                           'interest_row_ids': [r['id'] for r in interest], 'edge_ids': cut['edge_ids']})
    jsonl(root / 'account_months.jsonl', months)
    jsonl(root / 'daily_balances.jsonl', days)
    jsonl(root / 'cycles.jsonl', cycles)
    purchases = [r for r in house.rows if r['amount_sample_scope'] == 'ordinary_merchant_purchase']
    # Profiles are per account. Household totals and payments/purchases ratios
    # are not comparable to those empirical bands.
    metric_account = next((a for a in house.accounts if house.account_profile(a)), house.accounts[0])
    metric_rows = house.by_account[metric_account['id']]
    opened, closed = (date.fromisoformat(metric_account[k]) for k in ('open_date', 'close_date'))
    cursor = opened.replace(day=1)
    monthly_spend, monthly_rows, monthly_medians = [], [], []
    while cursor <= closed:
        end = cursor.replace(day=calendar.monthrange(cursor.year, cursor.month)[1])
        if cursor >= opened and end <= closed:
            selected = [r for r in metric_rows if cursor.isoformat() <= r['post_date'] <= end.isoformat()]
            monthly_rows.append(Decimal(len(selected)))
            monthly_spend.append(sum((-Decimal(r['amount']) for r in selected if Decimal(r['amount']) < 0
                                      and r['kind'] not in {'transfer', 'fx_transfer', 'card_payment', 'balance_transfer'}), Decimal(0)))
            amounts = [-Decimal(r['amount']) for r in selected if Decimal(r['amount']) < 0
                       and r['kind'] in {'purchase', 'subscription', 'housing', 'utilities'}]
            if amounts:
                monthly_medians.append(statistics.median(amounts))
        cursor = (end + timedelta(days=1))
    ratios = [Decimal(c['payments_by_due']) / Decimal(c['closing_owed_balance']) for c in cycles
              if c['account'] == metric_account['id'] and metric_account['product'] == 'credit_card'
              and c['outcome_observed'] and Decimal(c['closing_owed_balance']) > 0]
    def median_or_none(values: list[Decimal]) -> str | None:
        return str(statistics.median(values)) if values else None
    dump(root / 'gate_inputs.json', {'schema': VERSION, 'household': house.hid, 'split': house.spec['split'],
                                    'profile_calibrated': house.spec['profile_source'].startswith('real:'),
                                    'profile_account': metric_account['id'],
                                    'profile_metrics': {'currency': metric_account['currency'], 'monthly_spend': median_or_none(monthly_spend),
                                                       'rows_per_month': median_or_none(monthly_rows),
                                                       'median_purchase_amount': median_or_none(monthly_medians),
                                                       'payment_ratio': median_or_none(ratios)},
                                    'metric_scope': 'selected account; complete calendar-month medians; payments divided by statement owed through observed due dates; null means inapplicable or absent',
                                    'matcher_row_denominator': len(house.rows), 'purchase_row_count': sum(r['kind'] == 'purchase' for r in house.rows),
                                    'duplicate_relation_ids': [l['id'] for l in house.links if l['kind'] == 'duplicate']})
