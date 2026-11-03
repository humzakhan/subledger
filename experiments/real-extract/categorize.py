"""Provisional taxonomy-v0 rules and twice-phrased LOCAL model classification."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re
import sys
import time
import unicodedata
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import localmodel
from ledger_common import (ACCOUNTS, ROOT, SPLITS, atomic_csv, atomic_json,
                           atomic_jsonl, code_hashes, dec, identity, load_ledgers,
                           ledger_accounts, read_json, read_jsonl, safe_error, sha)

CATEGORIES = ['Income', 'Internal transfer', 'Credit card payment', 'Groceries',
              'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail',
              'Housing', 'Utilities & telecom', 'Subscriptions & software',
              'Entertainment', 'Travel', 'Health & pharmacy', 'Personal care',
              'Education', 'Insurance', 'Fees & interest', 'Government & taxes',
              'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other']
PROMPT_VERSION = 'taxonomy-v0-two-prompts-1'
RULE_VERSION = 'generic-rules-1'
RANK = {'low': 0, 'med': 1, 'high': 2}


def folded(value: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', value.casefold())
                   if not unicodedata.combining(c))


def merchant_key(value: str) -> str:
    return ' '.join(re.sub(r'[^\w]+', ' ', folded(value)).split())


def bounded_batches(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Bound both item count and input characters for the 4096-token server."""
    batches = []
    current: list[dict[str, Any]] = []
    characters = 0
    for row in rows:
        size = min(len(row['raw_description']), 1200)
        if current and (len(current) == 8 or characters + size > 2400):
            batches.append(current)
            current = []
            characters = 0
        current.append(row)
        characters += size
    if current:
        batches.append(current)
    return batches


def rule(row: dict[str, Any]) -> tuple[str, str] | None:
    text = folded(row['raw_description'])
    card = row['account_type'] == 'credit-card'
    value = dec(row['amount'])
    # Signs are handled by code. Broad PAYMENT must never swallow a rent,
    # utility or merchant bill payment on chequing.
    if ((card and value < 0 and re.match(r'^payment\b|^paiement\b', text))
            or re.search(r'\b(?:credit[ -]card|carte de credit) payment\b', text)
            or (not card and value < 0 and re.match(r'^bill payment\b', text)
                and re.search(r'\b(?:amex|american express|mastercard|visa|credit card)\b', text))):
        return 'Credit card payment', 'card_payment'
    if re.match(r'^(?:purchase |debit |credit )?interest\b|^interets?\b', text):
        return ('Income', 'interest_income') if not card and value > 0 else ('Fees & interest', 'interest')
    if re.match(r'^(?:(?:annual|monthly|membership|overlimit|late|service|account|card) )*fees?\b|^frais\b', text):
        return 'Fees & interest', 'fee'
    if re.match(r'^(?:money.back reward|cash[ -]?back|reward credit|pay (?:balance|payment) with points)\b', text):
        return 'Income', 'reward'
    if re.search(r'\b(?:atm|abm|guichet)\b', text):
        return 'Cash & ATM', 'atm'
    if re.match(r'^(?:interac )?e[ -]?transfer\b|^(?:internal |internet |eft )?(?:funds )?transfer\b|^virement\b', text):
        return 'Internal transfer', 'transfer'
    if not card and value > 0 and re.match(r'^(?:payroll|salary|direct deposit payroll)\b', text):
        return 'Income', 'payroll'
    return None


def flags(row: dict[str, Any], category: str) -> dict[str, bool]:
    text = folded(row['raw_description'])
    refund = ((row['account_type'] == 'credit-card' and dec(row['amount']) < 0)
              or bool(re.search(r'\b(?:refund|reversal|remboursement)\b', text)))
    refund = refund and category not in {'Credit card payment', 'Internal transfer', 'Income'}
    return {'is_refund': refund, 'is_recurring': False,
            'is_fx': bool(row.get('foreign_currency')),
            'is_business_candidate': category == 'Professional services' or bool(
                re.search(r'\b(?:business|professional|commercial|professionnel)\b', text))}


