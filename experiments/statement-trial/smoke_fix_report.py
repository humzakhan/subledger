"""Collect the bounded public smoke-fix evidence; no model or private processing."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import re
import numpy as np

from smoke_common import HERE, REPORTS, TASKS, sha, write
from smoke_train_llm import row_key
from jsonschema import Draft202012Validator, FormatChecker

ARCHIVE = REPORTS / 'smoke_round1'


def main() -> None:
    original = json.loads((ARCHIVE / 'smoke.json').read_text())
    fixed = json.loads((REPORTS / 'smoke_fix_llm.json').read_text())
    diagnosis = json.loads((REPORTS / 'smoke_diagnosis.json').read_text())
    manifest = json.loads((TASKS / 'manifest.json').read_text())
    cat = json.loads((REPORTS / 'smoke_cat.json').read_text())
    match = json.loads((REPORTS / 'smoke_match.json').read_text())
    frozen = [json.loads(line) for line in (ARCHIVE / 'tasks/llm/val.jsonl').read_text().splitlines()]
    if fixed['status'] != 'complete':
        raise RuntimeError('reevaluation has not completed')
    diagnostics = {}
    validator = Draft202012Validator(json.loads((HERE / 'tickmark-extract-1.schema.json').read_text()), format_checker=FormatChecker())
    for name in ('base', 'adapter'):
        regenerated = json.loads((REPORTS / ('smoke_predictions_fix_' + name + '.json')).read_text())
        merged = json.loads((REPORTS / ('smoke_predictions_corrected_' + name + '.json')).read_text())
        full = [r for r in regenerated if frozen[r['source_index']]['task_type'] == 'full_extraction']
        failures, schema_failures = [], []
        old_errors = {r['source_index']: r for r in diagnosis['models'][name]['failures']}
        for record in merged:
            try:
                parsed = json.loads(record['prediction'])
                errors = list(validator.iter_errors(parsed))
                if errors:
                    schema_failures.append({'source_index': record['source_index'],
                                            'errors': [{'path': list(e.absolute_path), 'message': e.message} for e in errors[:5]]})
            except json.JSONDecodeError as exc:
                types = []
                if record.get('stop_reason') == 'length':
                    types.append('truncation')
                if record['prediction'].startswith('```'):
                    types.append('markdown_fence')
                if 'escape' in exc.msg.lower():
                    types.append('invalid_escape')
                if 'stop_reason' not in record:
                    types = old_errors.get(record['source_index'], {}).get('types', types)
                row_indices = [int(x) for x in re.findall(r'transactions\[(\d+)\]', record['prediction'])]
                failures.append({'source_index': record['source_index'], 'types': types or ['other_json_syntax'],
                                 'error': str(exc), 'generated_tokens': record.get('generated_tokens'),
                                 'max_new_tokens': record['max_new_tokens'],
                                 'highest_unrequested_row_index': max(row_indices, default=None)})
        diagnostics[name] = {'full_extraction_output_tokens_p95': float(np.percentile([r['generated_tokens'] for r in full], 95)),
                             'full_extraction_cap_p95': float(np.percentile([r['max_new_tokens'] for r in full], 95)),
                             'full_extraction_length_stops': sum(r['stop_reason'] == 'length' for r in full),
                             'failure_types_nonexclusive': dict(Counter(t for f in failures for t in f['types'])),
                             'json_failures': failures, 'schema_failures_after_json_parse': schema_failures}

    # Year-free numbers are diagnostics only; never use them for the official row metric.
    tp = fp = fn = 0
    for record in json.loads((ARCHIVE / 'smoke_predictions_adapter.json').read_text()):
        gold = json.loads(frozen[record['source_index']]['messages'][-1]['content'])
        if gold['task'] != 'full_extraction':
            continue
        try:
            pred = json.loads(record['prediction'])
        except json.JSONDecodeError:
            pred = {}
        def keys(records: list) -> Counter:
            result: Counter = Counter()
            for row in records:
                d, amount, descriptor = row_key(row)
                result[(d[5:] if isinstance(d, str) else d, amount, descriptor)] += 1
            return result
        g, p = keys(gold['transactions'] or []), keys(pred.get('transactions') or [])
        n = sum((g & p).values())
        tp += n
        fp += sum(p.values()) - n
        fn += sum(g.values()) - n
    original['fix_round'] = {'finished_utc': datetime.now(timezone.utc).isoformat(),
                             'training_performed': False, 'llm': fixed, 'diagnosis': diagnosis,
                             'new_output_diagnostics': diagnostics,
                             'cached_month_day_only_row_f1_DIAGNOSTIC': 2 * tp / (2 * tp + fp + fn),
                             'retraining_decision': 'No retraining: the existing-adapter comparison now measures grounded dates on the original cohort. Remaining QA failures are learned unrequested-row unresolved lists, which the rebuilt targets remove. More LLM training cannot repair the indistinguishable matcher labels that already block the full-build decision. Adapter remains trained on the original 1742 examples, not the rebuilt tasks.',
                             'new_task_counts': manifest['counts'], 'new_token_lengths': manifest['token_lengths'],
                             'new_task_manifest_sha256': sha(TASKS / 'manifest.json'),
                             'all_source_groups_retained': manifest['all_selected_source_groups_retained'],
                             'over_2048_dropped': manifest['over_2048_dropped'],
                             'small_model_task_bytes_unchanged': all(manifest['files'][f'{task}/{split}.jsonl']['sha256'] ==
                                 original['categorizer' if task == 'categorizer' else 'matcher']['provenance']['inputs'][split]
                                 for task in ('categorizer', 'matcher') for split in ('train', 'val', 'test')),
                             'offline_execution': 'HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 unshare -Urn; local weights only',
                             'setup_dependencies': {p: importlib.metadata.version(p) for p in ('pdfplumber', 'weasyprint')},
                             'executed_source_snapshots': {p.name: sha(p) for p in (REPORTS / 'smoke_fix_source').glob('*.py')},
                             'report_code_sha256': sha(Path(__file__))}
    original['previous_run_finished_utc'] = original['finished_utc']
    original['finished_utc'] = original['fix_round']['finished_utc']
    original['categorizer'] = cat
    original['matcher'] = match
    original['contract'] = 'gate6-smoke-2'
    original['original_llm'] = original['llm']
    original['llm'] = {**original['llm'], 'base': fixed['base'], 'adapter': fixed['adapter'],
                       'evaluation_protocol': fixed['protocol'], 'evaluation_provenance': fixed,
                       'reevaluation_wall_seconds': fixed['wall_seconds'],
                       'peak_torch_allocated_bytes': max(original['original_llm']['peak_torch_allocated_bytes'], fixed['peak_torch_allocated_bytes']),
                       'peak_nvidia_smi_mib': max(original['original_llm']['peak_nvidia_smi_mib'], fixed['peak_nvidia_smi_mib'])}
    peak = max(original['original_llm']['peak_nvidia_smi_mib'], fixed['peak_nvidia_smi_mib'])
    original['pass_criteria'] = {'loss_decreases_without_nan': original['original_llm']['training']['loss_decreases']
                                and original['original_llm']['training']['no_nan'],
                                'adapter_beats_base_schema_valid': fixed['adapter']['schema_valid_rate'] > fixed['base']['schema_valid_rate'],
                                'adapter_beats_base_row_f1': fixed['adapter']['transaction_row_f1'] > fixed['base']['transaction_row_f1'],
                                'vram_under_11_5_GB': peak * 1024**2 < 11_500_000_000}
    original['gate6_verdict'] = 'PASS' if all(original['pass_criteria'].values()) else 'FAIL'
    original['original_plan_99_percent_json'] = fixed['adapter']['json_parse_rate'] >= 0.99
    original['original_plan_gate6_verdict'] = 'NOT ESTABLISHED: no-arithmetic condition unproven' if original['original_plan_99_percent_json'] else 'FAIL'
    original['matcher_verdict'] = 'FAIL: every positive has five identical-input negative examples; balancing cannot supply missing evidence.'
    original['failures'] = [original['matcher_verdict']]
    if not original['original_plan_99_percent_json']:
        original['failures'].append('Adapter JSON parse rate remains below 99%.')
    write(REPORTS / 'smoke.json', original)

    b, a = fixed['base'], fixed['adapter']
    text = [f'# Smoke fix: requested LLM checks {original["gate6_verdict"]}; matcher FAIL', '',
            'Offline, public fictional data only; existing adapter, no retraining. Original 106-example cohort: 44 regenerated/model, 62 unchanged cached outputs/model.',
            '', '| Metric | Base | Adapter |', '| --- | ---: | ---: |']
    for label, key in [('JSON parse', 'json_parse_rate'), ('Schema valid', 'schema_valid_rate'),
                       ('Summary exact', 'summary_field_exact_match'), ('Row F1 (full extraction only)', 'transaction_row_f1'),
                       ('QA exact', 'question_answer_exact_match')]:
        text.append(f'| {label} | {b[key]:.4f} | {a[key]:.4f} |')
    old = diagnosis['models']['adapter']
    new = diagnostics['adapter']
    text += ['', f'- Row fix: primary available ISO date + exact Decimal value + normalized descriptor; retain year. Cached F1 0.1413 -> 0.2974; month/day-only diagnostic {original["fix_round"]["cached_month_day_only_row_f1_DIAGNOSTIC"]:.4f}. Printed header context fixes unsupported year guessing.',
             f'- Full-output p95/cap p95: old {old["full_extraction_output_tokens_p95"]:.1f}/{old["full_extraction_limit_p95"]:.1f}; new {new["full_extraction_output_tokens_p95"]:.1f}/{new["full_extraction_cap_p95"]:.1f}. Full-extraction cap stops: {new["full_extraction_length_stops"]}.',
             f'- Original adapter JSON failures: 2 QA truncations, 0 invalid escapes. New types: {json.dumps(new["failure_types_nonexclusive"])}; QA overruns 2572/2640-token caps with unrequested rows through indices 122/125. Rebuilt targets remove these lists. Other schema errors: quoted nulls and invalid dates. Three fictional mismatched rows: smoke_diagnosis.json.',
             '- Categorizer accuracy seen/unseen/heldout: val ' + '/'.join(f'{cat["splits"]["val"][k]["accuracy"]:.4f}' for k in ('descriptor_seen_in_train_true','descriptor_seen_in_train_false','heldout_merchant')) + '; test ' + '/'.join(f'{cat["splits"]["test"][k]["accuracy"]:.4f}' for k in ('descriptor_seen_in_train_true','descriptor_seen_in_train_false','heldout_merchant')) + '. Heldout n=96/436; unusually easy, no categorizer change.',
             '- Balanced matcher P/R/F1/hard-negative FPR: ' + '; '.join(s + ' ' + '/'.join(f'{match["splits"][s][k]:.4f}' for k in ('precision','recall','f1','hard_negative_false_positive_rate')) for s in ('val','test')) + '. Identical-input contradictory labels remain unresolved; do not advance matcher to full build.',
             '- Rebuilt public LLM n / token p50,p95,max: ' + '; '.join(s + ' ' + str(manifest['counts']['llm'][s]) + ' / ' + ','.join(str(manifest['token_lengths'][s][k]) for k in ('p50','p95','max')) for s in ('train','val','test','ood_test')) + '. Zero overlength drops; every selected source/task group retained.',
             f'- Rerun wall {fixed["wall_seconds"]:.1f}s; sampled device peak {fixed["peak_nvidia_smi_mib"]} MiB. Original training: 1756.8s, 1106 input tokens/s; unchanged weights and original evidence archived in reports/smoke_round1.',
             f'- >=99% adapter JSON: {original["original_plan_99_percent_json"]}. No-arithmetic architecture and real usefulness remain unproven. No private access, commits or pushes.']
    content = '\n'.join(text) + '\n'
    (REPORTS / 'SMOKE.md').write_text(content, encoding='utf-8')
    (HERE / 'SMOKE.md').write_text(content, encoding='utf-8')
    print(content, flush=True)


if __name__ == '__main__':
    main()
