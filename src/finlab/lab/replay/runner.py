"""Replay reviewed work transactions; only explicit answers teach memory."""
from __future__ import annotations

from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Callable

from finlab.bench.score import interval
from finlab.lab.paths import check_path, check_split, real_root
from finlab.lab.evaluate import adapters
from finlab.lab.evaluate.io import Inputs, REPO, ledgers, legacy, statement
from finlab.lab.evaluate.metrics import ITERATIONS, SEED, ratio

Predictor = Callable[[dict], dict]
METRICS = ('questions_per_cycle', 'questions_per_100_transactions',
           'silent_error_rate', 'auto_coverage', 'first_time_question_share',
           'repeat_question_share')


def metric(cycles: list[dict], name: str) -> float | None:
    totals = Counter()
    for cycle in cycles:
        totals.update({k: cycle[k] for k in ('transactions', 'questions', 'automatic',
                       'silent_errors', 'first_time_questions', 'repeat_questions')})
    if name == 'questions_per_cycle':
        return ratio(totals['questions'], len(cycles))
    numerator, denominator, scale = {
        'questions_per_100_transactions': ('questions', 'transactions', 100),
        'silent_error_rate': ('silent_errors', 'automatic', 1),
        'auto_coverage': ('automatic', 'transactions', 1),
        'first_time_question_share': ('first_time_questions', 'questions', 1),
        'repeat_question_share': ('repeat_questions', 'questions', 1),
    }[name]
    value = ratio(totals[numerator], totals[denominator])
    return value * scale if value is not None else None


def simulate(rows: dict[str, list[dict]], universe: list[tuple[str, list[dict]]], *, threshold: float | None,
             ask_everything: bool = False) -> dict:
    rules = legacy('categorize')
    memory: dict[str, str] = {}
    seen: set[str] = set()
    errors = Counter()
    cycles = []
    cumulative = 0
    for ordinal, (group, all_rows) in enumerate(universe, 1):
        cycle = dict(cycle=ordinal, all_transactions=len(all_rows), transactions=0,
                     questions=0, automatic=0, silent_errors=0,
                     first_time_questions=0, repeat_questions=0)
        for row in rows.get(group, []):
            cycle['transactions'] += 1
            key = rules.merchant_key(row['raw_description'])
            prediction, method = None, 'abstain'
            if not ask_everything:
                if key and key in memory:
                    prediction, method = memory[key], 'lookup'
                elif row['_rule'] is not None:
                    prediction, method = row['_rule'], 'rule'
                elif threshold is not None and row['confidence'] is not None and row['confidence'] >= threshold:
                    prediction, method = row['pred'], 'model'
            if prediction is None:
                cycle['questions'] += 1
                cycle['repeat_questions' if key in seen else 'first_time_questions'] += 1
                if key:
                    memory[key] = row['gold']
            else:
                cycle['automatic'] += 1
                if prediction != row['gold']:
                    cycle['silent_errors'] += 1
                    errors[adapters.shape({**row, 'pred': prediction, 'method': method})] += 1
            seen.add(key)
        cumulative += cycle['questions']
        cycle['cumulative_questions'] = cumulative
        cycle['reviewed_coverage'] = ratio(cycle['transactions'], cycle['all_transactions'])
        cycle['metrics'] = {name: metric([cycle], name) for name in METRICS}
        cycles.append(cycle)
    fields = ('length', 'digits', 'store_number', 'fr_prefix', 'all_caps', 'truncated',
              'amount_sign', 'account_type', 'gold', 'predicted', 'method')
    return {'cycles': cycles, 'overall': {name: interval(
                cycles, [str(c['cycle']) for c in cycles], ITERATIONS,
                statistic=lambda sample, n=name: metric(sample, n), seed=SEED)
                for name in METRICS},
            'totals': {key: sum(c[key] for c in cycles) for key in (
                'transactions', 'questions', 'automatic', 'silent_errors',
                'first_time_questions', 'repeat_questions')},
            'error_shapes': [{**dict(zip(fields, key)), 'count': count}
                             for key, count in sorted(errors.items(), key=lambda p: repr(p[0])) if count >= 5],
            'suppressed_error_rows': sum(n for n in errors.values() if n < 5)}


