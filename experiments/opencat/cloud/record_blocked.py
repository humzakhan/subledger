"""Record the blocked Beam batch honestly, retaining the successful smoke evidence."""
import json
from pathlib import Path

REPO = Path('F:/projects/flab-main')
RUNS = Path('F:/projects/finance-models-data/opencat/runs')

def main() -> None:
    smoke = json.loads((RUNS/'s3b-beam/smoke-result.json').read_text())
    arms = json.loads((REPO/'experiments/opencat/cloud/arms.json').read_text(encoding='utf-8-sig'))
    rate = smoke['pairs_per_hour']
    hours = 275000/rate
    result = dict(status='blocked_parallel_ondemand_capacity', smoke=smoke,
        main_arms=[dict(a, status='not_run', verdict='unmeasured') for a in arms['arms']],
        parity_gap=None, actual_total_usd=None,
        cost_note='Billing unavailable. Smoke ran serverless because beam run default pool overrides handler pool. Quoted on-demand rate is not verified for this smoke.',
        reference_smoke_usd=159*.71/3600,
        projection=dict(reference_rate_usd_h=.71, train_hours_per_arm=hours,
            eight_arms_train_only_usd=8*hours*.71, includes_scoring=False,
            valid_for_ondemand_decision=False),
        capacity_failures=['5 RTX5090 nodes / 5h / $17.80','5 A6000 nodes / 5h / $16.00','2 RTX5090 nodes / 5h / $7.30'],
        cuts='No budget-selected arms: all main arms blocked before launch. L6 intentionally skipped. L5 derivation not built.',
        cleanup='No running containers; no reserved pools; no owned machines at final CLI inspection.')
    (RUNS/'s3b-results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    lines=['# S3 batch 2: Beam attempt (blocked)', '',
      '2026-11-17. Smoke completed; the requested parallel on-demand pilot did not run.', '',
      '| Arm | Setting | Top-1 all/k0 | R@3 k0 | Rename | Delta / CI90 | Verdict |',
      '|---|---|---|---|---|---|---|']
    for a in arms['arms']:
        lines.append(f"| {a['name']} | {json.dumps(a)} | — | — | — | — | Unmeasured |")
    lines += ['', '## Measured smoke', '',
      f"2,000 pairs, 125 steps, {smoke['seconds']:.2f} training seconds, {rate:,.0f} pairs/hour; process wall {smoke['process_wall_seconds']:.2f}s. Peak allocated/reserved VRAM {smoke['peak_vram_allocated_bytes']/2**30:.2f}/{smoke['peak_vram_reserved_bytes']/2**30:.2f} GiB.",
      'Same batch-1 trainer, descriptions off, prompt-v2, 4,096-token budget, 16 pairs/step, checkpointing, seed 20261116. No local GPU execution.',
      'The image used torch 2.11.0 (batch-1 torch 2.11.0+cu128), transformers 5.21.0, peft 0.21.3, bitsandbytes 0.50.2; Python image resolved to 3.12.8. These are recorded deviations; not a hardware parity result.', '',
      '## Capacity and SDK findings', '',
      'Single-node reservations were accepted but never showed an owned machine. Explicit five-node RTX5090 and A6000 reservations and a two-node RTX5090 reservation all failed: `insufficient compatible capacity`.',
      'Beam run defaults override a handler pool with an empty pool unless `--pool` is explicit. The smoke therefore used serverless scheduling, not verified reserved on-demand hardware. A zero idle timeout also cancelled an initial run immediately; the successful smoke used a 1,200-second ceiling and exited on completion.',
      'Windows multipart RemotePath.path used backslashes. A process-local POSIX-separator wrapper permits individual output downloads. Streaming uploads used --no-multipart. One intermediate archive upload failed with NoSuchUpload; public-v3.tar completed.', '',
      '## Cost and decisions', '',
      f"At the quoted $0.71/h reference rate, smoke container time (~159s) is about $0.0314; eight arms project to ${8*hours*.71:.2f} for training alone, excluding scoring, startup, retries, and variance. This is not a verified bill or a valid on-demand cost calibration because the smoke was serverless.",
      'Actual total spend is unavailable from the inspected CLI. No main-arm spending was launched. The initial $0.40 reservation ceiling was rejected; accepted single-node attempts had $1 ceilings and short TTLs. Reservations were explicitly released.',
      'No budget cuts were selected: parallel on-demand capacity blocked the whole batch. L6 was intentionally skipped; L5 public derivation remains unbuilt. No scores, C-versus-L1 parity gap, confidence intervals or keep/drop verdicts exist.', '',
      '## Artifacts and cleanup', '',
      'Public upload inventory: `F:/projects/finance-models-data/opencat/runs/s3b-beam/upload-manifest.json` (228 source/data files). Only explicit public mix/select files and code were archived; no checkout-wide upload. Beam additionally synced the cloud code directory.',
      'Smoke receipt and log: `runs/s3b-beam/smoke-result.json`, `smoke-log.json`; adapter: `runs/s3b-smoke/checkpoint/`; machine-readable blocked result: `runs/s3b-results.json` (paths relative to external opencat data root). Smoke was not scored.',
      'Final inspection: zero running Beam containers, zero reserved pools and zero owned machines. Public volume and cached image remain as inert storage artifacts. No commits or pushes. Batch-1 owned files unchanged by this task.']
    (REPO/'reports/opencat/s3b-beam.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')

if __name__ == '__main__': main()
