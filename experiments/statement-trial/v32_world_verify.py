"""Independent, bounded ledger/truth/recipe verification; never opens profiles.

python -I world_verify.py OUT
Exit nonzero on any invariant or quota failure. The builder calls verify on its
staging directory and renames it only after success. Rendering is a later step.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import covering
from descriptors import VOCAB, heldout_catalogue, normalized_descriptor, HOLDOUT_FRACTION
from world_truth import render_truth
from realism_gates import business_day as bank_business_day

DEBT = {'credit_card', 'line_of_credit', 'heloc'}
SPLITS = ('train', 'val', 'test', 'ood_test')
# Independent ISO 4217 snapshot for the currencies this world accepts.
ISO_MINOR = {'CAD': 2, 'USD': 2, 'MXN': 2, 'EUR': 2, 'GBP': 2, 'JPY': 0, 'KWD': 3}


def installment_target(target: Decimal, link: dict, currency: str) -> Decimal:
    """Independently interpret the versioned cumulative payment instruction."""
    if link.get('payment_contract') == 'statement-window-1':
        if 'installment' in link or 'installments' in link:
            raise ValueError('legacy_contract_has_installments')
        return target
    position, count = link.get('installment'), link.get('installments')
    if position not in ('1', '2', '3') or count not in ('1', '2', '3') or int(position) > int(count):
        raise ValueError('installment_contract_bounds')
    unit = Decimal(1).scaleb(-ISO_MINOR[currency])
    rounded = target.quantize(unit, rounding=ROUND_HALF_UP)
    return (rounded * Decimal(position) / Decimal(count)).quantize(unit, rounding=ROUND_HALF_UP)


def reject_float(value: str) -> None:
    raise ValueError('published_json_float')


def strict_json(raw: str) -> dict:
    return json.loads(raw, parse_float=reject_float, parse_constant=reject_float)



def read(path: Path) -> dict:
    if path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('json_size_bound')
    return strict_json(path.read_text(encoding='utf-8-sig'))


def lines(path: Path) -> list[dict]:
    result = []
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if len(line) > 1024 * 1024 or len(result) >= 100000:
                raise ValueError('jsonl_size_bound')
            result.append(strict_json(line))
    return result


def seed_for(*parts: object) -> int:
    return int.from_bytes(hashlib.sha256(json.dumps(parts, separators=(',', ':')).encode()).digest(), 'big')


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def new_household_audit_index() -> dict[str, set[str]]:
    """Cross-household descriptor sets used by the unchanged verifier predicates."""
    return {'train_descriptors': set(), 'heldout_descriptors': set()}


def household_must_fix_findings(house, seed: int, audit_index: dict[str, set[str]]) -> dict[str, list[str]]:
    """Evaluate the unchanged world_verify must-fix predicates in memory.

    This is called before a generated household is accepted, so failures are
    retried by the normal 20-attempt builder loop. No rows are persisted.
    """
    findings: dict[str, list[str]] = defaultdict(list)
    accounts = {account['id']: account for account in house.accounts}
    rows_by_account = {aid: sorted((row for row in house.rows if row['account'] == aid),
                                   key=lambda row: (row['post_date'], row['id']))
                       for aid in accounts}
    train_local = set()
    heldout_local = set()
    _, heldout_ids = heldout_catalogue(seed)
    for row in house.rows:
        if house.spec['split'] == 'train':
            train_local.add(normalized_descriptor(row['description']))
        if row.get('merchant_id') in heldout_ids:
            heldout_local.add(normalized_descriptor(row['description']))
    if (train_local & audit_index['heldout_descriptors']
            or heldout_local & audit_index['train_descriptors']
            or train_local & heldout_local):
        findings['heldout_descriptor_leak'].append(house.hid)

    for aid, account in accounts.items():
        rows = rows_by_account[aid]
        if account['product'] not in DEBT:
            injected_opening = ('ACCOUNT-NEGATIVE' in account.get('edge_ids', [])
                                and 'ACCOUNT-NEGATIVE' in house.inject and Decimal(account['opening']) < 0)
            first_income = next(((row['post_date'], row['id']) for row in rows
                                 if row['kind'] == 'payroll' and Decimal(row['amount']) > 0), None)
            balance = Decimal(account['opening'])
            bad_balance = Decimal(account['opening']) < 0 and not injected_opening
            for row in rows:
                balance += Decimal(row['amount'])
                if balance < 0 and not (injected_opening and first_income is not None
                                        and (row['post_date'], row['id']) < first_income):
                    bad_balance = True
            if bad_balance:
                findings['no_uninjected_negative_balance'].append(aid)

    def q(value: Decimal, currency: str) -> str:
        result = value.quantize(Decimal('1').scaleb(-ISO_MINOR[currency]), rounding=ROUND_HALF_UP)
        return str(abs(result) if result.is_zero() else result)

    for row in house.rows:
        if row['kind'] != 'interest':
            continue
        account = accounts[row['account']]
        factor = Decimal('-1') if account['product'] in DEBT else Decimal('1')
        prior = Decimal(account['opening']) + factor * sum(
            (Decimal(other['amount']) for other in house.rows if other['account'] == row['account']
             and (other['post_date'], other['id']) < (row['post_date'], row['id'])), Decimal('0'))
        if row.get('interest_basis') != q(max(Decimal('0'), prior), account['currency']):
            findings['interest_balance_basis'].append(row['id'])

    modes = ('full', 'statement_balance', 'partial', 'minimum')
    pending = {link['txn_ids'][1] for link in house.links if link.get('payment_mode') in modes}
    pending_debits = {link['txn_ids'][0] for link in house.links if link.get('payment_mode') in modes}
    row_by_id = {row['id']: row for row in house.rows}
    cut_by_id = {cut['id']: cut for cut in house.cuts}
    for link in sorted(house.links, key=lambda item: (row_by_id[item['txn_ids'][0]]['post_date'], item['id'])):
        mode = link.get('payment_mode')
        if mode not in modes:
            continue
        debit, credit = (row_by_id[identity] for identity in link['txn_ids'])
        card, source = accounts[credit['account']], accounts[debit['account']]
        account_rows = rows_by_account[card['id']]
        basis = max(Decimal('0'), Decimal(card['opening']) - sum(
            (Decimal(row['amount']) for row in account_rows
             if (row['post_date'], row['id']) < (debit['post_date'], debit['id'])
             and row['id'] not in pending), Decimal('0')))
        if link.get('payment_contract') in ('statement-window-1', 'statement-window-2'):
            cycle = cut_by_id[link['statement_cycle_id']]
            close = date.fromisoformat(cycle['period_end'])
            statement = max(Decimal('0'), Decimal(cycle['closing']))
            minimum = min(statement, max(Decimal(card['minimum_floor']), statement * Decimal(card['minimum_percent'])))
            target = statement if mode in ('full', 'statement_balance') else minimum if mode == 'minimum' else min(
                statement, max(Decimal(card['minimum_floor']), statement * Decimal('.4')))
            target = installment_target(target, link, card['currency'])
            paid = sum((Decimal(row['amount']) for row in account_rows if row['kind'] == 'card_payment'
                        and close.isoformat() < row['post_date'] <= credit['post_date']
                        and row['id'] not in pending), Decimal('0'))
            projected = floor = basis
            for row in account_rows:
                if ((row['post_date'], row['id']) >= (credit['post_date'], credit['id'])
                        and row['id'] not in pending and row['kind'] != 'interest'):
                    projected -= Decimal(row['amount'])
                    floor = min(floor, projected)
            requested = min(max(Decimal('0'), Decimal(q(target, card['currency'])) - paid),
                            max(Decimal('0'), floor))
        elif mode == 'full':
            requested = basis
        elif mode == 'statement_balance':
            from calendar import monthrange
            day = date.fromisoformat(debit['post_date'])
            close = day.replace(day=min(card['cycle_day'], monthrange(day.year, day.month)[1]))
            if close >= day:
                previous = close.replace(day=1) - timedelta(days=1)
                close = previous.replace(day=min(card['cycle_day'], previous.day))
            statement = max(Decimal('0'), Decimal(card['opening']) - sum(
                (Decimal(row['amount']) for row in account_rows if row['post_date'] <= close.isoformat()
                 and row['id'] not in pending), Decimal('0')))
            requested = min(basis, statement)
        else:
            requested = min(basis, max(Decimal(card['minimum_floor']),
                                       basis * (Decimal(card['minimum_percent']) if mode == 'minimum' else Decimal('.4'))))
        running = Decimal(source['opening'])
        available = None
        for row in sorted((row for row in rows_by_account[source['id']] if row['id'] not in pending_debits),
                          key=lambda item: (item['post_date'], item['id'])):
            future = (row['post_date'], row['id']) >= (debit['post_date'], debit['id'])
            if future and available is None:
                available = running
            running += Decimal(row['amount'])
            if future:
                available = running if available is None else min(available, running)
        available = max(Decimal('0'), available if available is not None else running)
        if not (link.get('payment_basis') == q(basis, card['currency'])
                and link.get('requested_payment') == q(requested, card['currency'])
                and link.get('available_funds') == q(available, source['currency'])
                and credit['amount'] == q(min(requested, available), card['currency'])):
            findings['funds_limited_payment'].append(link['id'])
        pending.discard(credit['id'])
        pending_debits.discard(debit['id'])

    positive_links = {frozenset(link['txn_ids']) for link in house.links}
    positives = negatives = hard_negatives = 0
    for pair in house.matcher_pairs:
        left, right = row_by_id[pair['left']], row_by_id[pair['right']]
        positive = frozenset((left['id'], right['id'])) in positive_links
        positives += pair['label'] == 'positive'
        negatives += pair['label'] == 'negative'
        hard = (not positive and left['account'] != right['account']
                and left['currency'] == right['currency']
                and left['kind'] in ('card_payment', 'transfer') and right['kind'] in ('card_payment', 'transfer')
                and Decimal(left['amount']) * Decimal(right['amount']) < 0
                and abs(abs(Decimal(left['amount'])) - abs(Decimal(right['amount'])))
                    <= max(abs(Decimal(left['amount'])), abs(Decimal(right['amount']))) * Decimal('.05')
                and abs((date.fromisoformat(left['post_date']) - date.fromisoformat(right['post_date'])).days) <= 10)
        if pair.get('hard') and not hard:
            findings['matcher_hard_evidence'].append(pair['left'] + '/' + pair['right'])
        hard_negatives += pair['label'] == 'negative' and hard
    if negatives != 9 * positives:
        findings['matcher_1_to_9'].append(house.hid)
    return dict(findings)


def register_household_descriptors(house, seed: int, audit_index: dict[str, set[str]]) -> None:
    _, heldout_ids = heldout_catalogue(seed)
    if house.spec['split'] == 'train':
        audit_index['train_descriptors'].update(normalized_descriptor(row['description']) for row in house.rows)
    audit_index['heldout_descriptors'].update(normalized_descriptor(row['description']) for row in house.rows
                                               if row.get('merchant_id') in heldout_ids)


def verify(out: Path) -> dict:
    plan = read(out / 'plan.json')
    receipt = read(out / 'build_receipt.json')
    digest = hashlib.sha256((out / 'plan.json').read_bytes()).hexdigest()
    warnings = []
    failures = 0
    errors = []
    checks = Counter()
    failed_checks = Counter()
    def check(ok: bool, name: str, context: str = '') -> None:
        nonlocal failures
        checks[name] += 1
        if not ok:
            failures += 1
            failed_checks[name] += 1
            if len(errors) < 60 and failed_checks[name] <= 3:
                errors.append(name + (':' + context if context else ''))
    def q(value: Decimal, cur: str) -> str:
        result = value.quantize(Decimal('1').scaleb(-ISO_MINOR[cur]), rounding=ROUND_HALF_UP)
        return str(abs(result) if result.is_zero() else result)
    check(plan['minor_units'] == ISO_MINOR, 'iso_minor_units')
    check(receipt['schema'] == 'world-build-receipt-2', 'manifest_receipt_schema')
    check(digest == receipt['plan_sha256'], 'frozen_plan_hash')
    check(plan['frozen_at_ns'] == receipt['frozen_at_ns'] < receipt['truths_finished_at_ns'], 'frozen_plan_order')
    for filename, expected_hash in plan['code_sha256'].items():
        source = Path(__file__).with_name(filename)
        if not source.exists() or file_hash(source) != expected_hash:
            warnings.append('recorded_code_mismatch:' + filename)
    manifested = receipt.get('files_sha256', {})
    published = {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()
                 and p.relative_to(out).parts[0] not in ('docs', 'reports', 'tasks', 'models', 'export', '.render-staging')
                 and p.name not in ('.pilot-render.lock',)
                 and p.relative_to(out).as_posix() not in receipt.get('retained_files_sha256', {})
                 and p.relative_to(out).as_posix() not in ('build_receipt.json', 'coverage.json')}
    check(set(manifested) == published, 'published_manifest_inventory')
    for rel, expected_hash in manifested.items():
        target = out / rel
        safe = not Path(rel).is_absolute() and '..' not in Path(rel).parts and target.resolve().is_relative_to(out.resolve()) and not target.is_symlink()
        check(safe, 'manifest_path_guard', rel)
        if safe:
            check(target.is_file() and file_hash(target) == expected_hash, 'published_file_hash', rel)
    # Parse every published world JSON/JSONL, including summary and receipt, with
    # floats/non-finite constants rejected. Retained nonstatement media is opaque.
    for rel in sorted(published | {'build_receipt.json'} | ({'coverage.json'} if (out / 'coverage.json').exists() else set())):
        path = out / rel
        if path.suffix in ('.json', '.yaml'):
            read(path)
            check(True, 'decimal_only_json', rel)
        elif path.suffix == '.jsonl':
            lines(path)
            check(True, 'decimal_only_jsonl', rel)
    for rel, expected_hash in receipt.get('retained_files_sha256', {}).items():
        target = out / rel
        check(not Path(rel).is_absolute() and '..' not in Path(rel).parts and target.resolve().is_relative_to(out.resolve()), 'retained_path_guard')
        if not target.resolve().is_relative_to(out.resolve()):
            continue
        check(file_hash(target) == expected_hash, 'retained_artifact_hash', rel)
    cat = read(out / 'edge_cases.yaml')
    check(cat == plan['quotas'], 'catalogue_frozen')
    catalogue = {e['id']: e for e in cat['entries']}
    actual_assignments, truth_paths = [], set()
    family_splits, institution_splits = {}, {}
    household_counts, cut_counts, document_counts = Counter(), Counter(), Counter()
    links_count, profile_sources, counts = Counter(), Counter(), Counter()
    edges = {s: defaultdict(set) for s in SPLITS}
    doc_edges = {s: Counter() for s in SPLITS}
    merchant_splits = defaultdict(set)
    merchants_catalogue, heldout_ids = heldout_catalogue(plan['seed'])
    train_descriptors, heldout_descriptors = set(), set()
    ratios = defaultdict(list)
    activity_months = defaultdict(list)
    refund_partial = refund_total = purchases_total = 0
    matcher_counts = Counter()
    purchase_lags = Counter()
    starts, duplicate_descriptions, duplicate_amounts = set(), set(), set()
    payroll_amounts, rent_amounts = set(), set()
    planned_documents = {d['id']: d for d in plan['documents']}
    actual_documents = set()
    real_like_docs = 0
    csv_only_docs = 0
    calibrated_households = 0
    for spec in plan['households']:
        hid, split = spec['hid'], spec['split']
        root = out / 'households' / hid
        world = read(root / 'world.json')
        records = lines(root / 'ledger.jsonl')
        links = lines(root / 'links.jsonl')
        cuts = lines(root / 'cuts.jsonl')
        rows = {r['id']: r for r in records}
        link_map = {l['id']: l for l in links}
        cut_map = {c['id']: c for c in cuts}
        accounts = {a['id']: a for a in world['accounts']}
        check(len(rows) == len(records) and len(link_map) == len(links) and len(cut_map) == len(cuts), 'unique_ids', hid)
        check(2 <= len(accounts) <= 7 and 6 <= spec['months'] <= 60, 'world_bounds', hid)
        check(world['plan_sha256'] == digest and all(world[k] == spec[k] for k in spec), 'world_plan', hid)
        bucket = seed_for('household-split-v3', hid) % 100
        base = 'train' if bucket < 80 else 'val' if bucket < 90 else 'test'
        check(spec['base_split'] == base and (split == base or split == 'ood_test' and base == 'train'), 'household_hash_split', hid)
        check(bool(world['life_events']), 'life_events', hid)
        profile_sources[spec['profile_source']] += 1
        calibrated_households += spec['profile_source'].startswith('real:')
        household_counts[split] += 1
        counts.update(households=1, accounts=len(accounts), months=spec['months'], transactions=len(rows), cuts=len(cuts))
        check('merchant_holdout_ids' not in world, 'no_holdout_answer_in_world', hid)
        income = Decimal(world['monthly_income'])
        starts.add(world['start'])
        for budget in world['monthly_budgets']:
            check(Decimal('.7') <= Decimal(budget['spend_ratio']) <= Decimal('1.05'), 'income_spend_budget', hid)
            check(Decimal(budget['budget']) == Decimal(q(Decimal(budget['income']) * Decimal(budget['spend_ratio']), world['assignment']['home_currency'])), 'budget_arithmetic', hid)
        merchants = {m['merchant_id']: m for m in world['merchants']}
        for mid in set(merchants) & heldout_ids:
            check(split == ('val', 'test', 'ood_test')[seed_for(plan['seed'], mid, 'merchant-owner') % 3], 'heldout_catalogue_owner', hid)
        by_account = defaultdict(list)
        for row in records:
            rid = row['id']
            account = accounts[row['account']]
            cur = account['currency']
            check(row['household'] == hid and row['currency'] == cur, 'row_ownership', rid)
            check(row['category_seed'] in VOCAB, 'taxonomy_category', rid)
            check(isinstance(row['amount'], str) and q(Decimal(row['amount']), cur) == row['amount'], 'money_precision', rid)
            check(account['open_date'] <= row['trans_date'] <= row['post_date'] <= account['close_date'], 'row_dates', rid)
            trans, posted = date.fromisoformat(row['trans_date']), date.fromisoformat(row['post_date'])
            business_days = sum((trans + timedelta(days=d)).weekday() < 5 for d in range(1, (posted - trans).days + 1))
            check(posted.weekday() < 5 and 0 <= business_days <= 5, 'business_posting_lag', rid)
            if row['kind'] in ('card_payment', 'transfer', 'fx_transfer', 'refund', 'chargeback', 'balance_transfer'):
                check(bool(row['link_ids']), 'orphan_link', rid)
            if row['kind'] in ('payroll', 'deposit', 'invoice'):
                check(account['product'] in ('chequing', 'business_chequing'), 'income_product', rid)
            if row['kind'] in ('purchase', 'subscription', 'housing', 'utilities'):
                check(account['product'] in ('chequing', 'business_chequing', 'credit_card'), 'spending_product', rid)
            if account['product'] in ('line_of_credit', 'heloc'):
                check(row['kind'] in ('draw', 'card_payment', 'interest'), 'loc_activity', rid)
            if row['kind'] == 'payroll': payroll_amounts.add(row['amount'])
            if row['kind'] == 'housing': rent_amounts.add(row['amount'])
            if row['kind'] == 'purchase' and not row.get('injected'):
                purchase_lags['total'] += 1
                purchase_lags['same_or_next'] += business_days <= 1
            purchases_total += row['kind'] == 'purchase' and Decimal(row['amount']) < 0
            if row['kind'] == 'interest':
                check('interest_basis' in row and 'interest_apr' in row, 'interest_terms_present', rid)
                expected_interest = (Decimal('0') if row.get('previous_cycle_paid_in_full') else
                                     Decimal(row['interest_basis']) * Decimal(row['interest_apr']) * row.get('interest_days', 30) / (100 * Decimal(row.get('interest_year_days', 360))) *
                                     (-1 if account['product'] in DEBT else 1))
                check(row['amount'] == q(expected_interest, cur) and (row.get('interest_year_days') == 365 or world['schema'] != 'household-world-3.3'),
                      'interest_formula', rid)
                prior = Decimal(account['opening']) + (Decimal('-1') if account['product'] in DEBT else Decimal('1')) * sum(
                    (Decimal(r['amount']) for r in records if r['account'] == account['id'] and
                     (r['post_date'], r['id']) < (row['post_date'], row['id'])), Decimal('0'))
                check(row['interest_basis'] == q(max(Decimal('0'), prior), cur), 'interest_balance_basis', rid)
            check(all(lid in link_map and rid in link_map[lid]['txn_ids'] for lid in row['link_ids']), 'reverse_link', rid)
            if split == 'train':
                train_descriptors.add(normalized_descriptor(row['description']))
            if row['merchant_id']:
                check(row['merchant_id'] in merchants, 'merchant_identity', rid)
                merchant_splits[row['merchant_id']].add(split)
                check(row['category_seed'] == merchants[row['merchant_id']]['category_seed'], 'merchant_category', rid)
                normalized = normalized_descriptor(row['description'])
                if row['merchant_id'] in heldout_ids:
                    heldout_descriptors.add(normalized)
            fx = row['fx']
            if fx:
                check(q(Decimal(fx['amount']), fx['currency']) == fx['amount'], 'fx_original_precision', rid)
                converted = q(Decimal(fx['amount']) * Decimal(fx['rate']), cur)
                check(converted == fx['converted'] and abs(Decimal(row['amount'])) == Decimal(converted) + (Decimal(fx['fee']) if fx['fee_folded'] else Decimal('0')), 'fx_conversion', rid)
            by_account[account['id']].append(row)
            for edge in row['edge_ids']:
                check(edge in catalogue, 'known_edge', rid)
                if edge.startswith('LINK-') or edge in ('CARD-CHARGEBACK', 'CARD-BALANCE-TRANSFER', 'CARD-LIMIT-BREACH', 'EVENT-CASH-ADVANCE'):
                    continue  # count paired cases, not both endpoints
                if edge == 'AMT-ZERO':
                    check(Decimal(row['amount']) == 0, 'zero_case', rid)
                elif edge == 'DATE-TXN-POST':
                    check(row['trans_date'] != row['post_date'], 'date_case', rid)
                elif edge.startswith('AMT-FX-'):
                    check(bool(fx) or edge == 'AMT-FX-FEE-SEPARATE' and row['kind'] == 'fee_fx', 'fx_case', rid)
                elif edge.startswith('EVENT-INTEREST-'):
                    check(row['kind'] == 'interest' and (Decimal(row['amount']) < 0) == (edge == 'EVENT-INTEREST-CHARGED'), 'interest_case', rid)
                edges[split][edge].add(rid)
        for i, budget in enumerate(world['monthly_budgets']):
            start = budget['month']
            stop = world['monthly_budgets'][i + 1]['month'] if i + 1 < len(world['monthly_budgets']) else (date.fromisoformat(world['end']) + timedelta(days=1)).isoformat()
            spending = -sum((Decimal(r['amount']) for r in records if start <= r['post_date'] < stop and
                            r['currency'] == world['assignment']['home_currency'] and not r.get('injected') and
                            r['kind'] in ('purchase', 'housing', 'utilities', 'subscription', 'fee') and Decimal(r['amount']) < 0), Decimal('0'))
            check(Decimal('.70') <= spending / Decimal(budget['income']) <= Decimal('1.05'), 'observed_spend_income', hid)
        connected = set()
        for link in links:
            lid = link['id']
            check(len(link['txn_ids']) == 2 and all(r in rows for r in link['txn_ids']), 'link_endpoints', lid)
            a, b = (rows[r] for r in link['txn_ids'])
            da, db = Decimal(a['amount']), Decimal(b['amount'])
            check(link['household'] == hid and all(lid in r['link_ids'] for r in (a, b)), 'link_symmetry', lid)
            check(link['amounts'] == [a['amount'], b['amount']] and link['currencies'] == [a['currency'], b['currency']], 'link_sides', lid)
            kind = link['kind']
            links_count[kind] += 1
            if kind == 'fx_transfer':
                check(da <= 0 <= db and a['currency'] != b['currency'] and q(-da * Decimal(link['fx_rate']), b['currency']) == b['amount'], 'fx_link_amounts', lid)
            elif kind in ('refund', 'chargeback'):
                check(a['account'] == b['account'] and a['currency'] == b['currency'] and da < 0 < db and db <= -da,
                      'refund_amounts', lid)
                check((db < -da) == (link.get('refund_mode') == 'partial'), 'refund_mode', lid)
                if kind == 'refund' and a['kind'] == 'purchase':
                    refund_total += 1
                    refund_partial += db < -da
            elif kind == 'duplicate':
                check(a['account'] == b['account'] and da == db and a['description'] == b['description'], 'duplicate_rows', lid)
                duplicate_descriptions.add(a['description'])
                duplicate_amounts.add(a['amount'])
            else:
                check(a['currency'] == b['currency'] and da + db == 0 and a['account'] != b['account'], 'paired_amounts', lid)
            first, second = date.fromisoformat(a['post_date']), date.fromisoformat(b['post_date'])
            lag = (second - first).days
            business = sum(bank_business_day(first + timedelta(days=d)) for d in range(1, max(0, lag) + 1))
            check(lag >= 0 and business <= 7 and bank_business_day(second), 'link_lags_0_7_business_days', lid)
            if a['account'] != b['account']:
                connected.update((a['account'], b['account']))
            if link.get('payment_mode') == 'wrong_card':
                check(link['intended_account'] != b['account'] == link['actual_account'], 'wrong_card_case', lid)
            if 'LINK-IN-TRANSIT' in link['edge_ids']:
                check(a['post_date'][:7] != b['post_date'][:7], 'in_transit_case', lid)
            if 'LINK-REFUND-BEFORE-CUT' in link['edge_ids']:
                purchase_cuts = [c for c in cuts if c['account'] == a['account'] and not c['duplicate'] and not c['overlap'] and a['id'] in c['txn_ids']]
                check(len(purchase_cuts) == 1 and b['post_date'] <= purchase_cuts[0]['period_end'], 'refund_before_cut', lid)
            derived_link_edges = set()
            if 'CARD-LIMIT-BREACH' in link['edge_ids']:
                limit = Decimal(accounts[a['account']]['credit_limit'])
                actual_breach = kind == 'refund' and da + db == 0 and any(
                    r['account'] == a['account'] and (a['post_date'], a['id']) <= (r['post_date'], r['id']) < (b['post_date'], b['id'])
                    and Decimal(r['balance']) > limit for r in records)
                check(actual_breach, 'limit_breach_fixture', lid)
                if actual_breach: derived_link_edges.add('CARD-LIMIT-BREACH')
            if kind == 'chargeback' and a['kind'] == 'purchase' and b['kind'] == 'chargeback':
                derived_link_edges.add('CARD-CHARGEBACK')
            if a['kind'] == b['kind'] == 'balance_transfer' and a['account'] != b['account']:
                derived_link_edges.add('CARD-BALANCE-TRANSFER')
            if kind == 'card_payment' and link.get('intended_account') and link['intended_account'] != b['account']:
                derived_link_edges.add('LINK-WRONG-CARD')
            if link.get('payment_group'):
                peers = [l for l in links if l.get('payment_group') == link['payment_group']]
                if len({rows[l['txn_ids'][1]]['account'] for l in peers}) >= 2:
                    derived_link_edges.add('LINK-SPLIT-CARDS')
            for edge in set(link['edge_ids']) - {'CARD-CHARGEBACK', 'CARD-BALANCE-TRANSFER', 'CARD-LIMIT-BREACH', 'LINK-WRONG-CARD', 'LINK-SPLIT-CARDS'} | derived_link_edges:
                edges[split][edge].add(lid)
        pairs = lines(root / 'matcher_pairs.jsonl')
        positives = {frozenset(l['txn_ids']) for l in links}
        unique_pairs = set()
        for pair in pairs:
            left, right = rows[pair['left']], rows[pair['right']]
            key = (left['id'], right['id'])
            check(key not in unique_pairs, 'matcher_unique_pair', hid)
            unique_pairs.add(key)
            positive = frozenset(key) in positives
            check((pair['label'] == 'positive') == positive, 'matcher_label', hid)
            hard = (not positive and left['account'] != right['account']
                    and left['currency'] == right['currency']
                    and left['kind'] in ('card_payment', 'transfer') and right['kind'] in ('card_payment', 'transfer')
                    and Decimal(left['amount']) * Decimal(right['amount']) < 0
                    and abs(abs(Decimal(left['amount'])) - abs(Decimal(right['amount'])))
                        <= max(abs(Decimal(left['amount'])), abs(Decimal(right['amount']))) * Decimal('.05')
                    and abs((date.fromisoformat(left['post_date']) - date.fromisoformat(right['post_date'])).days) <= 10)
            if pair['hard']:
                check(hard, 'matcher_hard_evidence', hid)
            matcher_counts[pair['label']] += 1
            matcher_counts['hard_negative'] += pair['label'] == 'negative' and hard
        check(connected == set(accounts), 'all_accounts_linked', hid)
        for account in accounts.values():
            aid, cur = account['id'], account['currency']
            actual_assignments.append({k: account[k] for k in ('id', 'household', *covering.ACCOUNT_AXES)})
            family = account['layout_family']
            check(family not in family_splits or family_splits[family] == split, 'family_split_leak', aid)
            family_splits[family] = split
            institution = account['institution']['name']
            check(institution not in institution_splits or institution_splits[institution] == split, 'institution_split_leak', aid)
            institution_splits[institution] = split
            factor = Decimal('-1') if account['product'] in DEBT else Decimal('1')
            balance = Decimal(account['opening'])
            ar = sorted(by_account[aid], key=lambda r: (r['post_date'], r['id']))
            for row in ar:
                balance += factor * Decimal(row['amount'])
                check(row['balance'] == q(balance, cur), 'running_balance', row['id'])
            check(account['closing'] == q(balance, cur), 'account_closing', aid)
            balances = [Decimal(account['opening'])] + [Decimal(r['balance']) for r in ar]
            breach = max(balances) > Decimal(account['credit_limit']) if account['product'] in DEBT else min(balances) < -Decimal(account['overdraft_limit'])
            check(account['limit_breach'] == breach, 'limit_breach_flag', aid)
            if account['product'] in DEBT:
                windows = [(rows[l['txn_ids'][0]], rows[l['txn_ids'][1]]) for l in links if 'CARD-LIMIT-BREACH' in l['edge_ids']
                           and rows[l['txn_ids'][0]]['account'] == aid]
                check(all(Decimal(r['balance']) <= Decimal(account['credit_limit']) or
                          'CARD-LIMIT-BREACH' in spec['inject'] and any(
                              (a['post_date'], a['id']) <= (r['post_date'], r['id']) < (b['post_date'], b['id']) for a, b in windows)
                          for r in ar) and Decimal(account['opening']) <= Decimal(account['credit_limit']),
                      'no_uninjected_limit_breach', aid)
            else:
                injected_opening = 'ACCOUNT-NEGATIVE' in account['edge_ids'] and 'ACCOUNT-NEGATIVE' in spec['inject'] and Decimal(account['opening']) < 0
                first_income = next(((r['post_date'], r['id']) for r in ar if r['kind'] == 'payroll' and Decimal(r['amount']) > 0), None)
                check((Decimal(account['opening']) >= 0 or injected_opening) and all(
                    Decimal(r['balance']) >= 0 or injected_opening and first_income is not None and (r['post_date'], r['id']) < first_income for r in ar),
                      'no_uninjected_negative_balance', aid)
            check(account['monthly_income_equivalent'] == q(income * Decimal(account['income_fx_rate']), cur), 'income_currency_basis', aid)
            ratio = Decimal(account['closing']) / Decimal(account['monthly_income_equivalent'])
            ratios[account['product']].append(ratio)
            if account['product'] not in DEBT:
                check(abs(ratio) < 12, 'closing_income_plausibility', aid)
            months = Counter(r['post_date'][:7] for r in ar)
            cursor_month = date.fromisoformat(account['open_date']).replace(day=1)
            end_month = date.fromisoformat(account['close_date']).replace(day=1)
            while cursor_month <= end_month:
                activity_months[world['assignment']['activity']].append(months[cursor_month.isoformat()[:7]])
                cursor_month = (cursor_month.replace(day=28) + timedelta(days=4)).replace(day=1)
            base_cuts = sorted((c for c in cuts if c['account'] == aid and not c['duplicate'] and not c['overlap']), key=lambda c: c['period_start'])
            cursor, prior = account['open_date'], account['opening']
            for c in base_cuts:
                check(c['period_start'] == cursor and c['opening'] == prior, 'cut_continuity', c['id'])
                cursor = (date.fromisoformat(c['period_end']) + timedelta(days=1)).isoformat()
                prior = c['closing']
            check(cursor == (date.fromisoformat(account['close_date']) + timedelta(days=1)).isoformat(), 'complete_history', aid)
        for c in cuts:
            cid = c['id']
            cut_counts[split] += 1
            account = accounts[c['account']]
            cur = account['currency']
            factor = Decimal('-1') if account['product'] in DEBT else Decimal('1')
            ar = by_account[c['account']]
            selected = [r for r in ar if c['period_start'] <= r['post_date'] <= c['period_end']]
            opening = Decimal(account['opening']) + sum((factor * Decimal(r['amount']) for r in ar if r['post_date'] < c['period_start']), Decimal('0'))
            closing = opening + sum((factor * Decimal(r['amount']) for r in selected), Decimal('0'))
            check(c['household'] == hid and c['split'] == split, 'cut_ownership', cid)
            check(c['txn_ids'] == [r['id'] for r in selected] and c['opening'] == q(opening, cur) and c['closing'] == q(closing, cur), 'cut_reconciliation', cid)
            check(c['layout_family'] == account['layout_family'], 'cut_layout', cid)
            if c['duplicate']:
                parent = cut_map[c['duplicate_of']]
                check(all(c[k] == parent[k] for k in ('opening', 'closing', 'txn_ids', 'period_start', 'period_end')), 'duplicate_cut', cid)
            if c['overlap']:
                check(sum(b['account'] == c['account'] and not b['duplicate'] and not b['overlap'] and b['period_start'] <= c['period_end'] and b['period_end'] >= c['period_start'] for b in cuts) >= 2, 'overlap_cut', cid)
            if 'STMT-ZERO' in c['edge_ids']:
                check(not selected, 'empty_cut_case', cid)
            if 'STMT-SINGLE' in c['edge_ids']:
                check(len(selected) == 1, 'single_cut_case', cid)
            derived = set()
            begin, finish = date.fromisoformat(c['period_start']), date.fromisoformat(c['period_end'])
            length = (finish - begin).days + 1
            if length < 28: derived.add('DATE-SHORT-CYCLE')
            if length > 31: derived.add('DATE-LONG-CYCLE')
            if begin.year != finish.year: derived.add('DATE-YEAR-BOUNDARY')
            if any(r['kind'] == 'cash' and Decimal(r['amount']) < 0 for r in selected): derived.add('EVENT-CASH-ADVANCE')
            if not c['corrected'] and any(x['id'] != cid and not x['corrected'] and x['account'] == c['account'] and
                    all(x[k] == c[k] for k in ('period_start', 'period_end', 'txn_ids')) for x in cuts):
                derived.add('XST-DUPLICATE')
            if any(x['account'] == c['account'] and not x['duplicate'] and not x['overlap'] and
                   x['period_start'] >= c['period_start'] and x['period_end'] <= c['period_end'] and
                   (x['period_start'], x['period_end']) != (c['period_start'], c['period_end']) for x in cuts):
                derived.add('XST-OVERLAP')
            if c['period_end'] == account['close_date'] < world['end']: derived.add('XST-CLOSED')
            if not c['withheld'] and any(x['withheld'] and x['account'] == c['account'] and
                    date.fromisoformat(x['period_end']) + timedelta(days=1) == begin for x in cuts):
                derived.add('XST-MISSING-STMT')
            if not c['withheld']:
                for edge in (set(c['edge_ids']) | set(account['edge_ids'])) - {
                        'DATE-SHORT-CYCLE', 'DATE-LONG-CYCLE', 'DATE-YEAR-BOUNDARY', 'XST-CLOSED',
                        'XST-DUPLICATE', 'XST-OVERLAP', 'XST-MISSING-STMT', 'EVENT-CASH-ADVANCE'} | derived:
                    if edge == 'CARD-CREDIT-BALANCE' and not (account['product'] == 'credit_card' and opening < 0):
                        continue
                    if edge == 'ACCOUNT-NEGATIVE' and not (account['product'] not in DEBT and Decimal(account['opening']) < 0 and 'ACCOUNT-NEGATIVE' in spec['inject'] and c['period_start'] == account['open_date']):
                        continue
                    expected_product = {'PROD-LOC': 'line_of_credit', 'PROD-HELOC': 'heloc', 'PROD-BUSINESS': 'business_chequing'}.get(edge)
                    if expected_product:
                        check(account['product'] == expected_product, 'product_edge_case', cid)
                    if edge in ('PROD-USD', 'AMT-MXN'):
                        check(cur == ('USD' if edge == 'PROD-USD' else 'MXN'), 'currency_edge_case', cid)
                    if edge == 'EVENT-CASH-ADVANCE' or (edge in catalogue and catalogue[edge]['layer'] == 'statement') or edge.startswith('PROD-') or edge in ('AMT-MXN', 'CARD-CREDIT-BALANCE', 'ACCOUNT-NEGATIVE'):
                        if edge == 'ACCOUNT-NEGATIVE':
                            edges[split][edge].add(account['id'])
                        elif edge == 'EVENT-CASH-ADVANCE':
                            edges[split][edge].update(r['id'] for r in selected if r['kind'] == 'cash' and Decimal(r['amount']) < 0)
                        else:
                            edges[split][edge].add(cid)
            if c['withheld'] or c.get('component_only'):
                check(not (out / 'statements' / split / (cid + '.truth.json')).exists(), 'non_document_cut', cid)
                continue
            path = out / 'statements' / split / (cid + '.truth.json')
            truth_paths.add(path.relative_to(out).as_posix())
            truth = read(path)
            actual_documents.add(cid)
            document_counts[split] += 1
            counts['statement_truths'] += 1
            real_like_docs += truth['layout_family'] in covering.REAL_FAMILIES
            csv_only_docs += truth['csv_only']
            check(truth['schema'] == 'statement-truth-3' and truth['household'] == hid and truth['split'] == split, 'truth_ownership', cid)
            check(truth['plan_sha256'] == digest and plan['frozen_at_ns'] < truth['created_at_ns'] <= receipt['truths_finished_at_ns'] and path.stat().st_mtime_ns >= (out / 'plan.json').stat().st_mtime_ns, 'truth_after_freeze', cid)
            planned = planned_documents[cid]
            check(all(truth[k] == planned[k] for k in ('id', 'household', 'split', 'layout_family', 'csv_only', 'render_directives')), 'document_plan', cid)
            components = truth.get('accounts', [truth])
            check([part['id'] for part in components] == truth['component_cut_ids'], 'document_components', cid)
            for part in components:
                part_cut = cut_map[part['id']]
                check(part['account'] == part_cut['account'] and part['opening'] == part_cut['opening'] and part['closing'] == part_cut['closing'], 'truth_balances', part['id'])
                expected = [rows[r] for r in part_cut['txn_ids']]
                check([r['id'] for r in part['rows']] == part_cut['txn_ids'], 'truth_row_inventory', part['id'])
                credits = sum((Decimal(r['amount']) for r in expected if Decimal(r['amount']) >= 0), Decimal('0'))
                debits = -sum((Decimal(r['amount']) for r in expected if Decimal(r['amount']) < 0), Decimal('0'))
                check(part['total_credits'] == q(credits, cur) and part['total_debits'] == q(debits, cur), 'truth_totals', part['id'])
                for tr, lr in zip(part['rows'], expected):
                    check(tr['signed_amount'] == lr['amount'] and tr['amount'] == q(abs(Decimal(lr['amount'])), cur) and tr['direction'] == ('credit' if Decimal(lr['amount']) > 0 else 'debit' if Decimal(lr['amount']) < 0 else 'neutral') and all(tr[k] == lr[k] for k in ('kind', 'description', 'post_date', 'trans_date', 'fx', 'merchant_id', 'category_seed', 'link_ids', 'balance')), 'truth_row_content', tr['id'])
                check(part['credit_count'] == sum(Decimal(r['amount']) > 0 for r in expected), 'strict_credit_count', part['id'])
                if part['product_subtype'] in DEBT:
                    # Independent row-type classification, not a residual sum.
                    buckets = Counter()
                    for r in expected:
                        amount = Decimal(r['amount'])
                        if amount == 0: continue
                        if amount > 0:
                            bucket = 'payments' if r['kind'] == 'card_payment' else 'credits'
                        else:
                            bucket = {'cash': 'cash_advances', 'balance_transfer': 'cash_advances',
                                      'fee': 'fees', 'fee_fx': 'fees', 'nsf': 'fees', 'interest': 'interest'}.get(r['kind'], 'purchases')
                        buckets[bucket] += abs(amount)
                    for bucket in ('payments', 'credits', 'purchases', 'cash_advances', 'fees', 'interest'):
                        check(Decimal(part[bucket]) == buckets[bucket], 'independent_debt_bucket', part['id'] + '/' + bucket)
                    limit = Decimal(account['credit_limit'])
                    closing = max(Decimal('0'), Decimal(part['closing']))
                    minimum = min(closing, max(Decimal(account['minimum_floor']), closing * Decimal(account['minimum_percent'])))
                    check(part['credit_limit'] == account['credit_limit'] and part['available'] == q(max(Decimal('0'), limit - Decimal(part['closing'])), cur)
                          and part['minimum'] == q(minimum, cur), 'debt_summary_terms', part['id'])
                    check(len(part['cards']) == account['card_members'] and (part['product_subtype'] == 'credit_card' or
                          not part['cards'] and all(r['card'] is None for r in part['rows'])), 'product_card_members', part['id'])
                    check(Decimal(part['previous']) - Decimal(part['payments']) - Decimal(part['credits']) + sum((Decimal(part[k]) for k in ('purchases', 'cash_advances', 'fees', 'interest')), Decimal('0')) == Decimal(part['new_balance']), 'truth_debt_buckets', part['id'])
            for edge, directive in (('DOC-PACKAGE', 'package'), ('SAFE-INJECT-TEXT', 'untrusted_text')):
                present = directive in truth['render_directives']
                check(present == (edge in truth['edge_ids']), 'document_edge_recipe', cid)
                check(not present or not truth['csv_only'], 'document_recipe_pdf_cycle', cid)
                doc_edges[split][edge] += present
            if truth['layout_family'] in covering.REAL_FAMILIES:
                # Schema only: this invokes no PDF renderer, fonts or intake.
                import reallike_render
                try:
                    reallike_render.validate_truth(truth['layout_family'], render_truth(truth, truth['layout_family']))
                except (ValueError, KeyError, TypeError) as exc:
                    check(False, 'reallike_input_contract', cid + '/' + type(exc).__name__ + '/' + str(exc))
                else:
                    check(True, 'reallike_input_contract', cid)
            else:
                import layout
                try:
                    adapted = render_truth(truth)
                    family_seed = int(plan['family_seeds'][truth['layout_family']])
                    style = layout.institution_style(family_seed, ood=split == 'ood_test')
                    product = 'combined' if adapted.get('accounts') else adapted['product']
                    family = layout.family_layout(family_seed, product, adapted['language'], style, region=adapted['region'])
                    view = layout.present_combined(adapted, family, style) if adapted.get('accounts') else (
                        layout.present_ledger(adapted, family, style) if truth['renderer'] == 'ledger' else layout.present(adapted, family, style))
                    check(bool(view), 'synthetic_input_contract', cid)
                except (ValueError, KeyError, TypeError, IndexError) as exc:
                    check(False, 'synthetic_input_contract', cid + '/' + type(exc).__name__ + '/' + str(exc))
        modes = ('full', 'statement_balance', 'partial', 'minimum')
        pending = {l['txn_ids'][1] for l in links if l.get('payment_mode') in modes}
        pending_debits = {l['txn_ids'][0] for l in links if l.get('payment_mode') in modes}
        for link in sorted(links, key=lambda l: (rows[l['txn_ids'][0]]['post_date'], l['id'])):
            mode = link.get('payment_mode')
            if mode not in modes: continue
            a, b = (rows[r] for r in link['txn_ids'])
            card, source = accounts[b['account']], accounts[a['account']]
            basis = max(Decimal('0'), Decimal(card['opening']) - sum(
                (Decimal(r['amount']) for r in by_account[card['id']] if (r['post_date'], r['id']) < (a['post_date'], a['id']) and r['id'] not in pending), Decimal('0')))
            if link.get('payment_contract') in ('statement-window-1', 'statement-window-2'):
                cycle = cut_map[link['statement_cycle_id']]
                close = date.fromisoformat(cycle['period_end'])
                check(cycle['account'] == card['id'] and not cycle['duplicate'] and not cycle['overlap']
                      and link['statement_close'] == cycle['period_end']
                      and close < date.fromisoformat(b['post_date']) <= close + timedelta(days=21),
                      'cycle_payment_window', link['id'])
                statement = max(Decimal(0), Decimal(cycle['closing']))
                check(link['statement_basis'] == q(statement, card['currency']), 'statement_payment_basis', link['id'])
                minimum = min(statement, max(Decimal(card['minimum_floor']), statement * Decimal(card['minimum_percent'])))
                target = statement if mode in ('full', 'statement_balance') else minimum if mode == 'minimum' else min(
                    statement, max(Decimal(card['minimum_floor']), statement * Decimal('.4')))
                target = installment_target(target, link, card['currency'])
                paid = sum((Decimal(r['amount']) for r in by_account[card['id']] if r['kind'] == 'card_payment'
                            and close.isoformat() < r['post_date'] <= b['post_date'] and r['id'] not in pending), Decimal(0))
                # Independent guard: the instruction cannot consume credits from
                # pending refunds/matcher fixtures, or rely on unearned interest.
                projected = floor = basis
                for r in by_account[card['id']]:
                    if (r['post_date'], r['id']) >= (b['post_date'], b['id']) and r['id'] not in pending and r['kind'] != 'interest':
                        projected -= Decimal(r['amount'])
                        floor = min(floor, projected)
                requested = min(max(Decimal(0), Decimal(q(target, card['currency'])) - paid), max(Decimal(0), floor))
            elif mode == 'full': requested = basis
            elif mode == 'statement_balance':
                from calendar import monthrange
                day = date.fromisoformat(a['post_date'])
                close = day.replace(day=min(card['cycle_day'], monthrange(day.year, day.month)[1]))
                if close >= day:
                    prev = close.replace(day=1) - timedelta(days=1)
                    close = prev.replace(day=min(card['cycle_day'], prev.day))
                statement = max(Decimal('0'), Decimal(card['opening']) - sum(
                    (Decimal(r['amount']) for r in by_account[card['id']] if r['post_date'] <= close.isoformat() and r['id'] not in pending), Decimal('0')))
                check(link['statement_basis'] == q(statement, card['currency']), 'statement_payment_basis', link['id'])
                requested = min(basis, statement)
            else:
                requested = min(basis, max(Decimal(card['minimum_floor']), basis * (Decimal(card['minimum_percent']) if mode == 'minimum' else Decimal('.4'))))
            running = Decimal(source['opening'])
            available = None
            for r in sorted((r for r in by_account[source['id']] if r['id'] not in pending_debits), key=lambda r: (r['post_date'], r['id'])):
                future = (r['post_date'], r['id']) >= (a['post_date'], a['id'])
                if future and available is None:
                    available = running
                running += Decimal(r['amount'])
                if future:
                    available = running if available is None else min(available, running)
            available = max(Decimal('0'), available if available is not None else running)
            check(link['payment_basis'] == q(basis, card['currency']) and link['requested_payment'] == q(requested, card['currency'])
                  and link['available_funds'] == q(available, source['currency']) and b['amount'] == q(min(requested, available), card['currency']),
                  'funds_limited_payment', link['id'])
            pending.remove(b['id'])
            pending_debits.remove(a['id'])
    for mid in heldout_ids or ():
        check('train' not in merchant_splits[mid] and len(merchant_splits[mid]) <= 1, 'heldout_merchant_leak', mid)
    check(len(heldout_ids) == round(Decimal(len(merchants_catalogue)) * Decimal(HOLDOUT_FRACTION))
          and plan['merchant_holdout_fraction'] == HOLDOUT_FRACTION, 'merchant_holdout_fraction')
    check(not train_descriptors & heldout_descriptors, 'heldout_descriptor_leak')
    split_cov = covering.split_coverage(plan['households'], actual_assignments, plan['axes'])
    for split, detail in split_cov.items():
        check(detail['passed'] and detail == plan['split_coverage'][split], 'per_split_axis_coverage', split)
    check(matcher_counts['negative'] == 9 * matcher_counts['positive'], 'matcher_1_to_9')
    check(matcher_counts['hard_negative'] * 2 >= matcher_counts['negative'], 'matcher_half_hard')
    check(len(starts) > 1 and len(duplicate_descriptions) > 1 and len(duplicate_amounts) > 1, 'seeded_edge_variation')
    check(len(payroll_amounts) > 1 and len(rent_amounts) > 1, 'household_payroll_rent_variation')
    posting_share = Decimal(purchase_lags['same_or_next']) / max(1, purchase_lags['total'])
    check(Decimal('.50') <= posting_share <= Decimal('.75'), 'same_next_posting_share')
    check(Decimal('0.20') <= Decimal(refund_partial) / max(1, refund_total) <= Decimal('0.30'), 'partial_refund_share')
    expected_per_house = 1500 if plan.get('build_contract') == 'v3-full-1' else 2500
    check(plan['target_transactions'] == expected_per_house * counts['households'] and
          abs(Decimal(counts['transactions']) / plan['target_transactions'] - 1) <= Decimal(plan['transaction_tolerance']), 'pilot_transaction_scale')
    check(calibrated_households == round(len(plan['households']) * .3), 'calibration_fraction')
    check(family_splits == plan['family_splits'] and institution_splits == plan['institution_splits'], 'family_institution_plan')
    check(actual_assignments == plan['account_assignments'] or sorted(actual_assignments, key=lambda a: a['id']) == sorted(plan['account_assignments'], key=lambda a: a['id']), 'account_axis_plan')
    cov = covering.coverage(plan['households'], actual_assignments, plan['axes'])
    check(cov['passed'] and cov == plan['pair_coverage'], 'pilot_pairwise_and_values')
    check(actual_documents == set(planned_documents), 'planned_document_inventory')
    disk = {p.relative_to(out).as_posix() for p in (out / 'statements').rglob('*') if p.is_file()}
    check(disk == truth_paths, 'truth_inventory')
    quota_report = {}
    for split in SPLITS:
        quota_report[split] = {}
        for edge, entry in catalogue.items():
            if entry.get('stage') == 'later' or entry['layer'] not in ('world', 'statement'):
                continue
            count, quota = len(edges[split][edge]), entry['min_pilot']
            quota_report[split][edge] = {'count': count, 'quota': quota, 'passed': count >= quota}
            check(count >= quota, 'edge_quota', split + '/' + edge)
        for edge in ('DOC-PACKAGE', 'SAFE-INJECT-TEXT'):
            count = doc_edges[split][edge]
            expected = max(2, math.ceil(document_counts[split] / 12 if edge == 'DOC-PACKAGE' else .08 * document_counts[split]))
            check(plan['document_edge_quotas'][split][edge] == expected and count >= expected, 'document_recipe_quota', split + '/' + edge)
            quota_report[split][edge] = {'count': count, 'quota': expected, 'passed': count >= expected, 'evidence': 'truth recipe; media deferred'}
    check(abs(Decimal(real_like_docs) / max(1, counts['statement_truths']) - Decimal(plan['real_like_target'])) <= Decimal(plan['real_like_tolerance']), 'real_like_share')
    def distribution(values: list[int]) -> dict:
        ordered = sorted(values)
        return {'account_months': len(values), 'min': ordered[0], 'median': str(Decimal(ordered[(len(ordered)-1)//2]) / 2 + Decimal(ordered[len(ordered)//2]) / 2),
                'p90': ordered[min(len(ordered)-1, int(len(ordered)*.9))], 'max': ordered[-1], 'mean': str(Decimal(sum(values)) / len(values))}
    return {'schema': 'world-coverage-3.2', 'passed': failures == 0, 'failures': failures, 'errors': errors,
            'verifier_sha256': file_hash(Path(__file__)), 'link_calendar': 'Canadian bank business days',
            'warnings': warnings, 'per_split_coverage': split_cov,
            'closing_income_ranges': {k: {'min': str(min(v)), 'max': str(max(v))} for k, v in ratios.items()},
            'activity_account_months': {k: distribution(v) for k, v in activity_months.items()},
            'refund_share': str(Decimal(refund_total) / max(1, purchases_total)),
            'same_next_business_posting_share': str(posting_share),
            'partial_refund_share': str(Decimal(refund_partial) / max(1, refund_total)),
            'matcher_counts': dict(matcher_counts),
            'hard_negative_share': str(Decimal(matcher_counts['hard_negative']) / max(1, matcher_counts['negative'])),
            'checks': dict(checks), 'failed_checks': dict(failed_checks), 'counts': dict(counts), 'households_by_split': dict(household_counts),
            'cuts_by_split': dict(cut_counts), 'truths_by_split': dict(document_counts), 'links': dict(links_count),
            'profile_sources': dict(profile_sources), 'real_like_truths': real_like_docs, 'real_like_share': str(Decimal(real_like_docs) / max(1, counts['statement_truths'])),
            'csv_only_truths': csv_only_docs, 'pair_coverage': cov, 'edge_quota_checks': quota_report,
            'deferred_edges': [e['id'] for e in cat['entries'] if e.get('stage') == 'later' or e['layer'] not in ('world', 'statement')],
            'limitations': ['No rendering, OCR, capture or CSV wire verification.',
                            'DOC-PACKAGE and SAFE-INJECT-TEXT meet recipe quotas only; rendered realization is deferred.',
                            'Fictional truth is not reviewed gold; no realism-distance or full-v3 gate claim.']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    allowed = Path('/mnt/f/projects/finance-models-data/synthetic') if sys.platform != 'win32' else Path('F:/projects/finance-models-data/synthetic')
    root = args.out.resolve()
    if not root.is_relative_to(allowed.resolve()):
        parser.error('verification requires a synthetic root')
    try:
        result = verify(root)
    except Exception as exc:
        result = {'passed': False, 'failures': 1, 'errors': ['incomplete_or_malformed_build:' + type(exc).__name__]}
    (root / 'coverage.json').write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('pair_coverage', 'edge_quota_checks', 'checks', 'deferred_edges', 'per_split_coverage', 'activity_account_months')}, sort_keys=True))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
