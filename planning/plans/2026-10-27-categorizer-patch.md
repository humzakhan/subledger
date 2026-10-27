# Categorizer patch 1: realistic merchant names, shared across splits

- Status: failed
- Written: 2026-10-27 by Claude (orchestrator)
- Executor: coding agent started with this file as its prompt
- Related: `F:/projects/finance-models-data/synthetic/v3.1-full/reports/full_report.md`,
  `.../reports/categorizer_diagnosis.md`, `.../reports/categorizer_misclass_sample.jsonl`

## 0. Execution context (read first)

- You are running on **Humza-Desktop, the user's own PC**. The OVH account
  restriction in `AGENTS.md` does **not** apply to this machine. The user
  authorizes this plan's local CPU work:
  - Python scripts and dataset generation;
  - categorizer training and evaluation.
- Code lives in `F:/projects/finance-models-lab/experiments/statement-trial/`,
  on local branch `experiment/statement-trial`. That branch has many uncommitted
  and untracked files. Do not commit, stash, reset or push it. Leave its existing
  modifications alone.
- Python: WSL venv `/home/humza/tickmark-train/.venv/bin/python`. From Git Bash, run
  `MSYS_NO_PATHCONV=1 wsl -e bash -lc '<cmd>'` with `/mnt/f/...` paths.
- At most **2 heavy processes** at once.
- Data root for all outputs: `F:/projects/finance-models-data/synthetic/`.

## 1. Problem

The v3.1 categorizer scored **test macro-F1 0.605**, against **0.978** for the
v3-full baseline. Both used the same code and settings:
`smoke_train_cat.py`, character TF-IDF 3–5 plus amount sign, amount bucket and
account type, then logistic regression.

The diagnosis (`reports/categorizer_diagnosis.md`) found:

- **Every merchant is renamed separately per split.** This happens in
  `descriptors.heldout_catalogue` (lines ~207–245), called from `world.py` ~490.
  - Test merchant-name overlap with train is 0% in v3.1, against 93.66% in v3-full.
  - Descriptor rows seen in train fell from 55.34% to 13.10%.
- **Labels are consistent.**
  - Merchant ID, name and stem category conflicts are 0%.
  - Target↔ledger mismatches are 0.
- **Seen versus unseen descriptors:** test accuracy is 0.994 on seen descriptors
  and 0.475 on unseen ones.
- **Top confusions:** dining→entertainment, dining→shopping and dining→other.
- **The 30 sampled errors:** most test names carry no category signal. Examples:
  "MAPLE OAKRIDGE" is a café, and "HARBOUR SOUTHWIND" is transportation.
- **Weak cue words.** Where a name has a cue, it is one fixed suffix per category
  (`CATEGORY_NAMES`: COFFEE, MARKET, TRANSIT…), sometimes mutated (COFFEE→DINING).

## 2. First principles

**What the categorizer sees in the app.** One extracted transaction:
- the descriptor string, read from a real statement by the LLM or OCR;
- amount sign and size bucket;
- account type.

Nothing else.

**Where the category signal can come from**, from strongest to weakest:
1. **Merchant identity knowledge.** "TIM HORTONS #1234" is coffee because the
   world knows Tim Hortons. This is most real card spend, which is concentrated in
   chains.
2. **Lexical cues.** CAFE, PIZZERIA, PHARMACIE, GAS, PARKING and AUTO REPAIR
   reveal the category of unknown small businesses.
3. **Per-user history.** The same merchant was categorized before. In the app this
   is a lookup memory over user corrections, not this model, and it is out of scope.
4. **Context priors.** Amount, sign and account type are weak tie-breakers.

**What synthetic data can and cannot teach.**
- It can teach (1) only if it contains real merchant names.
- It can teach (2) only if cue words are varied and shared between train and test.
- It can teach **format robustness** for both: processor prefixes (SQ \*, TST\*),
  store numbers, cities, truncation, refunds and OCR noise.
- Fictional opaque names ("MAPLE OAKRIDGE") carry **zero transferable signal**.
  On an unseen opaque name, the right behavior is to **abstain** and ask the user.

