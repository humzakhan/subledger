# Household answer memory, then the release-candidate training datasets

- Status: frozen r2 (Opus-high review fixes applied 2026-11-02; nothing run)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet subagents; Opus reviews
- Related: [v5 real-full plan](2026-11-02-v5-real-full-dataset.md), [per-client tiers](2026-11-02-per-client-tiers.md),
  [matcher proof](2026-11-02-matcher-proof.md), D-009..D-012 in `docs/decisions.md`

## 1. Problem

Part A. The household categorizer (merchant-key lookup + TF-IDF LR at 0.95) reaches dev precision 0.996 at coverage 0.58; the bar
is precision >= 0.95 at coverage >= 0.70 (GOAL.md). On public business clients, per-client answer memory filed 55-62% of rows
silently and cut questions 57%. It has not been measured on the household.

Part B. Training data for the categorizer and matcher is spread over v5 realfull, v7 full, v7 public ledgers and v5 synthetic
pairs, with no single frozen, hashed release a local training run can consume.

## 2. First principles

In the app every row that is not filed silently is confirmed by the user (review or ask), and that answer is remembered per
merchant key. So at time t the memory holds the confirmed labels of all earlier rows. A household repeats merchants, so memory
should lift coverage on later rows; it cannot help a merchant's first occurrence. Labels here are Claude-policy labels
(agreement 0.90-0.92), so memory precision measures label consistency per merchant, an upper bound on what a user would see.

A release is useful only if it is reproducible (hashes, versions), excludes the holdout, keeps private rows separate from public
and fictional rows (D-009), and records permission per source.

## 3. Decisions

- **A-D1 Simulation (statement-level, causal).** Input pinned: the labelled file with sha 46ffacc1 (`receipt.json`) for the
  equivalence check, and the current labelled file (morning answers applied) for the primary run, after recording its own
  memory-off baseline. Models reuse `experiments/v5/realfull_cat.py` (`Models`/`predict`, arm a, threshold 0.95) fit on train rows.
  Statements are ordered by closing date; rows of statement S see memory only from statements closed before S. Per row:
  (1) memory: `mk2` confirmed earlier -> most recent confirmed label (an earlier "Other" is not filed silently); (2) lookup/LR at 0.95;
  (3) else ask. Same-statement repeats of an asked merchant are reported as "grouped-ask" (one question), never silent.
  **Primary variant:** after each statement, silent rows write their filed label to memory and confirmed rows write gold.
  Secondary: only confirmed rows write. Train statements feed memory but are not scored; scored = dev rows.
- **A-D2 Metrics.** Dev coverage and precision, memory on vs off; the **incremental** memory set (silent with memory on, not silent
  with memory off) with count and precision, split into same-item repeats (label inherited by construction, uninformative) and
  different-item same-`mk2` repeats; a causal-lookup variant (lookup only from train statements closed before S); first-occurrence
  share; grouped-ask count. Bootstrap (1000) by statement and by `mk2` cluster; gates use the lower of the two bounds.
- **A-D3 Decision.** If A-G1 passes, the household categorizer = memory -> lookup -> LR >= 0.95 -> ask (same shape as D-011),
  stated as provisional on Claude-policy labels (label-noise upper bound about 5.7% from the 63/63 dev audit; morning check
  confirmed verbally). Nothing is tuned on dev.
- **B-D1 Release `rc1`.** Public/fictional part `F:/projects/finance-models-data/release/rc1/`, private part
  `F:/projects/finance-models-data/private/lab/release/rc1/`. Contents:
  - Categorizer (private): household work rows with id, statement_id, date, amount string, currency, account, account_type,
    direction, raw_description, `mk2`, label item id, gold, tier (incl. user-confirmed), needs_user, split; the `merchant_key_v2`
    code hash/version.
  - Categorizer (public/fictional): v7 full synthetic ledgers with ledger ids (ledger-aware features recomputable); public ledger
    rows A/F/F2/DC with original split, ledger id and the frozen label map sha 6314e252 (F2 and DC noted as spent tests); taxonomy.
  - Matcher (private): all real candidate pairs with kind, cross_split, split, label (gold sha 124f421c applied), plus both legs'
    rows (`pair-rows.jsonl` fields) and one_sided/refund records.
  - Matcher (fictional): v5 synthetic pairs (69,040) and v7 full pair groups, with leg rows.
  - Private-only: real-derived v7 fitting targets (hash in the public manifest).
