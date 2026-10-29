#!/usr/bin/env python3
"""Local, WORK-only realism gate. Reports aggregate statistics, never row data."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import hashlib
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

for _thread_variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_thread_variable, '4')

import numpy as np
from scipy.spatial.distance import jensenshannon
from scipy.stats import fisher_exact, ks_2samp
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA_ROOT = Path('/mnt/f/projects/finance-models-data')
REAL_ROOT = DATA_ROOT / 'private/real-v1'
SYN_ROOT = DATA_ROOT / 'synthetic/v3-pilot'
ALIASES = {
    'amex-credit-card': 'credit_card',
    'tangerine-credit-card': 'credit_card',
    'tangerine-chequing-01': 'chequing',
    'tangerine-chequing-02': 'chequing',
}
CATEGORIES = (
    'Income', 'Internal transfer', 'Credit card payment', 'Groceries',
    'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail', 'Housing',
    'Utilities & telecom', 'Subscriptions & software', 'Entertainment', 'Travel',
    'Health & pharmacy', 'Personal care', 'Education', 'Insurance', 'Fees & interest',
    'Government & taxes', 'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other',
)
SEED_TO_CATEGORY = {
    'income': 'Income', 'internal_transfer': 'Internal transfer',
    'card_payment': 'Credit card payment', 'groceries': 'Groceries',
    'credit_card_payment': 'Credit card payment',
    'dining_coffee': 'Dining & coffee', 'transportation': 'Transportation', 'fuel': 'Fuel',
    'shopping_retail': 'Shopping & retail', 'housing': 'Housing',
    'utilities_telecom': 'Utilities & telecom', 'subscriptions_software': 'Subscriptions & software',
    'entertainment': 'Entertainment', 'travel': 'Travel', 'health_pharmacy': 'Health & pharmacy',
    'personal_care': 'Personal care', 'education': 'Education', 'insurance': 'Insurance',
    'fees_interest': 'Fees & interest', 'government_taxes': 'Government & taxes',
    'gifts_donations': 'Gifts & donations', 'professional_services': 'Professional services',
    'cash_atm': 'Cash & ATM', 'other': 'Other',
}
TAXONOMY_TO_SEED = {
    'Income': 'income', 'Internal transfer': 'internal_transfer',
    'Credit card payment': 'card_payment', 'Groceries': 'groceries',
    'Dining & coffee': 'dining_coffee', 'Transportation': 'transportation', 'Fuel': 'fuel',
    'Shopping & retail': 'shopping_retail', 'Housing': 'housing',
    'Utilities & telecom': 'utilities_telecom', 'Subscriptions & software': 'subscriptions_software',
    'Entertainment': 'entertainment', 'Travel': 'travel', 'Health & pharmacy': 'health_pharmacy',
    'Personal care': 'personal_care', 'Education': 'education', 'Insurance': 'insurance',
    'Fees & interest': 'fees_interest', 'Government & taxes': 'government_taxes',
    'Gifts & donations': 'gifts_donations', 'Professional services': 'professional_services',
    'Cash & ATM': 'cash_atm', 'Other': 'other',
}
SHAPE_CLASSES = ('letters', 'digits', 'spaces', 'punctuation', 'other')
KS_LIMIT = 0.20
JS_LIMIT = 0.10
SHARE_DIFF_LIMIT = 0.10
AUC_LIMIT = 0.75
PERMUTATIONS = 499
SCHEMA = 'gate4-realism-v2'
CORRECTIONS = {'sign': 'holder_cashflow on both sides; real card debt-positive negated, synthetic ledger unchanged',
               'posted_date_present': 'second printed date column only; single-date layouts expose one primary date',
               'composition': 'synthetic feature units sampled without replacement to real account-type shares; per-type AUC and maximum also reported',
               'features': 'all original features and LogisticRegression settings retained',
               'folds': 'class-stratified grouped round-robin; fold count limited by class group counts; every corrected unit scored'}


def dec(value: Any) -> Decimal:
    if not isinstance(value, str):
        raise ValueError('amount_contract')
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError('amount_contract')
    return number


def jsonl(path: Path):
    if path.is_symlink() or path.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('input_file_guard')
    with path.open(encoding='utf-8') as stream:
        for index, line in enumerate(stream):
            if index >= 100_000 or len(line) > 2 * 1024 * 1024:
                raise ValueError('input_size_guard')
            if line.strip():
                yield json.loads(line)


def txn_class(category: str, amount: Decimal, account_type: str,
              convention: str = 'holder_cashflow') -> str:
    if category == 'Credit card payment':
        return 'payments'
    credit_sign = amount < 0 if account_type == 'credit_card' and convention == 'legacy' else amount > 0
    return 'credits' if credit_sign else 'purchases'


def descriptor_shape(text: str) -> tuple[str, dict[str, float]]:
    counts = Counter()
    pattern: list[str] = []
    for char in text:
        if char.isalpha():
            key, symbol = 'letters', 'A'
        elif char.isdigit():
            key, symbol = 'digits', '9'
        elif char.isspace():
            key, symbol = 'spaces', '_'
        elif char.isalnum():
            key, symbol = 'other', '?'
        else:
            key, symbol = 'punctuation', '*'
        counts[key] += 1
        if not pattern or pattern[-1] != symbol:
            pattern.append(symbol)
    total = max(1, len(text))
    shares = {f'descriptor_shape_{key}': counts[key] / total for key in SHAPE_CLASSES}
    shares['descriptor_shape_runs'] = float(len(pattern))
    shares['descriptor_shape_words'] = float(len(text.split()))
    return ''.join(pattern), shares


def as_date(value: Any) -> date | None:
    if value is None or value == '':
        return None
    return date.fromisoformat(str(value))


def load_real(root: Path, *, corrected: bool = True) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    """Read only WORK ledger rows, proven from manifest source IDs."""
    manifest = list(jsonl(root / 'manifest.jsonl'))
    if len({row['id'] for row in manifest}) != len(manifest):
        raise ValueError('manifest_identity_guard')
    work_ids = {row['id'] for row in manifest if row.get('split') == 'work'}
    id_split = {row['id']: row.get('split') for row in manifest}
    labels = {row['txn_id']: row.get('category') for row in jsonl(root / 'labels/categories.jsonl')
              if row.get('split') == 'work'}
    all_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    counts = Counter()
    for alias, account_type in ALIASES.items():
        path = root / 'ledger' / f'{alias}.csv'
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size > 256 * 1024 * 1024:
            raise ValueError('ledger_file_guard')
        with path.open(encoding='utf-8-sig', newline='') as stream:
            for index, raw in enumerate(csv.DictReader(stream)):
                if index >= 100_000:
                    raise ValueError('ledger_row_guard')
                refs = json.loads(raw['source_refs'])
                source_ids = {ref['source_id'] for ref in refs}
                if (raw.get('split', 'work') != 'work' or not source_ids
                        or any(id_split.get(source_id) != 'work' for source_id in source_ids)):
                    counts['excluded_nonwork_rows'] += 1
                    continue
                if not source_ids <= work_ids:
                    raise ValueError('manifest_source_mismatch')
                amount = dec(raw['amount'])
                expected_convention = ('card-debit-positive-credit-negative' if account_type == 'credit_card'
                                       else 'chequing-credit-positive-debit-negative-description-rule')
                if raw.get('sign_convention') != expected_convention:
                    raise ValueError('real_sign_convention_guard')
                if corrected and account_type == 'credit_card':
                    amount = -amount
                category = labels.get(raw['txn_id'])
                if category not in CATEGORIES:
                    category = 'Other'
                    counts['unlabeled_work_rows'] += 1
                desc = raw.get('raw_description') or ''
                row = {
                    'account': alias, 'group': alias, 'account_type': account_type,
                    'amount': amount, 'category': category,
                    'amount_convention': 'holder_cashflow' if corrected else 'legacy',
                    'event_kind': raw.get('source_kind'),
                    'txn_date': as_date(raw.get('txn_date')),
                    'posted_date': as_date(raw.get('posted_date')),
                    'description': desc,
                }
                all_rows[account_type].append(row)
                counts['work_rows'] += 1
    return all_rows, dict(counts)


def printed_dates(account: dict, world: dict, plan: dict) -> str:
    """Use the same assigned family grammar as pilot_render.synthetic_view.

    Real-like family date columns come from reallike_render.expected_row.
    No PDF/OCR rendering or real input is needed to inspect this public design.
    """
    family = account['layout_family']
    if family in ('amex_cc', 'tangerine_cc'):
        return 'dual'
    if family == 'tangerine_chq':
        return 'single_trans'
    import layout
    seed = int(plan['family_seeds'][family])
    language = {'EN': 'en', 'FR': 'fr', 'bilingual': 'bi'}[world['assignment']['language']]
    style = layout.institution_style(seed, ood=world['split'] == 'ood_test')
    fam = layout.family_layout(seed, account['product'], language, style, region=world['region'])
    columns = fam['columns']
    if 'trans' in columns and 'post' in columns:
        return 'dual'
    return 'single_trans' if 'trans' in columns else 'single_post'


def load_synthetic(root: Path, profile_calibrated_only: bool = False, *,
                   corrected: bool = True, household_ids: set[str] | None = None) -> tuple[dict[str, list[dict[str, Any]]], int]:
    all_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    households = 0
    plan = json.loads((root / 'plan.json').read_text(encoding='utf-8')) if corrected else {}
    for hp in sorted((root / 'households').iterdir()):
        if household_ids is not None and hp.name not in household_ids:
            continue
        world_path = hp / 'world.json'
        ledger_path = hp / 'ledger.jsonl'
        if not world_path.is_file() or not ledger_path.is_file():
            continue
        world = json.loads(world_path.read_text(encoding='utf-8'))
        if corrected and not world.get('sign_convention', '').startswith('holder_cashflow_credit_positive'):
            raise ValueError('synthetic_sign_convention_guard')
        if profile_calibrated_only and not world.get('profile_source', '').startswith('real:'):
            continue
        account_by_id = {a['id']: a for a in world.get('accounts', [])}
        selected = {aid: ('credit_card' if a.get('product') == 'credit_card' else 'chequing')
                    for aid, a in account_by_id.items()
                    if a.get('product') in ('credit_card', 'chequing') and a.get('currency') == 'CAD'}
        if not selected:
            continue
        households += 1
        policies = {aid: printed_dates(account_by_id[aid], world, plan) for aid in selected} if corrected else {}
        for raw in jsonl(ledger_path):
            account_type = selected.get(raw.get('account'))
            if account_type is None:
                continue
            category = SEED_TO_CATEGORY.get(raw.get('category_seed'), 'Other')
            desc = raw.get('description') or ''
            txn, posted = as_date(raw.get('trans_date')), as_date(raw.get('post_date'))
            if corrected and policies[raw['account']] != 'dual':
                txn = posted if policies[raw['account']] == 'single_post' else txn
                posted = None
            all_rows[account_type].append({
                'account': raw['account'], 'group': world.get('hid', hp.name),
                # Real cards use debt-positive amounts; world ledgers use cashflow.
                'account_type': account_type, 'amount': (-1 if not corrected and account_type == 'credit_card' else 1) * dec(raw['amount']),
                'amount_convention': 'holder_cashflow' if corrected else 'legacy',
                'category': category, 'txn_date': txn,
                'posted_date': posted, 'description': desc,
                'printed_date_policy': policies.get(raw['account'], 'legacy_both_ledger_dates'),
                'event_kind': raw.get('kind'),
            })
    return all_rows, households


def safe_div(a: float, b: float) -> float:
    return float(a / b) if b else 0.0


def perm_js(real: list[str], synthetic: list[str], seed: int) -> tuple[float, float]:
    keys = sorted(set(real) | set(synthetic))
    if not keys or not real or not synthetic:
        return 1.0, 1.0
    def distance(left: list[str], right: list[str]) -> float:
        lc, rc = Counter(left), Counter(right)
        lp = np.array([lc[k] for k in keys], dtype=float)
        rp = np.array([rc[k] for k in keys], dtype=float)
        lp /= lp.sum(); rp /= rp.sum()
        return float(jensenshannon(lp, rp, base=2.0) ** 2)
    observed = distance(real, synthetic)
    combined = np.array(real + synthetic, dtype=object)
    nleft = len(real)
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(PERMUTATIONS):
        order = rng.permutation(len(combined))
        value = distance(combined[order[:nleft]].tolist(), combined[order[nleft:]].tolist())
        exceed += value >= observed - 1e-15
    return observed, (exceed + 1) / (PERMUTATIONS + 1)


def metric(name: str, value: float, p_value: float | None, threshold: float, relation: str) -> dict[str, Any]:
    passed = value <= threshold if relation == 'max' else value >= threshold
    p_text = None if p_value is None else ('<1e-300' if p_value <= 0 else format(float(p_value), '.6g'))
    return {'statistic': name, 'value': round(float(value), 6),
            'p_value': p_text,
            'threshold': threshold, 'pass': bool(passed)}


def compare_continuous(name: str, real: list[float], synthetic: list[float]) -> dict[str, Any]:
    if not real or not synthetic:
        return {'statistic': name, 'value': None, 'p_value': None,
                'threshold': KS_LIMIT, 'pass': False, 'status': 'not_evaluable'}
    test = ks_2samp(real, synthetic, method='auto')
    return metric(name, test.statistic, test.pvalue, KS_LIMIT, 'max')


def proportions(real_rows: list[dict[str, Any]], syn_rows: list[dict[str, Any]], suffix: str) -> dict[str, Any]:
    def hits(rows: list[dict[str, Any]]) -> int:
        return sum((abs(row['amount']) % 1 == Decimal('0') if suffix == '00'
                    else abs(row['amount']) % 1 == Decimal('0.99')) for row in rows)
    a, b = hits(real_rows), hits(syn_rows)
    nr, ns = len(real_rows), len(syn_rows)
    difference = abs(safe_div(a, nr) - safe_div(b, ns))
    p = fisher_exact([[a, nr-a], [b, ns-b]]).pvalue if nr and ns else 1.0
    return metric(f'share_amount_endswith_{suffix}_absolute_difference', difference, p,
                  SHARE_DIFF_LIMIT, 'max')


def month_key(row: dict[str, Any]) -> str | None:
    d = row['posted_date'] or row['txn_date']
    return d.strftime('%Y-%m') if d else None


def timing_key(d: date | None) -> list[str]:
    if d is None:
        return []
    return [f'dom_{d.day:02d}', f'dow_{d.weekday()}']


def marginals(account_type: str, real: list[dict[str, Any]], syn: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for label in ('purchases', 'credits', 'payments'):
        rv = [math.log(float(abs(r['amount']))) for r in real
              if txn_class(r['category'], r['amount'], account_type, r.get('amount_convention', 'legacy')) == label and r['amount'] != 0]
        sv = [math.log(float(abs(r['amount']))) for r in syn
              if txn_class(r['category'], r['amount'], account_type, r.get('amount_convention', 'legacy')) == label and r['amount'] != 0]
        results.append(compare_continuous(f'log_abs_amount_{label}', rv, sv))
    rmonths: dict[tuple[str, str, str], int] = Counter(
        (r['group'], r['account'], month_key(r)) for r in real if month_key(r))
    smonths: dict[tuple[str, str, str], int] = Counter(
        (r['group'], r['account'], month_key(r)) for r in syn if month_key(r))
    results.append(compare_continuous('rows_per_account_month', list(rmonths.values()), list(smonths.values())))
    rl = [(r['posted_date'] - r['txn_date']).days for r in real if r['posted_date'] and r['txn_date']]
    sl = [(r['posted_date'] - r['txn_date']).days for r in syn if r['posted_date'] and r['txn_date']]
    results.append(compare_continuous('posting_lag_days', rl, sl))
    rdates = [r['txn_date'] for r in real if r['txn_date']]
    sdates = [r['txn_date'] for r in syn if r['txn_date']]
    for dimension in ('dom', 'dow'):
        rcat = [f'{dimension}_{d.day:02d}' if dimension == 'dom' else f'{dimension}_{d.weekday()}' for d in rdates]
        scat = [f'{dimension}_{d.day:02d}' if dimension == 'dom' else f'{dimension}_{d.weekday()}' for d in sdates]
        value, p = perm_js(rcat, scat, 1000 + len(results))
        results.append(metric(f'{dimension}_distribution_js', value, p, JS_LIMIT, 'max'))
    rcat = [r['category'] for r in real]
    scat = [r['category'] for r in syn]
    value, p = perm_js(rcat, scat, 2000 + len(results))
    results.append(metric('category_mix_js', value, p, JS_LIMIT, 'max'))
    results.extend([proportions(real, syn, '00'), proportions(real, syn, '99')])
    rdesc = [r['description'] for r in real]
    sdesc = [r['description'] for r in syn]
    results.append(compare_continuous('descriptor_length', [float(len(x)) for x in rdesc],
                                      [float(len(x)) for x in sdesc]))
    rshape = [descriptor_shape(x)[0] for x in rdesc]
    sshape = [descriptor_shape(x)[0] for x in sdesc]
    value, p = perm_js(rshape, sshape, 3000 + len(results))
    results.append(metric('descriptor_shape_js', value, p, JS_LIMIT, 'max'))
    return results


def month_features(rows: list[dict[str, Any]], types: tuple[str, ...]) -> tuple[list[list[float]], list[int], list[str], list[str]]:
    buckets: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = month_key(row)
        if key:
            buckets[(row['group'], row['account'], key)].append(row)
    feature_names = ['rows_per_month', 'purchase_count', 'credit_count', 'payment_count',
                     'share_amount_endswith_00', 'share_amount_endswith_99',
                     'median_log_abs_amount', 'sd_log_abs_amount', 'mean_posting_lag_days',
                     'share_posted_date_present', 'share_weekend', 'share_month_start',
                     'share_month_end']
    feature_names += [f'share_category_{TAXONOMY_TO_SEED[c]}' for c in CATEGORIES]
    feature_names += [f'share_dow_{i}' for i in range(7)]
    feature_names += [f'account_type_{kind}' for kind in types]
    X, y, groups = [], [], []
    for (group, _account, _month), bucket in buckets.items():
        amounts = [abs(r['amount']) for r in bucket]
        logs = [math.log(float(a)) for a in amounts if a]
        classes = [txn_class(r['category'], r['amount'], r['account_type'], r.get('amount_convention', 'legacy')) for r in bucket]
        n = len(bucket)
        row = [float(n), float(classes.count('purchases')), float(classes.count('credits')),
               float(classes.count('payments')),
               safe_div(sum(a % 1 == Decimal('0') for a in amounts), n),
               safe_div(sum(a % 1 == Decimal('0.99') for a in amounts), n),
               float(np.median(logs)) if logs else 0.0,
               float(np.std(logs)) if logs else 0.0]
        lags = [(r['posted_date'] - r['txn_date']).days for r in bucket if r['posted_date'] and r['txn_date']]
        row += [float(np.mean(lags)) if lags else 0.0,
                safe_div(sum(r['posted_date'] is not None for r in bucket), n),
                safe_div(sum(bool(r['txn_date'] and r['txn_date'].weekday() >= 5) for r in bucket), n),
                safe_div(sum(bool(r['txn_date'] and r['txn_date'].day <= 7) for r in bucket), n),
                safe_div(sum(bool(r['txn_date'] and r['txn_date'].day >= 24) for r in bucket), n)]
        row += [safe_div(sum(r['category'] == c for r in bucket), n) for c in CATEGORIES]
        row += [safe_div(sum(bool(r['txn_date'] and r['txn_date'].weekday() == i) for r in bucket), n) for i in range(7)]
        kind = bucket[0]['account_type']
        row += [float(kind == k) for k in types]
        X.append(row); y.append(int(bucket[0].get('source') == 'synthetic')); groups.append(group)
    return X, y, feature_names, groups


def row_features(rows: list[dict[str, Any]], types: tuple[str, ...]) -> tuple[list[list[float]], list[int], list[str], list[str]]:
    names = ['log_abs_amount', 'amount_is_zero', 'amount_is_positive', 'amount_is_negative',
             'amount_endswith_00', 'amount_endswith_99', 'day_of_month', 'day_of_week',
             'posting_lag_days', 'posted_date_present']
    names += [f'descriptor_shape_{key}' for key in SHAPE_CLASSES]
    names += ['descriptor_shape_runs', 'descriptor_shape_words']
    names += [f'account_type_{kind}' for kind in types]
    X, y, groups = [], [], []
    for r in rows:
        amount = abs(r['amount']); d = r['txn_date']
        lag = (r['posted_date'] - d).days if r['posted_date'] and d else 0
        shape = descriptor_shape(r['description'])[1]
        vals = [math.log(float(amount)) if amount else 0.0, float(amount == 0),
                float(r['amount'] > 0), float(r['amount'] < 0),
                float(amount % 1 == Decimal('0')), float(amount % 1 == Decimal('0.99')),
                float(d.day) if d else 0.0, float(d.weekday()) if d else 0.0,
                float(lag), float(r['posted_date'] is not None)]
        vals += [shape[f'descriptor_shape_{key}'] for key in SHAPE_CLASSES]
        vals += [shape['descriptor_shape_runs'], shape['descriptor_shape_words']]
        vals += [float(r['account_type'] == kind) for kind in types]
        X.append(vals); y.append(int(r.get('source') == 'synthetic')); groups.append(r['group'])
    return X, y, names, groups


def grouped_auc(rows: list[dict[str, Any]], feature_builder: Any, *,
                match_composition: bool = False, permutation_repeats: int = 0,
                legacy_folds: bool = False) -> dict[str, Any]:
    types = ('credit_card', 'chequing')
    X, y, names, groups = feature_builder(rows, types)
    Xn = np.asarray(X, dtype=float); yn = np.asarray(y, dtype=int); gn = np.asarray(groups)
    composition = None
    if match_composition and len(y):
        rng = np.random.default_rng(4106)
        kind_masks = {kind: Xn[:, names.index('account_type_' + kind)] == 1 for kind in types}
        real_counts = {kind: int(((yn == 0) & mask).sum()) for kind, mask in kind_masks.items()}
        total_real = sum(real_counts.values())
        shares = {kind: safe_div(count, total_real) for kind, count in real_counts.items()}
        available = {kind: np.flatnonzero((yn == 1) & mask) for kind, mask in kind_masks.items()}
        capacity = min((len(available[k]) / share for k, share in shares.items() if share), default=0)
        selected = [np.flatnonzero(yn == 0)]
        counts = {}
        for kind in types:
            count = min(len(available[kind]), int(math.floor(capacity * shares[kind] + 1e-9)))
            counts[kind] = count
            selected.append(rng.choice(available[kind], size=count, replace=False))
        chosen = np.sort(np.concatenate(selected))
        Xn, yn, gn = Xn[chosen], yn[chosen], gn[chosen]
        composition = {'unit': 'account_month' if feature_builder is month_features else 'row',
                       'seed': 4106, 'replacement': False, 'real_counts': real_counts,
                       'real_shares': shares, 'synthetic_available': {k: len(v) for k, v in available.items()},
                       'synthetic_selected': counts}
    n_groups = len(set(gn))
    real_groups, syn_groups = sorted(set(gn[yn == 0])), sorted(set(gn[yn == 1]))
    folds = min(5, n_groups) if legacy_folds else min(5, len(real_groups), len(syn_groups))
    if len(set(yn)) < 2 or folds < 2:
        return {'auc': None, 'threshold': AUC_LIMIT, 'pass': False,
                'auc_ci95': [None, None], 'bootstrap_replicates': 0,
                'scored_rows': 0, 'unscored_rows': len(yn),
                'status': 'not_evaluable', 'top_gap_features': []}
    if legacy_folds:
        splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=4104)
        splits = splitter.split(Xn, yn, gn)
    else:
        # Every fold has a held-out real account and synthetic households. The
        # original five-fold splitter could skip test folds lacking either class.
        rng = random.Random(4104)
        assignment = {}
        for pool in (real_groups, syn_groups):
            rng.shuffle(pool)
            assignment.update({group: i % folds for i, group in enumerate(pool)})
        fold_id = np.array([assignment[g] for g in gn])
        splits = ((np.flatnonzero(fold_id != i), np.flatnonzero(fold_id == i)) for i in range(folds))
    pred = np.full(len(yn), np.nan)
    coef_rows = []
    drops: list[list[float]] = [[] for _ in names]
    from sklearn.metrics import roc_auc_score
    for fold, (train, test) in enumerate(splits):
        if len(set(yn[train])) < 2 or len(set(yn[test])) < 2:
            continue
        model = make_pipeline(SimpleImputer(strategy='constant', fill_value=0), StandardScaler(),
                              LogisticRegression(max_iter=1000, class_weight='balanced', random_state=4104))
        model.fit(Xn[train], yn[train])
        pred[test] = model.predict_proba(Xn[test])[:, 1]
        coef_rows.append(np.abs(model[-1].coef_[0]))
        if permutation_repeats:
            baseline = float(roc_auc_score(yn[test], pred[test]))
            rng = np.random.default_rng(4107 + fold)
            for column in range(len(names)):
                altered = Xn[test].copy()
                for _ in range(permutation_repeats):
                    altered[:, column] = rng.permutation(Xn[test, column])
                    drops[column].append(baseline - float(roc_auc_score(yn[test], model.predict_proba(altered)[:, 1])))
    mask = np.isfinite(pred)
    if not mask.any() or len(set(yn[mask])) < 2 or not coef_rows:
        return {'auc': None, 'threshold': AUC_LIMIT, 'pass': False,
                'auc_ci95': [None, None], 'bootstrap_replicates': 0,
                'scored_rows': int(mask.sum()), 'unscored_rows': int((~mask).sum()),
                'status': 'not_evaluable', 'top_gap_features': []}
    auc = float(roc_auc_score(yn[mask], pred[mask]))
    importance = np.mean(np.asarray(coef_rows), axis=0)
    top = [names[i] for i in np.argsort(importance)[::-1][:5]]
    feature_stats = {name: {source: {'mean': float(np.mean(Xn[yn == label, column])),
                    'median': float(np.median(Xn[yn == label, column]))} for source, label in (('real', 0), ('synthetic', 1))}
                    for column, name in enumerate(names)}
    permutation = sorted([{'feature': name, 'mean_auc_drop': float(np.mean(values)),
                    'sd_auc_drop': float(np.std(values)), **feature_stats[name]}
                    for name, values in zip(names, drops) if values], key=lambda r: r['mean_auc_drop'], reverse=True)[:10]
    input_hash = hashlib.sha256(Xn.tobytes() + yn.tobytes() +
        json.dumps(gn.tolist(), separators=(',', ':')).encode('utf-8')).hexdigest()
    return {'auc': round(auc, 6), 'threshold': AUC_LIMIT, 'pass': auc <= AUC_LIMIT and (legacy_folds or bool(mask.all())),
            **auc_confidence_interval(yn[mask], pred[mask], gn[mask]),
            'status': 'evaluated', 'folds': folds, 'groups': n_groups,
            'scored_rows': int(mask.sum()), 'unscored_rows': int((~mask).sum()),
            'fold_policy': 'legacy StratifiedGroupKFold(5), skipped single-class folds' if legacy_folds else 'class-stratified account/household groups; all units scored',
            'composition': composition, 'feature_aggregates': feature_stats,
            'feature_input_sha256': input_hash,
            'top10_permutation_importance': permutation,
            'permutation_method': {'repeats_per_fold': permutation_repeats, 'seed': 4107, 'unit': 'held-out feature unit; no refit'},
            'top_gap_features': top}


def auc_confidence_interval(y: Any, prediction: Any, groups: Any,
                            replicates: int = 499, seed: int = 4105) -> dict[str, Any]:
    """Stratified cluster bootstrap of fixed out-of-fold predictions, no refit.

    Source accounts/households are sampled separately by class. Intervals do not
    estimate classifier-training uncertainty; the real account count is small.
    """
    yn, pn, gn = np.asarray(y), np.asarray(prediction), np.asarray(groups)
    unique, inverse = np.unique(gn, return_inverse=True)
    pools = []
    for label in (0, 1):
        pool = np.unique(inverse[yn == label])
        if not len(pool):
            return {'auc_ci95': [None, None], 'bootstrap_replicates': 0}
        pools.append(pool)
    if set(pools[0]) & set(pools[1]):
        raise ValueError('bootstrap_group_class_guard')
    rng = np.random.default_rng(seed)
    scores = []
    # Cache the ranking/ties: cluster weights change, scores do not. This is
    # exactly weighted Mann-Whitney AUC without sorting again per replicate.
    order = np.argsort(pn, kind='stable')
    ordered_y, ordered_groups = yn[order], inverse[order]
    starts = np.r_[0, np.flatnonzero(np.diff(pn[order])) + 1]
    for _ in range(replicates):
        multiplicity = np.zeros(len(unique), dtype=int)
        for pool in pools:
            sampled = rng.choice(pool, size=len(pool), replace=True)
            multiplicity += np.bincount(sampled, minlength=len(unique))
        weights = multiplicity[ordered_groups]
        pos = np.add.reduceat(weights * ordered_y, starts).astype(float)
        neg = np.add.reduceat(weights * (1 - ordered_y), starts).astype(float)
        earlier_neg = np.cumsum(neg) - neg
        scores.append(float(np.sum(pos * (earlier_neg + .5 * neg)) / (pos.sum() * neg.sum())))
    return {'auc_ci95': np.quantile(scores, [.025, .975]).tolist(),
            'auc_ci97_5': np.quantile(scores, [.0125, .9875]).tolist(),
            'bootstrap_replicates': replicates, 'bootstrap_seed': seed,
            'ci_method': 'class-stratified account/household cluster percentile; fixed OOF predictions',
            'class_cluster_counts': [len(pool) for pool in pools]}


def tagged_rows(real: dict, synthetic: dict, kind: str | None = None) -> list[dict]:
    kinds = (kind,) if kind else ('credit_card', 'chequing')
    return [dict(row, source=source) for source, by_type in (('real', real), ('synthetic', synthetic))
            for key in kinds for row in by_type.get(key, [])]


def maximum_auc(by_type: dict[str, dict]) -> dict:
    if any(result['auc'] is None for result in by_type.values()):
        return {'auc': None, 'auc_ci95': [None, None], 'pass': False, 'status': 'not_evaluable'}
    value = max(result['auc'] for result in by_type.values())
    return {'auc': value, 'auc_ci95': [max(r['auc_ci97_5'][i] for r in by_type.values()) for i in (0, 1)],
            'ci_method': 'maximum of per-type 97.5% cluster intervals; Bonferroni nominal simultaneous 95% for two types',
            'threshold': AUC_LIMIT, 'pass': all(r['pass'] for r in by_type.values()), 'status': 'evaluated'}


def corrected_classifiers(real: dict, synthetic: dict) -> dict:
    rows = tagged_rows(real, synthetic)
    result = {'account_month': grouped_auc(rows, month_features, match_composition=True, permutation_repeats=3),
              'row_shape_amount_timing': grouped_auc(rows, row_features, match_composition=True, permutation_repeats=3)}
    within = {}
    for name, builder in (('row', row_features), ('account_month', month_features)):
        results = {kind: grouped_auc(tagged_rows(real, synthetic, kind), builder, permutation_repeats=3)
                   for kind in ('credit_card', 'chequing')}
        within[name] = {'by_type': results, 'maximum': maximum_auc(results)}
    result['within_account_type'] = within
    # Keep the genuine source distributions visible before composition sampling.
    matrix, labels, names, _ = row_features(rows, ('credit_card', 'chequing'))
    arr, lab = np.asarray(matrix), np.asarray(labels)
    result['natural_composition_feature_aggregates'] = {name: {
        source: {'mean': float(np.mean(arr[lab == label, i])), 'median': float(np.median(arr[lab == label, i]))}
        for source, label in (('real', 0), ('synthetic', 1))} for i, name in enumerate(names)}
    result['sign_audit'] = {}
    for source, by_type in (('real', real), ('synthetic', synthetic)):
        rows = by_type.get('credit_card', [])
        charges = [r for r in rows if r['amount'] < 0 and r['category'] != 'Credit card payment']
        # Category-defined merchant spending is independent of the sign being audited.
        merchant = [r for r in rows if r['category'] not in ('Income', 'Internal transfer', 'Credit card payment', 'Other')
                    and r['category'] not in ('Fees & interest',)]
        result['sign_audit'][source] = {'card_rows': len(rows), 'card_negative_share': safe_div(sum(r['amount'] < 0 for r in rows), len(rows)),
            'merchant_spend_rows': len(merchant), 'merchant_spend_negative_share': safe_div(sum(r['amount'] < 0 for r in merchant), len(merchant)),
            'nonpayment_negative_rows': len(charges)}
        purchases = [r for r in rows if r.get('event_kind') in ('purchase', 'purchases')]
        result['sign_audit'][source]['explicit_purchase_rows'] = len(purchases)
        result['sign_audit'][source]['explicit_purchase_negative_share'] = safe_div(sum(r['amount'] < 0 for r in purchases), len(purchases)) if purchases else None
        result['sign_audit'][source]['purchase_label_note'] = 'real purchase kinds are extractor classifications, not human-reviewed debit/refund labels; merchant_spend is a category-defined proxy' if source == 'real' else 'event_kind purchase from fictional ledger'
    result['printed_date_policy_counts'] = dict(Counter(r['printed_date_policy'] for bucket in synthetic.values() for r in bucket))
    return result


def make_report(real_by_type: dict[str, list[dict[str, Any]]], syn_by_type: dict[str, list[dict[str, Any]]],
                real_counts: dict[str, int], syn_households: int) -> dict[str, Any]:
    all_real, all_syn = [], []
    types = ('credit_card', 'chequing')
    per_type = {}
    for kind in types:
        real = [dict(r, source='real') for r in real_by_type.get(kind, [])]
        syn = [dict(r, source='synthetic') for r in syn_by_type.get(kind, [])]
        all_real += real; all_syn += syn
        per_type[kind] = {
            'counts': {'real_work_rows': len(real), 'synthetic_rows': len(syn),
                       'real_accounts': len({r['account'] for r in real}),
                       'synthetic_households': len({r['group'] for r in syn})},
            'marginals': marginals(kind, real, syn),
        }
    classifiers = corrected_classifiers(real_by_type, syn_by_type)
    auc_month = classifiers['account_month']
    auc_row = classifiers['row_shape_amount_timing']
    criteria = [dict(m, account_type=kind) for kind, data in per_type.items()
                for m in data['marginals']]
    criteria += [dict(auc_month, statistic='account_month_classifier_auc', account_type='all'),
                 dict(auc_row, statistic='row_shape_amount_timing_classifier_auc', account_type='all')]
    criteria += [dict(classifiers['within_account_type'][name]['maximum'],
                     statistic=name+'_within_type_maximum_auc', account_type='all')
                 for name in ('row', 'account_month')]
    evaluated = [c for c in criteria if c.get('status') != 'not_evaluable']
    return {
        'schema': SCHEMA, 'corrections': CORRECTIONS,
        'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'verdict': 'pass' if evaluated and len(evaluated) == len(criteria) and all(c['pass'] for c in evaluated) else 'fail',
        'criteria': criteria,
        'account_types': per_type,
        'classifiers': classifiers,
        'counts': {'work_rows': real_counts.get('work_rows', 0),
                   'excluded_nonwork_rows': real_counts.get('excluded_nonwork_rows', 0),
                   'unlabeled_work_rows': real_counts.get('unlabeled_work_rows', 0),
                   'synthetic_rows': len(all_syn), 'synthetic_households': syn_households,
                   'real_accounts': len({r['account'] for group in real_by_type.values() for r in group})},
        'threshold_note': 'The plan states distances must be under their thresholds but gives no numeric KS/JS/share limits; pilot operational limits are KS <= 0.20, JS <= 0.10, share difference <= 0.10. Classifier threshold is the plan value AUC <= 0.75.',
        'caveat': 'Real n is small: about 33 statements and roughly 1.9k WORK rows. Categories are provisional taxonomy-v0 labels; no holdout rows were used.',
    }


def compare_measurement(old_root: Path, new_root: Path, data_root: Path, output: Path) -> dict:
    """Matched, train-only old/new comparison; aggregate output outside v3-full."""
    if not output.resolve().is_relative_to(new_root.resolve()) or output.is_symlink():
        raise ValueError('comparison_output_guard')
    plan = json.loads((new_root / 'plan.json').read_text(encoding='utf-8'))
    specs = plan['households']
    if len(specs) != 30 or any(s['split'] != 'train' for s in specs):
        raise ValueError('comparison_requires_frozen_30_train_households')
    ids = {s['hid'] for s in specs}
    old_plan = json.loads((old_root / 'plan.json').read_text(encoding='utf-8'))
    if not ids <= {s['hid'] for s in old_plan['households'] if s['split'] == 'train'}:
        raise ValueError('matched_households_not_frozen_train')
    real_old, counts = load_real(data_root / 'private/real-v1', corrected=False)
    real_new = {kind: [dict(r, amount=-r['amount'] if kind == 'credit_card' else r['amount'],
                            amount_convention='holder_cashflow') for r in rows] for kind, rows in real_old.items()}
    report = {'schema': 'gate4-measurement-comparison-2', 'corrections': CORRECTIONS,
              'work_counts': counts, 'households_matched': len(ids), 'datasets': {},
              'fold_correction': 'before retains legacy five-fold skips; after uses class-stratified group folds to score every unit',
              'provenance': {'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'old_plan_sha256': hashlib.sha256((old_root / 'plan.json').read_bytes()).hexdigest(),
                  'new_plan_sha256': hashlib.sha256((new_root / 'plan.json').read_bytes()).hexdigest()}}
    for name, root in (('old_descriptors_matched_v3_full', old_root), ('B0B39709_train_sample', new_root)):
        print(json.dumps({'comparison_stage': name, 'phase': 'legacy'}, separators=(',', ':')), flush=True)
        old, households = load_synthetic(root, True, corrected=False, household_ids=ids)
        rows = tagged_rows(real_old, old)
        before = {'row_shape_amount_timing': grouped_auc(rows, row_features, legacy_folds=True),
                  'account_month': grouped_auc(rows, month_features, legacy_folds=True)}
        before_shared_folds = {'row_shape_amount_timing': grouped_auc(rows, row_features),
                               'account_month': grouped_auc(rows, month_features)}
        del rows, old
        print(json.dumps({'comparison_stage': name, 'phase': 'corrected'}, separators=(',', ':')), flush=True)
        new, _ = load_synthetic(root, True, corrected=True, household_ids=ids)
        after = corrected_classifiers(real_new, new)
        natural_rows = tagged_rows(real_new, new)
        after_natural_mix = {'row_shape_amount_timing': grouped_auc(natural_rows, row_features),
                             'account_month': grouped_auc(natural_rows, month_features)}
        report['datasets'][name] = {'calibrated_households': households,
            'synthetic_rows': sum(map(len, new.values())), 'before': before,
            'before_shared_folds': before_shared_folds, 'after_semantics_natural_mix': after_natural_mix, 'after': after}
        del new
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix('.json.tmp')
    temp.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    os.replace(temp, output)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, default=DATA_ROOT)
    parser.add_argument('--synthetic-root', type=Path)
    parser.add_argument('--compare-root', type=Path, help='30-household train sample; compare against matched synthetic-root')
    parser.add_argument('--output', type=Path, help='aggregate measurement-comparison JSON, inside compare-root')
    parser.add_argument('--profile-calibrated-only', action='store_true',
                        help='Compare every eligible CAD account in real-profile households.')
    args = parser.parse_args()
    real_root = args.data_root / 'private/real-v1'
    synthetic_root = args.synthetic_root or args.data_root / 'synthetic/v3-pilot'
    try:
        if args.compare_root:
            if args.output is None:
                raise ValueError('comparison output required')
            compare_measurement(synthetic_root, args.compare_root, args.data_root, args.output)
            print(json.dumps({'status': 'comparison_complete', 'schema': SCHEMA}))
            return 0
        real, counts = load_real(real_root)
        passed = True
        # Default invocation publishes both comparisons; keep the existing flag
        # for callers explicitly requesting only the calibrated report.
        for calibrated in ((True,) if args.profile_calibrated_only else (False, True)):
            synthetic, households = load_synthetic(synthetic_root, calibrated)
            report = make_report(real, synthetic, counts, households)
            report['comparison'] = 'profile_calibrated_households' if calibrated else 'full_world'
            output = synthetic_root / ('reports/gate4-calibrated.json' if calibrated else 'reports/gate4.json')
            output.parent.mkdir(parents=True, exist_ok=True)
            tmp = output.with_suffix('.json.tmp')
            tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            os.replace(tmp, output)
            print(json.dumps({'verdict': report['verdict'], 'comparison': report['comparison'],
                              'work_rows': counts.get('work_rows', 0),
                              'synthetic_rows': report['counts']['synthetic_rows'],
                              'classifiers': {name: report['classifiers'][name] for name in ('account_month', 'row_shape_amount_timing')},
                              'criteria': len(report['criteria'])}, separators=(',', ':')))
            passed = passed and report['verdict'] == 'pass'
            del synthetic, report
        return 0 if passed else 1
    except Exception as error:
        print(type(error).__name__)
        return 2


if __name__ == '__main__':
    sys.exit(main())