**Consequences.**
- **Overlap alone is cosmetic.** Restoring train/test name overlap would raise
  the number through memorization without improving real-world use.
- **What does help:**
  - real public merchant names;
  - rich cue vocabulary;
  - per-bucket evaluation that matches how the app is used;
  - a confidence threshold for abstention.
- **The categorizer is decoupled from the PDFs.** It consumes text rows only. The
  patch can therefore rewrite only the categorizer export. World, PDFs, OCR, LLM
  tasks and matcher pairs stay untouched.

## 3. Decisions

| # | Decision | Why |
| --- | --- | --- |
| D1 | Patch **only the categorizer export**, into a new root. No world, render, OCR, LLM or matcher regen. | The categorizer reads text rows only. This is hours of work instead of days. |
| D2 | Use **real public brand names** (chains) in categorizer rows only, never in PDFs or the LLM export. | Real names carry the transferable signal. Brand names are public facts, not private data. |
| D3 | Write the brand lexicon **from general public knowledge**. Never mine WORK, private or holdout statements for names. | This keeps real statement content out of the repo and prompts. |
| D4 | **Ordinary merchants share one name across all splits.** Only the existing reserved held-out merchant IDs (`merchant_holdout=true`) keep split-owned names. | This matches the design intent ("Ordinary merchants may cross"), and the held-out evaluation stays meaningful. |
| D5 | Each category gets a **rich cue vocabulary** (8–20 EN/FR/ES words) shared by train and test. Held-out cued merchants pair **new stems** with known cues. | This tests cue generalization, not cue memorization. |
| D6 | Keep labels, splits, row IDs, amounts and context features **byte-identical**. Change only `descriptor` and `descriptor_variants`, plus additive metadata fields. | Any metric change is then attributable to names alone. |
| D7 | Keep the trainer **identical** to `smoke_train_cat.py` for the headline comparison. Add a separate evaluation script for buckets and abstention. | This keeps the comparison fair. |

Rejected options:
- **Full v3.2 regen:** days of compute for the same categorizer gain.
- **Only fixing overlap:** the score improves cosmetically, with no real gain.
- **Training on WORK data now:** this waits for the user's label review. It is step 3 in §11.

## 4. Scope and constraints

**In scope**
- New code in `experiments/statement-trial/`:
  - `merchant_lexicon.yaml`;
  - `categorizer_patch.py`;
  - `categorizer_eval.py`.
- New data root `F:/projects/finance-models-data/synthetic/v3.1-catpatch1/`.
- Training and evaluation of categorizer models.
- One optional aggregate-only calibration on WORK data (step 2).

**Out of scope / must not change**
- `F:/projects/finance-models-data/synthetic/v3.1-full/**` is read-only.
- `world.py`, `descriptors.py`, `world_verify.py`, `smoke_train_cat.py`,
  `smoke_common.py` and the realism gates. You may *import* their functions,
  but do not edit them.
- LLM tasks, matcher pairs, PDFs and OCR.

**Privacy**
- Never open `F:/projects/finance-models-data/private/**` or
  `C:\Users\humza\Documents\Statements`.
- Never open the real holdout (latest 6 months per bank).
- The WORK calibration in step 2 may run as a local script. It must print only
  counts and percentages, never descriptor text.
- No uploads or publishing. Do not push the experiment branch.

## 5. Expected outcomes (pre-registered, do not edit after start)

Metrics are on the patched `test` split unless noted. "Merchant rows" means rows
with a `merchant_id`. Buckets are assigned by `categorizer_eval.py` from
`name_tier` and `merchant_seen_in_train`.

