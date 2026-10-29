# Local categorizer checkpoint and matched cat-1k evaluation

- Status: done (target missed)
- Written: 2026-10-29 by Codex implementation sub-agent
- Executor: Humza-Desktop CPU

## 1. Problem
No trusted saved v4.5 checkpoint identified; old evaluator uses incompatible features.

## 2. First principles
Use only descriptor text available in benchmark input. Synthetic labels are not human gold.

## 3. Decisions
Documented v4.5 char TF-IDF 3–5, 20k features, min_df=3, float32,
liblinear OVR C=1, max_iter=100, tol=.01. Reservoir cap 120k, seed 202610310.
Use raw descriptor consistently at train/inference because descriptor_norm is not
available in benchmark input. One process, at most two native threads. No tuning.

## 4. Scope and constraints
Fictional v4.5 TRAIN only; exclude benchmark IDs and all nonempty correlation
keys including cities. No private directories, tests, full suites or delegates.

## 5. Expected outcomes (pre-registered, do not edit after start)
Goal L3 >=.79 on exactly 1000 rows; zero retained training row/group overlap.
Report failures honestly; no accuracy forecast. Coverage=1, abstention=0 (argmax).

## 6. Procedure
Inventory known model locations without loading untrusted pickle. Verify frozen
benchmark and shard hashes, recover subset source groups, filter TRAIN before
reservoir sampling, fit once, persist hashes and dependencies, score using bench
summarize unchanged. Estimate energy at explicitly assumed 65W CPU package power.

## 7. Acceptance gates
Exact 1000 IDs, verified parent hash, zero row/group overlap. Label acceptance is
unresolved even if point target passes; no production release claim.

## 8. Deliverables
Reusable train/evaluate script; external model/manifest; bench JSON/Markdown report.

## 9. Results
One fit completed on 120,000 TRAIN rows sampled from 745,017 eligible rows;
118,488 excluded from 863,505. All 1000 benchmark source rows bound; zero retained
ID/group overlap. Artifact `F:/projects/finance-models-data/models/local-categorizer-v45-20261029/categorizer.joblib`,
SHA256 `b6212352e074e28a444a3ba885c61ff51f51adf307b0edd33fa3d2cc22295804`.
Training/source-check/save wall time 156.420s; fit/save 133.785s; process CPU
109.797s; approximate CPU energy 2.824Wh at assumed 65W (not metered).
No convergence warnings. Exact cat-1k L3 .702, clustered CI [.651140,.758097],
macro-F1 .623298; L2 .777. Inference 9370 rows/s, full coverage, no abstention.
See bench/reports/local-categorizer-cat-1k.{json,md} for all slices and receipts.
Executed only the requested fit/evaluation and syntax parsing; no tests/full suites.
Source/diff reviewed by this implementation child; no independent Claude review
claimed, since the child instruction prohibits starting delegates.

## 10. Expected vs actual
| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| Exact cohort | 1000 | 1000 | pass |
| Retained ID/group overlap | 0 | 0 | pass |
| L3 | >=.79 | .702 [.651140,.758097] | below target |
| Coverage / abstention | 1 / 0 | 1 / 0 | as registered |

## 11. Deviations and follow-ups
User explicitly authorizes branch push, no main merge; overrides main publication convention.
READY supersedes stale pending-review notes: WRONG1.3%, MINOR9.3%, relaxed10%
minor bar. Reporting text and inference scorer-hash guard changed during the fit;
no fitting logic changed. External training-source.py reconstructs the executed
source and is hashed separately in the receipt. The full-data source hashes and
sample-ID hash bind training lineage. No holdout-informed retry was attempted.
The older v1 smoke artifact hash matched its manifest but uses incompatible
features/taxonomy and unknown dependencies; never loaded. No saved v4.5 model
was found in the known v4.5 root or model inventory.
Top confusions: fast_food_restaurant→restaurant (14), gas_station→fashion_and_apparel_store
(12), restaurant→casual_eatery (10). These are diagnostics, not permission to tune
against this holdout. Product confidence/lookup policy and real holdouts remain unmeasured.
