# Categorizer v4.7 incremental patch

## 1. Scope
Deterministic filter/relabel pass over frozen v4.6. No new identities, descriptors or split assignments. Name/city ambiguities are dropped conservatively. Only affected amounts are redrawn.

## 2. Baseline
v4.6: 11/300 WRONG (3.7%), 28/300 MINOR (9.3%). v4.5: 1.3% WRONG, 9.3% MINOR. Automated gates do not establish independent precision.

## 3. Inputs
Local v4.6 shards and contracts; read-only places_v1.sqlite. No private files, uploads or hosted inference.

## 4. Rules
Population-wide frequency-backed distinctive names, compound/category and tagline rejection; sourced administrative-name exclusions and explicit user postal aliases; canonical coffee_shop and automotive_service leaves; source/chain contradictions; bounded per-leaf amount redraw; cue-only local Qwen consumer audit; identity repetition and French-QC leaf caps.

## 5. Targets (frozen before pilot)
- Independent review: WRONG <=2%, MINOR <=3%; implementation never self-grades.
- Zero split moves, new row IDs, or unrelated field changes; deterministic patch receipts.
- Zero surviving name/city/leaf/amount/B2B rule violations.
- At most 5 rows per merchant identity per split; French-QC L3 share <= train share +2 percentage points (or unavoidable one-row granularity).
- Re-run inherited v4.6 gates honestly; report changed-population failures, never silently waive them.
- Pilot val first, 100-row ungraded sample and gates, then remaining splits; final new-seed 300-row sample, 50/split.

## 6. Execution
Local Windows/WSL execution authorized. Sequential CPU work, one local llama.cpp server with four native threads maximum; no more than two heavy processes. Preserve v4.6 and existing experiment edits.

## 7. Evidence
Record input/output hashes, per-defect actions, counts, contradictions, audit decisions and baseline measurements. Holdouts are review-informed development diagnostics.

## 8. Publication
Only this plan/results file is committed and pushed to main via temporary worktree. catv47 code and notes remain uncommitted on experiment/statement-trial.


## 9. Results

Local incremental patch artifacts are present. This is not dataset acceptance: the new precision sample has no independent WRONG/MINOR judgments.

| Split | v4.6 | v4.7 | Dropped |
|---|---:|---:|---:|
| not_in_db_control | 31105 | 2880 | 28225 |
| test_fr_qc | 9836 | 345 | 9491 |
| test_unseen_chain | 10000 | 535 | 9465 |
| test_unseen_city | 156789 | 90003 | 66786 |
| train | 755358 | 256497 | 498861 |
| val | 69759 | 29813 | 39946 |

| Defect action | Rows |
|---|---:|
| candidate_redraw:amount | 40099 |
| candidate_relabel:leaf | 61746 |
| candidate_remap:postal_city | 547 |
| drop:admin_city | 6013 |
| drop:ambiguous_source_cohort | 150 |
| drop:b2b_nonconsumer | 327 |
| drop:chain_token_collision | 84 |
| drop:connector_tagline | 880 |
| drop:doubled_type_name | 124 |
| drop:fr_qc_leaf_share | 199 |
| drop:fr_qc_leaf_share_official_filter | 18 |
| drop:fused_name | 138 |
| drop:generic_name | 34715 |
| drop:list_name | 211 |
| drop:official_admin_city | 1376 |
| drop:repetition | 586649 |
| drop:stray_token | 21684 |
| drop:tagline_name | 206 |
| retained_redraw:amount | 38670 |
| retained_relabel:leaf | 13446 |
| retained_remap:postal_city | 80 |

## 10. Expected vs actual

