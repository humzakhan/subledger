"""Assemble public gate 6 evidence without reading source documents or private data."""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.metadata
import json
import platform
from pathlib import Path
import subprocess

from smoke_common import HERE, REPORTS, sha, write


def main() -> None:
    llm = json.loads((REPORTS / 'smoke_llm.json').read_text())
    cat = json.loads((REPORTS / 'smoke_cat.json').read_text())
    match = json.loads((REPORTS / 'smoke_match.json').read_text())
    base, adapter, training = llm.get('base', {}), llm.get('adapter', {}), llm.get('training', {})
    peak = llm.get('peak_nvidia_smi_mib')
    checks = {'llm_completed': llm['status'] == 'complete',
              'loss_decreases_without_nan': training.get('loss_decreases', False) and training.get('no_nan', False),
              'adapter_beats_base_schema_valid': adapter.get('schema_valid_rate', -1) > base.get('schema_valid_rate', 1),
              'adapter_beats_base_row_f1': adapter.get('transaction_row_f1', -1) > base.get('transaction_row_f1', 1),
              # Strict decimal GB interpretation, with total-device nvidia-smi (includes desktop) and process allocator.
              'vram_under_11_5_GB': peak is not None and peak * 1024**2 < 11_500_000_000
                  and llm.get('peak_torch_allocated_bytes', float('inf')) < 11_500_000_000}
    report = {'contract': 'gate6-smoke-1', 'finished_utc': datetime.now(timezone.utc).isoformat(),
              'gate6_verdict': 'PASS' if all(checks.values()) else 'FAIL',
              'gate6_verdict_basis': 'Detailed user pass criteria; this is not a pass of every original V3 plan condition.',
              'original_plan_gate6_verdict': 'FAIL' if adapter.get('json_parse_rate', 0) < 0.99 else 'NOT ESTABLISHED: no-arithmetic condition unproven',
              'pass_criteria': checks,
              'scope': 'Only public fictional synthetic/v3-pilot/tasks; no private access, no real holdout evaluation.',
              'llama_server': {'running_at_start': False, 'stopped': False,
                               'observation': 'WSL pgrep and Windows Win32_Process found no llama-server; initial GPU memory 2455 MiB.'},
              'llm': llm, 'categorizer': cat, 'matcher': match,
              'plan_notes': ['Specific user brief overrides the older 200-training-example smoke: all retained public training examples used for one epoch.',
                             'Original plan asks >=99% JSON; reported separately below.',
                             'Existing QA/reconciliation targets include computed sums/explanations; no-arithmetic architecture is not established by this smoke.',
                             'All results are fictional-data smoke evidence; not a real-data usefulness or release claim.'],
              'original_plan_99_percent_json': adapter.get('json_parse_rate', 0) >= 0.99,
              'original_plan_no_model_arithmetic': 'not established; existing tasks request computed sums and reconciliation explanations',
              'failures': [key for key, value in checks.items() if not value],
              'environment': {p: importlib.metadata.version(p) for p in ('torch', 'transformers', 'peft', 'bitsandbytes', 'accelerate', 'datasets', 'scikit-learn', 'lightgbm', 'flash-linear-attention')},
              'report_code_sha256': sha(Path(__file__))}
    report['hardware'] = {'hostname': platform.node(), 'python': platform.python_version(),
                          'gpu_driver': subprocess.check_output(['nvidia-smi', '--query-gpu=name,driver_version,memory.total',
                                                                '--format=csv,noheader'], text=True).strip()}
    if llm.get('failure'):
        report['failures'].append(llm['failure'])
    if match['splits']['val']['recall'] == 0:
        report['failures'].append('Matcher predicts no positives at frozen 0.5 threshold; conflicting feature signatures in training.')
    if adapter and not report['original_plan_99_percent_json']:
        report['failures'].append('Older plan >=99% JSON threshold not reached (separate from the detailed user pass criteria).')
    write(REPORTS / 'smoke.json', report)

    def metric(values: dict, key: str) -> str:
        v = values.get(key)
        return 'unavailable' if v is None else f'{v:.4f}'

    tokens = llm['tokens']
    lines = [f'# Gate 6: requested checks {report["gate6_verdict"]}; original plan {report["original_plan_gate6_verdict"]}',
             'Public fictional tasks only; WSL Humza-Desktop, RTX 3080 Ti. No private access, commits or pushes.',
             'Environment: `~/tickmark-train/.venv`, Python 3.12.14; trial venv untouched.',
             f'Model: Qwen/Qwen3.5-4B (post-trained), revision `{llm["model"]["revision"]}`; every downloaded SHA-256 in smoke.json.',
             'Offline: HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, `unshare -Urn`; namespace interfaces: lo only.',
             'No llama-server found; none stopped. Initial total GPU use: 2455 MiB.',
             f'Train tokens p50/p95/max: {tokens["train"]["p50"]}/{tokens["train"]["p95"]:.1f}/{tokens["train"]["max"]}; dropped {tokens["train"]["dropped_over_2048"]}, kept {tokens["train"]["kept"]}.',
             f'Val tokens p50/p95/max: {tokens["val"]["p50"]}/{tokens["val"]["p95"]:.1f}/{tokens["val"]["max"]}; dropped {tokens["val"]["dropped_over_2048"]}, evaluated {base.get("n", 0)}.',
             'QLoRA: NF4 double quant, bf16, all-linear r16/alpha32/dropout.05, seq2048/batch1/accum16, checkpointing, AdamW8bit 2e-4/cosine/3% warmup, one epoch; assistant-only loss.',
             f'Base → adapter JSON/schema: {metric(base,"json_parse_rate")} → {metric(adapter,"json_parse_rate")} / {metric(base,"schema_valid_rate")} → {metric(adapter,"schema_valid_rate")}.',
             f'Base → adapter summary exact / row F1 / QA exact: {metric(base,"summary_field_exact_match")} → {metric(adapter,"summary_field_exact_match")} / {metric(base,"transaction_row_f1")} → {metric(adapter,"transaction_row_f1")} / {metric(base,"question_answer_exact_match")} → {metric(adapter,"question_answer_exact_match")}.',
             f'Loss first → last window: {metric(training,"loss_first_window")} → {metric(training,"loss_last_window")}; no NaN: {training.get("no_nan", "unavailable")}; every-10-step logs in smoke.json.',
             f'Train wall: {metric(training,"wall_seconds")} s; input/assistant tokens per second: {metric(training,"tokens_per_second")} / {metric(training,"assistant_tokens_per_second")}; LLM total {metric(llm,"wall_seconds")} s.',
             f'Peak VRAM: torch allocated {llm.get("peak_torch_allocated_bytes", 0)/1e9:.3f} GB; sampled total-device nvidia-smi {peak} MiB; 11.5 GB uses decimal bytes.',
             'Categorizer macro-F1 / accuracy (val; test): ' + '; '.join(f'{split} '+ '/'.join(metric(cat['splits'][split]['all'], k) for k in ('macro_f1','accuracy')) for split in ('val','test')) + '.',
             'Categorizer seen/unseen macro-F1 / accuracy: ' + '; '.join(f'{split} {seen} '+ '/'.join(metric(cat['splits'][split]['descriptor_seen_in_train_' + seen], k) for k in ('macro_f1','accuracy')) for split in ('val','test') for seen in ('true','false')) + '.',
             'Held-out merchant macro-F1 / accuracy: ' + '; '.join(f'{s} '+ '/'.join(metric(cat['splits'][s]['heldout_merchant'], k) for k in ('macro_f1','accuracy')) for s in ('val','test')) + '; amount sign/bucket used (raw amount absent).',
             'Matcher precision/recall/F1/hard-negative FPR: ' + '; '.join(f'{s} '+ '/'.join(metric(match['splits'][s], k) for k in ('precision','recall','f1','hard_negative_false_positive_rate')) for s in ('val','test')) + f'; conflicting train feature signatures: {match["conflicting_train_feature_signatures"]}.',
             'Failures: ' + json.dumps(report['failures'], ensure_ascii=False) + '.',
             'Older plan >=99% JSON: ' + str(report['original_plan_99_percent_json']) + '; existing QA/reconciliation tasks contain arithmetic targets. Gate 7 / real usefulness remains untested.']
    text = lines[0] + '\n\n' + '\n'.join('- ' + line for line in lines[1:]) + '\n'
    (REPORTS / 'SMOKE.md').write_text(text, encoding='utf-8')
    (HERE / 'SMOKE.md').write_text(text, encoding='utf-8')
    print(report['gate6_verdict'], checks, flush=True)


if __name__ == '__main__':
    main()
