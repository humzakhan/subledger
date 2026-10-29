# What failed

Append bullets at the end. Format: result with numbers (source), then the lesson.

- **v3.1 categorizer score.** Test macro-F1 0.604507 vs 0.977920 (v3-full). Cause: every merchant renamed per split, so test merchant-name overlap with train was 0% (v3-full 93.66%). Source: `DATA/synthetic/v3.1-full/reports/full_report.md`. Lesson: a headline metric is meaningless without the seen/unseen breakdown; a high v3-full score came from name overlap, not generalization.
- **Synthetic scores overstated real performance.** Pilot categorizer 98.48% overall but 76.17% on held-out merchants (449 examples); v3-full 0.977920 vs held-out merchants 0.431014 macro-F1. Source: `ET/PILOT_REVIEW.md`, `full_report.md`. Lesson: never quote an overall synthetic categorizer metric as product accuracy; only the user's reviewed real holdout can establish that, and it has not been scored.
- **Catpatch1.** 9 of 12 targets passed; E6 opaque abstention 0.000 (needed at least 0.70), E7 macro-F1 0.985587 (above 0.85-0.95 band), E10 probe 0.604167 (needed at least 0.90). Unseen lexicon brands 6/62 = 0.0968, outside lexicon 72/156 = 0.4615, cued 49/100. Round 1 also stopped on a name collision. Source: `planning/plans/2026-10-27-categorizer-patch.md`. Lesson: more brand names in training does not teach the model unseen brands; reserve canonical brand names before assigning fictional stems.
- **Catpatch2.** F1-F4 failed: probe coverage 0.4433 at precision 0.8947 (needed 0.85 coverage); unseen-brand coverage 0.2341; external precision 0.7060 at coverage 0.2167. Source: `...-patch-2.md`. Lesson: abstaining until precision is high kills coverage when the fallback has no knowledge.
- **Catpatch3.** Unseen-brand raw accuracy 0.4810, down from 0.5514; synthetic opaque raw 0.2262 to 0.1563; cued 0.9250 to 0.8730; F7 needed at least +10 pp and only the external set (+10.49 pp) met it. Source: `...-patch-3.md`. Lesson: small frozen multilingual embeddings hold no brand knowledge; validation gains (0.7749 raw) did not transfer to heldout brands.
- **Zero-shot LLM fallback targets.** Held-out brands 0.5383 (target 0.75), lookup misses 0.6710 (0.75), full external 0.7121 (0.80), probe 0.7767 (0.85). One prompt only; a different prompt could differ. Source: `...-llm-fallback.md`. Lesson: untrained 4B is not enough alone; keep the fine-tuned 9B as the preferred candidate, still unproven.
- **Gaming a realism metric.** Descriptor-shape JS 0.07 reached with gibberish in 42% of rows. Source: Claude memory `children-game-metrics`. Lesson: add plausibility gates and eyeball raw rows after every "pass".
- **EasyOCR.** CER 44.8%, amount exact 7.9% at first. Source: `ET/V31_RESUME.md`. Lesson: swap engine rather than tune; RapidOCR reached CER 9.4367% (still above the 5% target; fax 13.3548%).
- **Early matcher smoke.** F1 0.25-0.29 because 12 payments had identical observable inputs but contradictory labels. Source: `ET/SMOKE.md`, `ET/MATCHER.md`. Lesson: reject conflicting-label pairs at build time.
- **First places build lost Canada.** `operating_status='open'` kept 28,438 of 1,638,013 Canadian rows. Source: plan section 12. Lesson: missing status is not closed; do not gate on an optional field.
- **Places first run on slow storage.** Full-F: validation was interrupted for slow lookup (128 VAL descriptors: 57.7 ms mean on direct F: vs 3.69 ms on a native WSL replica). Source: plan section 9. Lesson: p95 12.322 ms was measured on a 20.967 GiB WSL replica, not direct F:; budget disk for a second copy (47.450 GiB combined after the Canada fix).
- **Foursquare direct download.** Latest FSQ OS Places is gated (account, form, token); T1 fails. Source: plan sections 9 and 12. Lesson: Overture carries Foursquare-derived records; do not bypass the gate.
- **Gate 4 realism (aggregate).** v3.1 overall FAIL on 18 aggregate criteria; v3-full gate4b calibrated AUC about 0.96 (only 4 real accounts, 2 banks, so a relative diagnostic). Source: `full_report.md`, `ET/V31_RESUME.md`. Lesson: treat as relative before/after only.
- **Known v3.1 data gaps accepted.** OCR CER 9.4367% (target 5%); one OOD household rejected (h00496); raw world_verify FAIL with 1,262 findings; 4 households under 12 matcher links. Source: `full_report.md`. Lesson: the stop-rule accepted these; any LLM result must be read with them in mind.
- **Categorizer v4 passed every gate but failed human row review.** All Q1–Q8 passed, yet sampled rows showed uniform-by-category sampling, unpayable POIs (rivers, parks), random processor prefixes, source category noise and generic bookkeeping flags. Source: timeline entry 2026-10-27 "v4 human row review". Lesson: always eyeball raw rows after gates pass, and weight synthetic mixes by real spending distributions.