| ID | Metric | Expected |
| --- | --- | --- |
| E1 | Non-merchant rows (payments, transfers, fees, income, ATM): accuracy | ≥ 0.97 (unchanged from v3.1 ±0.01) |
| E2 | **Seen real brand** (new store numbers, cities and truncations): accuracy | ≥ 0.95 |
| E3 | **Seen fictional** (cued or opaque, name in train): accuracy | ≥ 0.95 |
| E4 | **Unseen cued fictional** (held-out stem + known cue word): accuracy | 0.80–0.95 |
| E5 | **Unseen opaque fictional**: accuracy | ≤ 0.45 (near prior; unlearnable by design) |
| E6 | Unseen opaque, at the val-chosen threshold: abstain rate | ≥ 0.70 |
| E7 | Overall test macro-F1 (no abstention) | 0.85–0.95 |
| E8 | Precision on answered rows at the val-chosen threshold (target 0.97) | ≥ 0.96 on test, with coverage ≥ 0.85 |
| E9 | Name-shuffle control: merchant-row accuracy | drops to ≤ 0.50 |
| E10 | Independent probe set (§6 step 7): seen-brand accuracy | ≥ 0.90 |
| E11 | Label-invariance check | 0 differences in id, label, split, amount_sign, amount_bucket, account_type, flags |
| E12 | Leakage check | 0 held-out names, stems or normalized descriptors in train |

**Falsifiers**
- E2 or E10 below 0.90 means the name signal is not reaching the model.
  Suspect formatting, truncation or label mapping.
- E9 not dropping means a leak through non-name features or IDs.
- E4 below 0.70 means the cues are too weak or not shared.

Any falsifier triggers the stop in §7.

## 6. Procedure

1. **Inventory (read-only).**
   - **Merchants and rows:** from `v3.1-full/households/*/ledger.jsonl`, build a
     table per `merchant_id` with:
     - category_seed;
     - `merchant_holdout` and its owner split;
     - row count per split;
     - kinds (purchase, refund, recurring…).
   - **Rows without a merchant:** count them by category.
   - **Baselines** for row-format features on merchant rows, taken from the
     current categorizer export:
     - prefix rate (SQ\*, TST\* and similar);
     - store-number rate;
     - location rate;
     - truncation rate;
     - length distribution.

   Output: `v3.1-catpatch1/reports/inventory.json`.

   *Check:* row totals equal the v3.1 export (train 1,413,868 / val 190,863 /
   test 191,525 / ood_test 2,363).

2. **Optional WORK calibration (aggregate only).**
   - Run a local script over WORK statements (not holdout) that outputs only:
     - % of purchase rows whose merchant matches a lexicon chain (after step 3);
     - % of rows with a recognizable category cue word;
     - % opaque.
   - Use these to set the tier mix in step 4. Default if skipped: brand 55% /
     cued 35% / opaque 10% of merchant rows.
   - Record the numbers only, in `reports/calibration.json`.

3. **Author `merchant_lexicon.yaml`.** Write it from general knowledge only.
   - **Brands:** 300–500 real public chains, covering:
     - every merchant category present in the export;
     - Canada including Quebec French forms (e.g. PHARMAPRIX, SAQ, IGA, METRO,
       COUCHE-TARD), the US and Mexico (e.g. OXXO, SORIANA).

     Each entry has a canonical name, category, country set and 1–4 bank
     descriptor spellings (e.g. `TIM HORTONS #`, `TIMHORTONS`).
   - **Cues:** per category, 8–20 EN/FR/ES cue words (e.g. dining: CAFE, BISTRO,
     PIZZERIA, SUSHI, GRILL, BOULANGERIE, TAQUERIA…).
   - **Ambiguous brands** whose category is unclear (e.g. Costco, Walmart,
     Amazon) get one documented category in the lexicon. List them in the report.

   *Check:* every category with merchant rows has ≥ 5 brands and ≥ 8 cues, and
   there are no duplicate canonical names.

4. **Assign new identities.** This is the deterministic step, seed 20261027.
   - **Ordinary merchant IDs** each get one identity shared by all splits, drawn
     within the same category:
     - Brand tier: assign brands to the **highest-volume** ordinary merchants
       first, so chain concentration matches reality.
     - Cued tier: a fictional stem plus a cue word.
     - Opaque tier: a fictional stem only. Reuse `MERCHANT_STEM_POOL` stems,
       filtered for no accidental cue words.
   - **Held-out merchant IDs** keep split ownership:
     - ~70% cued with **stems never used in train**;
     - ~20% opaque;
     - ~10% **held-out real brands** that never appear in train. These are reported
       separately as "unseen brand" and are not a gate.
   - Output: `reports/identity_map.jsonl` (merchant_id → tier, name, cue, split
     owner) and the tier-mix achieved.

   *Check:* each ordinary ID has exactly one name. The held-out sets are disjoint
   from train at name, stem and normalized-descriptor level (E12).

