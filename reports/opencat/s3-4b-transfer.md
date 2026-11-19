# S3 4B transfer: recipe C

Gate: **FAIL** (requires all-episode top-1 delta >= +2.0 percentage points).

4B NF4 double-quantized QLoRA; mix-pilot-v1 unchanged; seed 20261116; descriptions off; 135,000-pair / 600-minute cap; 512 max sequence length; 4,096 padded-token budget; batch 16, accumulation 1; checkpointing; r16/alpha32, seven default projections; AdamW LR 0.0002. CUDA day0-env. 9 GiB allocator cap and approximately 85% GPU duty pacing.

Pairs trained: 135,000; training wall 2.251 h; process wall 2.281 h; 59,971.3 pairs/h. Peak reserved VRAM 8.281 GiB; peak allocated 6.760 GiB.

| Metric | 4B | C (0.6B) |
|---|---:|---:|
| Top-1 all | 62.21% | 61.74% |
| Top-1 k0 | 53.28% | 56.64% |
| R@3 k0 | 84.61% | 83.98% |
| Rename drop (original minus renamed) | -0.04% | -0.27% |

Paired all top-1 delta vs C: +0.47 pp; CI90 [-4.08, +4.79] pp. Ledger-clustered bootstrap: 2,000 draws, seed 20261116; n=5120, ledgers=146.

Caveats: **pairs 48,176–113,984 were trained on a Beam serverless RTX4090** (resumed from the local checkpoint; resumed locally again from the Beam snapshot after Beam ran out of credits), so `training_seconds`/pairs-per-hour above count only local receipts and overstate throughput; one seed; local 3080 Ti versus cloud C hardware/CUDA variation; no private-domain evidence or S4 overall verdict. Rename drop uses the eval metric sign (lower is better). Pacing targets average duty, not an instantaneous utilization ceiling. Memory values are PyTorch allocator peaks, not whole-device VRAM. The time cap includes setup/recovery after the first short measurement. No new tests or extra validation.

Run: `F:/projects/finance-models-data/opencat/runs/s3-4b-transfer-c`. Exact config, attempt history, logs, checkpoints, scoring metadata and machine-readable metrics are retained there (job history alongside run).
