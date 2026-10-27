# Categorizer patch 3: public alias coverage and local semantic fallback

- Status: failed
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [catpatch2](2026-10-27-categorizer-patch-2.md)

## 1. Problem

Catpatch2 lookup achieved 103/103 correct hits on the brand probe but raw model
accuracy was about .35 on misses, .47 on cued rows and .551440 on F3. Its .905
threshold lost coverage. Character n-grams cannot supply unseen-brand knowledge.

## 2. First principles

Use public entity names for exact knowledge and frozen multilingual embeddings
for semantic descriptors. Amount/account context remains explicit. Unseen opaque
names remain underdetermined. Pretrained-model corpus overlap is unknown; F3 is
a downstream training/lookup holdout, not a guaranteed pretraining holdout.

## 3. Decisions

Preserve catpatch2 rows and frozen splits byte-for-byte in a new root. Expand NSI
matchNames, alternate names, brand/operator Wikidata names and EN/FR aliases.
Use bounded polite SPARQL batches and provenance snapshots; accept new public
entities only with an unambiguous reviewed class/industry mapping in the allowed
CA/US/global sectors. Block all existing validation/F3 identities, QIDs and aliases
transitively; never infer labels from final evaluation descriptors.
Use intfloat/multilingual-e5-small if its downloaded model artifact is permissively
licensed and <=500MB. Freeze the encoder and fit logistic regression on normalized
descriptor embeddings plus existing sign/bucket/account features. Deduplicate
encoder inputs and aggregate identical feature/label records with sample weights.
Use all feasible train rows; cap unique records if memory requires it and report.
Keep the char model available; optional ensemble weights selected only on VAL.
Threshold selection maximizes VAL coverage subject to precision >=.92, including
heldout-brand and unseen-opaque rows. Lookup predictions may be accepted separately.

## 4. Scope and constraints