5. **Re-render descriptors** (`categorizer_patch.py`).
   - For each merchant row, regenerate the descriptor with the *existing*
     `descriptors.descriptor(merchant, rng, ctx)` and `surface(...)` code paths.
     - Pass a `Merchant` built with the new `clean_name`/`descriptor_stem`.
     - Use a per-row RNG seeded from (seed, row id).
     - Pass the same ctx shape/split/kind that `world.py` uses (~lines 520–530, 885),
       including refund and recurring forms.
     - Brand rows use one of the lexicon's bank spellings as the stem.
   - Regenerate `descriptor_variants` where the original had any.
   - Non-merchant rows are copied **byte-identical**.
   - Write `v3.1-catpatch1/tasks/categorizer/{train,val,test,ood_test}.jsonl`.
     - Recompute `descriptor_seen_in_train`.
     - Add the additive fields `name_tier` (brand/cued/opaque/none) and
       `merchant_seen_in_train`.
   - Write a manifest with input hashes, code hashes, lexicon hash, seed and
     decision IDs D1–D7. The manifest must state that **these rows do not match
     the PDF text** and must never be joined with LLM tasks.

   *Check:*
   - E11 label invariance holds.
   - Format-feature rates stay within ±3 percentage points of the step-1 baselines.
   - Eyeball 20 random rows per tier and save the sample to
     `reports/eyeball_sample.jsonl`. Stop if any row reads as gibberish or
     contradicts its label.

6. **Train.**
   - **Headline:** `smoke_train_cat.py --data-root /mnt/f/.../v3.1-catpatch1 --save
     .../models/categorizer-v1.joblib`, with identical code.
   - **Control:** the same trainer on a copy with merchant names shuffled across
     categories inside train only (`v3.1-catpatch1-shufctl`). Delete that root
     after recording its metrics.

7. **Evaluate (`categorizer_eval.py`).**
   - **Per-bucket accuracy and macro-F1:** compute E1–E5.
   - **Threshold:** choose a confidence threshold on **val** for 0.97 precision,
     then apply it to test to get E6 and E8.
   - **Cross-evaluation:**
     - the old v3.1 model on the patched test;
     - the patched model on the old v3.1 test.
   - **Independent probe set:** a separate fresh agent writes 300 brand
     descriptors and 100 cued small-business descriptors, without reading
     `categorizer_patch.py`. Formats should be varied and realistic, as seen on
     public receipt and statement examples from general knowledge. This gives E10.
   - **Per-class F1:** report it, plus the top 10 confusions.

   Output: `reports/categorizer_patch_eval.json` and `.md`.

8. **Report.** Fill §9–§11 of this file and commit **only this plan file** to
   `main` (see §8). Write the data-side report to
   `v3.1-catpatch1/reports/report.md`.

## 7. Acceptance gates

- **Hard gates:** E11, E12, the step-5 format check and the eyeball check must
  pass. On failure, fix the patch code and rerun from step 4. That is one fix
  round; then stop and report.
- **Model gates:** E2, E3, E4, E8, E9 and E10.
  - If a falsifier fires, stop. Diagnose with a 30-row error sample per failing
    bucket, write it up in §11, and do not tune further without a new plan.
- **Report-only:** E5 and E6 are reported, not gated beyond the stated ranges.
  Unseen real brands are reported separately.
- **Training settings:** never tune them on test. Thresholds come from val only.

## 8. Deliverables

- **Code** (left uncommitted on the experiment branch, as with the rest of
  `experiments/statement-trial/`):
  - `merchant_lexicon.yaml`;
  - `categorizer_patch.py`;
  - `categorizer_eval.py`.
- **Data:** `F:/projects/finance-models-data/synthetic/v3.1-catpatch1/`:
  - `tasks/categorizer/*`;
  - `models/categorizer-v1.joblib`;
  - `reports/*`;
  - the manifest.
