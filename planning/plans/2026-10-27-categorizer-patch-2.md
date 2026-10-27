# Categorizer patch 2: normalize, lookup, model, abstain

- Status: failed
- Written: 2026-10-27 by Codex implementation agent
- Executor: Codex on Humza-Desktop
- Related: [catpatch1](2026-10-27-categorizer-patch.md); `F:/projects/finance-models-data/synthetic/v3.1-catpatch1/reports/verification/verification.md`

## 1. Problem

Catpatch1 verified trained-brand accuracy .988, unused lexicon-brand .10,
outside-lexicon .46, cued probe .49, zero abstention and mojibake.

## 2. First principles

Normalize first, public merchant lookup second, character model third, abstain
last. Opaque unseen names contain no reliable category evidence. Synthetic
accuracy does not establish real statement performance. F1/F2 use a previously
seen probe and cannot be claimed as independent untouched evidence.

## 3. Decisions

Use NSI CA/US/global brands and explicit tag mapping; exclude ambiguous mappings.
Seed 20261027 samples 20% by normalized brand, before training; split that holdout
in half by brand for validation and F3. Neither half enters lookup or training.
Use separate supplemental validation/F3 rendered brand rows if the frozen source
merchant slots cannot cover every held-out brand. Frozen source labels/context
and nonmerchant bytes remain unchanged. Train normalized text with the existing
character TF-IDF/logistic family. Threshold is selected only on validation with
opaque rejection and covered precision constraints. Do not optimize on F1-F4.
Rejected: training on external data; private statement access; model-only brand
memorization as the whole pipeline; tuning on the previously seen probe.

## 4. Scope and constraints

Public sources and fictional categorizer exports only. New root:
`F:/projects/finance-models-data/synthetic/v3.1-catpatch2/`.
Code stays uncommitted in `experiments/statement-trial`; preserve unrelated edits.
No PDF/OCR/world regeneration. Never read private roots or Statements. Local WSL
Python `/home/humza/tickmark-train/.venv/bin/python` is authorized; at most two
heavy processes. Publish plan/index only via temporary main worktree.

## 5. Expected outcomes (pre-registered, do not edit after start)

"Pipeline" means normalize + lookup + model + abstain. Report every number,
including the ones without a target.

- F1: the frozen catpatch1 probe (v3.1-catpatch1-probe/probe.jsonl, unchanged), 300 brand rows. Pipeline coverage ≥.85 and precision on covered rows ≥.92. Also report lookup hits and misses separately.
- F2: the same probe's 100 cued rows. Accuracy ≥.75 (abstentions count as wrong); precision on covered rows ≥.85.
- F3: unseen-brand generalization. Before any training, hold out 20% of the sourced brand list, sampled by brand with a fixed seed. These brands are removed from the lookup AND from training. Render held-out brands with the new formats. Model-only accuracy ≥.60, or precision ≥.90 at coverage ≥.50.
- F4: the external set (DoDataThings/us-bank-transaction-categories, Hugging Face).
  - Map its categories to our taxonomy with a written table. Use only categories that map unambiguously and report what was excluded.
  - Do NOT train on it or tune on it. It is test only.
  - Target: precision ≥.85 at coverage ≥.60. Also report macro-F1.
- F5: synthetic test.
  - Unseen-opaque merchants: abstention ≥.60.
  - Overall precision on covered rows ≥.96.
  - Non-merchant accuracy ≥.97.
  - The abstention threshold must be chosen on a VAL split that contains unseen-opaque and held-out-brand rows. Never choose it on test, the probe or F4.
- F6: integrity.
  - Label invariance against v3.1-full: 0 diffs. Non-merchant rows must be byte-identical.
  - Train/test merchant leakage: 0.
  - F3 held-out brands absent from both train and the lookup.
  - Mojibake patterns (Ã, Â, �, ?-in-word) in final train/val/test rows: 0.
  - Shuffle-control accuracy ≤.50.

## 6. Procedure

1. Commit and push this registration before sourcing/building.
2. Fetch bounded public NSI and external source snapshots; hash URLs, versions,
   licenses and raw files in sources.json. Write tag/category mapping tables.
3. Freeze brands/holdouts. Implement deterministic repair, normalization and
   conservative ambiguity-aware lookup; no evaluation contents used for tuning.
4. Patch only categorizer descriptor fields/additive metadata from frozen inputs;
   preserve immutable fields and nonmerchant raw lines. Render processor,
   truncation, location and EN/FR cue variants. Audit invariance/encoding/leakage.
5. Train normalized text; run merchant descriptor shuffle control. Choose one
   threshold on validation, including unseen opaque and validation heldout brands.
6. Freeze code/model/threshold before running one evaluator for F1-F6; record
   hashes, bucket metrics, and 20 error rows per failing bucket.
7. At most one fix round based exclusively on validation diagnostics. If targets
   still fail, stop honestly. No F1-F4 error-driven tuning.
8. Fill sections 9-11, notes and index; commit/push results only to main.

## 7. Acceptance gates

