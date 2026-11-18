# S3 batch 2: Beam attempts (incomplete)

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

## Round 2: single-GPU reservations (2026-11-17)

**Incomplete: no full arm launched.** Tried RTX5090, A6000, L40 and RTX6000Ada in that order, one GPU per reservation, at most three concurrent pools. All reservation requests were accepted. No owned machine was observed. The agent released reservations before provisioning completed; this does **not** establish insufficient capacity. The requested 15-minute retries for up to two hours were **not completed**.

| GPU | Raw offer rate $/h | TTL | Commitment $ | Outcome |
|---|---:|---:|---:|---|
| RTX5090 | 0.715 | 4 h | 2.860 (calculated) | Released before ready |
| A6000 | 0.627 | 4 h | 2.508 (API) | Provider spin-up pending; released |
| L40 | 0.968 | 4 h | 3.872 (API) | Provider spin-up pending; released |
| RTX6000Ada | 1.067 | 4 h | 4.268 (API) | Provider spin-up pending; released |

The API exposed `PrivatePool.committed_spend_micros`: $10.648 across the last three pools. Including the calculated RTX5090 commitment gives $13.508. These are reservation commitments, **not verified charges or elapsed-use costs**. The agent stopped early because settlement/refund behavior and round-1 actual spend were unresolved. Actual total including round 1 remains unknown. No full-arm spend projection was approved or executed. No round-2 serverless use.

| Priority / arm | GPU | Pairs/h | Arm cost | Verdict / reason |
|---|---|---|---|---|
| 1 C | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 2 L3-k0 | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 3 L4-r60 | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 4 L4-r0 | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 5 L3-no-k8 | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 6 L5-on | None | Unmeasured | Unknown | Not run: early billing/cap stop; derivation still unbuilt |
| 7 L7-r8 (L7a) | None | Unmeasured | Unknown | Not run: early billing/cap stop |
| 8 L7-r32 (L7b) | None | Unmeasured | Unknown | Not run: early billing/cap stop |

C(cloud)-L1(local) parity and all keep-rule comparisons are unmeasured. No new adapters, predictions or training receipts exist. The existing 90,349 pairs/h smoke remains the only cloud throughput measurement.

The inspected CLI has no billing command. The public resource-rate endpoint returned HTTP 404; the SDK remote MCP billing/credit lookup could not import on Windows (`ModuleNotFoundError: fcntl`). No credentials were printed or copied.

Evidence: `F:/projects/finance-models-data/opencat/runs/s3b-beam/round2-attempt.json`; updated aggregate: `F:/projects/finance-models-data/opencat/runs/s3b-results.json`. Final CLI inspection confirmed **zero owned machines, zero reserved pools, zero running containers**. Local GPU and batch-1 owned files were untouched. No commits or pushes.

## Round 3: authentication stop (2026-11-17)

**Incomplete. Zero-container cleanup could not be verified.** Beam began returning `Unauthorized: Invalid auth token provided.` around 21:03 UTC. All five stop requests and the list request failed. A secure replacement-token request timed out. This is an authentication block, not an observed balance refusal. No reservations or machine/pool bookings were made.

The first five arms were submitted in priority order, at most five concurrently, using 2 vCPU and 8 GiB. C used RTX5090; pending lever requests were cancelled before starting and replaced by RTX4090. Settings: 135,000 pairs, prompt-v2, 4,096 tokens, 16 pairs/step, checkpointing, seed 20261116, descriptions off; unchanged batch-1 scorer was scheduled immediately after training. No arm reached scoring. Initial five-arm projection $15.49; revised mixed-GPU projection $12.45 plus setup/recovery overhead, below $16. Prior $13.508 commitments remain unverified charges.

| Arm | Last observed total pairs | GPU | Estimated cost through 21:02:18 UTC | Top-1 all/k0; R@3 k0; rename; ?/CI90 | Verdict |
|---|---:|---|---:|---|---|
| C | 33600 | RTX5090 | $0.6840 | Unmeasured | Unmeasured |
| L3-k0 | 36800 | RTX4090 | $0.4114 | Unmeasured | Unmeasured |
| L4-r60 | 17600 | RTX4090 | $0.4114 | Unmeasured | Unmeasured |
| L4-r0 | 17600 | RTX4090 | $0.4105 | Unmeasured | Unmeasured |
| L3-no-k8 | 17600 | RTX4090 | $0.4100 | Unmeasured | Unmeasured |
| L5-on | ? | ? | $0.0000 | Unmeasured | Unmeasured |
| L7-r8 | ? | ? | $0.0000 | Unmeasured | Unmeasured |
| L7-r32 | ? | ? | $0.0000 | Unmeasured | Unmeasured |