- **Plan results:** this file, with §9–§11 filled and Status set to `done` or
  `failed`.
  - Also update the status in the `planning/plans/README.md` index.
  - Commit to `main` in a separate worktree, so the experiment branch is never
    touched:
    ```
    git -C F:/projects/finance-models-lab worktree add F:/projects/fml-main-wt main
    ```
    Then pull, edit these two files, commit, push, and remove the worktree.
  - Commit message: `plans: record categorizer patch 1 results`.

---

## 9. Results (filled after execution)

### Round 1

**Failed at E12 after the single hard-gate correction round. No model was trained;
no model metric, cross-evaluation, threshold, shuffle control or independent probe
result is available.** The probe was not opened or polled because step 7 was not
reached. No real statement or private directory was opened.

The inventory covered all 999 synthetic households. Ledger/export totals match
exactly: train 1,413,868; val 190,863; test 191,525; OOD 2,363. Step 2 was skipped
by user instruction; the default tier target was 55/35/10. The achieved assigned
merchant-row mix was 54.0% brand / 35.4% cued / 10.6% opaque. The public-knowledge
lexicon has 397 canonical brands; 210 were assigned to training identities.
Held-out cue identities all use cues assigned in train (zero unshared cues).

The first completed export had E11=0 differences and E12=0 overlaps, but failed
format rates: prefix deltas +11.78 to +13.59 percentage points, store-number
+2.82 to +6.67 points, location +0.52 to +1.54 points, and fixed-width boundary
proxy −6.11 to −7.47 points. Twenty rows per tier were source-reviewed; no
category contradiction was found under the documented lexicon conventions.

The corrective identity map assigns opaque transportation name/stem `IRVING` to
a validation-owned held-out ID while an ordinary training fuel brand is also
`IRVING`. This is a definite name/stem E12 failure, independently of descriptor
rendering. The incomplete corrective build was stopped immediately on detection.
The normalized-descriptor, final format, E11 readback and final eyeball checks
were not completed. No second repair or model tuning was attempted.

Data root: `F:/projects/finance-models-data/synthetic/v3.1-catpatch1/`.
Manifest: `manifest.json`, SHA-256 `f738050c342fb6f4d9a459d9224b92e6ccddfeb8087796f1f892b68d902c73bb`.
Model SHA-256: **not available; model not created**.
Lexicon SHA-256: `2afead8657e8ad807168a2b5f2467e826a2c39b2abece0d87c7d6ab988f40fac` (unchanged throughout execution).
There is **no consumable dataset** at `tasks/categorizer/`. Mixed/incomplete files
were moved under `reports/failed_corrective_export/categorizer/`, with per-file
versions, row counts and hashes in the failed manifest. Source v3.1-full files
and all protected generator/trainer files were left unchanged.

Evidence: `reports/inventory.json`, `ledger_export_counts.json`,
`assignment_summary.json`, `hard_gates_attempt1.json`, `manifest_attempt1.json`,
`eyeball_sample_attempt1.jsonl`, `corrective_identity_failure.json`,
`hard_gates.json`, and `categorizer_patch_eval.json` / `.md` (explicitly unrun).

### Round 2

Round 2 status: **failed**. The fresh export passed E11/E12, the original
3pp format check, and a single Codex agent text review of 20 rows per tier (60
total). This is not independent human gold review. Written-file readback covered
all 1,798,619 rows: immutable fields and nonmerchant bytes are preserved; source
exports and six protected code hashes are unchanged. The lexicon remains frozen
at its Round 1 SHA-256. No private statements, WORK data, or real holdout was opened.

Merchant-row mix: 791,188 brand / 518,141 cued / 155,168 opaque; 397 lexicon brands,
210 assigned to ordinary training identities. Fifteen fictional stems use the
shortest remaining reviewed 11-character pool entries after reservation; the
other 245 are 4-10 characters. No format relaxation was needed.

| Split | Prefix delta (pp) | Store delta (pp) | Location delta (pp) | Truncation-proxy delta (pp) |
| --- | ---: | ---: | ---: | ---: |
| train | +0.000000 | +0.000000 | +0.000088 | +0.000000 |
| val | +0.000000 | +0.000000 | +0.000000 | +0.000000 |
| test | +0.000000 | +0.000624 | +0.000000 | -0.001248 |
| ood_test | +0.000000 | +0.057471 | +0.000000 | +0.000000 |

