# S3 batch 2: Beam attempt (blocked)

2026-11-17. Smoke completed; the requested parallel on-demand pilot did not run.

| Arm | Setting | Top-1 all/k0 | R@3 k0 | Rename | Delta / CI90 | Verdict |
|---|---|---|---|---|---|---|
| C | {"name": "C", "lever": "control", "k": [0, 4, 8], "rename_rate": "inherited mix-pilot-v1", "rank": 16, "lr": 0.0002} | — | — | — | — | Unmeasured |
| L3-k0 | {"name": "L3-k0", "lever": "L3", "k": [0]} | — | — | — | — | Unmeasured |
| L3-no-k8 | {"name": "L3-no-k8", "lever": "L3", "k": [0, 4]} | — | — | — | — | Unmeasured |
| L4-r0 | {"name": "L4-r0", "lever": "L4", "rename_rate": 0} | — | — | — | — | Unmeasured |
| L4-r60 | {"name": "L4-r60", "lever": "L4", "rename_rate": 0.6} | — | — | — | — | Unmeasured |
| L5-on | {"name": "L5-on", "lever": "L5", "D2_D5": true} | — | — | — | — | Unmeasured |
| L7-r8 | {"name": "L7-r8", "lever": "L7", "rank": 8, "lr": 0.0001} | — | — | — | — | Unmeasured |
| L7-r32 | {"name": "L7-r32", "lever": "L7", "rank": 32, "lr": 0.0002} | — | — | — | — | Unmeasured |

## Measured smoke

2,000 pairs, 125 steps, 79.69 training seconds, 90,349 pairs/hour; process wall 121.44s. Peak allocated/reserved VRAM 1.97/2.20 GiB.
Same batch-1 trainer, descriptions off, prompt-v2, 4,096-token budget, 16 pairs/step, checkpointing, seed 20261116. No local GPU execution.
The image used torch 2.11.0 (batch-1 torch 2.11.0+cu128), transformers 5.21.0, peft 0.21.3, bitsandbytes 0.50.2; Python image resolved to 3.12.8. These are recorded deviations; not a hardware parity result.

## Capacity and SDK findings

Single-node reservations were accepted but never showed an owned machine. Explicit five-node RTX5090 and A6000 reservations and a two-node RTX5090 reservation all failed: `insufficient compatible capacity`.
Beam run defaults override a handler pool with an empty pool unless `--pool` is explicit. The smoke therefore used serverless scheduling, not verified reserved on-demand hardware. A zero idle timeout also cancelled an initial run immediately; the successful smoke used a 1,200-second ceiling and exited on completion.
Windows multipart RemotePath.path used backslashes. A process-local POSIX-separator wrapper permits individual output downloads. Streaming uploads used --no-multipart. One intermediate archive upload failed with NoSuchUpload; public-v3.tar completed.

## Cost and decisions

At the quoted $0.71/h reference rate, smoke container time (~159s) is about $0.0314; eight arms project to $17.29 for training alone, excluding scoring, startup, retries, and variance. This is not a verified bill or a valid on-demand cost calibration because the smoke was serverless.
Actual total spend is unavailable from the inspected CLI. No main-arm spending was launched. The initial $0.40 reservation ceiling was rejected; accepted single-node attempts had $1 ceilings and short TTLs. Reservations were explicitly released.
No budget cuts were selected: parallel on-demand capacity blocked the whole batch. L6 was intentionally skipped; L5 public derivation remains unbuilt. No scores, C-versus-L1 parity gap, confidence intervals or keep/drop verdicts exist.

## Artifacts and cleanup

Public upload inventory: `F:/projects/finance-models-data/opencat/runs/s3b-beam/upload-manifest.json` (228 source/data files). Only explicit public mix/select files and code were archived; no checkout-wide upload. Beam additionally synced the cloud code directory.
Smoke receipt and log: `runs/s3b-beam/smoke-result.json`, `smoke-log.json`; adapter: `runs/s3b-smoke/checkpoint/`; machine-readable blocked result: `runs/s3b-results.json` (paths relative to external opencat data root). Smoke was not scored.
Final inspection: zero running Beam containers, zero reserved pools and zero owned machines. Public volume and cached image remain as inert storage artifacts. No commits or pushes. Batch-1 owned files unchanged by this task.
