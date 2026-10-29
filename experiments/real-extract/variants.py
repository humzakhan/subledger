"""Build and check private, work-only real-anchored statement variants.

All source reads, rendered PDFs, extraction artifacts, and receipts stay below
the local private data root. Console output contains only aggregate counts,
opaque IDs, pass/fail, and exception type names.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import random
import re
import runpy
import shutil
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent / 'statement-trial'
DEFAULT_ROOT = Path('/mnt/f/projects/finance-models-data/private/real-v1')
N_DEFAULT = 5
VERSION = 'real-anchored-variants-2'
TIER = 'private-mix'
CENTS = Decimal('0.01')
ALLOWED = {
    ('amex', 'credit-card'): 'amex_cc',
    ('tangerine', 'credit-card'): 'tangerine_cc',
    ('tangerine', 'chequing'): 'tangerine_chq',
}
ACCOUNT_TYPE = {'amex': 'amex-credit-card', 'tangerine-card': 'tangerine-credit-card',
                'tangerine-chequing': 'tangerine-chequing'}
FAKE_WORDS = ('FICTIVA', 'ZORVIA', 'NIMBORA', 'VELTIX', 'QUORALI', 'TAVENOR', 'MIRVEX',
              'BEXONA', 'LUNTRI', 'CAVORIN', 'PAXELI', 'DOVRAN', 'JEXORA', 'KELVAN')
CATEGORY_WORD = {
    'Income': 'INCOME', 'Internal transfer': 'TRANSFER', 'Credit card payment': 'PAYMENT',
    'Groceries': 'MARKET', 'Dining & coffee': 'CAFE', 'Transportation': 'TRANSIT',
    'Fuel': 'FUEL', 'Shopping & retail': 'RETAIL', 'Housing': 'HOUSING',
    'Utilities & telecom': 'UTILITY', 'Subscriptions & software': 'SUBSCRIPTION',
    'Entertainment': 'ENTERTAINMENT', 'Travel': 'TRAVEL', 'Health & pharmacy': 'HEALTH',
    'Personal care': 'PERSONAL', 'Education': 'EDUCATION', 'Insurance': 'INSURANCE',
    'Fees & interest': 'SERVICE', 'Government & taxes': 'GOVERNMENT',
    'Gifts & donations': 'GIFT', 'Professional services': 'PROFESSIONAL',
    'Cash & ATM': 'CASH', 'Other': 'GOODS',
}
STOP_IDENTITY = frozenset(('street', 'road', 'avenue', 'qc', 'on', 'canada', 'account', 'card'))
CURRENT_STAGE = 'initialization'


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value: str) -> str:
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold())
                             if not unicodedata.combining(c)).split())


def seed_for(master: str, statement_id: str, n: int) -> tuple[str, random.Random]:
    seed = hashlib.sha256(json.dumps([master, 'variant', statement_id, n],
                                     separators=(',', ':')).encode()).hexdigest()
    return seed, random.Random(int(seed, 16))


def add_months(value: date, months: int) -> date:
    index = value.year * 12 + value.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    day = min(value.day, (date(year + (month == 12), 1 if month == 12 else month + 1, 1)
                          - timedelta(days=1)).day)
    return date(year, month, day)


def month_shift(start: date, end: date, rng: random.Random) -> tuple[date, date, int]:
    months = rng.choice(tuple(range(-48, -1)) + tuple(range(2, 49)))
    candidate = add_months(end, months)
    # Preserve the source closing weekday and cycle length by applying one
    # common whole-week correction to every statement date.
    correction = (end.weekday() - candidate.weekday()) % 7
    if correction > 3:
        correction -= 7
    delta = (candidate + timedelta(days=correction) - end).days
    return start + timedelta(days=delta), end + timedelta(days=delta), months


def money(value: Any) -> Decimal:
    if not isinstance(value, str):
        raise ValueError('money_type')
    result = Decimal(value)
    if not result.is_finite() or abs(result) >= Decimal('10000000'):
        raise ValueError('money_bound')
    return result


def jitter(value: Decimal, rng: random.Random, sigma: float) -> Decimal:
    if value == 0:
        return value
    sign = -1 if value < 0 else 1
    magnitude = abs(value)
    factor = Decimal(str(rng.lognormvariate(-sigma * sigma / 2, sigma)))
    target = (magnitude * factor).quantize(CENTS, rounding=ROUND_HALF_UP)
    if target == magnitude:
        target = max(CENTS, target + Decimal(rng.choice((-1, 1))) * Decimal('1.00'))
    if target == magnitude:
        target += Decimal('0.01')
    # Preserve the original cent ending (price style) while changing dollars.
    if magnitude >= Decimal('1.00') and target >= Decimal('1.00'):
        cents = magnitude % Decimal('1.00')
        target = (target // Decimal('1.00')) + cents
        if target == magnitude:
            target += Decimal('1.00')
    return target.copy_negate() if sign < 0 else target


def pseudo_token(source: str, rng: random.Random) -> str:
    # Replace letters with fictional glyphs of a similar visual width. Using
    # only I/L kept character counts but collapsed real-width descriptors into
    # one-line rows, changing Tangerine's row density and pagination.
    narrow_upper, medium_upper, wide_upper = 'I', 'ABCDEFGHJKLNPQRSTUVXYZ', 'MW'
    narrow_lower, medium_lower, wide_lower = 'iljtf', 'abcdefghknopqrsuvxyz', 'mw'
    out = []
    for char in source:
        if char.isalpha():
            lower = char.islower()
            folded = char.casefold()
            narrow = 'iljtf' if lower else 'IJLT'
            wide = 'mw' if lower else 'MW'
            if folded in narrow.casefold():
                pool = narrow_lower if lower else narrow_upper
            elif folded in wide.casefold():
                pool = wide_lower if lower else wide_upper
            else:
                pool = medium_lower if lower else medium_upper
            alternatives = pool.replace(char, '')
            if alternatives:
                pool = alternatives
            out.append(rng.choice(pool))
        elif char.isdigit():
            out.append(str(rng.randrange(10)))
        else:
            out.append(char)
    return ''.join(out)


def fake_descriptor(source: str, category: str, rng: random.Random) -> str:
    # Preserve separators, token lengths, letter case, and digit-run positions.
    chunks = re.split(r'([A-Za-zÀ-ÿ]+|\d+)', source)
    output = []
    first = True
    for chunk in chunks:
        if not chunk:
            continue
        if chunk.isalpha():
            replacement = pseudo_token(chunk, rng)
            output.append(replacement)
            first = False
        elif chunk.isdigit():
            output.append(''.join(str(rng.randrange(10)) for _ in chunk))
        else:
            output.append(chunk)
    value = ''.join(output).strip() or 'FICTIVA'
    return value[:200]


def fictional_identity(rng: random.Random, ordinal: int) -> tuple[str, list[dict[str, str]]]:
    a = FAKE_WORDS[ordinal % len(FAKE_WORDS)]
    b = FAKE_WORDS[(ordinal * 5 + 3) % len(FAKE_WORDS)]
    first = f'{a} {b}'
    return first, [{'holder': first, 'last4': f'{rng.randrange(10000):04d}'}]


def date_value(row: dict[str, Any], keys: tuple[str, ...], offset: int) -> str:
    for key in keys:
        if row.get(key):
            return (date.fromisoformat(row[key]) + timedelta(days=offset)).isoformat()
    raise ValueError('date_missing')


def category_for(source_id: str, row_index: int, ledger_rows: list[dict[str, Any]],
                 labels: dict[str, dict[str, Any]]) -> str:
    source_row = f'{source_id}:{row_index}'
    matches = [r for r in ledger_rows if r.get('split') == 'work' and any(
        ref.get('source_id') == source_id and ref.get('row_id') == source_row
        for ref in r.get('source_refs', []))]
    if len(matches) != 1:
        raise ValueError('category_row_link')
    label = labels.get(matches[0]['txn_id'])
    category = label.get('category') if label else None
    if category not in CATEGORY_WORD:
        raise ValueError('category_missing')
    return category


def kind_direction(tx: dict[str, Any], account: str, category: str) -> tuple[str, str]:
    kind = str(tx.get('kind') or '').casefold()
    amount = money(tx['amount'])
    if account == 'chequing':
        direction = 'credit' if amount >= 0 else 'debit'
        if kind in {'interest_income', 'interest'} and direction == 'credit':
            return 'interest', direction
        return ('deposit' if direction == 'credit' else 'withdrawal'), direction
    direction = 'credit' if amount < 0 else 'debit'
    if kind in {'payment', 'payments', 'card_payment'} or category == 'Credit card payment':
        return 'card_payment', 'credit'
    if kind in {'interest'}:
        return 'interest', 'debit'
    if kind in {'fee', 'fees', 'fee_fx', 'nsf'}:
        return 'fee', 'debit'
    if kind in {'reward', 'rewards'}:
        return 'reward', 'credit'
    if kind in {'refund'} or direction == 'credit' and kind not in {'reward', 'rewards'}:
        return 'refund', 'credit'
    return 'purchase', direction


def row_template(tx: dict[str, Any], account: str, category: str, family: str,
                 rng: random.Random, offset: int, sigma: float) -> dict[str, Any]:
    kind, direction = kind_direction(tx, account, category)
    if family == 'tangerine_cc':
        # Keep the source extractor's transaction class. The Tangerine work
        # sources contain no FX rows, so category labels must not synthesize
        # payments/rewards/credits or any foreign-currency detail.
        source_kind = str(tx.get('kind') or '').casefold()
        source_amount = money(tx['amount'])
        kind = {'purchases': 'purchase', 'purchase': 'purchase',
                'credits': 'refund', 'credit': 'refund', 'refund': 'refund',
                'payments': 'payment', 'payment': 'payment', 'card_payment': 'payment',
                'interest': 'interest', 'fees': 'fee', 'fee': 'fee',
                'rewards': 'reward', 'reward': 'reward'}.get(source_kind, 'refund' if source_amount < 0 else 'purchase')
        direction = 'credit' if source_amount < 0 or kind in {'payment', 'reward', 'refund'} else 'debit'
    source_amount = money(tx['amount'])
    shown = jitter(abs(source_amount), rng, sigma)
    descriptor = str(tx['description'])
    # Foreign-currency evidence is represented only by source-side parser
    # metadata. It must not survive as a disguised numeric suffix in a variant.
    for fx in tx.get('foreign_currency', []):
        raw = fx.get('raw')
        if isinstance(raw, str) and raw:
            descriptor = descriptor.replace(raw, '')
    descriptor = ' '.join(descriptor.split())
    if tx.get('foreign_currency'):
        descriptor = re.sub(r'(?i)\b(?:united states dollars?|us dollars?|euros?|pound sterling)\b.*$', '', descriptor)
        descriptor = descriptor.split('@', 1)[0]
    descriptor = re.sub(r'(?i)[A-Za-z .]{2,}?\s*[+\-−–]?\s*\d[\d,]*\.\d{2}\s*@\s*\d+\.\d+', '', descriptor)
    descriptor = ' '.join(descriptor.split())
    row: dict[str, Any] = {
        'trans_date': date_value(tx, ('transaction_date',), offset),
        'post_date': date_value(tx, ('posting_date', 'transaction_date'), offset),
        'description': fake_descriptor(descriptor, category, rng),
        'amount': f'{abs(shown):.2f}', 'direction': direction, 'kind': kind,
        'category': category, 'fx': None,
        '_source_amount': f'{abs(source_amount):.2f}',
    }
    if account == 'credit-card' and family != 'tangerine_cc' and tx.get('foreign_currency'):
        source_fx = tx['foreign_currency'][0]
        currency = source_fx.get('currency') if source_fx.get('currency') in {'USD', 'EUR', 'GBP'} else 'USD'
        if family == 'amex_cc' and currency == 'GBP':
            currency = 'USD'
        if family == 'tangerine_cc' and currency == source_fx.get('currency'):
            rate = Decimal(str(source_fx['rate']))
            foreign_amount = abs(jitter(money(str(source_fx['amount'])), rng, sigma))
            posted_amount = (foreign_amount * rate).quantize(CENTS, rounding=ROUND_HALF_UP)
            row['amount'] = f'{posted_amount:.2f}'
            row['fx'] = {'currency': currency, 'amount': f'{foreign_amount:.2f}',
                         'rate': format(rate, 'f')}
        else:
            # The foreign amount and posted amount are both fictionalized. A
            # 1:1 rate keeps the renderer's exact two-place FX equation.
            row['fx'] = {'currency': currency, 'amount': row['amount'], 'rate': '1.0000'}
    if account == 'credit-card':
        if kind in {'card_payment', 'payment'}:
            row['description'] = 'PAYMENT - ' + row['description']
        elif kind == 'interest':
            row['description'] = 'PURCHASE INTEREST ' + row['description']
        elif kind == 'fee':
            row['description'] = 'ANNUAL FEE ' + row['description']
        elif kind == 'reward':
            row['description'] = 'MONEY-BACK REWARD ' + row['description']
    # The independent extractor recognizes FX anywhere in a descriptor, so
    # clear any residual marker after all activity prefixes have been applied.
    row['description'] = row['description'].split('@', 1)[0].strip()
    row['description'] = re.sub(r'(?i)\b(?:united states dollars?|us dollars?|euros?|pound sterling)\b.*$', '', row['description']).strip()
    if account != 'chequing':
        row.update(card=0, reward='$0.00', reward_category='Other')
    return row


def source_identity_tokens(source: dict[str, Any]) -> tuple[set[str], set[str], list[str]]:
    account_values = [str(source.get('statement', {}).get('account_number') or '')]
    account_values.extend(str(s.get('account_number') or '') for s in source.get('account_sections', []))
    identity_values: list[str] = []
    for item in source.get('other_text', []):
        if item.get('type') in {'address', 'header'} and isinstance(item.get('text'), str):
            identity_values.append(item['text'])
    for key, value in source.get('statement', {}).get('field_evidence', {}).items():
        if any(term in key.casefold() for term in ('name', 'address', 'member', 'holder')):
            if isinstance(value, dict) and isinstance(value.get('raw'), str):
                identity_values.append(value['raw'])
    nums = {re.sub(r'\D', '', v) for v in account_values if re.sub(r'\D', '', v)}
    tokens = {canonical(token) for value in identity_values for token in re.findall(r'[^\W_]+', value)
              if len(token) >= 4 and canonical(token) not in STOP_IDENTITY}
    return nums, tokens, account_values + identity_values


def assert_no_source_leak(source: dict[str, Any], truth: dict[str, Any]) -> None:
    nums, tokens, exact = source_identity_tokens(source)
    output_identity = [truth.get('identity', ''), truth.get('address', '')]
    output_identity.extend(c.get('holder', '') for c in truth.get('cards', []))
    for account in truth.get('accounts', []):
        output_identity.extend((account.get('account_number', ''),))
    output_identity.append(truth.get('account_number', ''))
    identity_text = canonical(' '.join(v for v in output_identity if isinstance(v, str)))
    for value in exact:
        normalized = canonical(value)
        if len(normalized) >= 4 and normalized in identity_text:
            raise ValueError('identity_exact_leak')
    for token in tokens:
        if re.search(r'(?<!\w)' + re.escape(token) + r'(?!\w)', identity_text):
            raise ValueError('identity_token_leak')
    for number in nums:
        if len(number) >= 4 and number in re.sub(r'\D', '', identity_text):
            runs = re.findall(r'\d{4,}', identity_text)
            if any(number in run for run in runs):
                raise ValueError('account_number_leak')
    source_descriptions = [canonical(t.get('description', '')) for t in source['transactions']]
    variant_descriptions = [canonical(r['description']) for r in truth.get('rows', [])]
    for account in truth.get('accounts', []):
        variant_descriptions.extend(canonical(r['description']) for r in account['rows'])
    if any(d and d == v for d in source_descriptions for v in variant_descriptions):
        raise ValueError('merchant_descriptor_leak')


def derive_card(truth: dict[str, Any], source: dict[str, Any], rng: random.Random,
                identity_name: str, cards: list[dict[str, str]]) -> None:
    rows = truth['rows']
    # Amex and Tangerine share card sign arithmetic; renderer recomputes its
    # printed category totals from row kinds. Preserve the source opening balance
    # only after independent jitter, then derive the closing amount from rows.
    source_open = next((s.get('value') for s in source['summary']
                        if s.get('field') in {'previous_balance', 'opening_balance'} and s.get('value')), None)
    opening = abs(jitter(abs(money(str(source_open or '100.00'))), rng, .15))
    truth['previous'] = f'{opening:.2f}'
    balance = opening + sum((money(r['amount']) * (1 if r['direction'] == 'debit' else -1)
                             for r in rows), Decimal(0))
    if balance < 0:
        # The exact-layout templates require nonnegative card balances. Reverse
        # payment magnitude is bounded by the fictional opening balance.
        truth['previous'] = f'{opening + abs(balance) + Decimal("10.00"):.2f}'
        balance = money(truth['previous']) + sum((money(r['amount']) *
            (1 if r['direction'] == 'debit' else -1) for r in rows), Decimal(0))
    if balance < 0:
        raise ValueError('negative_card_balance')
    truth['new_balance'] = f'{balance:.2f}'
    truth['cards'] = cards
    truth['account_number'] = f'FICT {rng.randrange(10000, 99999)} {rng.randrange(10000, 99999)}'
    truth['credit_limit'] = f'{max(Decimal("1000.00"), (balance * Decimal("1.5")).quantize(CENTS)):.2f}'
    truth['available'] = f'{max(Decimal(0), money(truth["credit_limit"]) - balance):.2f}'
    truth['cash_limit'] = f'{(money(truth["credit_limit"]) / 10).quantize(CENTS):.2f}'
    truth['available_cash'] = truth['cash_limit']
    truth['minimum'] = f'{min(balance, max(Decimal("10.00"), (balance * Decimal("0.03")).quantize(CENTS))):.2f}'
    truth['points_previous'] = rng.randrange(100, 9000)
    truth['points_earned'] = sum(1 for r in rows if r.get('category') in {'Groceries', 'Dining & coffee'})


def make_truth(source: dict[str, Any], family: str, category_by_row: dict[int, str],
               seed: str, rng: random.Random, sigma: float, row_edits: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    global CURRENT_STAGE
    CURRENT_STAGE = 'period'
    start = date.fromisoformat(source['statement']['period_start'])
    end = date.fromisoformat(source['statement']['period_end'])
    shifted_start, shifted_end, months = month_shift(start, end, rng)
    offset = (shifted_end - end).days
    account_kind = source['account']
    identity_name, cards = fictional_identity(rng, int(seed[:8], 16))
    truth: dict[str, Any] = {
        'schema': 'statement-truth-3', 'fictional': True, 'language': 'en', 'currency': 'CAD',
        'product': 'chequing' if account_kind == 'chequing' else 'credit_card',
        'period_start': shifted_start.isoformat(), 'period_end': shifted_end.isoformat(),
        'rows': [], 'cards': cards, 'identity': identity_name,
        'address': '999 FICTIVA LANE, EXAMPLE CITY QC A0A 0A0',
    }
    CURRENT_STAGE = 'row-conversion'
    rows = [row_template(tx, account_kind, category_by_row[tx['row_index']], family, rng, offset, sigma)
            for tx in source['transactions']]
    same_amounts = sum(money(row['_source_amount']) == money(row['amount']) for row in rows)
    if rows and same_amounts / len(rows) > .20:
        raise ValueError('amount_jitter_guard')
    # Drop a seeded 0–10% of existing rows, retaining at least one row.
    drop_n = min(max(0, len(rows) - 1), int(len(rows) * rng.uniform(0, .10))) if row_edits else 0
    dropped = set(rng.sample(range(len(rows)), drop_n)) if drop_n else set()
    rows = [row for i, row in enumerate(rows) if i not in dropped]
    # Add zero or more fictional rows using the same category mix, constrained
    # to at most 10% of the source row count.
    add_n = int(len(source['transactions']) * rng.uniform(0, .10)) if row_edits else 0
    mix = list(category_by_row.values())
    for i in range(add_n):
        template = rng.choice(source['transactions'])
        category = rng.choice(mix)
        tx = dict(template)
        tx['description'] = fake_descriptor(str(template['description']), category, rng)
        rows.append(row_template(tx, account_kind, category, rng, offset, sigma))
    rows.sort(key=lambda r: (r['post_date'], r['trans_date']))
    if account_kind == 'chequing':
        CURRENT_STAGE = 'account-layout'
        sections = source.get('account_sections', [])
        if len(sections) != 2:
            raise ValueError('chequing_sections')
        accounts = []
        for i, section in enumerate(sections):
            selected_source = [t for t in source['transactions'] if t.get('section') == section['id']]
            selected = [row_template(tx, account_kind, category_by_row[tx['row_index']], family, rng, offset, sigma)
                        for tx in selected_source]
            if selected:
                same = sum(money(row['_source_amount']) == money(row['amount']) for row in selected)
                if same / len(selected) > .20:
                    raise ValueError('amount_jitter_guard')
                drop_n = min(max(0, len(selected) - 1), int(len(selected) * rng.uniform(0, .10))) if row_edits else 0
                drop = set(rng.sample(range(len(selected)), drop_n)) if drop_n else set()
                selected = [row for j, row in enumerate(selected) if j not in drop]
                add_n = int(len(selected_source) * rng.uniform(0, .10)) if row_edits else 0
                for _ in range(add_n):
                    template = rng.choice(selected_source)
                    category = rng.choice([category_by_row[t['row_index']] for t in selected_source])
                    selected.append(row_template(template, account_kind, category, family, rng, offset, sigma))
            selected.sort(key=lambda r: (r['trans_date'], r['post_date']))
            source_open = next((s.get('value') for s in source['summary']
                                if s.get('field') == 'opening_balance' and s.get('section') == section['id']
                                and s.get('value')), None)
            opening = abs(jitter(abs(money(str(source_open or ('1000.00' if i == 0 else '1750.00')))), rng, .15))
            deficit = Decimal(0)
            running_delta = Decimal(0)
            for row in selected:
                running_delta += money(row['amount']) * (1 if row['direction'] == 'credit' else -1)
                deficit = max(deficit, -running_delta)
            if opening < deficit + Decimal('10.00'):
                opening = deficit + Decimal('10.00')
            balance = opening
            for row in selected:
                signed = money(row['amount']) * (1 if row['direction'] == 'credit' else -1)
                balance += signed
                if balance < 0:
                    raise ValueError('negative_chequing_balance')
                row['balance'] = f'{balance:.2f}'
            for row in selected:
                row.pop('_source_amount', None)
            accounts.append({'product': 'chequing', 'account_number': f'FICT {rng.randrange(10000, 99999)}',
                             'opening': f'{opening:.2f}', 'closing': f'{balance:.2f}', 'rows': selected})
        truth['accounts'] = accounts
        truth['product'] = 'chequing'
    else:
        CURRENT_STAGE = 'card-arithmetic'
        for row in rows:
            row.pop('_source_amount', None)
        truth['rows'] = rows
        derive_card(truth, source, rng, identity_name, cards)
        truth['due_date'] = (shifted_end + timedelta(days=21)).isoformat()
        truth['apr_purchase'] = '19.99'
        truth['apr_cash'] = '21.99'
    knobs = {'amount_sigma': sigma, 'month_shift': months, 'dropped_rows': len(dropped),
             'added_rows': add_n, 'row_edit_rate': (len(dropped) + add_n) / max(1, len(source['transactions']))}
    CURRENT_STAGE = 'leakage-guard'
    assert_no_source_leak(source, truth)
    CURRENT_STAGE = 'transform-complete'
    return truth, knobs


def source_records(root: Path) -> list[dict[str, Any]]:
    manifest = [json.loads(line) for line in (root / 'manifest.jsonl').read_text(encoding='utf-8').splitlines()
                if line.strip()]
    if len(manifest) > 1000 or len({r.get('id') for r in manifest}) != len(manifest):
        raise ValueError('manifest_contract')
    selected = [r for r in manifest if r.get('split') == 'work' and r.get('kind') == 'pdf']
    if not selected or any(r.get('split') != 'work' for r in selected):
        raise ValueError('work_sources_missing')
    if any(r.get('split') == 'holdout' and r in selected for r in manifest):
        raise ValueError('holdout_source')
    return selected


def load_categories(root: Path, ledger_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    labels = {}
    path = root / 'labels' / 'categories.jsonl'
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                if row.get('split') == 'work' and row.get('txn_id'):
                    labels[row['txn_id']] = row
    if not labels:
        raise ValueError('categories_missing')
    if any(row.get('split') != 'work' for row in ledger_rows if row['txn_id'] in labels and row.get('statement_id')):
        raise ValueError('holdout_labels')
    return labels


def extract_source(root: Path, record: dict[str, Any]) -> dict[str, Any]:
    path = root / 'extracted' / record['bank'] / record['account'] / (record['id'] + '.json')
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('source_boundary')
    source = json.loads(path.read_text(encoding='utf-8'))
    if source.get('schema') != 'real-statement-1' or source.get('split') != 'work' or source.get('id') != record['id']:
        raise ValueError('source_identity')
    return source


def build(root: Path, master: str, n_variants: int, sigma: float,
          replace_existing: bool = False, row_edits: bool = True) -> dict[str, Any]:
    if not root.resolve().is_relative_to(DEFAULT_ROOT.resolve()) or not (1 <= n_variants <= 30):
        raise ValueError('private_root_or_count')
    synthetic = root.parents[1] / 'synthetic'
    public = root / 'v3-public'
    if public.exists() or (synthetic.exists() and any(synthetic.glob('v3-public*'))):
        raise ValueError('public_tier_guard')
    ledger_rows = runpy.run_path(str(HERE / 'ledger_common.py'))['read_jsonl'](root / 'ledger' / 'amex-credit-card.jsonl')
    for account in ('tangerine-credit-card', 'tangerine-chequing-01', 'tangerine-chequing-02'):
        path = root / 'ledger' / (account + '.jsonl')
        if path.exists():
            ledger_rows.extend(runpy.run_path(str(HERE / 'ledger_common.py'))['read_jsonl'](path))
    labels = load_categories(root, ledger_rows)
    records = source_records(root)
    if str(TRIAL) not in sys.path:
        sys.path.insert(0, str(TRIAL))
    render_api = runpy.run_path(str(TRIAL / 'reallike_render.py'))
    output = root / 'variants'
    output.mkdir(parents=True, exist_ok=True)
    runtime = output / '.runtime'
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir()
    manifest_rows = []
    receipts = {}
    source_ids = {r['id'] for r in records}
    failures: Counter[str] = Counter()
    types: dict[str, str] = {}
    for record in records:
        stage = 'source'
        current_variant_id: str | None = None
        try:
            source = extract_source(root, record)
            family = ALLOWED[(record['bank'], record['account'])]
            stage = 'category'
            cats = {tx['row_index']: category_for(record['id'], tx['row_index'], ledger_rows, labels)
                    for tx in source['transactions']}
            for index in range(n_variants):
                stage = 'transform'
                seed, rng = seed_for(master, record['id'], index)
                variant_id = hashlib.sha256(f'{record["id"]}:{index}:{seed}'.encode()).hexdigest()[:20]
                current_variant_id = variant_id
                truth, knobs = make_truth(source, family, cats, seed, rng, sigma, row_edits)
                truth['tier'] = TIER
                folder = output / variant_id
                truth_path = folder / 'truth.json'
                truth_text = json.dumps(truth, ensure_ascii=False, indent=2) + '\n'
                expected_truth_hash = hashlib.sha256(truth_text.encode('utf-8')).hexdigest()
                reused_receipt = None
                if folder.exists():
                    if replace_existing:
                        if folder.parent.resolve() != output.resolve() or not re.fullmatch(r'[0-9a-f]{20}', folder.name):
                            raise ValueError('variant_output_boundary')
                        shutil.rmtree(folder)
                        folder.mkdir()
                        truth_path.write_text(truth_text, encoding='utf-8')
                    else:
                    # Resume only the exact incomplete artifact created by a
                    # prior interrupted run; refuse pre-existing completed data.
                        existing = list(folder.iterdir())
                        sidecar_path = folder / 'variant.json'
                        receipt_path = folder / 'variant.truth.json'
                        if (sidecar_path.is_file() and receipt_path.is_file() and truth_path.is_file()
                                and digest(truth_path) == expected_truth_hash):
                            prior = json.loads(sidecar_path.read_text(encoding='utf-8'))
                            if (prior.get('source_statement_id') == record['id'] and prior.get('seed') == seed
                                    and prior.get('tier') == TIER and prior.get('truth_sha256') == expected_truth_hash):
                                reused_receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
                            else:
                                raise FileExistsError('variant_exists')
                        elif existing != [truth_path] or not truth_path.is_file() or digest(truth_path) != expected_truth_hash:
                            raise FileExistsError('variant_exists')
                else:
                    folder.mkdir()
                    truth_path.write_text(truth_text, encoding='utf-8')
                pdf_path = folder / 'variant.pdf'
                stage = 'render'
                if reused_receipt is not None:
                    receipt = reused_receipt
                else:
                    receipt = render_api['render'](family, truth, pdf_path)
                    sidecar = {'schema': VERSION, 'tier': TIER, 'source_statement_id': record['id'],
                               'variant_id': variant_id, 'seed': seed, 'knobs': knobs,
                               'account_type': record['bank'] + '-' + record['account'],
                               'source_split': 'work', 'source_manifest_sha256': digest(root / 'manifest.jsonl'),
                               'truth_sha256': digest(truth_path), 'pdf_sha256': digest(pdf_path)}
                    (folder / 'variant.json').write_text(json.dumps(sidecar, indent=2) + '\n', encoding='utf-8')
                # Runtime-only copies keep every extractor input/output under private/.
                raw_rel = Path('raw') / record['bank'] / record['account'] / (variant_id + '.pdf')
                staged_pdf = runtime / raw_rel
                staged_pdf.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(pdf_path, staged_pdf)
                manifest_rows.append({'id': variant_id[:12], 'split': 'work', 'kind': 'pdf',
                    'bank': record['bank'], 'account': record['account'], 'raw_path': raw_rel.as_posix(),
                    'sha256': digest(staged_pdf), 'statement_date': truth['period_end'],
                    'period_start': truth['period_start'], 'period_end': truth['period_end']})
                receipts[variant_id] = receipt
                types[variant_id] = record['bank'] + '-' + record['account']
        except Exception as exc:
            opaque = hashlib.sha256(str(record.get('id', 'unknown')).encode()).hexdigest()[:20]
            failures[type(exc).__name__] += 1
            print(f'fail\t{type(exc).__name__}\t{current_variant_id or opaque}\t{CURRENT_STAGE if stage == "transform" else stage}', file=sys.stderr)
    (runtime / 'manifest.jsonl').write_text(''.join(json.dumps(r, separators=(',', ':')) + '\n'
                                                      for r in manifest_rows), encoding='utf-8')
    (runtime / 'extracted').mkdir(exist_ok=True)
    extract_api = runpy.run_path(str(HERE / 'extract.py'))
    validate_api = runpy.run_path(str(HERE / 'validate.py'))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        extractor_rc = extract_api['run'](runtime, 'work')
        validation_rc = validate_api['run'](runtime, 'work')
    exact = Counter()
    reconcile = Counter()
    reconciliation_disagreements = 0
    leakage = Counter()
    exact_failures: Counter[str] = Counter()
    mismatch_fields: Counter[str] = Counter()
    mismatch_fields_by_account: dict[str, Counter[str]] = defaultdict(Counter)
    reconciliation_fields: Counter[str] = Counter()
    failure_ids: dict[str, list[str]] = defaultdict(list)
    trial_api = runpy.run_path(str(TRIAL / 'reallike_trial.py'))
    manifest_by_id = {r['id']: r for r in manifest_rows}
    for variant_id, receipt in receipts.items():
        opaque = manifest_by_id[variant_id[:12]]['id']
        try:
            extracted = json.loads((runtime / 'extracted' / types[variant_id].split('-')[0] /
                                    ('credit-card' if types[variant_id].endswith('credit-card') else 'chequing') /
                                    (opaque + '.json')).read_text(encoding='utf-8'))
            validation = json.loads((runtime / 'validation' / (opaque + '.json')).read_text(encoding='utf-8'))
            direct_reconcile = validate_api['reconcile'](extracted)
            recorded_reconcile = validation.get('reconcile', {}).get('pass')
            reconciliation_disagreements += int(recorded_reconcile is not direct_reconcile.get('pass'))
            comparison = trial_api['compare'](receipt['expected_extraction'], extracted)
            is_exact = not trial_api['mismatch_for'](comparison)
            exact[types[variant_id]] += int(is_exact)
            if not is_exact:
                paths = [key.removeprefix('mismatch:') for key in comparison if key.startswith('mismatch:')]
                for path in paths:
                    components = path.split('.')
                    field = components[-1]
                    if field in {'missing', 'count', 'extra', 'truth'} and len(components) > 1:
                        field = components[-2]
                    if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', field):
                        mismatch_fields[field] += 1
                        mismatch_fields_by_account[types[variant_id]][field] += 1
                parts = [path.split('.') for path in paths]
                groups = {part[1].removesuffix('[]') if len(part) > 1 and part[0] == 'truth'
                          else part[0] if part else 'projection' for part in parts}
                for group in groups or {'projection'}:
                    error_type = {'statement': 'StatementMismatchError', 'transactions': 'TransactionMismatchError',
                                  'summary': 'SummaryMismatchError', 'account_sections': 'AccountSectionMismatchError'}.get(
                                      group, 'ProjectionMismatchError')
                    exact_failures[error_type] += 1
                    failure_ids[error_type].append(variant_id)
                    print(f'failure\t{error_type}\t{variant_id}', file=sys.stderr)
            reconcile[types[variant_id]] += int(direct_reconcile.get('pass') is True)
            if direct_reconcile.get('pass') is not True:
                failure_ids['ReconciliationError'].append(variant_id)
                print(f'failure\tReconciliationError\t{variant_id}', file=sys.stderr)
                for reason in direct_reconcile.get('reasons', []):
                    field = {'balance_mismatch': 'amount', 'balance_missing': 'previous_balance',
                             'amount_unparsed': 'amount', 'running_balance_mismatch': 'running_balance'}.get(reason)
                    if field:
                        reconciliation_fields[field] += 1
            leakage[types[variant_id]] += 1
        except Exception as exc:
            failures[type(exc).__name__] += 1
            failure_ids[type(exc).__name__].append(variant_id)
            print(f'fail\t{type(exc).__name__}\t{opaque}', file=sys.stderr)
    summary = {'variants': dict(Counter(types.values())), 'leakage_guard_pass': sum(leakage.values()),
               'leakage_guard_fail': sum(Counter(types.values()).values()) - sum(leakage.values()),
               'extractor_exact_match': dict(exact), 'reconciliation_pass': dict(reconcile),
               'exact_failure_types': dict(exact_failures),
               'mismatch_field_counts': dict(mismatch_fields),
               'mismatch_fields_by_account': {k: dict(v) for k, v in mismatch_fields_by_account.items()},
               'reconciliation_field_counts': dict(reconciliation_fields),
               'failure_ids_by_type': dict(failure_ids),
               'extractor_rc': extractor_rc, 'validation_rc': validation_rc,
               'reconciliation_disagreements': reconciliation_disagreements,
               'failure_types': dict(failures), 'source_statement_count': len(source_ids),
               'variant_count': len(receipts), 'schema': VERSION}
    (output / 'pilot-report.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f"pass\tvariants\t{summary['variant_count']}")
    for key, value in sorted(summary['variants'].items()):
        print(f'count\t{key}\t{value}')
    print(f"count\tleakage_guard_pass\t{summary['leakage_guard_pass']}")
    print(f"count\tleakage_guard_fail\t{summary['leakage_guard_fail']}")
    for key, value in sorted(exact.items()):
        print(f'count\textractor_exact_match\t{key}\t{value}')
    for key, value in sorted(reconcile.items()):
        print(f'count\treconciliation_pass\t{key}\t{value}')
    print(f'count\treconciliation_disagreements\t{reconciliation_disagreements}')
    for key, value in sorted(mismatch_fields.items()):
        print(f'mismatch_field\t{key}\t{value}')
    for account, fields in sorted(mismatch_fields_by_account.items()):
        for key, value in sorted(fields.items()):
            print(f'mismatch_field\t{account}\t{key}\t{value}')
    for key, value in sorted(reconciliation_fields.items()):
        print(f'reconciliation_field\t{key}\t{value}')
    for key, value in sorted(failures.items()):
        print(f'failure\t{key}\t{value}')
    if extractor_rc or validation_rc:
        print('fail\textractor_or_validation')
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--master-seed', required=True)
    parser.add_argument('--n', type=int, default=N_DEFAULT)
    parser.add_argument('--sigma', type=float, default=.15)
    parser.add_argument('--replace-existing', action='store_true')
    parser.add_argument('--no-row-edits', action='store_true')
    args = parser.parse_args()
    started = time.monotonic()
    try:
        result = build(args.root, args.master_seed, args.n, args.sigma, args.replace_existing,
                       not args.no_row_edits)
        print(f'count\twall_seconds\t{time.monotonic() - started:.3f}')
        return int(result['extractor_rc'] != 0 or result['validation_rc'] != 0 or
                   result['leakage_guard_fail'] != 0 or sum(result['extractor_exact_match'].values()) != result['variant_count'])
    except Exception as exc:
        print(f'fail\t{type(exc).__name__}\tunknown', file=sys.stderr)
        print(f'count\twall_seconds\t{time.monotonic() - started:.3f}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