Public downloads and local WSL training/evaluation are explicitly authorized on
Humza-Desktop; OVH execution restriction does not apply. At most two heavy processes.
Never access private/** or Documents/Statements. No PDF/OCR/world rebuild, no unit
tests, no training/tuning on probe, F3 test brands or DoDataThings. The probe has
now been viewed twice. F4 catpatch2 errors were dumped in eval.md: DO NOT read that
file or errors.json; only aggregate JSON metrics count. One validation-only fix
round maximum, then stop honestly. No post-final tuning. Code stays uncommitted.
New root: F:/projects/finance-models-data/synthetic/v3.1-catpatch3/.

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

- F7: each tier must improve on catpatch2. Pre-abstention accuracy on lookup-miss probe rows, F3 and F4 must each rise by ≥10pp.

For F7 report both the fixed catpatch2-miss cohort (paired comparison) and the
new lookup-miss cohort; require the >=10pp gain on both. Report cued/nonmerchant/
opaque raw metrics too. Catpatch2 baselines come from aggregate eval.json only.

## 6. Procedure

1. Commit/push registration on main through a temporary worktree before execution.
2. Copy frozen row/split/mapping files with hashes; inventory packages. Fetch model
   and public metadata, record license/revision/SHA, retain raw responses/errors.
3. Expand aliases and freeze heldout QID/alias closure and conservative mapping.
   Audit no heldout identities/aliases enter lookup or downstream train.
4. Cache normalized descriptor embeddings locally, train weighted logistic model
   with frozen context features, and a merchant-descriptor shuffle control.
5. Calibrate on VAL only. At most one fix round based solely on VAL diagnostics.
   Freeze final code/model/data/threshold hashes before final inference.
6. Score F1-F7 once, aggregate reports only. Measure local CPU inference ms/row,
   model bytes, training resources, integrity and shuffle control. No error tuning.
7. Fill sections 9-11, CATPATCH3_NOTES.md and README index; commit/push plan/index
   only, retaining code/model/reports locally and uncommitted.

## 7. Acceptance gates

F1-F7 remain the registered hard targets. Any missed gate is a failure. Integrity
failure blocks headline scoring. No threshold changes on test/probe/F4; no moving
targets. Report skipped operations and failed downloads explicitly.

## 8. Deliverables

This plan/index on main in registration and results commits; local CATPATCH3_NOTES.md,
patch3 source/build/train/eval helpers, new root with provenance, immutable rows,
lookup, exclusion closure, embedding snapshot, fitted/control models, validation
and aggregate final reports, hashes, dependency versions and CPU cost.

---

## 9. Results (filled after execution)

**FAIL: F1 FAIL, F2 FAIL, F3 FAIL, F4 FAIL, F5 FAIL, F6 PASS, F7 FAIL.**

Local root: `F:/projects/finance-models-data/synthetic/v3.1-catpatch3/`.
Registration commit `be83b49ce1e4fd16add5717e6410b742ffe94bfe` was pushed before source/model execution.
The probe has been viewed twice; it is not untouched evidence. No F4 error rows
or catpatch2 eval.md/errors.json were read. No private roots were accessed.

Lookup: 2588 -> 3551 brands,
8078 alias keys, 19 conflicting keys blocked;
994 new Wikidata entities; 1010 NSI matchNames inputs.
31 existing training brand groups were removed
through shared holdout aliases/operator QIDs. Frozen closure: 679
QIDs and 1679 alias keys. All 81
final SPARQL batches succeeded; polite single-stream requests, User-Agent, bounded
responses and 1.1s minimum delay. Wikidata structured data CC0-1.0; NSI BSD-3-Clause.
Class queries use direct P31/P452 and CA/US country/headquarters; broader NSI records
also include global locationSet. The broad retail-chain class was rejected as
ambiguous. Per-class 250-result caps and missing labels limit lookup coverage.

Probe lookup: 113/300 hits
(0.376667), raw accuracy 1.000000; covered precision 1.000000; coverage 1.000000; answered-correct accuracy 1.000000; macro-F1 1.000000.
New lookup misses: raw accuracy 0.374332; covered precision 0.431579; coverage 0.508021; answered-correct accuracy 0.219251; macro-F1 0.335449.
Fixed catpatch2-miss cohort: raw accuracy 0.426396; covered precision 0.527778; coverage 0.548223; answered-correct accuracy 0.289340; macro-F1 0.408109.

Encoder: `intfloat/multilingual-e5-small`, revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, MIT.
Weights 470,641,600 bytes; complete local snapshot
493,292,184 bytes (<500,000,000). Offline AutoModel and
AutoTokenizer with local_files_only, no remote code. Masked mean/L2 pooling,
`query: ` prefix and max length 64; normalized descriptor embedding scaled by 10
plus existing sign/bucket/account features. No encoder fine-tuning. Pretraining
corpus overlap is unknown; F3 excludes downstream fitting/lookup only.

All 1,413,868 copied train rows were considered; deduplication yielded
151,485 weighted records and 64,826
descriptor embeddings. Effective training used 1,400,950 weighted rows
(150,466 records), excluding 12,918 rows
connected to the extended holdout. These excluded rows remain inert in the copied
exports for source invariance, and do not contribute to model fitting. Selection
indices/input/exclusion hashes are saved and bound into the fitted bundle.
Shuffle control used the same full effective population with exact row-level
merchant descriptor permutation, original context/labels and the same logistic settings.

Validation-only threshold **0.570457399**, selected over exact confidence
order statistics to maximize coverage at precision >=.92; no test opaque/precision
constraint added. Validation raw accuracy 0.774930; covered precision 0.920042; coverage 0.711065; answered-correct accuracy 0.654209; macro-F1 0.662205. No char ensemble.
One permitted validation-only fix round: see deviations below.

Warm CPU (8 threads): encoder batch32 1.750
ms/row; encoder single row 10.192 ms;
head/context/lookup 0.053 ms/row;
batch pipeline 1.803 ms/row; estimated single-row
pipeline 10.245 ms/row. Cache bypassed,
512 public VAL rows, 32 single-row timings; warm measurements omit model load.
Logistic artifact 30,384 bytes. Encoder preprocessing used
local CUDA, while downstream logistic fitting and the reported cost use CPU.
Preparation 49.597s; train 24.775s;
control 169.250s; final scoring/hash checks/cost 50.310s.
Peak RSS bytes: train 2,420,903,936; control 8,207,396,864;
evaluation 3,174,989,824. Training warnings: [].
Control warnings: []. Versions: `{"torch": "2.11.0+cu128", "transformers": "5.20.2", "numpy": "2.5.4", "scikit-learn": "1.9.1", "scipy": "1.18.1", "joblib": "1.6.0", "huggingface_hub": "2.3.0"}`.
No packages were installed/changed; before/after inventories are in reports/dependencies.json.

All 1,798,619 frozen rows audited against v3.1-full;
334,122 nonmerchant rows are byte-identical. Raw exported train
aliases overlapping the extended holdout: 13;
effective fitted selection overlap is zero as required. No unit tests, PDF/OCR,
world rebuild or full project validation. These are measured local categorizer
experiments, not evidence of performance on private/real bank statements.

| Local artifact | SHA-256 |
|---|---|
| `reports/eval.json` | `759abca6dd589952239a530ee2fb6596e9ce78e12fef2649783abf5db7d7bde0` |
| `reports/validation.json` | `883c8e4da50fc12e7ae2b8c1177437a11a63ae844a0185ef6d8369fd6bfc1000` |
| `reports/frozen_evaluation.json` | `164daceef4c76ae727a53fee79037e6f102c9c49b4393da2f400e6d122604b94` |
| `reports/input_copies.json` | `24a370dff091819bdce9f78318577c10990c56529f75b2e11b0f1f8a0773fe1f` |
| `reports/registration_check.json` | `4b865807f483107aafa0969d586ce793079dfb412a2e60c0c66ea1698fd58a33` |
| `reports/train_categorizer-v3.json` | `118e9d252f4029157e3a8215b342cb97edc6e7347dc6cdaa821d5e4745c084b9` |
| `reports/train_shuffle.json` | `9b5f35bfd5db4a197ef6ea6243e2f4c055d2e38b8a9c6899f6531e9b39178d6e` |
| `lookup_brands.json` | `ce447d66a50ccb8fa72b918da70397b2e33f6758bde60661d45dd6059d1828cd` |
| `brands.json` | `89b55deca3250e5d8ef21c57bb064e319a7783e87bf309ce4a6a1b8e2f13f6a4` |
| `holdout_exclusions.json` | `65b313b00141051ba4b776607377e451cb616c9eedd12b2629e6e065a06bd318` |
| `sources.json` | `c51438ba71f60ba986fe691e95dd603010229f6c7f171d9b0c7db756de18f16d` |
| `manifest.json` | `377c9386e2992a09ac926f2f29047fd08b305dc80ffc6ef5831192416b347ab0` |
| `models/categorizer-v3.joblib` | `1a7fc19e392aa93085a33fcb52b9ef58a85593f78ab1d432f9e4398e6b58b475` |
| `models/shuffle.joblib` | `011a7a57b80d4076151c9fa5db5f2b73234b9605ead407890fd458e8739b8fe0` |
| `models/multilingual-e5-small/model.safetensors` | `1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477` |
| `cache/training-selection.json` | `828341fed429473c1c5b8195099d05a79458cffa1727f6b29466b78266e8aef8` |

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| F1 | coverage >=.85; covered precision >=.92 | raw accuracy 0.610000; covered precision 0.740385; coverage 0.693333; answered-correct accuracy 0.513333; macro-F1 0.524750 | FAIL |
| F2 | accuracy >=.75; covered precision >=.85 | raw accuracy 0.540000; covered precision 0.666667; coverage 0.600000; answered-correct accuracy 0.400000; macro-F1 0.406912 | FAIL |
| F3 | raw accuracy >=.60 OR precision >=.90 at coverage >=.50 | raw accuracy 0.480967; covered precision 0.643158; coverage 0.488683; answered-correct accuracy 0.314300; macro-F1 0.310038 | FAIL |
| F4 | precision >=.85 at coverage >=.60; macro-F1 reported | raw accuracy 0.402800; covered precision 0.606623; coverage 0.453000; answered-correct accuracy 0.274800; macro-F1 0.374026 | FAIL |
| F5 | opaque abstention >=.60; covered precision >=.96; nonmerchant accuracy >=.97 | raw accuracy 0.775303; covered precision 0.928187; coverage 0.733241; answered-correct accuracy 0.680585; macro-F1 0.735256; opaque abstention 0.764160; nonmerchant raw accuracy 0.984750; covered precision 0.993007; coverage 0.973848; answered-correct accuracy 0.967039; macro-F1 0.758476 | FAIL |
| F6 | zero integrity diffs/leaks/mojibake; shuffle raw accuracy <=.50 | label/feature diffs 0; nonmerchant byte diffs 0; effective train brand/alias overlap 0/0; lookup QID/alias overlap 0/0; train/test merchant ID/name/descriptor overlap 0/0/0; mojibake {'train': 0, 'val': 0, 'test': 0, 'ood_test': 0}; shuffle raw accuracy 0.452929 | PASS |
| F7 | each tier improves; miss/F3/F4 raw gains >=10pp | {"comparisons": {"fixed_lookup_miss": {"before": 0.350253807106599, "after": 0.4263959390862944, "gain_pp": 7.614213197969544, "pass": false}, "new_lookup_miss": {"before": 0.350253807106599, "after": 0.37433155080213903, "gain_pp": 2.4077743695540055, "pass": false}, "F3": {"before": 0.551440329218107, "after": 0.4809670781893004, "gain_pp": -7.047325102880664, "pass": false}, "F4": {"before": 0.2979, "after": 0.4028, "gain_pp": 10.489999999999998, "pass": true}}, "other_tiers": {"none": {"before": 0.9952364206016816, "after": 0.9847501518590748}, "brand": {"before": 0.6956631081267997, "after": 0.7597042513863216}, "cued": {"before": 0.9249967899332306, "after": 0.8730258089368259}, "opaque": {"before": 0.22617431441759436, "after": 0.15628563670920445}, "probe_cued": {"before": 0.47, "after": 0.54}}} | FAIL |


- F1: lookup is still perfect (113/113), but covers only 37.67% of brand rows.
  Among the 187 misses, only 41 of 95 answered predictions are correct. Expanded
  public metadata gives a small hit-rate gain, not enough to offset fallback errors.
- F2: pre-abstention accuracy is only .54, so threshold changes alone cannot reach
  .75 answered-correct accuracy. The .60 coverage further reduces accuracy to .40;
  covered precision .666667 also misses .85. Synthetic VAL cues (.889554 raw) did
  not establish transfer to the historically viewed probe's cue distribution.
- F3: raw .480967 is worse than catpatch2's .551440 and below .60; precision
  .643158 at .488683 coverage fails the alternative .90/.50 gate. This frozen small
  encoder plus the selected logistic head did not demonstrate unseen-brand knowledge.
  VAL's source-frequency brand rows and this uniform-by-heldout-brand supplemental
  set have different weighting; aggregate VAL gains did not transfer. This is a
  distribution-based inference, not an explanation derived from final error rows.
- F4: raw accuracy improved .297900 -> .402800, but covered precision .606623 and
  coverage .453000 still miss .85/.60. Macro-F1 .374026 is reported. Public brand
  lookup/semantic features did not solve external synthetic format/taxonomy transfer.
- F5: opaque abstention .764160 passes .60, but overall covered precision .928187
  misses .96 and nonmerchant answered-correct accuracy .967039 misses .97 (raw
  .984750). The required VAL selection constraint was .92, so it did not enforce
  the separate .96 synthetic-test target. No threshold was changed after scoring.
- F7: raw gains are +7.61pp on the fixed old-miss cohort, +2.41pp on new misses,
  -7.05pp on F3 and +10.49pp on F4; only F4 meets +10pp. Synthetic nonmerchant,
  cued and opaque raw accuracies also regress. The all-tier improvement claim fails.


## 11. Deviations and follow-ups

- Fix budget: `{"rounds_used": 1, "status": "complete", "basis": "only initial VAL diagnostics: confident opaque errors and low answered coverage; no probe/F3/F4 inference", "candidates": [{"name": "initial-categorizer-v3", "report": "initial-validation", "C": 4.0, "coverage": 0.5442720769850928, "precision": 0.920276249870272, "raw_accuracy": 0.7135910115590611, "threshold": 0.9801813960075378}, {"name": "candidate-C001", "report": "validation-candidate-C001", "C": 0.01, "coverage": 0.6504860351547456, "precision": 0.92, "raw_accuracy": 0.7375820970632487, "threshold": 0.8124406337738037}, {"name": "candidate-C0001", "report": "validation-candidate-C0001", "C": 0.001, "coverage": 0.7110645530684659, "precision": 0.9200415968571264, "raw_accuracy": 0.7749295210512532, "threshold": 0.570457398891449}], "selected": {"name": "candidate-C0001", "report": "validation-candidate-C0001", "C": 0.001, "coverage": 0.7110645530684659, "precision": 0.9200415968571264, "raw_accuracy": 0.7749295210512532, "threshold": 0.570457398891449}, "selection": "maximum VAL coverage subject to precision >=.92, ties lower C", "max_iter": 1000, "final_inputs_read": false, "wall_seconds": 123.43195378803648, "model_sha256": "1a7fc19e392aa93085a33fcb52b9ef58a85593f78ab1d432f9e4398e6b58b475"}`. No final test/probe/F4 diagnostics
  were used to modify the model, lookup or threshold; no post-final tuning.
- Initial broad subclass SPARQL acquisition was cancelled before metrics because
  of query cost; final source queries use bounded direct instance/industry classes.
  The final query manifest includes all successful responses and source hashes.
- The setup's verbatim checker initially flagged one missing blank line after the
  section heading. F1-F6 text was verified byte-identical after line-ending normalization;
  section 5 was never edited after registration. The discrepancy is formatting only.
- A pre-metric preparation authoring attempt hit null brand IDs during sorting;
  nulls were made explicit empty IDs and preparation was rerun before fitting.
- After scoring, the reporting-only handoff helper was corrected to read main's
  Git log from the primary checkout: WSL Git cannot interpret the temporary
  Windows worktree's absolute .git link. This changed only reporting code; model,
  lookup, evaluator, data and threshold stayed frozen. Its prior hash is retained
  in reports/frozen_evaluation.json and the new hash in reporting_deviation.json.
- The model and source licenses are recorded from their public metadata; mapping
  is one implementation agent's semantic review, not independently reviewed human gold.
- Known historical probe exposure and unknown pretrained corpus overlap prevent
  claims of an untouched benchmark. F4 remains external synthetic, test-only, with
  unchanged catpatch2 mapping and fixed missing-context defaults. No F4 errors read.
- F7 is reported conservatively on both original and new lookup-miss cohorts, and
  requires strict raw improvement in every other reported tier. No targets moved.
- Only plan/index are committed and pushed. New model/code/notes/reports stay local.
  Stop after the final report; any further experiment needs new preregistration.
