"""Adapters and content-free error features.

Matcher gold: labels/pairs.jsonl, one object per independently reviewed pair:
{pair_id: str, txn_a: str, txn_b: str, label: bool, split: 'work'}.
Both endpoints must exist in the work ledger. Include independently audited
negatives and missed links; recall is conditional on this labelled universe.
Prediction: same pair_id and label, optional numeric confidence; match.py records
with pair_ids/status are also accepted (only status=matched predicts positive).
"""
from __future__ import annotations
from collections import Counter
from decimal import Decimal
import re
from typing import Callable
from .io import Inputs, legacy, statement, unique

CATEGORIES = tuple(legacy('categorize').CATEGORIES)


def category(value: object) -> str | None:
    if value is None or value == '':
        return None
    if value in CATEGORIES:
        return value
    from .taxonomy import L3_TO_REAL
    return L3_TO_REAL.get(value)


def reviewed(root, rows: list[dict], inputs: Inputs) -> list[dict]:
    labels = unique(inputs.read(root / 'labels/categories.jsonl', 'category_suggestions'), 'txn_id')
    sources = unique(rows, 'txn_id')
    queue = inputs.read(root / 'labels/review.csv', 'review', csv_file=True)
    unique(queue, 'txn_id')
    result = []
    for review in queue:
        source = sources[review['txn_id']]
        if review['account'] != source['account'] or review['split'] != source['split']:
            raise ValueError('review_identity')
        if review['reviewed'].strip().casefold() != 'yes':
            continue
        gold = review['corrected_category'].strip() or labels[review['txn_id']]['category']
        if gold not in CATEGORIES:
            raise ValueError('review_category')
        result.append({**source, **{k: v for k, v in labels[source['txn_id']].items() if k.startswith('is_')},
                       'gold': gold})
    return result


def no_ml(rows: list[dict]) -> dict[str, dict]:
    rules = legacy('categorize')
    history: dict[str, list[tuple[str, str, str]]] = {}
    result = {}
    # Do not learn from another row on the same date (ties have no ordering).
    for date in sorted({r['sort_date'] for r in rows}):
        batch = [r for r in rows if r['sort_date'] == date]
        for row in batch:
            key = rules.merchant_key(row['raw_description'])
            known = {c for cycle, group, c in history.get(key, []) if cycle < row['cycle_id'] and group != statement(row)}
            rule = rules.rule(row)
            prediction = next(iter(known)) if len(known) == 1 else rule[0] if rule else None
            result[row['txn_id']] = {'category': prediction, 'method': 'lookup' if len(known) == 1 else 'rule' if rule else 'abstain', 'confidence': 1.0 if prediction else 0.0}
        for row in batch:
            history.setdefault(rules.merchant_key(row['raw_description']), []).append((row['cycle_id'], statement(row), row['gold']))
    return result


def categorizer(rows: list[dict], predictions: list[dict] | Callable) -> list[dict]:
    pred = unique([predictions({k:v for k,v in r.items() if k != 'gold'}) for r in rows] if callable(predictions) else predictions, 'txn_id')
    if set(pred) - {r['txn_id'] for r in rows}:
        raise ValueError('prediction_outside_reviewed_universe')
    out = []
    seen: dict[str, str] = {}
    rules = legacy('categorize')
    for row in sorted(rows, key=lambda r: (r['sort_date'], statement(r))):
        p = pred.get(row['txn_id'], {})
        raw = p.get('category')
        value = category(raw)
        confidence = p.get('confidence')
        if confidence is not None and (type(confidence) not in (float, int) or not 0 <= confidence <= 1):
            raise ValueError('confidence_contract')
        key = rules.merchant_key(row['raw_description'])
        out.append({**row, 'group': statement(row), 'pred': value, 'correct': value == row['gold'],
                    'attempted': raw is not None and raw != '', 'confidence': confidence,
                    'unmapped': raw is not None and raw != '' and value is None,
                    'method': p.get('method') if p.get('method') in {'lookup', 'rule', 'model', 'abstain'} else 'model',
                    'seen_merchant': row.get('seen_merchant', key in seen and seen[key] < row['cycle_id'])})
        seen[key] = min(seen.get(key,row['cycle_id']),row['cycle_id'])
    return out


def matcher(root, ledger: list[dict], predictions: list[dict], inputs: Inputs) -> list[dict]:
    gold = inputs.read(root / 'labels/pairs.jsonl', 'pairs')
    if any(p.get('reviewed') is False or p.get('tier') == 'silver' or p.get('unresolved') for p in gold):
        raise ValueError('unreviewed_pair_gold_refused')
    unique(gold, 'pair_id')
    sources = unique(ledger, 'txn_id')
    parent = {statement(r): statement(r) for r in ledger}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for pair in gold:
        a, b = (statement(sources[pair[k]]) for k in ('txn_a', 'txn_b'))
        parent[find(a)] = find(b)
        if type(pair['label']) is not bool:
            raise ValueError('pair_label_boolean_required')
    by_pair = {tuple(sorted((p['txn_a'], p['txn_b']))): p['pair_id'] for p in gold}
    normalized = []
    for p in predictions:
        if 'pair_ids' in p:
            if len(p['pair_ids']) != 2:
                continue
            key = tuple(sorted(p['pair_ids']))
            if key not in by_pair:
                raise ValueError('unlabelled_predicted_pair')
            p = {'pair_id': by_pair[key], 'label': p['status'] == 'matched', 'confidence': float(p['score']) if p.get('score') else None}
        if type(p['label']) is not bool:
            raise ValueError('pair_prediction_boolean_required')
        normalized.append(p)
    pred = unique(normalized, 'pair_id')
    if set(pred) - {p['pair_id'] for p in gold}:
        raise ValueError('prediction_outside_pair_universe')
    out = []
    for pair in gold:
        p = pred.get(pair['pair_id'], {})
        row = sources[pair['txn_a']]
        out.append({**row, 'group': find(statement(row)), 'gold': pair['label'], 'pred': p.get('label', False),
                    'affected_statements': [statement(sources[pair[k]]) for k in ('txn_a','txn_b')],
                    'correct': p.get('label', False) == pair['label'], 'attempted': p.get('label', False),
                    'confidence': p.get('confidence'), 'method': 'model'})
    return out


