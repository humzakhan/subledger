# v5.3-full preflight

- Status: in progress
- Written: 2026-10-29 by Codex
- Executor: Windows CPU, fast off, M/40 minutes, hard stop 60.

## Problem and principles
Prepare fictional full training without launching. Preserve frozen splits and exclusion contracts. Static correctness cannot establish label correctness.

## Decisions and scope
Reuse v52 screens and selected rows; remove cat_full; add 800 continuation rows. No private paths, GPU, job creation, merge or force push.

## Expected outcomes (pre-registered)
16,800 train and 960 val rows; continuation/full extraction each 2,400 train rows. Zero benchmark input/statement overlap; all rows within 16,384 tokens. Quote <=19 USD, reservation cap20.

## Procedure and acceptance
Build, inspect every row, upload/check, preview three per kind, quote exact config, inspect post-run artifacts. Fail closed on failed gates; never launch.

## Deliverables
Builder, preflight driver, external manifests/config/receipts, report and pushed branch.

## Results
Completed without launching. See [preflight evidence](../reports/2026-10-29-v53-full-preflight.md).

| Expected | Actual | Verdict |
|---|---|---|
| 16,800 train / 960 val | 16,800 / 960 | PASS |
| 2,400 continuation / full-extraction training rows each | 2,400 each | PASS |
| No cat_full | Zero both splits | PASS |
| Zero benchmark overlaps, all rows <=16,384 | Zero; maximum5,060 | PASS |
| Quote <=19, reservation20 | $13.283421312, cap20 | PASS |
| No launch/GPU/private data | None used | PASS |

Packed optimizer steps remain an estimate (~362; ~11 warmup), not a provider schedule guarantee. All42 preview checks passed. Post-run commands/source and prior same-size adapter receipts checked; new adapter runtime deliberately unrun. About8 minutes versus40 target; fast off, no workers.