- **2026-10-27 v4.1 realism.** 1,661,413 rows; 8,000 government payments; self-review 27/240 unrealistic; max store/terminal share 0.012038% versus v4 8.380707%. Gates: Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6 FAIL. Source: [v4.1 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-1.md), local quality.json. Lesson: explicit source/payability contracts and actual row review are needed alongside integrity; spending proxies and synthetic scores remain assumptions, not real-statement evidence.

- **2026-10-27 v4.2 precision-first labels.** Frozen v4.1 candidates reduced to 29,090 physical parents under brand/keyword/high-confidence evidence with contradiction vetoes. 147/150 accepted-source leaves reach 200 train events; thin leaves and unchanged frequency-target shortfalls are disclosed. Self-review is informational (13/240); the independent 300-row R6b verdict remains pending. Automatic checks and repeated synthetic events cannot establish precision. See [v4.2 results](../planning/plans/2026-10-27-categorizer-dataset-v4-2.md).

- **2026-10-28 v4.3 source capacity and merchant semantics.** Source-only identity/frequency preflight caught conflicting Rogers retail/biller labels and utility dilution before rendering. Whole-identity labels, source/coverage-floor-aware repeat compression, sourced transport and exact subscription scenarios give measured automatic gates; former empty leaves now have `{"arts_and_crafts_space": 1007, "planetarium": 1394, "stadium_arena": 1438}` train rows. Independent R6b is still pending; repeated synthetic rows and automated checks do not prove label precision. See [v4.3 results](../planning/plans/2026-10-28-categorizer-dataset-v4-3.md).

  Prior Q6 content informed universal source fixes, invalidating untouched-final-holdout status for all five evaluation slices. Final comparisons are development diagnostics; independent R6b precision remains pending.


### 2026-10-28: v4.3 remaining precision flaws
- Keyword/brand acceptance must share corporate/distribution vetoes and operating-region guards. Country/subdivision GeoJSON exclusions matter for localized banners. Complete names preserve category evidence that truncation can remove.
- Concentrated chain holdouts need whole-component selection and per-chain caps; 65 planned chains replace 17 prior chains. Fare products must distinguish rides, passes and stored-value credits; fare-free operators generate no paid ride.
- V4.4 measured results and remaining independent precision gate: [plan](../planning/plans/2026-10-28-categorizer-dataset-v4-4.md). All slices are content-informed development diagnostics.


## 2026-10-28: v4.5 registration

V4.4 hand-written rules whack-a-mole regressed independent precision from v4.3 4/300 WRONG and 15 MINOR to 13/300 WRONG and 19 MINOR. New explicit_l3_contract and confirming_keyword paths accepted listing artifacts, sibling errors and nonconsumer payees. Superseded by v4.5; local per-identity LLM audit is a hypothesis, not a measured fix. See [v4.5 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-5.md).


## 2026-10-28: v4.5 measured results

Rules whack-a-mole -> local per-identity audit remains a precision hypothesis until parent R6b review. V4.4 independently failed (13/300 WRONG, 19 MINOR). V4.5 has 28,491 schema-valid audited identities, but independent WRONG/MINOR rates are missing: FAIL. See [v4.5 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-5.md).

- **2026-10-28 — v3.2 full dataset measured results:** Resolution alone left the tiny/wrapped Tangerine layout unreadable. Independent univariate calibration targets could be jointly infeasible; installment metadata initially used the wrong contract; an empty declared account exposed a carry-forward audit defect; and a rare transfer phrase still ended in dangling TO. Those stopped candidates were retained, corrected and rebuilt. Legacy matcher per-case caps also under-emitted genuine links. No threshold was relaxed. See [plan](../planning/plans/2026-10-28-llm-dataset-v3-2.md); checker/geometry/installment changes and 30 examples await independent parent review.
