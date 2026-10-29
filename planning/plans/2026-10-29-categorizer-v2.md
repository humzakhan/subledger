# Categorizer v2 and confidence cascade

- Status: completed; target failed
- Written: 2026-10-29 before execution
- Executor: Codex implementation child, Humza-Desktop

## Problem and first principles
V1 L3 .745 is below .79. A larger multilingual encoder may improve descriptor
semantics; confidence ranking can defer uncertain rows to a later LLM.

## Decisions, scope and constraints
One e5-base round, same 120k train hash, exclusions, 6000 validation reservoir,
four epochs maximum, early stopping, optimizer, batch 64 and blend grid as v1.
One training process, two CPU threads. Fictional inputs only; private paths forbidden.
User authorizes local GPU execution. No new tests or full suites. Model choice
uses validation accuracy; ties retain v1. Temperature uses validation NLL on a
fixed 401-point log grid .05..10. Operational threshold targets 90% validation
coverage with confidence ties retained. Final ranked coverage curve uses stable
cohort order to break ties and is descriptive, never a deployment threshold choice.

## Expected outcomes (frozen)
Target L3 >=.79; plausible range .74-.83. Higher covered accuracy at lower
coverage is expected but not guaranteed. Report all outcomes including failure.

## Procedure and acceptance
Train once, freeze validation selection/calibration before final predictions,
score cat-1k once, preserve predictions and deferred IDs. Use exact existing
clustered scorer. Measure CPU/GPU throughput, wall time and estimated energy.
Artifacts and hashes outside git. Commit and push branch without merging.

## Deliverables
Runner, cascade module, small report, external bundle, journal, pushed SHA.

## Results
V2 .753 [.7039,.7992]; v1 wins validation. CPU/GPU 18.70/1359.01 rows/s. Wall 715.01s; estimated 68.04 Wh. See bench/reports/categorizer-encoder-v2-cat-1k.md for hashes and artifact paths.

## Expected vs actual
| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| L3 | >=.79 | .753 | FAIL |
| Plausible range | .74-.83 | .753 | Within range |
| Coverage curve | Higher precision at lower coverage | .745 to .922857 | Observed |
| Val threshold | 90% val coverage | 90% val, 86.8% holdout | Recorded |

## Deviations and follow-ups
Independent review not delegated: this is an implementation child and its task
does not authorize further delegation. Co-author trailer is requested attribution,
not evidence of independent review.
