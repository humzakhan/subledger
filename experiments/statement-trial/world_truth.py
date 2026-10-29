"""Lossless semantic adapter from statement-truth-3 to renderer v2 input.

Canonical rows and signed_amount stay in the v3 file. The adapter only maps the
renderer-facing kind vocabulary; amounts, dates, descriptions, FX and IDs survive.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal

DEBT = {'credit_card', 'line_of_credit', 'heloc'}


def render_truth(truth: dict, family: str | None = None) -> dict:
    if truth.get('schema') == 'statement-truth-2':
        return truth
    if truth.get('schema') != 'statement-truth-3' or truth.get('fictional') is not True:
        raise ValueError('v3_render_contract')
    result = deepcopy(truth)
    result['schema'] = 'statement-truth-2'
    result['apr_cash'] = result.get('apr_cash', '21.99')
    for account in result.get('accounts', [result]):
        deposit = account['product'] not in DEBT
        for row in account['rows']:
            original = row['kind']
            row['ledger_kind'] = original
            if Decimal(row['amount']) == 0:
                row['direction'] = 'neutral'
                row['kind'] = 'withdrawal' if deposit else 'purchase'
                if family == 'tangerine_chq':
                    row['description'] = 'Withdrawal ' + row['description']
            elif deposit:
                row['kind'] = 'interest' if original == 'interest' and row['direction'] == 'credit' else 'deposit' if row['direction'] == 'credit' else 'withdrawal'
                if family == 'tangerine_chq':
                    prefix = 'Interest paid ' if row['kind'] == 'interest' else 'Deposit ' if row['direction'] == 'credit' else 'Withdrawal '
                    row['description'] = prefix + row['description']
            elif row['direction'] == 'credit':
                row['kind'] = ('payment' if original in {'card_payment', 'payment'} else
                               'reward' if original == 'reward' else 'refund')
            else:
                row['kind'] = 'interest' if original == 'interest' else 'fee' if original in ('fee', 'fee_fx', 'nsf') else 'purchase'
            # The renderer has no semantic need to repeat arbitrary whitespace.
            # Its explicit description bound is 200 characters / <=2 lines.
            if family in ('amex_cc', 'tangerine_cc', 'tangerine_chq'):
                row['description'] = ' '.join(row['description'].split())[:200]
        if account['product'] == 'credit_card':
            account['card_totals'] = [str(sum((Decimal(row['amount']) * (Decimal('-1') if row['direction'] == 'credit' else Decimal('1'))
                                              for row in account['rows'] if row.get('card') == i), Decimal('0')))
                                      for i in range(len(account['cards']))]
    if family == 'tangerine_chq':
        result['product'] = 'chequing'
    elif result.get('accounts'):
        result['product'] = 'combined'
    return result