def recurring(rows: list[dict[str, Any]], labels: dict[str, dict[str, Any]]) -> None:
    """At least 3 distinct dates at weekly/fortnightly/monthly/quarterly/yearly cadence.

    Partition by account, split, merchant and category. Holdout cannot influence
    work labels. Only dates participating in a regular run receive this flag.
    """
    grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        label = labels[row['txn_id']]
        label['is_recurring'] = False
        key = merchant_key(label['merchant_clean'])
        if key in {'', 'unknown'} or label['category'] in {'Internal transfer', 'Credit card payment', 'Cash & ATM'}:
            continue
        grouped[row['account'], row['split'], key, label['category']].append(row)
    for values in grouped.values():
        dates = sorted({date.fromisoformat(r['txn_date']) for r in values})
        regular: set[date] = set()
        for lo, hi in ((5, 9), (11, 17), (26, 35), (80, 100), (350, 380)):
            run: list[date] = []
            for current in dates:
                if run and not lo <= (current - run[-1]).days <= hi:
                    if len(run) >= 3:
                        regular.update(run)
                    run = []
                run.append(current)
            if len(run) >= 3:
                regular.update(run)
        for row in values:
            labels[row['txn_id']]['is_recurring'] = date.fromisoformat(row['txn_date']) in regular