F1-F6 are hard targets as stated. Integrity defects block training/evaluation
until corrected within the single allowed validation-only fix round. Final target
misses are failures, not permission to move targets or tune on test. Record all
unrun metrics and limits explicitly. No new unit tests or full project validation.

## 8. Deliverables

Uncommitted normalize.py, lookup.py, patch/build/train helpers, catpatch2_eval.py,
and CATPATCH2_NOTES.md. Data root holds source provenance/mappings, frozen brand
splits, exports, model/control, reports/eval.json and eval.md plus error samples.
This plan/index only are committed on main, registration and results separately.

---

## 9. Results (filled after execution)

**FAILED: F1 FAIL, F2 FAIL, F3 FAIL, F4 FAIL, F5 PASS, F6 PASS.** No final error-driven tuning followed.

Root: `F:/projects/finance-models-data/synthetic/v3.1-catpatch2/`. Frozen source split counts: {'train': 1413868, 'val': 190863, 'test': 191525, 'ood_test': 2363}. All 1,798,619 rows were read back against v3.1-full; 334,122 nonmerchant rows are byte-identical.

Threshold **0.905**, selected only on 194,739 validation rows including separate validation heldout brands and unseen-opaque rows. Validation: precision 0.961118; coverage 0.464350; accuracy 0.446295; opaque abstention 0.945400. Supplemental F3 rows: 3,888 rendered views of 324 heldout brand groups; views are correlated within brand.

Training: 300,000/1,413,868 fixed-seed reservoir rows; 2,480/2,588 lookup brands exposed to model training, leaving 108 lookup-only brands. Reported training phase 58.728s; control 64.491s; calibration 11.402s; final evaluation including integrity audit 137.602s. Headline peak RSS 1,577,172,992 bytes (OS process measurement). Versions: `{"joblib": "1.6.0", "numpy": "2.5.4", "python": "3.12.14", "scipy": "1.18.1", "sklearn": "1.9.1"}`. Warnings: `["'n_jobs' has no effect since 1.8 and will be removed in 1.10. You provided 'n_jobs=1', please leave it unspecified."]`; no convergence warning.

F1/F2 are the **previously seen probe**, not independent untouched evidence. Probe unchanged: `14a95c814bea3899ab040da1cefd48174eb7e822f22374b0234718511c396760`. No private originals, private directories, PDFs, OCR, unit tests or full project validation were used/run. These are categorizer-only synthetic exports and do not match the PDFs.

Sources:

- NSI `c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d`, BSD-3-Clause: 3559 eligible mapped records; 3,235 unambiguous connected brand groups, 2,588 train/lookup, 323 validation, 324 F3 test (647 heldout = ceil 20%). Raw tags, Wikidata IDs and locationSet retained. Unmapped/ambiguous drops are counted in brands.json.
- DoDataThings `52c743e136de9fe7749183541c8e1260786c6df7`, MIT per dataset card: 16000 rows; 10000 retained, 6000 excluded. External synthetic test only; never training or threshold tuning.
- Mapping table: `mapping.md`; category counts/exclusions and all per-bucket metrics: `reports/eval.json`. No optional Wikidata queries. External context is absent; fixed negative/10_50/credit_card defaults were used.

| Artifact under data root | SHA-256 |
|---|---|
| `reports/eval.json` | `5067dc7aea35cf05ffb08962983ce3b15c1aa1f6f1ab28b2ac36d79c262da56b` |
| `reports/eval.md` | `28f07d1d11cb4cc67ca62b3d88c3282bc9a15bba3c5757591a69de396eb267a8` |
| `reports/errors.json` | `fcdb86c60ffa1b8bc40153135f8871ed3914653917edf4e9eef9073c86a16e29` |
| `reports/validation.json` | `4a827196634d87cd150973d99f78119e3310413609c34eede555e4890269af05` |
| `reports/frozen_evaluation.json` | `2fafc7361622a36a3cff151c923be848b2e5e1ba8012395b917a3205343efda2` |
| `reports/pretrain_integrity.json` | `f3bd80699c9078230892e99acc19252a37d4ab83e8ee854e74f13e6eaeaa04c2` |
| `reports/correction.json` | `747a5c9973d66a25023d264ff2494ce691f793252e4843f3024a39def8897cca` |
| `sources.json` | `c8dd29ec26c431bf2fe4ac49e0f15d39d06688d8199e0afee9c86a1a0685fa15` |
| `brands.json` | `4c00785c1e129eb0a0f5c2ded9816a60e00fba37294c99cb8b20417b91bab7c5` |
| `mapping.json` | `1bc41047f6cb933613b0d82331fba1e29654f1354db69066a620337161277eb8` |
| `manifest.json` | `3ddc802b6a7d2907fab3ffa1bd2b71e06764184e131710e146b24bb3a75e279d` |
| `models/categorizer-v2.joblib` | `8be0714a4331ba0afaddbd085803fc7619dd2c11b1bd24dc16d481000355e373` |
| `models/shuffle.joblib` | `c066963f09e596fa1d09158654fdc69a5b08b8adec4ccf53ade3196d92c646f7` |

