"""Fit private calibration distributions locally. Never emit real data or fitted values."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import calendar
from decimal import Decimal, localcontext
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys
import tempfile
import unicodedata
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_contract as contract
from ledger_common import ROOT, atomic_json, dec, identity, read_json, safe_error, sha

MAX_ROWS = 100_000
MAX_BYTES = 256 * 1024 * 1024
MAX_LINE = 2 * 1024 * 1024
PROVINCES = frozenset(('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON', 'PE', 'QC', 'SK', 'YT'))


def jsonl(path: Path) -> Iterable[dict[str, Any]]:
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('file_limit')
    with path.open(encoding='utf-8') as stream:
        count = 0
        while line := stream.readline(MAX_LINE + 1):
            if len(line) > MAX_LINE:
                raise ValueError('line_limit')
            if not line.strip():
                continue
            row = json.loads(line)
            count += 1
            if not isinstance(row, dict) or count > MAX_ROWS:
                raise ValueError('row_limit')
            yield row


def tracked(root: Path, path: Path, inputs: dict[str, str]) -> None:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('input_boundary')
    inputs[path.relative_to(root).as_posix()] = sha(path)


def work_inputs(root: Path) -> dict[str, Any]:
    """Only split/ID metadata from holdout rows is used to reject contamination."""
    inputs: dict[str, str] = {}
    manifest_path = root / 'manifest.jsonl'
    tracked(root, manifest_path, inputs)
    records = list(jsonl(manifest_path))
    if not 1 <= len(records) <= 1000 or len({r['id'] for r in records}) != len(records):
        raise ValueError('manifest_contract')
    for r in records:
        if (not re.fullmatch(r'[0-9a-f]{12}', r['id']) or r['split'] not in ('work', 'holdout', 'fresh')
                or (r['bank'], r['account']) not in (('amex', 'credit-card'),
                    ('tangerine', 'credit-card'), ('tangerine', 'chequing'))
                or r['kind'] not in ('pdf', 'csv')):
            raise ValueError('manifest_contract')
    manifest = {r['id']: r for r in records}
    cycle_splits: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for record in records:
        cycle = record.get('statement_date') or record.get('cycle_close')
        date.fromisoformat(cycle)
        cycle_splits[record['bank'], record['account'], cycle].add(record['split'])
    if any(len(splits) != 1 for splits in cycle_splits.values()):
        raise ValueError('cross_split_cycle')
    work_ids = {r['id'] for r in records if r['split'] == 'work'}
    if not work_ids:
        raise ValueError('work_empty')
    receipt_path = root / 'ledger' / 'receipt.json'
    tracked(root, receipt_path, inputs)
    ledger_receipt = read_json(receipt_path)
    if ledger_receipt['manifest_sha256'] != inputs['manifest.jsonl']:
        raise ValueError('stale_ledger')
    accounts = sorted(ledger_receipt['accounts'])
    if not accounts or any(a not in contract.ACCOUNTS for a in accounts):
        raise ValueError('account_contract')
    rows: list[dict[str, Any]] = []
    all_ids: set[str] = set()
    holdout_txns: set[str] = set()
    for account in accounts:
        path = root / 'ledger' / (account + '.jsonl')
        tracked(root, path, inputs)
        if ledger_receipt['outputs'][path.name] != inputs[path.relative_to(root).as_posix()]:
            raise ValueError('stale_ledger')
        for row in jsonl(path):
            txn_id = row['txn_id']
            if txn_id in all_ids or not re.fullmatch(r'[0-9a-f]{64}', txn_id):
                raise ValueError('transaction_identity')
            all_ids.add(txn_id)
            if len(all_ids) > MAX_ROWS or row['split'] not in ('work', 'holdout', 'fresh') or row['account'] != account:
                raise ValueError('ledger_contract')
            if row['split'] in ('holdout', 'fresh'):
                holdout_txns.add(txn_id)
                continue
            refs = row['source_refs']
            if not refs or len(refs) > 2 or any(ref['source_id'] not in work_ids for ref in refs):
                raise ValueError('holdout_source')
            if row.get('statement_id') is not None and row['statement_id'] not in work_ids:
                raise ValueError('holdout_statement')
            for ref in refs:
                source = manifest[ref['source_id']]
                if (ref['source_sha256'] != source['sha256']
                        or source['account'] != row['account_type']
                        or not account.startswith(source['bank'] + '-' + source['account'])
                        or (source.get('statement_date') or source.get('cycle_close')) != row['cycle_id']):
                    raise ValueError('source_identity')
            expected_type = 'credit-card' if 'credit-card' in account else 'chequing'
            if row['account_type'] != expected_type:
                raise ValueError('account_type')
            dec(row['amount'])
            date.fromisoformat(row['txn_date'])
            if row.get('posted_date'):
                date.fromisoformat(row['posted_date'])
            if not isinstance(row['raw_description'], str) or len(row['raw_description']) > 8000:
                raise ValueError('description_limit')
            rows.append(row)
    by_id = {row['txn_id']: row for row in rows}
    work_txns = set(by_id)
    label_path = root / 'labels' / 'categories.jsonl'
    tracked(root, label_path, inputs)
    labels = {}
    label_ids = set()
    for label in jsonl(label_path):
        txn_id = label['txn_id']
        if txn_id in label_ids or txn_id not in all_ids:
            raise ValueError('label_identity')
        label_ids.add(txn_id)
        if txn_id in holdout_txns:
            if label['split'] != 'holdout':
                raise ValueError('label_split')
            continue
        if label['split'] != 'work' or label['category'] not in contract.CATEGORIES:
            raise ValueError('label_contract')
        if not isinstance(label['merchant_clean'], str) or len(label['merchant_clean']) > 8000:
            raise ValueError('merchant_limit')
        if any(type(label[key]) is not bool for key in ('is_refund', 'is_fx')):
            raise ValueError('label_flags')
        labels[txn_id] = label
    if set(labels) != set(by_id):
        raise ValueError('work_label_coverage')
    match_path = root / 'labels' / 'matches.jsonl'
    tracked(root, match_path, inputs)
    candidates = []
    seen_matches = set()
    for match in jsonl(match_path):
        pair = match['pair_ids']
        if (match['match_id'] in seen_matches or len(pair) not in (1, 2)
                or len(set(pair)) != len(pair) or not set(pair) <= all_ids):
            raise ValueError('match_contract')
        seen_matches.add(match['match_id'])
        # Stored ambiguity/status may depend on holdout candidates. Recompute
        # degree using only WORK pairs instead of importing that status.
        if len(pair) == 2 and set(pair) <= work_txns:
            if match.get('cross_split') is not False or match['type'] not in ('payment', 'transfer', 'refund'):
                raise ValueError('match_split')
            left, right = (by_id[t] for t in pair)
            if abs(dec(left['amount'])) != abs(dec(right['amount'])):
                raise ValueError('match_amount')
            currencies = {r['currency'] for r in (left, right) if r.get('currency')}
            if len(currencies) > 1:
                raise ValueError('match_currency')
            if match['type'] == 'transfer' and (left['account'] == right['account']
                    or any(labels[t]['category'] != 'Internal transfer' for t in pair)):
                raise ValueError('match_transfer')
            candidates.append(match)
    degree = Counter(t for m in candidates for t in m['pair_ids'])
    matches = [m for m in candidates if all(degree[t] == 1 for t in m['pair_ids'])]
    extractions = {}
    extraction_bytes = 0
    for source_id in sorted(work_ids):
        record = manifest[source_id]
        path = root / 'extracted' / record['bank'] / record['account'] / (source_id + '.json')
        extraction_bytes += path.stat().st_size
        if extraction_bytes > 1024 * 1024 * 1024:
            raise ValueError('extraction_total_limit')
        tracked(root, path, inputs)
        if ledger_receipt['inputs'].get(path.relative_to(root).as_posix()) != inputs[path.relative_to(root).as_posix()]:
            raise ValueError('stale_extraction')
        out = read_json(path)
        if any(out[k] != record[k] for k in ('id', 'bank', 'account', 'split')) or out['input_sha256'] != record['sha256']:
            raise ValueError('extraction_identity')
        extractions[source_id] = out
    return {'rows': rows, 'labels': labels, 'matches': matches, 'candidates': candidates,
            'manifest': manifest, 'extractions': extractions, 'inputs': inputs,
            'accounts': accounts, 'alias_map': ledger_receipt.get('section_account_aliases', {})}


def histogram(values: Iterable[str], keys: tuple[str, ...],
              prior: dict[str, float] | None = None) -> dict[str, Any]:
    counts = Counter(values)
    if set(counts) - set(keys):
        raise ValueError('histogram_key')
    n = counts.total()
    weights = prior or dict.fromkeys(keys, 1 / len(keys))
    if not math.isclose(sum(weights.values()), 1, abs_tol=1e-7):
        raise ValueError('prior_weights')
    return {key: contract.probability((counts[key] + 1) / (n + len(keys)), n, weights[key])
            for key in keys}


def rate(hits: int, n: int, prior: float = .1) -> dict[str, Any]:
    return contract.probability((hits + 1) / (n + 2), n, prior)


def moments(values: list[float], prior: tuple[float, float],
            prior_ranges: tuple[tuple[float, float], tuple[float, float]],
            floor: float = 2, min_mean: float = 0) -> dict[str, Any]:
    return {key: contract.parameter(value, len(values), default, floor=floor,
                bounds=(min_mean if key == 'mean' else 0, None), prior_range=limits)
            for key, value, default, limits in (
                ('mean', statistics.fmean(values) if values else 0, prior[0], prior_ranges[0]),
                ('sd', statistics.pstdev(values) if values else 0, prior[1], prior_ranges[1]))}


def mixture(amounts: list[Decimal]) -> list[dict[str, Any]]:
    """Two-component Gaussian log mixture, deterministic median partition."""
    with localcontext() as context:
        context.prec = 40
        logs = sorted(float(abs(amount).ln()) for amount in amounts if amount != 0)
    n = len(logs)
    split = n // 2
    groups = (logs[:split], logs[split:])
    enough = min(map(len, groups)) >= contract.MIN_OBSERVATIONS
    components = []
    for index, group in enumerate(groups):
        reason = None if enough else ('missing' if n == 0 else
                                      'small_count' if n < 20 else 'small_component')
        group_n = len(group) if enough else n
        components.append({
            'weight': contract.probability((len(group) + 1) / (n + 2), n, .5, reason),
            'log_mean': contract.parameter(statistics.fmean(group) if group else 0,
                group_n, math.log(20 if index == 0 else 250), floor=1,
                prior_range=(-3, 12), reason=reason),
            'log_sd': contract.parameter(max(.2, statistics.pstdev(group)) if group else 0,
                group_n, 1.2 if index == 0 else 1.4, floor=.5,
                bounds=(.2, None), prior_range=(.2, 3), reason=reason)})
    return components


def token_shape(token: str) -> str:
    result = ''
    for char in token:
        kind = unicodedata.category(char)
        shaped = ('9' if char.isdigit() else 'A' if char.isupper() else
                  'a' if kind[0] in ('L', 'M') else
                  char if char in "*#.,:/+_()&'~$%=-" else '~')
        if shaped == '9' and result.endswith('9'):
            result += '|'
        result += shaped
    return result


def shape_histogram(counts: Counter[str], prior: tuple[str, ...]) -> list[dict[str, Any]]:
    # Deterministic top cap; rare and overlong entries are absent, not raw fallbacks.
    kept = sorted(((s, n) for s, n in counts.items() if n >= 5 and len(s) <= 200),
                  key=lambda item: (-item[1], item[0]))[:contract.MAX_SHAPES]
    n = sum(count for _, count in kept)
    if n < contract.MIN_OBSERVATIONS:
        reason = 'missing' if n == 0 else 'small_count'
        return [{'shape': s, 'probability': contract.probability(0, n, 1 / len(prior), reason)} for s in prior]
    return [{'shape': s, 'probability': contract.probability((count + 1) / (n + len(kept)), n, 1 / len(kept))}
            for s, count in kept]


def descriptor_grammar(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grams: dict[int, Counter[str]] = {n: Counter() for n in (1, 2, 3)}
    suffixes: dict[str, Counter[str]] = {k: Counter() for k in ('store_number', 'city_suffix', 'province_suffix', 'channel_prefix')}
    chars, lengths, casing = [], [], []
    hits: Counter[str] = Counter()
    for row in rows:
        text = row['raw_description']
        tokens = text.split()
        if len(tokens) > 256:
            raise ValueError('descriptor_token_limit')
        shapes = [token_shape(t) for t in tokens]
        for n in (1, 2, 3):
            grams[n].update(' '.join(shapes[i:i+n]) for i in range(len(shapes) - n + 1))
        size = len(text)
        chars.append('zero' if size == 0 else 'one_fifteen' if size <= 15 else
                     'sixteen_thirty' if size <= 30 else 'thirtyone_sixty' if size <= 60 else 'sixtyone_more')
        length = len(tokens)
        lengths.append('zero' if length == 0 else 'one' if length == 1 else 'two' if length == 2 else
                       'three_four' if length <= 4 else 'five_eight' if length <= 8 else 'nine_more')
        casing.append('none' if not any(c.isalpha() for c in text) else
                      'upper' if text.isupper() else 'lower' if text.islower() else 'title' if text.istitle() else 'mixed')
        stores = [shapes[i] for i, t in enumerate(tokens) if re.fullmatch(r'#?\d+', t)]
        if stores:
            suffixes['store_number'].update(stores)
            hits['store_number'] += 1
        if tokens and tokens[-1].upper().strip('.,') in PROVINCES:
            suffixes['province_suffix'].update([shapes[-1]])
            hits['province_suffix'] += 1
            # Shape-only proxy, not a geocoder or a verified city label.
            if len(tokens) >= 2 and tokens[-2].isalpha():
                suffixes['city_suffix'].update([shapes[-2]])
                hits['city_suffix'] += 1
        if tokens and tokens[0].upper().strip(':') in ('POS', 'ACH', 'ATM', 'ONLINE', 'DEBIT', 'INTERAC', 'BILL', 'PAYMENT'):
            suffixes['channel_prefix'].update([shapes[0]])
            hits['channel_prefix'] += 1
        if sum(len(v) for v in grams.values()) > 500_000:
            raise ValueError('grammar_cardinality')
    return {'token_ngrams': {key: shape_histogram(grams[n], prior) for key, n, prior in (
                ('unigram', 1, ('AAAA', 'Aaaa', '9|9')),
                ('bigram', 2, ('AAAA AAAA', 'Aaaa Aaaa')),
                ('trigram', 3, ('AAAA AAAA AA', 'AAAA 9|9 AA')))},
            'character_length': histogram(chars, contract.LENGTHS),
            'token_length': histogram(lengths, contract.TOKEN_LENGTHS),
            'casing': histogram(casing, contract.CASING),
            **{key + '_shapes': shape_histogram(counts, ('9|9',) if key == 'store_number' else ('AAAA',))
               for key, counts in suffixes.items()},
            **{key + '_rate': rate(hits[key], len(rows)) for key in suffixes}}


def section_alias(section: dict[str, Any], aliases: dict[str, str]) -> str:
    value = section.get('account_number')
    if not isinstance(value, str) or not re.sub(r'\D', '', value):
        raise ValueError('section_identity')
    key = identity('deposit-account-v1', re.sub(r'\D', '', value))
    return aliases[key]


def statements(data: dict[str, Any], account: str) -> list[dict[str, Any]]:
    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for source_id, out in data['extractions'].items():
        record = data['manifest'][source_id]
        source_account = record['bank'] + '-' + record['account']
        if source_account != account and not (source_account == 'tangerine-chequing' and account.startswith(source_account)):
            continue
        cycle = out['statement']['statement_date']
        if cycle != (record.get('statement_date') or record.get('cycle_close')):
            raise ValueError('cycle_identity')
        date.fromisoformat(cycle)
        groups[cycle].append((record, out))
    result = []
    for cycle, sources in sorted(groups.items()):
        pdfs = [s for s in sources if s[0]['kind'] == 'pdf']
        csvs = [s for s in sources if s[0]['kind'] == 'csv']
        if len(pdfs) > 1 or len(csvs) > 1:
            raise ValueError('cycle_sources')
        record, out = (pdfs or csvs)[0]
        selected_sections = None
        if record['account'] == 'chequing' and data['alias_map']:
            selected_sections = {s['id'] for s in out['account_sections'] if section_alias(s, data['alias_map']) == account}
            if not selected_sections:
                continue
        rows = [r for r in data['rows'] if r['account'] == account and r['cycle_id'] == cycle]
        if any(r['source_refs'][0]['source_id'] != record['id'] for r in rows):
            raise ValueError('cycle_row_identity')
        if selected_sections is not None and any(r['section_id'] not in selected_sections for r in rows):
            raise ValueError('cycle_section_identity')
        summary = [s for s in out['summary'] if selected_sections is None or s.get('section') in selected_sections]
        st = out['statement']
        start, end = st.get('period_start'), st.get('period_end')
        days = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1 if start and end else None
        pages = st.get('page_count') or record.get('pages')
        if pages is not None and (type(pages) is not int or not 1 <= pages <= 100):
            raise ValueError('pages_contract')
        if days is not None and not 1 <= days <= 400:
            raise ValueError('period_contract')
        result.append({'cycle': date.fromisoformat(cycle), 'record': record, 'out': out,
            'rows': rows, 'summary': summary, 'days': days, 'pages': pages,
            'member_sections': len({t.get('section') for t in out['transactions'] if t.get('section') is not None}) or 1})
    return result


def recurring(rows: list[dict[str, Any]], labels: dict[str, Any]) -> tuple[list[str], list[float], dict[str, set[str]]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        label = labels[row['txn_id']]
        merchant = ' '.join(re.sub(r'[^\w]+', ' ', unicodedata.normalize('NFKC', label['merchant_clean']).casefold()).split())
        if merchant in ('', 'unknown') or label['category'] in ('Internal transfer', 'Credit card payment', 'Cash & ATM'):
            continue
        groups[merchant, label['category']].append(row)
    cadence, jitter = [], []
    by_cycle: dict[str, set[str]] = defaultdict(set)
    for (merchant, category), group in groups.items():
        days = sorted({date.fromisoformat(r['txn_date']) for r in group})
        regular: dict[date, str] = {}
        for (low, high), kind in zip(contract.CADENCE_WINDOWS, contract.CADENCES, strict=False):
            run: list[date] = []
            for day in days + [date.max]:
                if run and not low <= (day - run[-1]).days <= high:
                    if len(run) >= 3:
                        regular.update(dict.fromkeys(run, kind))
                    run = []
                run.append(day)
        included = [r for r in group if date.fromisoformat(r['txn_date']) in regular]
        if not included:
            continue
        # One cadence observation per recurring group avoids treating row count
        # as independent evidence for a merchant-level statistic.
        cadence.append(Counter(regular.values()).most_common(1)[0][0])
        values = [abs(dec(r['amount'])) for r in included]
        mean = sum(values, Decimal(0)) / len(values)
        if mean > 0:
            with localcontext() as context:
                context.prec = 40
                variance = sum(((v - mean) ** 2 for v in values), Decimal(0)) / len(values)
                jitter.append(float(variance.sqrt() / mean))
        for row in included:
            by_cycle[row['cycle_id']].add(identity(merchant, category))
    return cadence, jitter, by_cycle


def summary_number(statement: dict[str, Any], fields: tuple[str, ...]) -> Decimal | None:
    for field in fields:
        values = {dec(s['value']) for s in statement['summary'] if s['field'] == field and s.get('value') is not None}
        if len(values) > 1:
            raise ValueError('summary_conflict')
        if values:
            return next(iter(values))
    return None


def payment_statistics(cycles: list[dict[str, Any]], labels: dict[str, Any]) -> tuple[list[str], list[str]]:
    kinds, lags = [], []
    for previous, current in zip(cycles, cycles[1:]):
        if not 1 <= (current['cycle'] - previous['cycle']).days <= 40:
            continue
        balance = summary_number(previous, ('closing_balance',))
        minimum = summary_number(previous, ('minimum_payment',))
        # CSV-only cycles or unresolved/credit balances cannot label behaviour.
        if balance is None or balance <= 0:
            continue
        eligible = [r for r in current['rows'] if labels[r['txn_id']]['category'] == 'Credit card payment'
                    and dec(r['amount']) < 0 and previous['cycle'] < date.fromisoformat(r.get('posted_date') or r['txn_date']) <= current['cycle']]
        paid = sum((abs(dec(r['amount'])) for r in eligible), Decimal(0))
        kinds.append('none' if paid == 0 else 'full' if paid == balance else
                     'overpayment' if paid > balance else 'minimum' if minimum is not None and paid == minimum else 'partial')
        if eligible:
            lag = min((date.fromisoformat(r.get('posted_date') or r['txn_date']) - previous['cycle']).days for r in eligible)
            lags.append('same_day' if lag == 0 else 'one_seven' if lag <= 7 else 'eight_fourteen' if lag <= 14 else
                        'fifteen_twentyone' if lag <= 21 else 'twentytwo_thirtyone' if lag <= 31 else 'over_thirtyone')
    return kinds, lags


def percentile_band(values: list[Decimal], *, applicable: bool = True,
                    monthly: bool = False) -> dict[str, Any]:
    """Empirical linear quantiles; sparse evidence has no invented bounds."""
    n = len(values)
    result = {'p05': None, 'p50': None, 'p95': None, 'observations': n,
              'source': 'prior', 'fit_quality': 'prior', 'reason': 'inapplicable' if not applicable else
              'missing' if not n else 'small_count'}
    threshold = contract.MIN_MONTHLY_OBSERVATIONS if monthly else contract.MIN_OBSERVATIONS
    if not applicable or n < threshold:
        return result
    ordered = sorted(values)
    for name, probability in (('p05', Decimal('.05')), ('p50', Decimal('.50')), ('p95', Decimal('.95'))):
        index = (n - 1) * probability
        low = int(index)
        value = ordered[low] + (ordered[min(low + 1, n - 1)] - ordered[low]) * (index - low)
        result[name] = format(value, 'f')
    result.update(source='fitted', reason='sufficient' if n >= contract.MIN_OBSERVATIONS else 'small_count',
                  fit_quality='fitted' if n >= contract.MIN_OBSERVATIONS else 'small_n')
    return result


def metric_bands(cycles: list[dict[str, Any]], rows: list[dict[str, Any]],
                 labels: dict[str, Any], card: bool) -> dict[str, Any]:
    """Calendar months with complete WORK coverage; no holdout gap filling."""
    covered: set[date] = set()
    for cycle in cycles:
        st = cycle['out']['statement']
        if not st.get('period_start') or not st.get('period_end'):
            continue
        start, end = (date.fromisoformat(st[k]) for k in ('period_start', 'period_end'))
        if not 1 <= (end - start).days + 1 <= 400:
            raise ValueError('band_period_contract')
        covered.update(start + timedelta(days=i) for i in range((end - start).days + 1))
    months = sorted({d.replace(day=1) for d in covered})
    samples: dict[str, list[Decimal]] = {k: [] for k in contract.BAND_METRICS}
    nonpurchase = {'Income', 'Internal transfer', 'Credit card payment', 'Fees & interest', 'Cash & ATM'}
    for month in months:
        days = calendar.monthrange(month.year, month.month)[1]
        if any(month + timedelta(days=i) not in covered for i in range(days)):
            continue
        selected = [r for r in rows if (r.get('posted_date') or r['txn_date'])[:7] == month.isoformat()[:7]]
        spend, purchases = Decimal(0), []
        for row in selected:
            label = labels[row['txn_id']]
            amount = dec(row['amount']) * (1 if card else -1)
            if amount > 0 and label['category'] not in ('Internal transfer', 'Credit card payment'):
                spend += amount
                if label['category'] not in nonpurchase and not label['is_refund']:
                    purchases.append(amount)
        samples['monthly_spend'].append(spend)
        samples['rows_per_month'].append(Decimal(len(selected)))
        if purchases:
            samples['median_purchase_amount'].append(statistics.median(purchases))
    if card:
        for previous in cycles:
            owed = summary_number(previous, ('closing_balance',))
            due_values = {s['value'] for s in previous['summary'] if s['field'] == 'due_date' and s.get('value')}
            if owed is None or owed <= 0 or len(due_values) != 1:
                continue
            close = previous['cycle']
            due = date.fromisoformat(next(iter(due_values)))
            if not 1 <= (due - close).days <= 40:
                raise ValueError('band_due_contract')
            if any(close + timedelta(days=i) not in covered for i in range(1, (due - close).days + 1)):
                continue
            paid = sum((abs(dec(r['amount'])) for r in rows
                        if labels[r['txn_id']]['category'] == 'Credit card payment' and dec(r['amount']) < 0
                        and close.isoformat() < (r.get('posted_date') or r['txn_date']) <= due.isoformat()), Decimal(0))
            samples['payment_ratio'].append(paid / owed)
    return {key: percentile_band(values, applicable=card or key != 'payment_ratio',
                                monthly=key in contract.MONTHLY_BAND_METRICS) for key, values in samples.items()}


def fit_account(data: dict[str, Any], account: str) -> dict[str, Any]:
    rows = [r for r in data['rows'] if r['account'] == account]
    if not rows:
        raise ValueError('account_work_empty')
    cycles = statements(data, account)
    if not cycles or {r['cycle_id'] for r in rows} - {s['cycle'].isoformat() for s in cycles}:
        raise ValueError('cycle_coverage')
    labels = data['labels']
    count = len(rows)
    pdfs = [s for s in cycles if s['record']['kind'] == 'pdf']
    card = rows[0]['account_type'] == 'credit-card'
    amount_groups: dict[tuple[str, str], list[Decimal]] = defaultdict(list)
    fx_currencies = []
    fee_interest_kinds = []
    for row in rows:
        amount = dec(row['amount'])
        label = labels[row['txn_id']]
        if amount:
            amount_groups[contract.CATEGORY_KEYS[label['category']], 'positive' if amount > 0 else 'negative'].append(amount)
        kind = row.get('source_kind')
        rule = label.get('rule_id') if label.get('method') == 'rule' else None
        if kind == 'interest' or rule in ('interest', 'interest_income'):
            fee_interest_kinds.append('interest')
        elif kind in ('fee', 'fees') or rule == 'fee':
            fee_interest_kinds.append('fee')
        elif label['category'] != 'Fees & interest' and kind:
            fee_interest_kinds.append('other')
        if labels[row['txn_id']]['is_fx']:
            currencies = {item.get('currency') or 'unresolved' for item in row.get('foreign_currency', [])}
            fx_currencies.extend(c if c in contract.CURRENCIES else 'other' for c in (currencies or {'unresolved'}))
    cadence, jitter, recurring_cycles = recurring(rows, labels)
    behaviour, payment_lags = payment_statistics(cycles, labels) if card else ([], [])
    transfer_ids = {t for match in data['matches'] if match['type'] == 'transfer' for t in match['pair_ids']}
    transfer_counts = [sum(r['txn_id'] in transfer_ids for r in s['rows']) for s in cycles]
    lag_bins = []
    for row in rows:
        if row.get('posted_date'):
            lag = (date.fromisoformat(row['posted_date']) - date.fromisoformat(row['txn_date'])).days
            lag_bins.append('negative' if lag < 0 else 'zero' if lag == 0 else 'one' if lag == 1 else
                            'two' if lag == 2 else 'three' if lag == 3 else 'four_seven' if lag <= 7 else
                            'eight_thirty' if lag <= 30 else 'over_thirty')
    result = {'schema': contract.VERSION, 'account': account, 'account_type': rows[0]['account_type'], 'split': 'work',
        'label_status': 'human' if all(labels[r['txn_id']].get('method') == 'human' for r in rows) else 'provisional',
        'statement_shape': {
            'rows_per_statement': moments([len(s['rows']) for s in cycles], (40, 30), ((0, 250), (0, 150))),
            'pages_per_statement': moments([s['pages'] for s in pdfs if s['pages'] is not None], (3, 2), ((1, 20), (0, 10)), min_mean=1),
            'card_member_sections': moments([s['member_sections'] for s in pdfs] if card else [], (2, 1), ((1, 8), (0, 4)), min_mean=1),
            'accounts_per_pdf': moments([max(1, len(s['out']['account_sections'])) for s in pdfs] if not card else [1 for _ in pdfs], (2, 1), ((1, 8), (0, 4)), min_mean=1),
            'cycle_days': moments([s['days'] for s in cycles if s['days'] is not None], (30, 5), ((20, 40), (0, 15)), min_mean=1),
            'closing_day': histogram((f'd{s["cycle"].day:02d}' for s in cycles), contract.DOM),
            'csv_only_rate': rate(len(cycles) - len(pdfs), len(cycles), .2),
            'summary_fields': {field: rate(sum(any(v['field'] == field for v in s['summary']) for s in pdfs), len(pdfs), .5)
                               for field in contract.SUMMARY_FIELDS}},
        'amounts': {'by_category_sign': {key: {sign: mixture(amount_groups[key, sign]) for sign in ('positive', 'negative')}
                                       for key in contract.CATEGORY_KEYS.values()},
            'zero_rate': rate(sum(dec(r['amount']) == 0 for r in rows), count, .01),
            'round_amount_rate': rate(sum(dec(r['amount']) == dec(r['amount']).to_integral_value() for r in rows), count, .25),
            'fx_rate': rate(sum(labels[r['txn_id']]['is_fx'] for r in rows), count, .1),
            'fx_currency_mix': histogram(fx_currencies, contract.CURRENCIES),
            'refund_rate': rate(sum(labels[r['txn_id']]['is_refund'] for r in rows), count, .05),
            # Ambiguous joint-category rows are excluded from both denominators.
            'interest_rate': rate(fee_interest_kinds.count('interest'), len(fee_interest_kinds), .05),
            'fee_rate': rate(fee_interest_kinds.count('fee'), len(fee_interest_kinds), .05)},
        'timing': {'day_of_week': histogram((contract.DOW[date.fromisoformat(r['txn_date']).weekday()] for r in rows), contract.DOW),
            'day_of_month': histogram((f'd{date.fromisoformat(r["txn_date"]).day:02d}' for r in rows), contract.DOM),
            'posting_lag': histogram(lag_bins, contract.LAGS),
            'posting_date_present_rate': rate(len(lag_bins), count, .7),
            'payment_lag': histogram(payment_lags, contract.PAYMENT_LAGS)},
        'behaviour': {'category_mix': histogram((contract.CATEGORY_KEYS[labels[r['txn_id']]['category']] for r in rows), tuple(contract.CATEGORY_KEYS.values())),
            'recurring_count_per_statement': moments([len(recurring_cycles[s['cycle'].isoformat()]) for s in cycles], (5, 4), ((0, 30), (0, 20))),
            'recurring_cadence': histogram(cadence, contract.CADENCES),
            'recurring_amount_jitter': moments(jitter, (.3, .4), ((0, 2), (0, 2)), floor=.1),
            'payment_behaviour': histogram(behaviour, contract.PAYMENT_TYPES),
            'transfer_count_per_statement': moments(transfer_counts, (2, 2), ((0, 20), (0, 15))),
            'transfer_row_rate': rate(sum(labels[r['txn_id']]['category'] == 'Internal transfer' for r in rows), count, .1)},
        'descriptor_grammar': descriptor_grammar(rows)}
    result.update(metric_bands(cycles, rows, labels, card))
    return result


def fit(root: Path, *, rebuild: bool = False) -> dict[str, tuple[int, int]]:
    root = root.resolve()
    destination = root / 'profiles'
    if destination.exists() and not rebuild:
        raise FileExistsError('profiles_exist')
    # O_EXCL serializes coordinators. A crash leaves an explicit recovery lock.
    lock = root / '.profile.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        data = work_inputs(root)
        from profile_check import check_profile, check_receipt
        counts = {}
        receipt: dict[str, Any] = {'schema': 'calibration-receipt-v1', 'split': 'work',
            'inputs': data['inputs'], 'code': {name: sha(Path(__file__).with_name(name)) for name in
                ('profile.py', 'profile_contract.py', 'profile_check.py', 'ledger_common.py')},
            'statement_ids': sorted(data['extractions']),
            'transaction_ids': sorted(r['txn_id'] for r in data['rows']),
            'match_ids': sorted(m['match_id'] for m in data['candidates']), 'accounts': {}, 'outputs': {}}
        with tempfile.TemporaryDirectory(prefix='.profiles-', dir=root) as directory:
            staging = Path(directory)
            for account in data['accounts']:
                profile = fit_account(data, account)
                check_profile(profile)
                atomic_json(staging / (account + '.json'), profile)
                counts[account] = contract.parameter_counts(profile)
                receipt['accounts'][account] = {
                    **{quality + '_bands': sum(profile[k]['fit_quality'] == quality for k in contract.BAND_METRICS)
                       for quality in ('fitted', 'small_n', 'prior')},
                    'transaction_ids': sorted(r['txn_id'] for r in data['rows'] if r['account'] == account),
                    'statement_ids': sorted({s['record']['id'] for s in statements(data, account)}),
                    'fitted_parameters': counts[account][0], 'prior_parameters': counts[account][1]}
                receipt['outputs'][account + '.json'] = sha(staging / (account + '.json'))
            atomic_json(staging / '_schema.json', contract.schema())
            receipt['outputs']['_schema.json'] = sha(staging / '_schema.json')
            if any(sha(root / path) != digest for path, digest in data['inputs'].items()):
                raise ValueError('inputs_changed')
            check_receipt(root, receipt)
            atomic_json(staging / '_receipt.json', receipt)
            # Same-filesystem directory publication; no partial profiles are consumed.
            backup = root / 'profiles.before-world-r6'
            if destination.exists():
                if destination.is_symlink() or backup.exists():
                    raise ValueError('profile_backup_guard')
                os.rename(destination, backup)
            try:
                os.rename(staging, destination)
            except OSError:
                if backup.exists() and not destination.exists():
                    os.rename(backup, destination)
                raise
        for account, (fitted, prior) in counts.items():
            print('parameters', account, 'fitted', fitted, 'prior', prior, sep='\t')
            details = receipt['accounts'][account]
            print('bands', account, 'fitted', details['fitted_bands'], 'small_n', details['small_n_bands'],
                  'prior', details['prior_bands'], sep='\t')
        print('schema', contract.VERSION, sep='\t')
        print('work_only', 'PASS', sep='\t')
        print('profile_fit', 'PASS', sep='\t')
        return counts
    finally:
        lock.unlink()


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--root', type=Path, default=ROOT)
        parser.add_argument('--rebuild', action='store_true', help='Preserve old profiles in profiles.before-world-r6')
        args = parser.parse_args()
        fit(args.root, rebuild=args.rebuild)
        return 0
    except Exception as exc:
        safe_error(exc, 'profile')
        print('profile_fit\tFAIL')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
