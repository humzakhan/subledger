# S3 recipe C: local hardware reproducibility

Reproducibility check only; no acceptance gate. Deltas are local minus Beam C.

Qwen3-Reranker-0.6B LoRA; frozen mix-pilot-v1 first 135,000 pairs in stored order; seed 20261116; descriptions off; six-hour total deadline. Sequence 512; padded-token budget 4,096; batch 16; accumulation 1; gradient checkpointing; r16/alpha32, seven default projections; AdamW LR 0.0002. Local day0-env, 9 GiB allocator cap, approximately 85% duty pacing, checkpoints every 30 minutes plus final checkpoint.

Trained pairs: 135,000; training wall 3.478 h; process wall 3.480 h; peak reserved VRAM 2.682 GiB.

| Metric | Local C | Beam C | Delta (pp) | CI90 (pp) |
|---|---:|---:|---:|---:|
| Top-1 all | 59.49% | 61.74% | -2.25 | [-10.73, +4.09] |
| Top-1 k0 | 55.94% | 56.64% | -0.70 | [-10.31, +6.51] |
| R@3 k0 | 84.10% | 83.98% | +0.12 | [-4.45, +6.10] |
| Rename drop (original minus renamed) | -0.08% | -0.27% | +0.20 | [-0.27, +0.77] |

Frozen E-dev-select v1: 5,120 episodes, descriptions off. Paired ledger-clustered bootstrap: 2,000 draws, seed 20261116, shared full episode context for rename pairs. Rename drop is lower-is-better.

One seed; hardware/CUDA differences may affect results. Public data only; no private or E-test evidence. No new tests or extra validation runs. Allocator peaks do not measure whole-device memory; pacing targets average duty.

Adapter retained at `F:/projects/finance-models-data/opencat/runs/s3-c-local/checkpoint`; config, receipts, scoring metadata, logs and metrics remain in the local run directory.