def extraction(ledger: list[dict], predictions: list[dict]) -> list[dict]:
    """Multiset matching uses eval_protocol row_key, preserving signed Decimal.

    Predictions: {statement_id, transactions:[{account,posting_date,
    transaction_date,description,amount,currency}], reconciles:bool}.
    Reconciliation is recomputed from balances and signed amounts, never trusted.
    """
    protocol = legacy('eval_protocol')
    pred = unique(predictions, 'statement_id')
    groups = {statement(r) for r in ledger}
    if set(pred) - groups:
        raise ValueError('prediction_outside_statement_universe')
    out = []
    for group in sorted(groups):
        gold = [r for r in ledger if statement(r) == group]
        p = pred.get(group, {})
        values = p.get('transactions', [])
        if not isinstance(values, list):
            raise ValueError('transactions_list_required')
        gc = Counter(protocol.row_key({'account': r['account'], 'posting_date': r['posted_date'],
             'transaction_date': r['txn_date'], 'description': r['raw_description'],
             'amount': r['amount'], 'currency': r['currency']}) for r in gold)
        pc = Counter(protocol.row_key(r) for r in values)
        tp = sum((gc & pc).values())
        # Align nonmonetary identity as a multiset, so wrong signed amounts
        # contribute to the signed-amount denominator instead of disappearing.
        def without_amount(key):
            return key[:2] + key[3:]
        ga, pa = {}, {}
        for key, count in gc.items():
            ga.setdefault(without_amount(key), Counter())[key[2]] += count
        for key, count in pc.items():
            pa.setdefault(without_amount(key), Counter())[key[2]] += count
        aligned = sum(min(sum(v.values()), sum(pa.get(k, {}).values())) for k,v in ga.items())
        signed_correct = sum(sum((v & pa.get(k, Counter())).values()) for k,v in ga.items())
        errors = []
        remaining = pc.copy()
        for source in gold:
            key = protocol.row_key({'account':source['account'],'posting_date':source['posted_date'],
                'transaction_date':source['txn_date'],'description':source['raw_description'],
                'amount':source['amount'],'currency':source['currency']})
            if remaining[key]:
                remaining[key] -= 1
            else:
                errors.append({**source,'gold':'Other','pred':None,'method':'model'})
        remaining_gold = gc.copy()
        for value in values:
            key = protocol.row_key(value)
            if remaining_gold[key]:
                remaining_gold[key] -= 1
            else:
                errors.append({'raw_description':value.get('description','') if isinstance(value,dict) else '',
                    'amount':'0','gold':'Other','pred':None,'method':'model'})
        reconciles = False
        try:
            opening, closing = Decimal(p['opening_balance']), Decimal(p['closing_balance'])
            amounts = [Decimal(r['amount']) for r in values]
            reconciles = all(x.is_finite() for x in [opening, closing, *amounts]) and opening + sum(amounts, Decimal(0)) == closing
        except (KeyError, TypeError, ArithmeticError, ValueError):
            pass
        out.append({**gold[0], 'group': group, 'gold': 'Other', 'pred': None,
                    'correct': gc == pc and reconciles, 'attempted': bool(values), 'method': 'model',
                    '_errors': errors, 'signed_correct': signed_correct, 'aligned': aligned, 'row_tp': tp, 'gold_rows': len(gold), 'pred_rows': len(values),
                    'reconciles': reconciles, 'strict_json': set(p) == {'statement_id', 'transactions', 'opening_balance', 'closing_balance'}})
    return out


def shape(row: dict) -> tuple:
    text = row.get('raw_description', '')
    amount = Decimal(row.get('amount', '0'))
    return (('0-15' if len(text) < 16 else '16-31' if len(text) < 32 else '32-63' if len(text) < 64 else '64+'),
            bool(re.search(r'\d', text)), bool(re.search(r'#\s*\d', text)),
            bool(re.match(r'(?i)^(paiement|achat|virement|frais|interet)', text)), text.isupper(),
            bool(row.get('is_truncated', row.get('truncated', False))),
            'negative' if amount < 0 else 'positive' if amount > 0 else 'zero',
            row.get('account_type') if row.get('account_type') in {'credit-card', 'chequing', 'savings'} else 'unknown',
            row['gold'] if row['gold'] in CATEGORIES else 'pair',
            row.get('pred') if row.get('pred') in CATEGORIES else 'abstain_or_pair', row['method'])