Cross-evaluation: old model on patched test accuracy 0.466425 / macro-F1
0.509139; patched model on old test accuracy 0.418838 / macro-F1 0.520650.
Nonmerchant baseline accuracy is 0.994757 versus 0.997123 after the patch
(delta +0.002366, within the registered 0.01 allowance).

Threshold (selected on validation only): `{"source": "val only; maximum coverage among tied-score thresholds with accuracy >=0.97", "value": 0.14776082200178273, "precision": 0.9890444978859182, "coverage": 1.0}`.
Registered falsifiers: `['probe_E10']`.

Data root: `F:/projects/finance-models-data/synthetic/v3.1-catpatch1/`.
Manifest: `manifest.json`, SHA-256 `9096c935c56095f6b1c05df660002a2b9e47cc14016b70e33ec80cf50f029c42`.
Headline model: `models/categorizer-v1.joblib`, SHA-256 `7e9ae64ceaa476414899f94b645acab8bc2418520840d5fe75372a4538a0f405`.
Shuffle control model SHA-256: `c3858e5a0266013f69fd843646011fa496919b14359090c5c3028545435acea4`;
its temporary root is removed after metric/provenance capture.
These categorizer rows do not match PDF text and must never join LLM tasks.

Detailed buckets, per-class F1, top confusions and available cross-evaluations are
in `reports/categorizer_patch_eval.json` / `.md`. Readback evidence is in
`reports/readback_round2.json`; text samples are `reports/eyeball_sample.jsonl`.

## 10. Expected vs actual

### Round 1

| ID | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| E1 | ≥ 0.97 | not run: hard-gate stop | not evaluated |
| E2 | ≥ 0.95 | not run: hard-gate stop | not evaluated |
| E3 | ≥ 0.95 | not run: hard-gate stop | not evaluated |
| E4 | 0.80–0.95 | not run: hard-gate stop | not evaluated |
| E5 | ≤ 0.45 | not run: hard-gate stop | not evaluated |
| E6 | ≥ 0.70 | not run: hard-gate stop | not evaluated |
| E7 | 0.85–0.95 | not run: hard-gate stop | not evaluated |
| E8 | ≥ 0.96 @ cov ≥ 0.85 | not run: hard-gate stop | not evaluated |
| E9 | ≤ 0.50 | not run: hard-gate stop | not evaluated |
| E10 | ≥ 0.90 | not run: hard-gate stop | not evaluated |
| E11 | 0 diffs | 0 differences in attempt 1; corrective check not completed | not completed |
| E12 | 0 leaks | 1 name + 1 stem collision (one held-out identity); descriptor check not completed | failed |

### Round 2

| ID | Expected | Round 2 actual | Verdict |
| --- | --- | --- | --- |
| E1 | >=0.97; baseline +/-0.01 | 0.997123 | PASS |
| E2 | >=0.95 | 1.000000 | PASS |
| E3 | >=0.95 | 1.000000 | PASS |
| E4 | 0.80-0.95 | 0.946039 | PASS |
| E5 | <=0.45 | 0.186591 | PASS |
| E6 | >=0.70 | 0.000000 | FAIL |
| E7 | 0.85-0.95 | 0.985587 | FAIL |
| E8 | precision >=0.96; coverage >=0.85 | precision 0.9848166035765565; coverage 1.000000 | PASS |
| E9 | <=0.50 | 0.442052 | PASS |
| E10 | >=0.90 | 0.604167 | FAIL |
| E11 | 0 differences | 0 | PASS |
| E12 | 0 leaks | 0 | PASS |

## 11. Deviations and follow-ups

### Round 2 authorization (D-R2)

