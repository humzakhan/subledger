# Categorizer patch 3: public alias coverage and local semantic fallback

- Status: ready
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

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.