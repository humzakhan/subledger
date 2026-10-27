# Categorizer patch 2: normalize, lookup, model, abstain

- Status: ready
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

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending. F1/F2 caveat: previously seen probe; never an untouched holdout claim.