def replay(predictions: Path | Predictor | None = None, *, root: Path | None = None,
           thresholds: tuple[float, ...] = (0.5, 0.7, 0.9), out: Path,
           predictor_version: str | None = None) -> dict:
    """Replay independent stacks with empty initial memory on reviewed work rows."""
    check_split('work')
    root, out = check_path(root or real_root()), check_path(out)
    if not 1 <= len(thresholds) <= 20 or any(type(t) not in (float, int) or not 0 <= t <= 1 for t in thresholds):
        raise ValueError('threshold_contract')
    thresholds = tuple(sorted(set(thresholds)))
    inputs = Inputs()
    source = ledgers(root, inputs)
    gold = adapters.reviewed(root, source, inputs)
    # Cycles are statement() groups, ordered by ISO cycle close, then statement
    # identity. Within each statement: ISO sort date, then original ledger order.
    grouped = {}
    for row in source:
        date.fromisoformat(row['cycle_id'])
        date.fromisoformat(row['sort_date'])
        group = statement(row)
        grouped.setdefault(group, []).append(row)
    if any(len({r['cycle_id'] for r in values}) != 1 for values in grouped.values()):
        raise ValueError('statement_cycle_contract')
    universe = sorted(grouped.items(), key=lambda p: (p[1][0]['cycle_id'], p[0]))
    rank = {r['txn_id']: i for i, r in enumerate(source)}
    gold.sort(key=lambda r: (r['cycle_id'], statement(r), r['sort_date'], rank[r['txn_id']]))
    if callable(predictions):
        if not predictor_version:
            raise ValueError('callable_requires_version')
        inputs.hashes['predictor_version'] = hashlib.sha256(predictor_version.encode()).hexdigest()
        values = predictions
    else:
        values = inputs.read(check_path(predictions), 'predictions') if predictions is not None else []
    adapted = adapters.categorizer(gold, values)
    # Reuse the no_ml baseline's generic rule branch without its offline gold
    # history: replay memory must learn only from actual simulated questions.
    rule_predictions = adapters.no_ml([{**r, 'sort_date': '2000-01-01'} for r in gold])
    by_group = {}
    for row in adapted:
        row['_rule'] = rule_predictions[row['txn_id']]['category']
        by_group.setdefault(statement(row), []).append(row)
    stacks = {'memory+rules': simulate(by_group, universe, threshold=None),
              **{f'memory+rules+model@{t}': simulate(by_group, universe, threshold=t) for t in thresholds},
              'ask_everything': simulate(by_group, universe, threshold=None, ask_everything=True)}
    baseline = stacks['memory+rules']['cycles']
    for result in stacks.values():
        pairs = list(zip(result['cycles'], baseline))
        def difference(sample: list, name: str) -> float | None:
            a, b = (metric([p[i] for p in sample], name) for i in (0, 1))
            return a - b if a is not None and b is not None else None
        result['minus_memory_rules'] = {n: interval(pairs, [str(i) for i in range(len(pairs))],
            ITERATIONS, statistic=lambda s, name=n: difference(s, name), seed=SEED) for n in METRICS}
    paths = [*Path(__file__).parent.glob('*.py'), * (REPO / 'src/finlab/lab/evaluate').glob('*.py'),
             REPO / 'src/finlab/bench/score.py', REPO / 'src/finlab/bench/common.py',
             REPO / 'src/finlab/lab/paths.py', REPO / 'experiments/real-extract/categorize.py',
             REPO / 'experiments/real-extract/ledger_common.py']
    report = {'schema': 'lab-replay-v1', 'split': 'work', 'seed': SEED,
              'bootstrap_iterations': ITERATIONS, 'bootstrap_unit': 'observed_statement_cycle',
              'uncertainty': 'conditional_on_realized_history; cycles_are_not_independent; no_history_resimulation',
              'cycle_count': len(universe), 'uncertainty_status': 'insufficient' if len(universe) < 20 else 'descriptive',
              'all_rows': len(source), 'reviewed_rows': len(gold),
              'reviewed_coverage': ratio(len(gold), len(source)),
              'model_predictions_supplied': predictions is not None, 'thresholds': thresholds,
              'input_sha256': inputs.hashes,
              'code_version': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
              'code_sha256': {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},
              'stacks': stacks}
    out.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    check_path(out / 'report.json').write_text(rendered + '\n', encoding='utf-8')
    check_path(out / 'report.md').write_text('# Product replay (aggregates only)\n\n```json\n' + rendered + '\n```\n', encoding='utf-8')
    return report