The parent, with explicit user authority, authorized a second fix round on
2026-10-27. This supersedes the Round 1 stop for this round only; §5 stays frozen.
Reserve all lexicon canonical names, spellings and distinctive brand tokens from
all fictional stem pools, and assert this plus cue-word inequality in E12.
Rebuild a clean categorizer export, rerun E11/E12, report format-feature deltas,
and inspect 20 rows per tier. Format deltas beyond 3pp through 6pp (or deliberate
brand-spelling differences) are recorded deviations; any delta beyond 6pp or
sample gibberish/label contradiction stops the run. Continue through headline,
shuffle control, validation-threshold evaluation, cross-evaluation and independent
probe only while §7 falsifier rules permit. E10 uses case-insensitive lexicon
canonical-name or spelling membership. Lexicon edits after probe access are
forbidden. Local CPU execution on Humza-Desktop is explicitly authorized, with
at most two heavy processes. Publish only this plan and its README index to main.

### Round 1

- WORK calibration was skipped as explicitly instructed. No private/real data,
  real holdout, PDF/OCR, LLM or matcher regeneration was used.
- The original renderer shape profiles live under the prohibited private root.
  They were not opened. Public export statistics and fallback renderer shapes
  were used instead. Truncation is a documented fixed-width boundary **proxy**;
  true original width draws/pre-truncation strings were unavailable. Length
  quantiles are reported separately and are not claimed unchanged.
- The sole correction round used shorter cue-free stems, training-shared cues,
  full visible cued names and at most 32 seeded candidate draws selected against
  public format deficits. Selection also depends on deterministic stream state.
  Before any corrective gate result completed, one partial build was interrupted
  at about 150,000 merchant train rows to restore the exact public world seed/city
  location override and avoid redundant draws. The restarted correction was
  stopped on its E12 identity failure; no additional repair round followed.
- The implementation excluded cue words from fictional stems but failed to
  reserve canonical real-brand names before assigning them. This caused the
  `IRVING` collision. It is an implementation defect, not evidence about model
  quality. A new plan must reserve/deduplicate canonical brand names and spellings
  as well as fictional names/stems, and check these before rendering.
- The renderer's unrelated AMZN substitution was suppressed only in process;
  `category_opaque=True` prevents its fixed dining suffix replacing authored
  names/cues. Nonmerchant records remain byte-identical, so additive metadata
  appears on merchant records only. Public synthetic geographic combinations
  are not authenticated real merchant locations.
- Steps 6–7 were not executed because of the hard stop. No headline/control model,
  validation threshold, per-class F1, confusion table, cross-evaluation, 30-row
  model-error sample or E10 result exists. No shuffle-control root was created by
  this run. The independent probe remained unopened, and the lexicon was never
  edited after its initial authoring. Its availability is unknown.
- The expected-outcomes section (§5) remains unchanged. Status `failed` records
  the mandatory stop; unrun checks are not successes. Experiment code and notes
  remain uncommitted; only this plan and the index are published to main.

Known follow-ups after this plan:
1. **A new patch plan.** Correct the brand/stem reservation defect and rerun the
   hard gates before any training. The present plan authorizes no further repair.
2. **Real data.** After the user's label review, train on reviewed WORK rows plus
   patched synthetic rows, locally. Evaluate on WORK validation. Evaluate on the
   real holdout only once, at the end.
3. **App layer.** Add per-user merchant memory: user corrections override the model.
4. **v3.2 world.** Fold D4 and D5 into `descriptors.heldout_catalogue`, so future
   PDFs and LLM tasks also carry shared ordinary names.

### Round 2 execution and diagnosis

D-R2 authorized this second correction round; §5 was not edited. The
filter conservatively reserves **all** brand component tokens, including generic
tokens, plus full canonical names and spellings, for every fictional tier/split.
E12 now asserts fictional-brand conflicts and cue equalities before rendering.
An authoring preflight found too few unique short stems; the existing reviewed
pool supplied fifteen 11-character fallbacks before any descriptor gate ran.
Round 1 output was archived wholesale as `v3.1-catpatch1-round1-archive` before
the clean build. Public fallback shapes, the fixed-width truncation proxy,
bounded 32-draw format balancing, byte-identical nonmerchant records, and skipped
WORK calibration remain documented limitations. No model settings were tuned.

The two headline report-only misses are retained without tuning:

- **E6 = 0% opaque abstention.** Validation accuracy is 98.90445% at full
  coverage, already above the 97% target. The prescribed maximum-coverage rule
  therefore selects the minimum validation confidence, 0.1477608220; every test
  row is answered. That global precision objective does not require rejection
  of unfamiliar opaque merchants. Their accuracy is only 526/2,819 (18.6591%).