- **B-D2 Permissions.** Every source gets a state: Delaware public domain; DC CC BY 4.0 (attribution text); Overture release
  2026-10-21.0 per-theme licence; Claude-written lexicon; v7 full = "fictional, informed by real aggregates (targets private)";
  household = private (D-009, local only). Any upload needs a separate decision.
- **B-D3 Format and determinism.** JSONL UTF-8, rows sorted by id, `sort_keys`, `\n` endings, no timestamps or absolute paths in
  hashed content; amounts as strings. `manifest.json` per part: input and output sha256, row counts per split/source, source commits,
  input-path allowlist, permission states. Datasheet (counts + schema) at `release/rc1/DATASHEET.md`, committed copy
  `docs/datasets/rc1.md`. Builder `experiments/release/build_rc1.py`; run twice, hashes identical. Sources are never modified.
- **B-D4 Holdout check.** The builder reads holdout statement ids from the named split-metadata file (ids only), asserts the list
  is non-empty and disjoint from work ids, asserts every real row's statement_id is in the work set, and checks both legs of every
  real pair/negative/one_sided record via a txn->statement map. Only allowlisted input paths are opened.
- Rejected: training models in this plan (next step); uploading anything (D-009).

## 4. Scope and constraints

In: A simulation script + metrics; rc1 builder, manifests, datasheet; close-out, STATUS/GOAL. Out: model training, LLM data,
holdout scoring. Privacy: only Claude reads rows; stdout and committed files are counts/schema only; nothing leaves the machine;
local desktop execution allowed. Budget ~1.5 hours.

## 5. Expected outcomes (pre-registered, do not edit after start)

r2 note: lowered before any run after the review showed the train lookup already covers 267/476 dev rows and 9/209 unseen rows.

| Metric | Expected |
| --- | --- |
| Dev coverage, memory on (primary) | 0.60-0.68 |
| Coverage gain vs memory off | +0.02 to +0.10 |
| Incremental memory rows / precision | 10-50 / 0.90-1.00 |
| Bar met (precision >= 0.95 at coverage >= 0.70) | p ~ 0.2 |
| First-occurrence share of unseen dev rows | 0.50-0.80 |
| rc1 builds deterministically with 0 holdout rows | yes |

Falsified (memory helps the household) if the coverage gain lower bound <= 0.

## 6. Procedure

1. A: `experiments/v7/household_memory.py` -> `private/lab/v7/household-memory.json`. Equivalence: memory off on the pinned file
   reproduces dev 0.996 / 0.58 to 3 dp, else stop.
2. B (parallel): builder, manifests, datasheet; run twice, identical hashes.
3. Fill §9-11, STATUS/GOAL, notebook; commit code + docs (no data) and push.

## 7. Acceptance gates

- **A-G1 (primary variant):** dev precision >= 0.95 and coverage >= 0.70, lower bounds >= 0.93 / >= 0.65. Pass -> adopt A-D3 as
  provisional. Fail -> memory is still adopted if the coverage gain lower bound > 0 and incremental precision >= 0.95 (it can
  only remove questions), and the 0.70 bar is recorded as unmet; else keep the current categorizer.
- **B-G1:** rebuild hashes identical, holdout assertions pass, private rows only under `private/`, every source has a permission
  state. Fail -> fix before any training.

## 8. Deliverables

Two scripts, local metrics/manifests, `docs/datasets/rc1.md`, this plan completed, STATUS/GOAL/notebook updates; commits pushed.

---

## 9. Results (filled after execution)

## 10. Expected vs actual

## 11. Deviations and follow-ups
