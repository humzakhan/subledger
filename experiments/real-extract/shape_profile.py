"""Local WORK-only structural histograms. Never persist words or source amounts."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'statement-trial'))
import gate4_realism as gate
import gen2

MIN_N = 5
PROVINCES = frozenset(('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON', 'PE', 'QC', 'SK', 'YT'))
KINDS = ('purchases', 'payments', 'credits')
PUBLIC_CITIES = frozenset(str(item[0]).upper() for item in (*gen2.CA, *gen2.QC))


def input_hashes(root: Path) -> list[list[int]]:
    """Fixed input slots, numeric SHA256 bytes; no source paths or tokens."""
    paths = [root / 'manifest.jsonl', root / 'labels/categories.jsonl']
    paths += [root / 'ledger' / (alias + '.csv') for alias in gate.ALIASES]
    result = []
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size > 256 * 1024 * 1024:
            raise ValueError('input_hash_guard')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            while block := stream.read(1024 * 1024):
                digest.update(block)
        result.append(list(digest.digest()))
    return result


def numeric_hist(values: list[float]) -> list[dict[str, Any]]:
    """Merge adjacent bins until every released interval has five observations."""
    counts = Counter(values)
    bins: list[dict[str, Any]] = []
    pending = 0
    low = None
    high = None
    for value, n in sorted(counts.items()):
        if low is None:
            low = value
        high = value
        pending += n
        if pending >= MIN_N:
            bins.append({'lo': low, 'hi': high, 'n': pending})
            pending, low = 0, None
    if pending:
        if not bins:
            return []  # Entire stratum is too small; release nothing.
        bins[-1]['hi'] = high
        bins[-1]['n'] += pending
    return bins


def categorical_hist(values: list[Any]) -> list[dict[str, Any]]:
    """Numeric class IDs only. Rare classes merge into an explicit other bin."""
    counts = Counter(values)
    bins = [{'codes': [key], 'n': n} for key, n in sorted(counts.items()) if n >= MIN_N]
    rare = sum(n for n in counts.values() if n < MIN_N)
    if rare:
        # Never include the suppressed class identities in the merged bin.
        if rare < MIN_N and bins:
            smallest = min(bins, key=lambda b: b['n'])
            rare += smallest['n']
            bins.remove(smallest)
        if rare >= MIN_N:
            bins.append({'codes': [], 'n': rare})
    return bins


def shape_runs(text: str) -> tuple[tuple[int, ...], list[int]]:
    codes: list[int] = []
    lengths: list[int] = []
    for c in text:
        code = 0 if c.isalpha() else 1 if c.isdigit() else 2 if c.isspace() else 4 if c.isalnum() else 3
        if codes and codes[-1] == code:
            lengths[-1] += 1
        else:
            codes.append(code)
            lengths.append(1)
    return tuple(codes), lengths


def fit(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    scalar: dict[str, list[float]] = defaultdict(list)
    classes: dict[str, list[int]] = defaultdict(list)
    patterns: dict[tuple[int, ...], list[list[int]]] = defaultdict(list)
    monthly: dict[tuple[str, str], Counter] = defaultdict(Counter)
    by_kind: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        text = row['description']
        if len(text) > 8000:
            raise ValueError('descriptor_bound')
        kind = gate.txn_class(row['category'], row['amount'], row['account_type'])
        by_kind[kind].append(row)
        month = gate.month_key(row)
        if month:
            monthly[row['account'], month][kind] += 1
        scalar['token_count'].append(len(text.split()))
        scalar['character_length'].append(len(text))
        scalar['observed_field_width'].append(len(text))
        scalar['whitespace_run_length'].extend(len(item) for item in re.findall(r'\s+', text))
        letters = [c for c in text if c.isalpha()]
        scalar['uppercase_share'].append(round(sum(c.isupper() for c in letters) / max(1, len(letters)), 2))
        runs = re.findall(r'\d+', text)
        scalar['digit_run_length'].extend(len(run) for run in runs)
        classes['digit_run_present'].append(int(bool(runs)))
        classes['prefix'].append(1 if text.lstrip().startswith('*') else 2 if text.lstrip().startswith('#') else 3 if re.match(r'^(?:SQ\s*\*|TST\*|PAYPAL\s*\*|AMZN\s+MKTP\s+CA\*|IC\*)', text.upper()) else 0)
        words = text.upper().split()
        classes['city_province_suffix'].append(2 if words and words[-1] in PROVINCES else 1 if any(text.upper().rstrip().endswith(city) for city in PUBLIC_CITIES) else 0)
        # Fixed punctuation classes, never observed punctuation strings.
        classes['punctuation'].extend(1 if c == '*' else 2 if c == '#' else 3 if c in '-/' else 4 if c in '.,:' else 5
                                      for c in text if not c.isalnum() and not c.isspace())
        classes['category'].append(gate.CATEGORIES.index(row['category']))
        codes, lengths = shape_runs(text)
        scalar['descriptor_shape_runs'].append(len(codes))
        scalar['descriptor_shape_words'].append(len(text.split()))
        if len(codes) <= 80:
            patterns[codes].append(lengths)
    result.update({key: numeric_hist(values) for key, values in scalar.items()})
    result.update({key: categorical_hist(values) for key, values in classes.items()})
    # Each pattern and each conditional run-length interval independently has n>=5.
    result['patterns'] = [
        {'codes': list(codes), 'n': len(samples),
         'lengths': [numeric_hist([sample[i] for sample in samples]) for i in range(len(codes))]}
        for codes, samples in sorted(patterns.items()) if len(samples) >= MIN_N
    ]
    result['by_kind'] = {}
    for kind in KINDS:
        selected = by_kind[kind]
        result['by_kind'][kind] = {
            'rows_per_month': numeric_hist([bucket[kind] for bucket in monthly.values()]),
            # Fixed quarter-log bins avoid preserving source transaction amounts.
            'log_abs_amount': numeric_hist([math.floor(math.log(float(abs(r['amount']))) * 4) / 4
                                           for r in selected if r['amount']]),
            'cents': categorical_hist([0 if abs(r['amount']) % 1 == 0 else 1 if abs(r['amount']) % 1 == Decimal('.99') else 2 for r in selected]),
            'category': categorical_hist([gate.CATEGORIES.index(r['category']) for r in selected]),
        }
    return result


def assert_bins(value: Any) -> None:
    if isinstance(value, dict):
        if 'n' in value and (type(value['n']) is not int or value['n'] < MIN_N):
            raise ValueError('small_bin_guard')
        for child in value.values():
            assert_bins(child)
    elif isinstance(value, list):
        for child in value:
            assert_bins(child)
    elif isinstance(value, str):
        raise ValueError('string_value_guard')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, default=gate.DATA_ROOT)
    args = parser.parse_args()
    try:
        root = args.data_root.resolve()
        if root != gate.DATA_ROOT.resolve():
            raise ValueError('data_root_guard')
        private = root / 'private/real-v1'
        for directory in (root / 'private', private, private / 'ledger', private / 'labels', private / 'calibration'):
            if directory.is_symlink() or not directory.resolve().is_relative_to(root):
                raise ValueError('path_guard')
        before = input_hashes(private)
        rows, counts = gate.load_real(private)
        profile = {kind: fit(items) for kind, items in rows.items()}
        assert_bins(profile)
        if input_hashes(private) != before:
            raise ValueError('inputs_changed_guard')
        out = private / 'calibration/shape-v1.json'
        if out.is_symlink():
            raise ValueError('output_guard')
        out.parent.mkdir(parents=True, exist_ok=True)
        previous = out.with_name('shape-v1.before-template-fit.json')
        if previous.is_symlink():
            raise ValueError('backup_guard')
        if out.exists() and not previous.exists():
            previous.write_bytes(out.read_bytes())
        tmp = out.with_suffix('.json.tmp')
        if tmp.exists():
            raise ValueError('temporary_output_guard')
        with tmp.open('x', encoding='utf-8') as stream:
            json.dump({'version': 1, 'minimum_bin_n': MIN_N, 'account_types': profile}, stream)
            stream.write('\n')
        os.replace(tmp, out)
        provenance = out.with_name('shape-v1.provenance.json')
        provenance_tmp = provenance.with_suffix('.json.tmp')
        if provenance.is_symlink() or provenance_tmp.exists():
            raise ValueError('provenance_guard')
        with provenance_tmp.open('x', encoding='utf-8') as stream:
            json.dump({'version': 1, 'inputs_sha256': before,
                       'code_sha256': [list(hashlib.sha256(Path(p).read_bytes()).digest())
                                       for p in (__file__, gate.__file__)],
                       'output_sha256': list(hashlib.sha256(out.read_bytes()).digest())}, stream)
            stream.write('\n')
        os.replace(provenance_tmp, provenance)
        print(json.dumps({'passed': True, 'work_rows': counts.get('work_rows', 0),
                          'excluded_nonwork_rows': counts.get('excluded_nonwork_rows', 0)}))
        return 0
    except Exception:
        print(json.dumps({'passed': False}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
