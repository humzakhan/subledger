# Multilingual categorizer encoder

- Status: completed; target failed
- Written: 2026-10-29, before training
- Executor: Codex implementation sub-agent on Humza-Desktop

## Problem and first principles
V0 cat-1k L3 is .702; unseen-chain .448. Raw descriptors need multilingual semantic features, but brand knowledge may remain absent.

## Decisions, scope and constraints
Reuse v0's exact 120k reservoir and exclusions. Investigate gas/apparel without using it to select hyperparameters. MIT multilingual-e5-small, <=150M parameters, raw descriptor with fixed query prefix; mean pooling and linear head. At most four epochs, AdamW encoder 2e-5/head 1e-3, batch 64, max length 64, bf16, one process/two CPU threads. Val only for best checkpoint and weights {0,.25,.5,.75,1} mixing v0 probabilities. No new tests/full suites. Fictional inputs only; never access private paths.

## Expected outcomes (frozen)
Target cat-1k L3 >=.79; encoder expected .72-.82. Exact v0 scorer/cluster CIs and slices, CPU/GPU throughput, hashes, wall time and estimated energy required. Below target remains a reported failure.

## Procedure and acceptance
Audit five gas errors and train label distributions; extract shared loader; train with validation selection and stop after two nonimproving epochs; freeze; evaluate cat-1k once. Artifacts outside git. Commit/push branch only. No main merge. Runtime permitted explicitly by user on this PC.

## Deliverables
Encoder script, report, model artifact/manifest, journal entry.

## Results
Selected epoch 1 and 75% encoder / 25% v0 on val. Exact cat-1k .7450 [.6905,.7948]; CPU 58.79 rows/s; GPU 2787.50 rows/s. Fit 365.71s; wall 434.67s; estimated 42.65 Wh (not metered). Artifact directory F:/projects/finance-models-data/models/categorizer-encoder-20261029; bundle SHA256 02d14d00653ad8fb24562daf47b26d008b97bb05e744f090ac4dd7d803d5fb6e. See bench/reports/categorizer-encoder-cat-1k.md and adjacent JSON.

## Expected vs actual

| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| L3 target | >=.79 | .745 | FAIL |
| Expected range | .72-.82 | .745 | Within expectation |
| Exact sample/scorer | same as v0 | ID hash/scorer preserved | Met |
| CPU/GPU throughput | measured | 58.79 / 2787.50 rows/s | Recorded |
| Energy | recorded | estimate 42.65 Wh | Not metered |

## Deviations and follow-ups
Stopped after epoch 3. Val excludes declared train identity keys except city. Public download/setup excluded from wall/energy. No train-side label repair justified. Tom Thumb gold ambiguity and semantic Valero alias overlap retained for comparability. Labels/source snapshot were saved during execution; v0/L2 map were packaged afterwards and hash-covered separately. Committed script automates packaging on future runs; no repeat holdout evaluation. Independent Claude review not launched from this implementation child under the no-further-delegation instruction. No new tests or full suites. Offline reload and private accuracy unverified.
