"""Nested statement-held-out acceptance; stdout contains aggregate metrics only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

from finlab.lab.diagnose import lexicon, lex_predict
from finlab.lab.review import merchant_key
from finlab.lab.synth5.core import rows
from finlab.lab.train.trainers import Trainer

REAL = tuple(i / 10 for i in range(3, 10))
SYNTH = (*REAL, .95, 1.)
ARMS = ('A', 'B', 'C', 'D')


def fit(train: list[dict]) -> Trainer:
    if len({r['gold'] for r in train}) < 2:
        raise ValueError('two_training_classes_required')
    model = Trainer('tfidf', {'C': 1., 'max_iter': 200, 'threshold': 0.}, 42)
    model.fit(train, [1.] * len(train))
    return model


def load(path: Path, *, dev: bool = False) -> list[dict]:
    result = rows(path)
    for r in result:
        if dev:
            r['gold'] = r['category']
        if not all(isinstance(r.get(k), str) and r[k] for k in
                   ('id', 'statement_id', 'raw_description', 'gold')):
            raise ValueError('row_schema')
    if not result or len({r['id'] for r in result}) != len(result):
        raise ValueError('empty_or_duplicate_rows')
    return result


def key(row: dict) -> str:
    return row.get('merchant_key') or merchant_key(row['raw_description'])


def cache(train: list[dict], held: list[dict], synthetic: Trainer) -> list[dict]:
    history = defaultdict(set)
    for r in train:
        history[key(r)].add(r['gold'])
    inputs = [{**r, 'txn_id': r['id']} for r in held]
    real = fit(train).predict(inputs)
    syn = synthetic.predict(inputs)
    result = []
    for r, a, s in zip(held, real, syn):
        known = history.get(key(r))
        # Conflicting known merchants abstain, as in diagnose's lookup model.
        b = (next(iter(known)), 1.) if known and len(known) == 1 else (None, 0.)
        result.append({'gold': r['gold'], 'statement': r['statement_id'],
                       'A': (a['category'], a['confidence']),
                       'B': b if known else (a['category'], a['confidence']),
                       'synth': (s['category'], s['confidence']), 'seen': known is not None})
    return result


def predict(record: dict, arm: str, threshold: float, synth_threshold: float = 1.) -> str | None:
    label, confidence = record[arm]
    if label is not None and confidence >= threshold:
        return label
    label, confidence = record['synth']
    return label if synth_threshold < 1. and confidence >= synth_threshold else None


def counts(records: list[dict], predictions: list[str | None]) -> list[int]:
    return [len(records), sum(p is not None for p in predictions),
            sum(p is not None and p == r['gold'] for r, p in zip(records, predictions))]


def metrics(c: list[int]) -> dict:
    n, covered, correct = c
    return {'rows': n, 'correct': correct, 'wrong': covered - correct,
            'U': correct - 19 * (covered - correct),
            'accuracy': correct / n if n else None,
            'coverage': covered / n if n else None,
            'precision': correct / covered if covered else None}


def score(records: list[dict], arm: str, threshold: float, synth_threshold: float = 1.) -> int:
    return metrics(counts(records, [predict(r, arm, threshold, synth_threshold) for r in records]))['U']


def tune(train: list[dict], synthetic: Trainer) -> dict:
    statements = sorted({r['statement_id'] for r in train})
    if len(statements) < 2:
        raise ValueError('inner_two_statements_required')
    cached = []
    for statement in statements:
        cached.extend(cache([r for r in train if r['statement_id'] != statement],
                            [r for r in train if r['statement_id'] == statement], synthetic))
    thresholds = {a: max(REAL, key=lambda t: (score(cached, a, t), t)) for a in ('A', 'B')}
    # Equal utility/threshold pipelines resolve deterministically to B.
    base = max(('A', 'B'), key=lambda a: (score(cached, a, thresholds[a]), thresholds[a], a))
    rt, st = max(((rt, st) for rt in REAL for st in SYNTH),
                 key=lambda ts: (score(cached, base, *ts), *ts))
    return {'A': {'real_threshold': thresholds['A']}, 'B': {'real_threshold': thresholds['B']},
            'C': {'pipeline': base, 'real_threshold': rt, 'synthetic_threshold': st}}


def total(per: dict, arm: str, statements: list[str]) -> list[int]:
    return [sum(per[s][arm][i] for s in statements) for i in range(3)]


def intervals(per: dict, left: str, right: str | None = None) -> dict:
    statements = sorted(per)
    rng = random.Random(20261031)
    samples = defaultdict(list)
    for _ in range(2000):
        keys = [rng.choice(statements) for _ in statements]
        a = metrics(total(per, left, keys))
        b = metrics(total(per, right, keys)) if right else None
        for metric in ('U', 'coverage', 'precision'):
            if a[metric] is not None and (b is None or b[metric] is not None):
                samples[metric].append(a[metric] - b[metric] if b else a[metric])
    result = {}
    for metric in ('U', 'coverage', 'precision'):
        values = sorted(samples[metric])
        result[metric] = {'ci95': [values[int(.025 * (len(values) - 1))],
                                          values[int(.975 * (len(values) - 1))]] if values else None,
                          'defined_draws': len(values)}
    return result


def save(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')


def run(args: argparse.Namespace) -> dict:
    train = load(args.rows)
    source = rows(args.synth_dir / 'categorizer/train.jsonl')
    if not 0 < args.n_synth <= len(source):
        raise ValueError('synthetic_sample_size')
    synthetic = fit(random.Random(7).sample(source, args.n_synth))
    statements = sorted({r['statement_id'] for r in train})
    if not (2 if args.dev else 3) <= len(statements) <= 200:
        raise ValueError('statement_count')
    report = {'mode': 'dev' if args.dev else 'nested_cv', 'synthetic_rows': args.n_synth,
              'bootstrap_draws': 2000, 'bootstrap_seed': 20261031, 'folds': []}
    if args.dev:
        frozen = tune(train, synthetic)
        report.update(status='thresholds_frozen_before_dev_scoring', frozen_thresholds=frozen)
        save(args.out, report)
        dev = load(args.dev, dev=True)
        if set(statements) & {r['statement_id'] for r in dev}:
            raise ValueError('dev_statement_overlap')
        if {r['id'] for r in train} & {r['id'] for r in dev}:
            raise ValueError('dev_id_overlap')
        folds = [(train, dev, frozen)]
    else:
        folds = (([r for r in train if r['statement_id'] != s],
                  [r for r in train if r['statement_id'] == s], None) for s in statements)
    try:
        entries = lexicon()['entries']
    except FileNotFoundError:
        entries = None
    per = defaultdict(dict)
    unseen = {'synthetic': [0, 0, 0], 'lexicon': [0, 0, 0]}
    for training, held, frozen in folds:
        chosen = frozen or tune(training, synthetic)
        cached = cache(training, held, synthetic)
        base = chosen['C']['pipeline']
        ps = {a: [predict(r, a, chosen[a]['real_threshold']) for r in cached] for a in ('A', 'B')}
        ps['C'] = [predict(r, base, chosen['C']['real_threshold'], chosen['C']['synthetic_threshold']) for r in cached]
        target = sum(p is not None for p in ps['C'])
        dt = min(REAL, key=lambda t: (abs(sum(predict(r, base, t) is not None for r in cached) - target), -t))
        ps['D'] = [predict(r, base, dt) for r in cached]
        report['folds'].append({'rows': len(held), **chosen,
                                'D': {'pipeline': base, 'real_threshold': dt}})
        for statement in sorted({r['statement'] for r in cached}):
            indices = [i for i, r in enumerate(cached) if r['statement'] == statement]
            for arm in ARMS:
                per[statement][arm] = counts([cached[i] for i in indices], [ps[arm][i] for i in indices])
        for r, original in zip(cached, held):
            if not r['seen']:
                for name, p in [('synthetic', r['synth'][0] if r['synth'][1] >= .5 else None),
                                ('lexicon', lex_predict(original, entries) if entries is not None else None)]:
                    c = counts([r], [p])
                    unseen[name] = [x + y for x, y in zip(unseen[name], c)]
    keys = sorted(per)
    report['arms'] = {a: {**metrics(total(per, a, keys)), 'bootstrap': intervals(per, a),
                          'threshold_distribution': dict(Counter(json.dumps(f[a], sort_keys=True) for f in report['folds']))}
                      for a in ARMS}
    best = max(('A', 'B'), key=lambda a: (report['arms'][a]['U'], a))
    report['best_real'] = best
    report['comparisons'] = {}
    for name, other in [('C-best-real', best), ('C-D', 'D')]:
        ci = intervals(per, 'C', other)
        report['comparisons'][name] = {m: {'delta': report['arms']['C'][m] - report['arms'][other][m]
                                                         if report['arms']['C'][m] is not None and report['arms'][other][m] is not None else None,
                                              **ci[m]} for m in ci}
    lower = report['comparisons']['C-best-real']['U']['ci95'][0]
    report['verdict'] = 'PASS' if lower > 0 else 'FAIL'
    report['unseen_merchants'] = {'synthetic_threshold': .5, 'synthetic': metrics(unseen['synthetic']),
                                  'lexicon': metrics(unseen['lexicon']) if entries is not None else None}
    report['status'] = 'scored'
    save(args.out, report)
    return {k: report[k] for k in ('arms', 'comparisons', 'verdict')}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows', type=Path)
    parser.add_argument('synth_dir', type=Path)
    parser.add_argument('n_synth', type=int)
    parser.add_argument('--out', type=Path, default=Path('accept_nested-report.json'))
    parser.add_argument('--dev', type=Path)
    args = parser.parse_args()
    try:
        result = run(args)
    except (ValueError, KeyError, OSError):
        parser.exit(2, 'acceptance_input_error\n')
    # Thresholds and fold metadata are retained in the report, not stdout.
    print(json.dumps({'arms': {a: {k: v for k, v in m.items() if k not in ('threshold_distribution', 'bootstrap')}
                                     for a, m in result['arms'].items()},
                      'comparisons': result['comparisons'], 'verdict': result['verdict']}, sort_keys=True))


if __name__ == '__main__':
    main()
