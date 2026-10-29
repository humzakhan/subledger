"""Independent local shape/privacy/schema and WORK receipt assertions. Prints PASS/FAIL."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_contract as contract
from ledger_common import ROOT, read_json, safe_error, sha


def require(condition: bool) -> None:
    # Runtime guards must survive python -O; never include a data-bearing message.
    if not condition:
        raise AssertionError('profile_contract')


def validate(value: Any, rule: dict[str, Any], document: dict[str, Any]) -> None:
    if '$ref' in rule:
        require(rule['$ref'] == '#/$defs/parameter')
        rule = document['$defs']['parameter']
    kind = rule['type']
    if isinstance(kind, list):
        if value is None:
            require('null' in kind)
            return
        require('string' in kind)
        kind = 'string'
    require({'object': type(value) is dict, 'array': type(value) is list,
             'string': type(value) is str, 'integer': type(value) is int,
             'number': type(value) in (int, float)}[kind])
    if 'enum' in rule:
        require(value in rule['enum'])
    if kind == 'object':
        require(set(value) == set(rule['properties']))
        for key, item in value.items():
            validate(item, rule['properties'][key], document)
    elif kind == 'array':
        require(rule.get('minItems', 0) <= len(value) <= rule.get('maxItems', 10_000))
        for item in value:
            validate(item, rule['items'], document)
    elif kind == 'string':
        require(len(value) <= rule.get('maxLength', 200))
        if 'pattern' in rule:
            require(re.fullmatch(rule['pattern'], value) is not None)
    elif kind in ('number', 'integer'):
        require(math.isfinite(value))
        require(rule.get('minimum', -math.inf) <= value <= rule.get('maximum', math.inf))


def leaves(value: Any) -> Iterator[Any]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from leaves(item)
    elif isinstance(value, list):
        for item in value:
            yield from leaves(item)
    else:
        yield value


def parameters(value: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], dict[str, Any]]]:
    if isinstance(value, dict):
        if set(value) == {'value', 'range', 'observations', 'source', 'reason'}:
            yield path, value
        else:
            for key, item in value.items():
                yield from parameters(item, path + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from parameters(item, path + (str(index),))


def distribution(values: list[dict[str, Any]]) -> None:
    require(math.isclose(sum(p['value'] for p in values), 1, abs_tol=2e-5))
    require(all(0 <= p['range'][0] <= p['value'] <= p['range'][1] <= 1 for p in values))
    require(len({(p['observations'], p['source'], p['reason']) for p in values}) == 1)


def check_profile(profile: dict[str, Any]) -> None:
    document = contract.schema()
    validate(profile, document, document)
    require(('credit-card' in profile['account']) == (profile['account_type'] == 'credit-card'))
    # Decimal band strings are numeric fields, not descriptor strings.
    for item in leaves({k: v for k, v in profile.items() if k not in contract.BAND_METRICS}):
        if isinstance(item, str):
            require(re.search(r'\d{3,}', item) is None)
            if len(item.split()) > 2:
                require(re.fullmatch(contract.SHAPE_PATTERN, item) is not None)
    for name in contract.BAND_METRICS:
        band = profile[name]
        n = band['observations']
        threshold = contract.MIN_MONTHLY_OBSERVATIONS if name in contract.MONTHLY_BAND_METRICS else contract.MIN_OBSERVATIONS
        if band['source'] == 'fitted':
            require(n >= threshold)
            require((band['fit_quality'], band['reason']) ==
                    (('fitted', 'sufficient') if n >= contract.MIN_OBSERVATIONS else ('small_n', 'small_count')))
            from decimal import Decimal
            values = [Decimal(band[q]) for q in ('p05', 'p50', 'p95')]
            require(all(v.is_finite() and v >= 0 for v in values))
            require(values[0] <= values[1] <= values[2])
        else:
            require(band['fit_quality'] == 'prior')
            require(all(band[q] is None for q in ('p05', 'p50', 'p95')))
            require((n == 0 and band['reason'] in ('missing', 'inapplicable')) or
                    (0 < n < threshold and band['reason'] == 'small_count'))
        if name == 'payment_ratio' and profile['account_type'] != 'credit-card':
            require(n == 0 and band['source'] == 'prior' and band['reason'] == 'inapplicable')
    for path, param in parameters(profile):
        require(param['range'][0] <= param['value'] <= param['range'][1])
        if param['source'] == 'fitted':
            require(param['observations'] >= contract.MIN_OBSERVATIONS and param['reason'] == 'sufficient')
        else:
            require(param['reason'] != 'sufficient')
            if param['reason'] == 'missing':
                require(param['observations'] == 0)
            elif param['reason'] == 'small_count':
                require(0 < param['observations'] < contract.MIN_OBSERVATIONS)
            elif param['reason'] == 'small_component':
                require(20 <= param['observations'] < 40)
        if path[-1] in ('sd', 'log_sd'):
            require(param['range'][0] >= 0)
        if (path[-1].endswith('_rate') or path[-1] in ('weight', 'probability')
                or 'summary_fields' in path):
            require(0 <= param['range'][0] <= param['value'] <= param['range'][1] <= 1)
    histograms = [profile['statement_shape']['closing_day'], profile['amounts']['fx_currency_mix'],
        *[profile['timing'][key] for key in ('day_of_week', 'day_of_month', 'posting_lag', 'payment_lag')],
        *[profile['behaviour'][key] for key in ('category_mix', 'recurring_cadence', 'payment_behaviour')],
        *[profile['descriptor_grammar'][key] for key in ('character_length', 'token_length', 'casing')]]
    for histogram in histograms:
        distribution(list(histogram.values()))
    grammar = profile['descriptor_grammar']
    for entries in [*grammar['token_ngrams'].values(),
                    *[grammar[key] for key in ('store_number_shapes', 'city_suffix_shapes',
                                               'province_suffix_shapes', 'channel_prefix_shapes')]]:
        require(len({entry['shape'] for entry in entries}) == len(entries))
        distribution([entry['probability'] for entry in entries])
    for signs in profile['amounts']['by_category_sign'].values():
        for components in signs.values():
            distribution([component['weight'] for component in components])


def metadata(path: Path) -> Iterator[dict[str, Any]]:
    # Separate reader, with no dependency on the fitter's filtering logic.
    require(path.stat().st_size <= 256 * 1024 * 1024)
    with path.open(encoding='utf-8') as stream:
        count = 0
        while line := stream.readline(2 * 1024 * 1024 + 1):
            require(len(line) <= 2 * 1024 * 1024)
            if not line.strip():
                continue
            count += 1
            require(count <= 100_000)
            row = json.loads(line)
            require(isinstance(row, dict))
            yield row


def check_receipt(root: Path, receipt: dict[str, Any]) -> None:
    require(receipt['schema'] == 'calibration-receipt-v1' and receipt['split'] == 'work')
    records = list(metadata(root / 'manifest.jsonl'))
    manifest = {r['id']: r for r in records}
    require(0 < len(records) == len(manifest) <= 1000)
    require(set(receipt['accounts']) == set(read_json(root / 'ledger' / 'receipt.json')['accounts']))
    require(all(r['split'] in ('work', 'holdout') for r in manifest.values()))
    work_sources = {k for k, r in manifest.items() if r['split'] == 'work'}
    holdout_sources = set(manifest) - work_sources
    require(set(receipt['statement_ids']) == work_sources)
    require(len(receipt['statement_ids']) == len(work_sources))
    account_rows: dict[str, set[str]] = {}
    work_rows, holdout_rows = set(), set()
    for account in receipt['accounts']:
        require(account in contract.ACCOUNTS)
        account_rows[account] = set()
        for row in metadata(root / 'ledger' / (account + '.jsonl')):
            require(row['account'] == account and row['split'] in ('work', 'holdout'))
            txn_id = row['txn_id']
            if row['split'] == 'holdout':
                holdout_rows.add(txn_id)
                continue
            require(txn_id not in work_rows)
            require(bool(row['source_refs']))
            require(all(ref['source_id'] in work_sources for ref in row['source_refs']))
            require(row.get('statement_id') is None or row['statement_id'] in work_sources)
            work_rows.add(txn_id)
            account_rows[account].add(txn_id)
        details = receipt['accounts'][account]
        require(set(details['transaction_ids']) == account_rows[account])
        require(len(details['transaction_ids']) == len(account_rows[account]))
        require(set(details['statement_ids']) <= work_sources)
    require(work_rows.isdisjoint(holdout_rows))
    require(set(receipt['transaction_ids']) == work_rows)
    require(len(receipt['transaction_ids']) == len(work_rows))
    matches = {}
    for match in metadata(root / 'labels' / 'matches.jsonl'):
        require(match['match_id'] not in matches)
        matches[match['match_id']] = match
    expected = {key for key, match in matches.items() if len(match['pair_ids']) == 2
                and set(match['pair_ids']) <= work_rows}
    require(set(receipt['match_ids']) == expected)
    require(len(receipt['match_ids']) == len(expected))
    forbidden_matches = set()
    for key, match in matches.items():
        if set(match['pair_ids']) & holdout_rows:
            forbidden_matches.add(key)
        if key in expected:
            require(match.get('cross_split') is False)
    forbidden = holdout_sources | holdout_rows | forbidden_matches
    require(not any(item in forbidden for item in leaves(receipt) if isinstance(item, str)))
    allowed_inputs = {'manifest.jsonl', 'ledger/receipt.json', 'labels/categories.jsonl', 'labels/matches.jsonl'}
    allowed_inputs.update('ledger/' + a + '.jsonl' for a in receipt['accounts'])
    allowed_inputs.update('extracted/' + r['bank'] + '/' + r['account'] + '/' + k + '.json'
                          for k, r in manifest.items() if k in work_sources)
    require(set(receipt['inputs']) == allowed_inputs)
    for relative, digest in receipt['inputs'].items():
        path = root / relative
        require(path.resolve().is_relative_to(root.resolve()) and not path.is_symlink())
        require(sha(path) == digest)


def check(root: Path) -> None:
    directory = root / 'profiles'
    receipt = read_json(directory / '_receipt.json')
    check_receipt(root, receipt)
    require(read_json(directory / '_schema.json') == contract.schema())
    expected = {a + '.json' for a in receipt['accounts']} | {'_schema.json', '_receipt.json'}
    require({p.name for p in directory.iterdir()} == expected)
    require(all(not p.is_symlink() and p.is_file() for p in directory.iterdir()))
    require(set(receipt['outputs']) == expected - {'_receipt.json'})
    for name, digest in receipt['outputs'].items():
        require(sha(directory / name) == digest)
    require(set(receipt['code']) == {'profile.py', 'profile_contract.py', 'profile_check.py', 'ledger_common.py'})
    for name, digest in receipt['code'].items():
        require(sha(Path(__file__).with_name(name)) == digest)
    for account in receipt['accounts']:
        profile = read_json(directory / (account + '.json'))
        check_profile(profile)
        require(profile['account'] == account)
        counts = contract.parameter_counts(profile)
        details = receipt['accounts'][account]
        require(counts == (details['fitted_parameters'], details['prior_parameters']))
        for quality in ('fitted', 'small_n', 'prior'):
            require(sum(profile[k]['fit_quality'] == quality for k in contract.BAND_METRICS) == details[quality + '_bands'])
    for name in ('schema', 'digit_sequences', 'shape_strings', 'parameter_ranges', 'work_only_receipt', 'artifact_hashes'):
        print(name, 'PASS', sep='\t')


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--root', type=Path, default=ROOT)
        args = parser.parse_args()
        check(args.root.resolve())
        print('profile_check\tPASS')
        return 0
    except Exception as exc:
        safe_error(exc, 'profile_check')
        print('profile_check\tFAIL')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