- **E7 = 0.985587 macro-F1**, above the preregistered 0.85-0.95 interval. Both
  seen-name buckets are perfect (149,188 test rows combined). This synthetic
  result does not establish transfer to unfamiliar public brands or real data.

The shuffle control uniformly permutes complete merchant descriptor strings,
including their formatting wrappers, within train. It tests text signal against
the unchanged amount/account features; it does not isolate canonical names from
every other text feature. No model or threshold settings were changed.

**Registered stop: E10 = 87/144 (60.4167%), below 90%.** All 30 seeded
in-lexicon error rows in `probe_errors.json` were inspected. Their descriptors
are readable public-brand examples across processor prefixes, plain names,
store/location suffixes, and refunds. The errors include common brands such as
RONA, KROGER, DOLLARAMA, NETFLIX, TACO BELL and STARBUCKS. There are no probe
labels absent from the model and no canonical-brand/lexicon label conflicts.

The decisive stratification is actual training exposure: assigned ordinary
brands score **81/82 (98.7805%)**, while lexicon brands not assigned to ordinary
training identities score **6/62 (9.6774%)**. Thus **56 of the 57 E10 errors**
come from lexicon membership without actual training exposure. The lexicon has
397 brands, but only 210 were assigned to ordinary training identities. Being
listed in YAML did not teach a brand to this supervised classifier. Known-brand
name signal reaches the model; the exposure gap explains nearly all of E10's
failure, rather than a general loss of name signal in rendering.

Separately, absent-lexicon probe brands score **72/156 (46.1538%)**, and cued
probe rows score **49/100 (49%)**. The cued probe result does not support a claim
that the 94.6039% synthetic held-out-cue accuracy transfers to independently
worded descriptors. It remains a separate report-only probe result.

No further training, inference, lexicon edit, threshold adjustment or model
tuning followed this falsifier. A future preregistered plan would need to address
training exposure and unknown-merchant abstention, and use a new untouched probe;
this opened probe cannot support an unchanged independent-holdout claim after
test-informed changes.

Control cleanup deviation: automatic policy review rejected recursive deletion ("blocked by policy"). The complete control root was instead archived, without deleting artifacts, at
F:/projects/finance-models-data/synthetic/v3.1-catpatch1/reports/shuffle_control_archive/. Metrics, model hash, and provenance are preserved; the original control-root path is absent.


Probe sub-results (E10 uses case-insensitive canonical-name or listed-spelling
membership; absent brands and cued rows remain separate):

```json
{
  "path": "/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch1-probe/probe.jsonl",
  "sha256": "14a95c814bea3899ab040da1cefd48174eb7e822f22374b0234718511c396760",
  "lexicon_sha256_after_probe": "2afead8657e8ad807168a2b5f2467e826a2c39b2abece0d87c7d6ab988f40fac",
  "lexicon_changed_after_probe": false,
  "brand_in_lexicon_E10": {
    "n": 144,
    "accuracy": 0.6041666666666666,
    "macro_f1": 0.4108279389426286
  },
  "brand_outside_lexicon": {
    "n": 156,
    "accuracy": 0.46153846153846156,
    "macro_f1": 0.2597664884135472
  },
  "cued": {
    "n": 100,
    "accuracy": 0.49,
    "macro_f1": 0.3944022480787187
  },
  "brand_actually_assigned_ordinary": {
    "n": 82,
    "accuracy": 0.9878048780487805,
    "macro_f1": 0.8787878787878788
  },
  "note": "E10 membership follows user instruction (case-insensitive canonical name or listed spelling), including lexicon brands not assigned to training merchants.",
  "brand_in_lexicon_not_assigned": {
    "n": 62,
    "accuracy": 0.0967741935483871,
    "macro_f1": 0.0782051282051282
  },
  "kind_counts": {
    "brand": 300,
    "cued": 100
  },
  "labels_absent_model": {},
  "canonical_label_conflict_rows": 0
}
```

Only this plan and the README index are published. Experiment code/notes remain
uncommitted; the experiment branch is never committed or pushed.