def review_queues(root: Path, rows: list[dict[str, Any]], labels: dict[str, dict[str, Any]]) -> dict[str, int]:
    strata: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    selected = set()
    reasons = {}
    for row in rows:
        label = labels[row['txn_id']]
        if row['split'] == 'holdout':
            selected.add(row['txn_id'])
            reasons[row['txn_id']] = 'holdout_full_review'
        elif label['confidence'] == 'low':
            selected.add(row['txn_id'])
            reasons[row['txn_id']] = 'low_confidence'
        else:
            strata[row['account'], label['category'], label['method'], label['confidence']].append(row)
    # Stable hash ranking within each stratum; ceil(10%) ensures small strata
    # are represented. Hence the realized rate can exceed ten percent.
    for values in strata.values():
        values.sort(key=lambda r: identity('review-sample-v0', r['txn_id']))
        for row in values[:(len(values) + 9) // 10]:
            selected.add(row['txn_id'])
            reasons[row['txn_id']] = 'stratified_sample'
    output: dict[str, list[dict[str, Any]]] = {'work': [], 'holdout': []}
    for row in rows:
        if row['txn_id'] not in selected:
            continue
        label = labels[row['txn_id']]
        output[row['split']].append({**row, **label, 'review_reason': reasons[row['txn_id']],
                                    'corrected_category': '', 'corrected_merchant': '',
                                    'reviewed': '', 'reviewer': '', 'notes': ''})
    fields = ['txn_id', 'account', 'split', 'merchant_clean', 'category', 'confidence',
              'review_reason', 'txn_date', 'posted_date', 'raw_description', 'amount',
              'is_refund', 'is_recurring', 'is_fx', 'is_business_candidate', 'method',
              'corrected_category', 'corrected_merchant', 'reviewed', 'reviewer', 'notes']
    for split in ('work', 'holdout'):
        output[split].sort(key=lambda r: (r['account'], r['category'],
                                         merchant_key(r['merchant_clean']), r['txn_date'], r['txn_id']))
        name = 'review.csv' if split == 'work' else 'review_holdout.csv'
        path = root / 'labels' / name
        if path.exists():
            raise FileExistsError('preserve_review_queue')
        atomic_csv(path, output[split], fields, {'raw_description', 'merchant_clean'})
    return {'work': len(output['work']), 'holdout': len(output['holdout']),
            'low_confidence_work': sum(v == 'low_confidence' for v in reasons.values()),
            'sampled_work': sum(v == 'stratified_sample' for v in reasons.values())}


def run(root: Path, *, classifier: Callable[..., list[Any]] | None = None,
        model_sha: str | None = None, start_model: bool = True) -> dict[str, Any]:
    rows = [r for r in load_ledgers(root) if r["split"] != "fresh"]  # fresh rows are never labelled, queued or sent to a model here
    folder = root / 'labels'
    folder.mkdir(exist_ok=True)
    # All code and input hashes frozen BEFORE any real holdout classification.
    frozen = code_hashes()
    ledger_receipt_hash = sha(root / 'ledger' / 'receipt.json')
    receipt_path = folder / 'categorization-freeze.json'
    if receipt_path.exists():
        previous = read_json(receipt_path)
        if previous['code_sha256'] != frozen or previous['ledger_receipt_sha256'] != ledger_receipt_hash:
            raise ValueError('frozen_code_or_input_changed')
    else:
        atomic_json(receipt_path, {'code_sha256': frozen, 'ledger_receipt_sha256': ledger_receipt_hash,
                                  'prompt_version': PROMPT_VERSION, 'rule_version': RULE_VERSION,
                                  'taxonomy': CATEGORIES})
    if any((folder / name).exists() for name in ('categories.jsonl', 'review.csv', 'review_holdout.csv')):
        raise FileExistsError('preserve_labels_and_reviews')
    if model_sha is None:
        model_sha = sha(localmodel.MODEL)
    if model_sha != 'fictional-stub' and model_sha != 'ef6f244d63abcba4f8d30b7cbd9369e9e798fc33cf21109889373f59af329c93':
        raise ValueError('model_sha_mismatch')
    classifier = classifier or localmodel.classify
    labels = {}
    pending = []
    for row in rows:
        result = rule(row)
        if result:
            category, rule_id = result
            generic_merchant = {'card_payment': 'CREDIT CARD PAYMENT', 'interest_income': 'INTEREST',
                                'interest': 'INTEREST', 'fee': 'ACCOUNT FEE', 'reward': 'CARD REWARD',
                                'atm': 'ATM', 'transfer': 'TRANSFER', 'payroll': 'PAYROLL'}[rule_id]
            labels[row['txn_id']] = {'txn_id': row['txn_id'], 'split': row['split'],
                'merchant_clean': generic_merchant, 'category': category, 'confidence': 'high',
                'method': 'rule', 'rule_id': rule_id, 'two_prompt_agree': None,
                'model_sha256': None, 'prompt_version': PROMPT_VERSION,
                'rule_version': RULE_VERSION, 'taxonomy_version': 'taxonomy-v0',
                **flags(row, category)}
        else:
            pending.append(row)
    # Per-transaction checkpoints allow interruption recovery without repeating
    # completed prompts. They are private and are never printed.
    cache_path = folder / 'model-checkpoints.jsonl'
    cache = {}
    if cache_path.exists():
        for value in read_jsonl(cache_path):
            if value['cache_id'] in cache:
                raise ValueError('duplicate_checkpoint')
            cache[value['cache_id']] = value
    started = time.monotonic()
    model_seconds = 0.0
    calls = 0
    try:
        if start_model and pending:
            localmodel.start_server()
        for split in ('work', 'holdout'):
            selected = [r for r in pending if r['split'] == split]
            completed = 0
            for batch in bounded_batches(selected):
                inputs = [json.dumps({'description': r['raw_description'][:1200],
                                      'sign': 'positive' if dec(r['amount']) > 0 else 'negative' if dec(r['amount']) < 0 else 'zero',
                                      'account_type': r['account_type']}, ensure_ascii=False) for r in batch]
                answers: list[list[dict[str, str]]] = []
                for variant in (0, 1):
                    ids = [identity(frozen, model_sha, split, r['txn_id'], inputs[i], variant)
                           for i, r in enumerate(batch)]
                    missing = [i for i, key in enumerate(ids) if key not in cache]
                    if missing:
                        tick = time.monotonic()
                        output = classifier([inputs[i] for i in missing], CATEGORIES,
                                            structured=True, prompt_variant=variant)
                        elapsed = time.monotonic() - tick
                        model_seconds += elapsed
                        calls += 1
                        with cache_path.open('a', encoding='utf-8') as stream:
                            for index, value in zip(missing, output, strict=True):
                                checkpoint = {'cache_id': ids[index], 'result': value,
                                              'seconds': elapsed / len(missing)}
                                stream.write(json.dumps(checkpoint, ensure_ascii=False) + '\n')
                                stream.flush()
                                cache[ids[index]] = checkpoint
                    answers.append([cache[key]['result'] for key in ids])
                for row, a, b in zip(batch, *answers, strict=True):
                    category_agree = a['category'] == b['category']
                    merchant_agree = merchant_key(a['merchant_clean']) == merchant_key(b['merchant_clean'])
                    agree = category_agree and merchant_agree
                    confidence = min((a['confidence'], b['confidence']), key=RANK.__getitem__) if agree else 'low'
                    if len(row['raw_description']) > 1200 or merchant_key(a['merchant_clean']) in {'', 'unknown'}:
                        confidence = 'low'
                    label = {'txn_id': row['txn_id'], 'split': row['split'],
                             'merchant_clean': a['merchant_clean'].strip(), 'category': a['category'],
                             'confidence': confidence, 'method': 'model', 'rule_id': None,
                             'two_prompt_agree': agree, 'category_agree': category_agree,
                             'merchant_agree': merchant_agree, 'alternate': b,
                             'input_truncated': len(row['raw_description']) > 1200,
                             'model_sha256': model_sha, 'prompt_version': PROMPT_VERSION,
                             'rule_version': RULE_VERSION, 'taxonomy_version': 'taxonomy-v0',
                             **flags(row, a['category'])}
                    labels[row['txn_id']] = label
                completed += len(batch)
                print('model_progress', split, completed, len(selected), sep='\t', flush=True)
    finally:
        if start_model:
            localmodel.stop_server()
    recurring(rows, labels)
    if code_hashes() != frozen or sha(root / 'ledger' / 'receipt.json') != ledger_receipt_hash:
        raise ValueError('inputs_changed')
    # Verify underlying ledger hashes again, not merely the receipt.
    load_ledgers(root)
    report: dict[str, Any] = {'schema': 'taxonomy-v0-report', 'code_sha256': frozen,
                              'model_sha256': model_sha, 'model_seconds_this_run': model_seconds,
                              'model_seconds_total': sum(c['seconds'] for c in cache.values()),
                              'wall_seconds': time.monotonic() - started, 'model_calls_this_run': calls,
                              'accounts': {}}
    for account in ledger_accounts(root):
        values = [labels[r['txn_id']] for r in rows if r['account'] == account]
        report['accounts'][account] = {'categories': dict(Counter(v['category'] for v in values)),
                                      'methods': dict(Counter(v['method'] for v in values)),
                                      'confidence': dict(Counter(v['confidence'] for v in values))}
        for category, count in sorted(report['accounts'][account]['categories'].items()):
            print('category_count', account, category, count, sep='\t')
        for metric in ('methods', 'confidence'):
            for key, count in sorted(report['accounts'][account][metric].items()):
                print(metric, account, key, count, sep='\t')
    model_values = [v for v in labels.values() if v['method'] == 'model']
    report['two_prompt'] = {'items': len(model_values),
                           'agree': sum(v['two_prompt_agree'] for v in model_values),
                           'category_agree': sum(v['category_agree'] for v in model_values),
                           'merchant_agree': sum(v['merchant_agree'] for v in model_values)}
    report['review'] = review_queues(root, rows, labels)
    atomic_jsonl(folder / 'categories.jsonl', (labels[r['txn_id']] for r in rows))
    report['categories_sha256'] = sha(folder / 'categories.jsonl')
    atomic_json(folder / 'category-report.json', report)
    for key, value in report['two_prompt'].items():
        print('two_prompt', key, value, sep='\t')
    for key, value in report['review'].items():
        print('review_queue', key, value, sep='\t')
    print('model_runtime_seconds', round(report['model_seconds_total'], 2), sep='\t')
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        run(args.root)
        return 0
    except Exception as exc:
        safe_error(exc, 'categorize')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
