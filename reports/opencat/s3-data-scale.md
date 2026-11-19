# S3 data-scale check: recipe C ×3

Status: launch prepared; measured metrics and verdict pending. The detached job replaces this report after scoring and commits/pushes this report only.

Frozen mix-pilot-v1 contains 2,000,006 pairs (counted locally); use its first 405,000 without building data. Sorted shards, stored row order, one pass, no shuffle or epoch repeat; resume skips completed batches.

Recipe C: Qwen3-Reranker-0.6B, prompt-v2, descriptions off, seed 20261116, AdamW LR 0.0002, LoRA r16/alpha32 seven projections, max sequence 512, batch 16, accumulation 1, token budget 4096, gradient checkpointing. Local day0-env, 9 GiB allocator cap, approximately 85% duty pacing, 10-minute checkpoints, at most four training attempts and three scoring attempts within a persisted 14-hour deadline. Expected training duration 9–10 hours at approximately 44k pairs/hour; scoring follows within the deadline.

Score only frozen E-dev-select v1 (5,120 episodes), descriptions off, against runs/s3b-r4-c/select.jsonl. Report top-1 all, top-1 k0, R@3 k0, rename drop, and ledger-clustered paired bootstrap CI90 (2,000 draws, seed 20261116), using the same metric functions as transfer_execute.report(). KEEP 3× only if top-1 delta >= +1 pp and CI90 lower bound > 0; otherwise USE 135k. No verdict exists yet.

Run: `F:/projects/finance-models-data/opencat/runs/s3-scale-c3x`. State: `runs/s3-scale-c3x-job.json`; metrics after scoring: `runs/s3-scale-c3x/scale-metrics.json`. Offline models and public data only. No new tests or extra validation runs.