## 10. Expected vs actual

| Target | Expected | Actual | Verdict |
|---|---|---|---|
| F1 | coverage ≥.85 and precision ≥.92 | precision 0.894737; coverage 0.443333; accuracy 0.396667; 103 lookup hits (precision 1.000000; coverage 1.000000; accuracy 1.000000), 197 misses (precision 0.533333; coverage 0.152284; accuracy 0.081218) | FAIL |
| F2 | accuracy ≥.75 and covered precision ≥.85 | precision 0.866667; coverage 0.150000; accuracy 0.130000; raw accuracy 0.470000 | FAIL |
| F3 | model-only raw accuracy ≥.60 OR covered precision ≥.90 at coverage ≥.50 | model-only raw accuracy 0.551440; precision 0.885714; coverage 0.234053; accuracy 0.207305; macro-F1 0.258922 | FAIL |
| F4 | precision ≥.85 at coverage ≥.60; report macro-F1 | precision 0.706045; coverage 0.216700; accuracy 0.153000; macro-F1 0.240472; raw macro-F1 0.205745 | FAIL |
| F5 | opaque abstention ≥.60; covered precision ≥.96; nonmerchant accuracy ≥.97; validation-only threshold | opaque abstention 0.995221; overall covered precision 0.973025, coverage 0.474794; nonmerchant accuracy 0.988235 (raw 0.995236) | PASS |
| F6 | all integrity differences/leaks/pattern matches 0; shuffle accuracy ≤.50 | label/feature diffs 0; nonmerchant byte diffs 0; identity/name/normalized descriptor overlaps 0/0/0; heldout IDs in train/lookup 0/0; heldout alias keys in train/lookup 0/0; mojibake {'train': 0, 'val': 0, 'test': 0, 'ood_test': 0}; shuffle accuracy 0.462458 | PASS |

Miss interpretation (aggregate evidence only; final error rows were saved, not inspected for tuning):

- F1 misses its registered coverage and/or precision gate. Lookup covered 103/300 brand rows; the remaining 197 rows rely on a thresholded model or forced ambiguity abstention. The catalog intentionally excludes heldout/ambiguous brands and lacks some taxonomy categories; lookup membership is broader than actual model exposure.
- F2 raw accuracy is 0.470000, versus answered-correct accuracy 0.130000 and coverage 0.150000. This distinguishes model errors from the additional loss through abstention; the required .75 answered-correct accuracy is not established.
- F3 does not meet either alternative: 0.551440 raw accuracy, or 0.885714 precision at 0.234053 coverage. Character features and public name cues do not establish the required unseen-brand generalization.
- F4 remains below its precision/coverage gate: precision 0.706045; coverage 0.216700; accuracy 0.153000. This external synthetic format/taxonomy transfer result cannot be replaced by the easier synthetic validation result, nor treated as real bank performance.

## 11. Deviations and follow-ups

- **One correction round consumed**, before training and based only on train/validation diagnostics. Literal Â matches were valid French circumflexes, not malformed UTF-8; merchant descriptors preserve the accent as lowercase â. Corrected 5,688 train, 947 validation, 854 test and 7 OOD rows. Validation demonstrated that Brown’s Chicken → Browns and Budget Brake → Budget truncations collided with different heldout brands. Reserving all frozen heldout alias keys repaired 19 train truncations. The independent post-correction readback passed. No F1-F4 inference/errors were used in the correction.
- Source acquisition initially failed on NSI trailing commas; incomplete authoring builds were restarted before model work. Empty normalized aliases were excluded; static source review dropped ambiguous mobile-phone shops and completed public format branches. Original incomplete/failure evidence is retained in logs and build_audit_before_correction.json.
- Bounded 300,000-row reservoir instead of fitting all 1,413,868 rows; same reservoir and model settings for headline/control. No model parameter search. Character TF-IDF/logistic family unchanged.
- Brands sampled per row for broader exposure, with public-brand merchant IDs; original world merchant slots retained separately. Generated merchant identities are split-disjoint, while frozen source context and flags remain unchanged. Source descriptor_seen_in_train flags are not recomputed and are not model inputs. NSI-empty categories use cue identities.
- Separate uniform rendered brand validation/F3 files supplement, rather than alter, the frozen task row counts. Some truncation collisions use the full own merchant name; prevented initial collisions are counted in the initial build audit.
- Mapping is a single implementation-agent semantic review, not independent human gold annotation. Ambiguous multi-category brand aliases force abstention. Dataset-card MIT declaration retained; data and experiment code were not published.
- The single correction budget is exhausted. Stop after these final results; no further tuning on final errors. Any follow-up needs a new preregistration and a fresh untouched probe. Static normalizer review also leaves short numeric-brand/reference-word handling as a candidate for a new, validation-only study; this run makes no claim of exhaustive descriptor normalization.
- Only this plan and README index are committed/pushed to main. Experiment code, notes, datasets, models and reports stay local/uncommitted.