Last observed total estimate: **$2.3343**, including a 15.584-second failed C startup ($0.0071). Final cost is unknown. Rates: RTX5090 $1.09/h, RTX4090 $0.69/h, plus 2?$0.19 vCPU/h and 8?$0.02 GiB/h = $1.63/h or $1.23/h. Task elapsed seconds and per-arm estimates are in `runs/s3b-results.json` under `round3`; these are not invoice amounts.

C hit a mounted-volume directory-replacement failure at its 20-minute checkpoint. The four levers were stopped to preserve their existing checkpoints. Recovery uses local container checkpoint replacement and copies completed snapshots to the public volume; C resumed past 30,400 pairs and all levers resumed. Repeated work is included in cost. The next checkpoint publication was not observed before authentication loss; this fix remains unverified at runtime. First C startup also required correcting the worker upload path.

Partial checkpoints remain on the public volume. No adapter, prediction or final receipt download succeeded after authentication loss. C(cloud) and L1(local) context scores, paired CI90 and keep-rule verdicts remain unavailable. L5-on and L7-r8/r32 were not run because the first five did not finish. L5 derivation remains unbuilt.

Each submitted container has a 9,000-second CLI lifetime plus `timeout --signal=KILL 9000s` around its entrypoint, with immediate exit after scoring. The SDK names the Pod lifetime `keep_warm_seconds`; no deployment or idle service was created. Resumed C deadline is approximately 23:28:20 UTC; the four levers approximately 23:30:02?23:30:06 UTC. These deadlines are not observed cleanup evidence. Last snapshot: five running containers; zero remaining cannot be confirmed. No machines or pools were created in round 3, but final inventory calls were unauthorized.

Evidence: `F:/projects/finance-models-data/opencat/runs/s3b-beam/round3-*.json*`, first-attempt task snapshots, per-arm logs, `c-failure-logs.jsonl`, and aggregate `F:/projects/finance-models-data/opencat/runs/s3b-results.json`. The installed local Beam SDK RemotePath join was corrected to POSIX paths for Windows downloads; credentials were not opened or copied. No local GPU use, batch-1 file edits, commits or pushes.

## Round 4 (2026-11-17/18): one serverless RTX4090 container at a time

135k pairs, descriptions off, seed 20261116; E-dev select (5,120 episodes); paired CI90 vs C clustered by ledger.

| Arm | Top-1 all | k0 | R@3 k0 | Δ vs C [CI90] | Rename Δ | Verdict |
|---|---:|---:|---:|---|---:|---|
| C | 61.74 | 56.64 | 83.98 | reference | — | comparator |
| L3-k0 | 55.66 | 53.05 | 78.91 | −6.07 [−8.52, −3.39] | +0.04 | drop |
| L4-r60 | 59.16 | 54.96 | 78.01 | −2.58 [−5.51, +0.70] | +0.08 | drop |
| L4-r0 | 53.11 | 48.01 | 78.59 | −8.63 [−17.42, −2.07] | +2.11 | drop |
| L3-no-k8 | 61.45 | 56.80 | 82.89 | −0.29 [−1.94, +1.22] | +0.43 | drop |
| L1+L2a stack | 60.21 | 51.33 | 79.92 | −1.52 [−7.18, +2.71] | +0.08 | drop (L2a random negatives, descriptions off; 135k pairs, 5,365 s) |
| L7-r32 | 4.98 | 4.96 | 15.08 | −56.76 [−61.89, −50.49] | +0.70 | drop: collapsed (LoRA r32/α64; scores ≈ 0.13 for every label; final loss 0.378 vs C 0.288) |

C and L3-k0 resumed round-3 snapshots. C needed a score-only rerun (edev select was missing on the volume). Spend ≈ $8 metered; R1-dev veto not applicable (no keeps).
