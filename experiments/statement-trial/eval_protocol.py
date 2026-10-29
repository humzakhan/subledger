"""Frozen, model-independent Tickmark v3.1 prediction-file evaluation.

No inference, private discovery or holdout loading. CLI outputs aggregates only.
See V31_NOTES_EVAL.md for the record and denominator contracts.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable

VERSION = 'tickmark-eval-3.1-2'
HERE = Path(__file__).resolve().parent
CRITICAL = ('account', 'transaction_date', 'posting_date', 'description', 'amount',
            'posted_amount', 'currency', 'original_amount', 'original_currency', 'raw_amount')
MONEY = {'amount', 'posted_amount', 'original_amount'}
REF = re.compile(r'^p[1-9][0-9]*l[1-9][0-9]*$')
INPUT_REF = re.compile(r'^\[(p[1-9][0-9]*l[1-9][0-9]*)\]', re.M)
MAX_RSS_BYTES = 4 * 1024**3
# numerator, denominator; all aggregate estimates use sums, never means of rates.
RATES = {
    'json_parse_rate': ('parsed', 'examples'), 'schema_valid_rate': ('valid', 'examples'),
    'row_precision': ('row_tp', 'pred_rows'), 'row_recall': ('row_tp', 'gold_rows'),
    'missed_row_rate': ('row_fn', 'gold_rows'), 'unsupported_row_rate': ('row_fp', 'pred_rows'),
    'row_f1': ('twice_tp', 'f1_den'),
    'critical_field_exact_match': ('field_correct', 'field_gold'),
    'critical_value_accuracy': ('field_correct', 'field_attempted'),
    'critical_abstention_rate': ('field_abstain', 'field_gold'),
    'unsupported_value_rate': ('null_hallucinated', 'null_gold'),
    'critical_row_exact_match': ('critical_rows_correct', 'critical_rows'),
    'summary_value_accuracy': ('summary_correct', 'summary_attempted'),
    'summary_value_recall': ('summary_correct', 'summary_gold'),
    'summary_abstention_rate': ('summary_abstain', 'summary_gold'),
    'qa_value_accuracy': ('qa_correct', 'qa_attempted'),
    'qa_value_recall': ('qa_correct', 'qa_gold'),
    'qa_abstention_rate': ('qa_abstain', 'qa_gold'),
    'qa_null_abstention_rate': ('qa_null_abstain', 'qa_null'),
    'evidence_ref_validity': ('refs_valid', 'refs_total'),
    'evidence_item_coverage': ('evidence_items_valid', 'evidence_items'),
    'null_reason_coverage': ('null_reason_valid', 'null_reason_total'),
    'document_flags_exact_match': ('flags_correct', 'examples'),
}


def output_cap(input_tokens_4b: int, input_tokens_9b: int | None = None) -> int:
    counts = (input_tokens_4b,) if input_tokens_9b is None else (input_tokens_4b, input_tokens_9b)
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError('input token counts must be nonnegative integers')
    max_input = max(counts)
    if max_input >= 8192:
        raise ValueError('input exhausts shared 8192-token sequence')
    return min(8192 - max_input, 12288, max(1024, 4 * max_input))


def check_memory() -> None:
    from smoke_common import process_rss_bytes
    if process_rss_bytes() > MAX_RSS_BYTES:
        raise MemoryError('evaluation process RSS guard')


def scalar(value: Any, monetary: bool = False) -> Any:
    if monetary and isinstance(value, str) and re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?', value):
        try:
            return ('decimal', Decimal(value))
        except InvalidOperation:
            pass
    # Distinguish booleans, strings and malformed containers without hashing failures.
    return (type(value).__name__, json.dumps(value, sort_keys=True, ensure_ascii=False))


def row_key(row: Any) -> tuple:
    if not isinstance(row, dict):
        return ('invalid_row',)
    return tuple(scalar(value, money) for value, money in (
        (row.get('account'), False),
        (row.get('posting_date') or row.get('transaction_date'), False),
        (row.get('amount'), True), (row.get('currency'), False),
        (row.get('description'), False)))


def parsed(value: Any) -> dict | None:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return None
    return value if isinstance(value, dict) else None


def items(value: Any) -> list:
    return value if isinstance(value, list) else []


def compare_fields(count: Counter, gold: dict, pred: dict, fields: Iterable[str]) -> None:
    for field in fields:
        g, p = gold.get(field), pred.get(field)
        if g is None:
            count['null_gold'] += 1
            count['null_hallucinated'] += p is not None
            continue
        count['field_gold'] += 1
        count['field_abstain'] += p is None
        count['field_attempted'] += p is not None
        count['field_correct'] += p is not None and scalar(g, field in MONEY) == scalar(p, field in MONEY)


def score_example(example: dict, prediction: Any, validator: Any = None) -> Counter:
    gold = parsed(example.get('gold'))
    if gold is None:
        messages = example.get('messages', [])
        gold = parsed(messages[-1].get('content')) if messages else None
    if gold is None:
        raise ValueError('gold object required')
    if validator is not None and not validator.is_valid(gold):
        raise ValueError('gold must conform to schema v2')
    pred = parsed(prediction)
    count: Counter = Counter(examples=1, parsed=int(pred is not None))
    count['valid'] = int(pred is not None and validator is not None and validator.is_valid(pred))
    pred = pred or {}
    count['flags_correct'] = pred.get('document_flags') == gold.get('document_flags')
    text = example.get('input_text')
    if text is None:
        text = '\n'.join(m.get('content', '') for m in example.get('messages', []) if m.get('role') != 'assistant')
    valid_refs = set(INPUT_REF.findall(text))
    if not valid_refs:
        raise ValueError('serialized input with line ids required')

    row_task = gold.get('task') in {'full_extraction', 'reconciliation'}
    grows = items(gold.get('transactions')) if row_task else []
    prows = items(pred.get('transactions'))
    # Optional independent full-row truth includes omitted rows; hidden values are
    # used for row coverage only, never for visible-field/QA accuracy.
    full_rows = example.get('scoring_rows', grows) if row_task else []
    if not isinstance(full_rows, list) or any(not isinstance(row, dict) for row in full_rows):
        raise ValueError('scoring_rows must be a list of objects')
    gc, pc = Counter(map(row_key, full_rows)), Counter(map(row_key, prows))
    gc.pop(('invalid_row',), None)
    count.update(gold_rows=len(full_rows), pred_rows=len(prows), row_tp=sum((gc & pc).values()))
    count['row_fn'] = count['gold_rows'] - count['row_tp']
    count['row_fp'] = count['pred_rows'] - count['row_tp']
    count['twice_tp'] = 2 * count['row_tp']
    count['f1_den'] = count['gold_rows'] + count['pred_rows']
    candidates: dict[tuple, deque] = defaultdict(deque)
    evidence_candidates: dict[str, set[int]] = defaultdict(set)
    for index, row in enumerate(prows):
        if isinstance(row, dict):
            candidates[row_key(row)].append(index)
            for ref in items(row.get('evidence_refs')):
                if isinstance(ref, str):
                    evidence_candidates[ref].add(index)
    used = set()
    alignment = []
    # Reserve every exact match before using evidence to diagnose incorrect keys.
    # A bad early row must not steal a later gold row's exact prediction.
    for grow in grows:
        if not isinstance(grow, dict):
            raise ValueError('gold transaction object required')
        queue = candidates[row_key(grow)]
        while queue and queue[0] in used:
            queue.popleft()
        match = queue.popleft() if queue else None
        alignment.append(match)
        if match is not None:
            used.add(match)
    for grow, match in zip(grows, alignment):
        # For field diagnostics, an incorrect key may still identify the same
        # printed row by evidence. This never repairs row precision/recall.
        if match is None:
            anchors = set(grow.get('evidence_refs', []))
            hits = set()
            for ref in anchors:
                hits.update(evidence_candidates.get(ref, ()))
            hits.difference_update(used)
            match = next(iter(hits)) if len(hits) == 1 else None
        prow = prows[match] if match is not None else {}
        if match is not None:
            used.add(match)
        compare_fields(count, grow, prow, CRITICAL)
        expected = [f for f in CRITICAL if grow.get(f) is not None]
        if expected:
            count['critical_rows'] += 1
            count['critical_rows_correct'] += bool(prow) and all(
                scalar(grow.get(f), f in MONEY) == scalar(prow.get(f), f in MONEY) for f in CRITICAL)
    # Metadata is evaluated under the same critical-value/abstention convention.
    gm, pm = gold.get('metadata') or {}, pred.get('metadata') or {}
    compare_fields(count, gm, pm if isinstance(pm, dict) else {},
                   ('institution', 'product', 'period_start', 'period_end', 'currency'))
    summaries: dict[tuple, deque] = defaultdict(deque)
    def summary_key(row: dict) -> tuple:
        return tuple(scalar(row.get(f)) for f in ('field', 'account', 'unit'))
    for row in items(pred.get('summary')):
        if isinstance(row, dict):
            summaries[summary_key(row)].append(row)
    for row in items(gold.get('summary')):
        queue = summaries[summary_key(row)]
        other = queue.popleft() if queue else {}
        if row.get('value') is not None:
            count['summary_gold'] += 1
            value = other.get('value')
            count['summary_attempted'] += value is not None
            count['summary_abstain'] += value is None
            count['summary_correct'] += value is not None and scalar(row['value'], True) == scalar(value, True) and row.get('currency') == other.get('currency')
    if gold.get('task') == 'question_answering':
        ga, pa = gold.get('answer') or {}, pred.get('answer') or {}
        pa = pa if isinstance(pa, dict) else {}
        value = pa.get('value')
        if ga.get('value') is None:
            count['qa_null'] += 1
            count['qa_null_abstain'] += value is None
        else:
            count['qa_gold'] += 1
            count['qa_attempted'] += value is not None
            count['qa_abstain'] += value is None
            # Printed QA values are strict typed strings/booleans, no arithmetic.
            count['qa_correct'] += value is not None and scalar(ga['value']) == scalar(value)
    evidence_objects = [pred.get('metadata'), pred.get('answer')] + prows + items(pred.get('summary'))
    for obj in evidence_objects:
        if not isinstance(obj, dict):
            continue
        refs = items(obj.get('evidence_refs'))
        good = [isinstance(r, str) and bool(REF.fullmatch(r)) and r in valid_refs for r in refs]
        count['refs_total'] += len(refs)
        count['refs_valid'] += sum(good)
        resolved = obj.get('value') is not None if 'value' in obj else any(
            obj.get(f) is not None for f in (*CRITICAL, 'institution', 'product', 'period_start', 'period_end'))
        if resolved:
            count['evidence_items'] += 1
            count['evidence_items_valid'] += bool(refs) and all(good) and len(set(map(str, refs))) == len(refs)
    reasons = {r['field']: r.get('reason') for r in items(pred.get('unresolved'))
               if isinstance(r, dict) and isinstance(r.get('field'), str)}
    def reason(value: Any, path: str, own: Any = None) -> None:
        if value is None:
            count['null_reason_total'] += 1
            why = own or reasons.get(path)
            count['null_reason_valid'] += isinstance(why, str) and bool(why.strip())
    if isinstance(pred.get('metadata'), dict):
        for f in ('institution', 'product', 'period_start', 'period_end', 'currency'):
            reason(pred['metadata'].get(f), 'metadata.' + f)
    for i, row in enumerate(prows):
        if isinstance(row, dict):
            for f in CRITICAL:
                reason(row.get(f), f'transactions[{i}].{f}')
    for i, row in enumerate(items(pred.get('summary'))):
        if isinstance(row, dict):
            for f in ('value', 'account', 'currency'):
                reason(row.get(f), f'summary[{i}].{f}', row.get('reason'))
    if isinstance(pred.get('answer'), dict):
        reason(pred['answer'].get('value'), 'answer.value', pred['answer'].get('reason'))
    for field in ('transactions', 'summary', 'answer', 'explanation'):
        if field in pred:
            reason(pred[field], field)
    return count


def validator() -> Any:
    from jsonschema import Draft202012Validator, FormatChecker
    schema = json.loads((HERE / 'tickmark-extract-2.schema.json').read_text(encoding='utf-8'))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def estimate(records: list[tuple[str, Counter]], *, bootstrap: int, seed: int) -> dict:
    import numpy as np
    groups: dict[str, Counter] = defaultdict(Counter)
    for group, counts in records:
        groups[group].update(counts)
    keys = sorted({k for c in groups.values() for k in c})
    positions = {k: i for i, k in enumerate(keys)}
    matrix = np.array([[c[k] for k in keys] for c in groups.values()], dtype=np.float64)
    totals = matrix.sum(axis=0)
    samples = defaultdict(list)
    rng = np.random.default_rng(seed)
    # One resample at a time: no B x N allocation. Chunks of a document/household
    # stay together; a one-cluster slice gets a degenerate interval, flagged below.
    for _ in range(bootstrap):
        weights = rng.multinomial(len(matrix), np.full(len(matrix), 1 / len(matrix)))
        total = weights @ matrix
        for name, (num, den) in RATES.items():
            denominator = total[positions[den]] if den in positions else 0
            if denominator:
                samples[name].append((total[positions[num]] if num in positions else 0) / denominator)
    metrics = {}
    for name, (num, den) in RATES.items():
        numerator = totals[positions[num]] if num in positions else 0
        denominator = totals[positions[den]] if den in positions else 0
        ci = np.quantile(samples[name], [.025, .975]).tolist() if samples[name] else [None, None]
        metrics[name] = {'value': float(numerator / denominator) if denominator else None,
                         'numerator': int(numerator), 'denominator': int(denominator), 'ci95': ci}
    return {'examples': len(records), 'clusters': len(groups), 'ci_status': 'single_cluster' if len(groups) < 2 else 'estimated', 'metrics': metrics}


def evaluate(examples: Iterable[dict], predictions: dict[str, Any], *, bootstrap: int = 1000,
             seed: int = 3101, deployment: dict | None = None) -> dict:
    if not 100 <= bootstrap <= 10000:
        raise ValueError('bootstrap must be in [100,10000]')
    validate = validator()
    slices: dict[str, list] = defaultdict(list)
    seen = set()
    missing = 0
    for index, example in enumerate(examples):
        if index >= 200_000:
            raise ValueError('evaluation example bound')
        if index % 128 == 0:
            check_memory()
        identity = str(example.get('id', example.get('example_id', index)))
        if identity in seen:
            raise ValueError('duplicate example id')
        seen.add(identity)
        missing += identity not in predictions
        gold = parsed(example.get('gold')) or parsed(example.get('messages', [{}])[-1].get('content')) or {}
        counts = score_example(example, predictions.get(identity), validate)
        group = str(example.get('household', example.get('source_id', identity)))
        task = gold.get('task', 'unknown')
        # Length slice is source-row count, never prediction/output length.
        nrows = example.get('source_row_count')
        length = example.get('length_bucket') or ('unknown' if nrows is None else
            'short' if nrows <= 25 else 'medium' if nrows <= 75 else 'long' if nrows <= 150 else 'very_long')
        labels = {'task': task, 'format': example.get('input_format', example.get('format', example.get('source_format', 'unknown'))),
                  'language': example.get('language', 'unknown'), 'length': length,
                  'split': example.get('split', 'unknown')}
        slices['all'].append((group, counts))
        for name, value in labels.items():
            slices[f'{name}={value}'].append((group, counts))
            if name != 'split':
                slices[f'split={labels["split"]}/{name}={value}'].append((group, counts))
        joint = '/'.join(str(labels[k]) for k in ('task', 'format', 'language', 'length'))
        slices['joint=' + joint].append((group, counts))
        slices[f'split={labels["split"]}/joint={joint}'].append((group, counts))
    if not seen:
        raise ValueError('empty evaluation set')
    if set(predictions) - seen:
        raise ValueError('prediction ids outside frozen cohort')
    return {'protocol': VERSION, 'schema': 'tickmark-extract-2', 'examples': len(seen),
            'output_cap_policy': 'min(8192-max_input,12288,max(1024,4*max_input)); max_input=max(input_tokens_4b,input_tokens_9b); reject max_input>=8192',
            'missing_predictions': missing, 'bootstrap': {'replicates': bootstrap, 'seed': seed,
            'unit': 'household else source_id else example id', 'method': 'percentile cluster bootstrap'},
            'deployment': deployment or {'quantization': None, 'latency_ms': None, 'peak_rss_bytes': None,
                                         'status': 'not_measured'},
            'slices': {name: estimate(rows, bootstrap=bootstrap, seed=seed) for name, rows in sorted(slices.items())}}


def read_jsonl(path: Path) -> Iterable[dict]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024**3:
        raise ValueError('evaluation input file guard')
    with path.open('rb') as stream:
        for index in range(200_001):
            line = stream.readline(8 * 1024**2 + 1)
            if not line:
                return
            if len(line) > 8 * 1024**2 or index == 200_000:
                raise ValueError('evaluation input size guard')
            value = json.loads(line)
            if index % 64 == 0 or len(line) > 256 * 1024:
                check_memory()
            if not isinstance(value, dict):
                raise ValueError('evaluation record must be an object')
            yield value


def self_check() -> dict:
    base = {'schema': 'tickmark-extract-2', 'task': 'full_extraction',
            'metadata': {'institution': 'Fictional', 'product': 'chequing', 'period_start': '2026-01-01',
                         'period_end': '2026-01-31', 'currency': 'CAD', 'evidence_refs': ['p1l1']},
            'transactions': [{'account': 'A', 'transaction_date': '2026-01-02', 'posting_date': '2026-01-03',
                'description': 'FICTIONAL SHOP', 'amount': '-10.00', 'posted_amount': '-10.00', 'currency': 'CAD',
                'original_amount': None, 'original_currency': None, 'raw_amount': '10.00', 'evidence_refs': ['p1l2']}],
            'summary': [{'field': 'closing_balance', 'value': '90.00', 'unit': 'money', 'account': 'A',
                         'currency': 'CAD', 'evidence_refs': ['p1l3'], 'reason': None}],
            'answer': None, 'explanation': None, 'document_flags': [],
            'unresolved': [{'field': 'transactions[0].' + f, 'reason': 'not printed'}
                           for f in ('original_amount', 'original_currency')] +
                          [{'field': f, 'reason': 'not requested'} for f in ('answer', 'explanation')]}
    qa = deepcopy(base)
    qa.update(task='question_answering', transactions=None, summary=None,
              answer={'value': '90.00', 'reason': None, 'trace': [], 'evidence_refs': ['p1l3']},
              unresolved=[{'field': f, 'reason': 'not requested'} for f in ('transactions', 'summary', 'explanation')])
    nullqa = deepcopy(qa)
    nullqa['answer'].update(value=None, reason='not printed', evidence_refs=[])
    nullqa['unresolved'].append({'field': 'answer.value', 'reason': 'not printed'})
    examples = [{'id': str(i), 'source_id': str(i), 'gold': g, 'input_text': '[p1l1] header\n[p1l2] row\n[p1l3] total',
                 'format': 'pdf', 'language': 'EN', 'source_row_count': 1} for i, g in enumerate((base, qa, nullqa))]
    good = {str(i): e['gold'] for i, e in enumerate(examples)}
    bad = deepcopy(good)
    bad['0']['transactions'][0].update(account='B', amount='-11.00', evidence_refs=['p99l99'])
    bad['1']['answer']['value'] = None
    exact, perturbed = (evaluate(examples, pred, bootstrap=100) for pred in (good, bad))
    a, b = (r['slices']['all']['metrics'] for r in (exact, perturbed))
    assert a['schema_valid_rate']['value'] == 1 and a['evidence_item_coverage']['value'] == 1
    assert a['null_reason_coverage']['value'] == 1
    assert a['row_recall']['value'] == 1 and b['row_recall']['value'] == 0
    assert b['missed_row_rate']['value'] == 1 and b['unsupported_row_rate']['value'] == 1
    assert b['critical_field_exact_match']['value'] < a['critical_field_exact_match']['value']
    assert b['evidence_ref_validity']['value'] < a['evidence_ref_validity']['value']
    assert a['qa_value_accuracy']['denominator'] == 1 and a['qa_value_accuracy']['numerator'] == 1
    assert b['qa_value_recall']['value'] == 0 and b['qa_abstention_rate']['value'] == 1
    assert output_cap(100, 400) == 1600 and output_cap(3072, 3000) == 5120
    assert output_cap(8191) == 1 and output_cap(0) == 1024
    for counts in ((8192,), (100, 8192), (8193, 100)):
        try:
            output_cap(*counts)
        except ValueError:
            pass
        else:
            raise AssertionError('overlength input accepted')
    # Full source sidecars are allowed on non-row tasks, without demanding rows
    # that the prompt explicitly did not request.
    qa_example = deepcopy(examples[1])
    qa_example['scoring_rows'] = base['transactions']
    assert score_example(qa_example, qa, validator())['gold_rows'] == 0
    malformed = deepcopy(base)
    malformed['transactions'][0].update(amount='-12.00', evidence_refs=[['bad-ref']])
    malformed['unresolved'].append({'field': [], 'reason': 'invalid path'})
    assert score_example(examples[0], malformed, validator())['valid'] == 0
    return {'self_check': 'pass', 'gold_vs_gold': exact, 'perturbed_gold': perturbed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gold', type=Path, help='frozen example JSONL')
    parser.add_argument('--predictions', type=Path, help='JSONL {id,prediction}, all cohort examples')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--bootstrap', type=int, default=1000)
    parser.add_argument('--deployment', type=Path, help='optional aggregate Q4/runtime facts JSON')
    parser.add_argument('--self-check', action='store_true')
    args = parser.parse_args()
    try:
        if args.self_check:
            report = self_check()
        else:
            if args.gold is None or args.predictions is None or args.output is None:
                parser.error('--gold, --predictions and --output required')
            predictions = {}
            for record in read_jsonl(args.predictions):
                identity = str(record['id'])
                if identity in predictions:
                    raise ValueError('duplicate prediction id')
                predictions[identity] = record['prediction']
            deployment = None
            if args.deployment:
                if args.deployment.stat().st_size > 65536:
                    raise ValueError('deployment metadata size guard')
                deployment = json.loads(args.deployment.read_text(encoding='utf-8'))
                if not isinstance(deployment, dict):
                    raise ValueError('deployment metadata object required')
            report = evaluate(read_jsonl(args.gold), predictions, bootstrap=args.bootstrap, deployment=deployment)
            report['inputs_sha256'] = {}
            for name, path in (('gold', args.gold), ('predictions', args.predictions),
                               ('schema', HERE / 'tickmark-extract-2.schema.json'), ('code', Path(__file__))):
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    for block in iter(lambda: stream.read(1024**2), b''):
                        digest.update(block)
                report['inputs_sha256'][name] = digest.hexdigest()
        if args.output:
            from smoke_common import write
            write(args.output, report)
        print(json.dumps({'protocol': VERSION, 'status': 'pass', 'self_check': args.self_check,
                          'examples': report.get('examples')}, allow_nan=False))
        return 0
    except Exception as error:
        print(json.dumps({'status': 'error', 'exception_type': type(error).__name__}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