| Gate | Status |
|---|---|
| Q1 | FAIL |
| Q2 | PASS |
| Q3 | PASS |
| Q4 | FAIL |
| Q5 | PASS |
| Q6 | FAIL |
| Q7 | FAIL |
| Q8 | PASS |
| R1 | FAIL |
| R10 | PASS |
| R11 | PASS |
| R12 | PASS |
| R13 | PASS |
| R14 | FAIL |
| R15 | PASS |
| R16 | PASS |
| R17 | PASS |
| R18 | FAIL |
| R2 | PASS |
| R3 | FAIL |
| R4 | PASS |
| R5 | PASS |
| R6b | pending independent review |
| R7 | PASS |
| R8 | PASS |
| R9 | PASS |
| V46-1 | PASS |
| V46-10 | PASS |
| V46-2 | PASS |
| V46-3 | PASS |
| V46-4 | PASS |
| V46-5 | PASS |
| V46-6 | PASS |
| V46-7 | FAIL |
| V46-8 | PASS |
| V46-9 | FAIL |
| V47-1 | PASS |
| V47-2 | PASS |
| V47-3 | PASS |
| V47-4 | PASS |
| V47-5 | PASS |
| V47-6 | PASS |

Complete measurements: local reports/gates.json, inherited_execution.json, actions.json, counts.json, contradictions.json, frozen_row_readback.json and b2b_audit.json. Gate errors and historical-contract mismatches remain failures or unresolved, never passes.

| Split | Character L3 | L3 macro | L2 | L2 macro |
|---|---:|---:|---:|---:|
| not_in_db_control | 0.889236 | 0.644224 | 0.897917 | 0.676400 |
| test_fr_qc | 0.678261 | 0.541399 | 0.692754 | 0.622470 |
| test_unseen_chain | 0.371963 | 0.383876 | 0.450467 | 0.491781 |
| test_unseen_city | 0.993600 | 0.729984 | 0.994200 | 0.750165 |
| val | 0.982700 | 0.675117 | 0.984300 | 0.655895 |

Baselines are train-only report diagnostics, with inherited character/shuffle settings, at most four native threads. Changes in population and labels prevent direct causal comparisons with v4.6. Lookup metrics are in reports/lookup.json.

## 11. Deviations and limitations

- New furniture_and_home_store leaf is an explicit experimental taxonomy extension because the inherited taxonomy had no furniture/home leaf. The old fixed contract-count gate may therefore fail. Cafe maps to coffee_shop; vehicle_service maps to automotive_service.

- Official administrative type lists were added through a second val-first drop-only pass; postal mappings use only the three user-supplied aliases. Remaining administrative assertions are conservatively rejected, including cases where the administrative and postal names might coincide. This is not a comprehensive verified postal-city gazetteer.

- Ambiguous names are dropped rather than rewritten. A remaining burger source-cohort contradiction was resolved by dropping ambiguous non-QSR siblings while retaining explicit QSR labels; reports/cohort_consistency_filter.json records every removed row ID. A full-source-category/chain majority resolves residual mappings; see contradictions.json for retained conflicts. Amount redraws use authored triangular fictional distributions, not empirical spending measurements.

- Cue-only Qwen audit reads 12 public identity records. It is not human gold. R14 still checks equality with old v4.6 audit labels; requested deterministic leaf corrections retain the original audit evidence and therefore fail that equality. The historical 240-row Q6 review and rerender reproducibility are not falsely inherited as new passes. See inherited_execution.json for all attempted gate stages and exact errors.

- Repetition cap is five per merchant identity per split. French-QC leaf shares use physical-merchant train rows as their denominator, with +2 percentage points tolerance: comparing this merchant-only slice against all train bank-entry rows reduced the pilot to 44 rows; the explicit conditional denominator retains a viable sample. Final French-QC counts appear in the results table. Drop-only enforcement can reduce coverage and leave older minimum-count and distribution gates failing. Frozen IDs and unrelated-field preservation are independently read back, with original shard hashes.

- Independent 300-row sample: reports/precision_sample.jsonl, seed 20261028747, 50 per split, no implementation grading. Pilot: reports/pilot_precision_sample.jsonl (100 val rows). Prior reviewed rates: v4.6 WRONG 3.7%, MINOR 9.3%; v4.5 WRONG 1.3%, MINOR 9.3%. Target remains WRONG <=2%, MINOR <=3%.

- Code and CATV47_NOTES.md remain uncommitted on experiment/statement-trial. No private files, uploads or hosted inference. v4.6 artifacts are read-only inputs.
