# S3 data-scale check: recipe C ?3

Gate: **USE 135k** (requires all-episode top-1 delta >= +1.0 percentage point and CI90 lower bound > 0).

Qwen3-Reranker-0.6B LoRA; mix-pilot-v1 unchanged; seed 20261116; descriptions off; 405,000-pair / 14-hour deadline; 512 max sequence length; 4,096 padded-token budget; batch 16, accumulation 1; checkpointing; r16/alpha32, seven default projections; AdamW LR 0.0002. CUDA day0-env. 9 GiB allocator cap and approximately 85% GPU duty pacing.

Pairs trained: 405,000; training wall 10.537 h; process wall 10.540 h; 38,435.3 pairs/h. Peak reserved VRAM 2.682 GiB; peak allocated 2.208 GiB.

| Metric | C ?3 (0.6B) | C (135k) |
|---|---:|---:|
| Top-1 all | 60.86% | 61.74% |
| Top-1 k0 | 57.34% | 56.64% |
| R@3 k0 | 79.14% | 83.98% |
| Rename drop (original minus renamed) | -0.16% | -0.27% |

Paired all top-1 delta vs C: -0.88 pp; CI90 [-3.44, +1.48] pp. Ledger-clustered bootstrap: 2,000 draws, seed 20261116; n=5120, ledgers=146.

Pair order: sorted shards, stored row order, single pass, no epoch repeat or shuffle; resume skips completed batches. No new data built.

Caveats: one seed; local 3080 Ti versus cloud C hardware/CUDA variation; no private-domain evidence or S4 overall verdict. Rename drop uses the eval metric sign (lower is better). Pacing targets average duty, not an instantaneous utilization ceiling. Memory values are PyTorch allocator peaks, not whole-device VRAM. The time cap includes setup/recovery from initial launch. No new tests or extra validation.

Run: `F:/projects/finance-models-data/opencat/runs/s3-scale-c3x`. Exact config, attempt history, logs, checkpoints, scoring metadata and machine-readable metrics are retained there (job history alongside run).
