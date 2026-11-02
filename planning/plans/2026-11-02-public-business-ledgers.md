# Public business ledgers: real business-vendor data for categorizer training and evaluation

- Status: completed 2026-11-02: public tier built; M2 not adopted (calibration fail on public, household loss)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet (data-collector for steps 1–2, python-engineer for steps 3–8)
- Related: planning/plans/2026-11-02-v7-ledger-dataset.md, reports/v7-ledger-dataset.md,
  experiments/v7/ (schema.md, ledger_features.py, stage2.py, real_targets.py)

## 1. Problem

We have no real business statements. The only real data is one household. Evidence:

- **Stage-2 S** was trained on v7 synthetic data only. On real household dev it lost
  −0.167 coverage on unseen merchants and −0.216 on all rows (miscalibrated), yet
  gained +0.315 on the independently authored synthetic business set. We cannot tell
  whether business performance is real or a synthetic artifact.
- **Scout result (2026-11-02):** no redistributable real small-business bank dataset
  exists. No Canadian source has transaction-level vendor + amount + date + category.
- **Best real candidates found:**
  - Delaware state employee card transactions: public domain, about 2.25M rows,
    2014-05 to 2026-09, merchant, amount, date, coarse category and department.
  - DC purchase card transactions: CC BY 4.0 per data.gov, about 647k rows, vendor
    (capped at 50 characters), amount, date, MCC description and agency.
  - BC p-card data (OGL-BC): Canadian merchant strings, but aggregated per merchant,
    with no date or category.

## 2. First principles

- **What the categorizer sees.** At inference it sees a descriptor, an amount, a date
  and the ledger it belongs to. The hard case for businesses is a vendor it has never
  seen.
- **What government p-cards are.** They are real organisations paying real vendors:
  office supplies, software, travel, fuel, meals, repairs and utilities, with card
  processor descriptors (e.g. `GUESTRS*BESTWESTER`).
- **Labels are external.** MCC is assigned by the acquirer, not by us or a model.
  The label source is independent of our taxonomy, so it is a near-gold signal after
  a frozen category-level map. It is not row-level human gold: the MCC describes the
  merchant, not the purchase.
- **What this can fix.**
  - Exposure to real business vendor names and descriptor noise.
  - Calibration of confidence on real rows.
  - A real (if government-flavoured) business test.
- **What this cannot fix.** It has no income side, no matching pairs, no Canadian
  bank formats and no small-business mix (no inventory or payroll). It is also USD
  and US-centric. The household real dev stays the Canadian check.

## 3. Decisions

- **D1 Sources.** Primary sources are Delaware (A) and DC (B). The step-1 gate also
  checks Indiana p-card, GoC proactive disclosure and the Toronto/Calgary/Edmonton/
  Ottawa/Montreal portals; each joins only if it passes the same field+licence gate.
  - **BC (C)** is merchant strings only. It is a Canadian vocabulary tier with silver
    Claude labels per merchant: training only, never evaluation.
  - **Oklahoma** is excluded: the licence is unstated and rows carry cardholder names.
  - **Rejected:** scraping bank sample PDFs (too few rows); Claude-labelling public
    rows as gold (not independent).
- **D2 Window and size.** Take the most recent 36 months per source. Cap at 1.5M rows
  for A and all rows in the window for B, with a total cap of 2.5M. Downloads are
  limited to 2 GB of raw bytes per source, with resumable paged API pulls.
- **D2a Cap rule.** When a cap binds, keep the most recent rows (by date), never a
  random sample.
- **D3 Row schema.** Use the v7 observable column names exactly, plus labels and
  provenance in the rows file.
  - **Observable columns:** `ledger_id`, `account_id`, `account_type`=`credit_card`,
    `currency`=`USD`, `posted_date`, `amount` (Decimal string, sign: purchase
    negative, credit positive, as in v7), `raw_description`.
  - **Feature input:** only these 7 columns are passed to `ledger_features.features()`,
    which requires exactly that set.
  - **Labels:** `category` (guide, 23 classes) and `guide_mappable`.
  - **Source label fields:** `src_label` (raw MCC description or source category) and
    `label_source`=`mcc|src_cat|silver`.
  - **Provenance:** `source`, `licence`, `src_row_hash`, `split`.
  - **`biz_class`:** set to `operating_expense` only where the map says so, otherwise
    null. It is not scored.
- **D4 Ledgers.** A ledger is the finest org unit available, in 12-month windows:
  DC `AGENCY` and Delaware `dept_name`+`div_name`.
  - **Large units.** Units over 15k rows per window are split into k ledgers by
    `sha256(feature_key(raw_description)) mod k` over the full 12 months. This uses
    the same key `ledger_features` groups by, so per-payee feature statistics are
    unchanged and the split is reproducible. We do not split by time and we do not row-sample.
  - **Domain-prior risk.** Department ledgers are denser than v7 business ledgers,
    and the CRA/GST/Interac profile features are near zero on US rows, so a model
    can recognise "government p-card" ledgers. Report M2 gains by ledger-size bucket
    (rows per month: < 100, 100–1k, > 1k), plus §5 row 6b.
  - **Small units.** Units under 50 rows per window are dropped.
  - This models a multi-cardholder corporate card, which is realistic for mid-size
    businesses.
- **D5 Label map.** Map at the category level, never per row: MCC description → guide
  category, and source category → guide category.
  - **Unmappable.** Ambiguous categories go to `guide_mappable=false` and are excluded
    from training and scoring, e.g. "Miscellaneous Retail", government services,
    "Direct Marketing" and catch-alls.
  - **Process.** Claude drafts the map; an Opus-medium review checks it; then it is
    frozen before any model sees the rows.
  - **Merchant-vs-purchase overrides.** MCC labels the merchant, not the purchase.
    Before training, freeze an override list for the top 50 payee keys by A-train
    volume, setting each to its guide category or to U. This covers multi-category
    retailers (Amazon, Walmart, Costco, Home Depot) and processors (PayPal, SQ *) by
    the guide conventions used for household gold.
  - **Audit.** An Opus-medium reviewer, independent of the Claude drafter, checks
    200 rows from A-train and 200 from a DC audit slice. The slice is 5% of DC
    payee groups, which are then removed from DC scoring. The reviewer reports row
    error and the worst 10 payee groups. Only A-train and the DC audit slice may
    inform the single map revision.
  - **Re-audit.** It uses fresh rows: 200 new A-train rows and a fresh 5% of DC
    payee groups, which are also removed from DC scoring.
  - **Cross-source agreement.** For keys present in both A and DC, report how often
    the A map and the DC map assign the same category. The gate is ≥ 0.90 before
    freezing; below that, align the maps once on those shared keys. Skip the check
    if Delaware's category proves MCC-derived, and say so.
  - **Coverage.** Report coverage over all rows (unmappable counts as not covered)
    as well as over mappable rows.
- **D6 Descriptor variants.** The raw source string is the primary input. A secondary
  bank-style variant renders the string through the v7 card templates (`tpl.py`) to
  measure format sensitivity. It is evaluation only and never added to training.
- **D7 Splits** (frozen before any training).
  - **Source holdout.** All of DC (B) is a test set. This is cross-publisher
    generalization and the headline.
  - **Delaware (A)** is split by canonical payee group (v7 `payee_key`, non-transitive
    merge): train 80 / dev 10 / test 10. Dev is used for public thresholds.
  - **Seen vs unseen.** Use one key everywhere: `merchant_key_v2` (the key the PM
    path uses), computed after truncating every descriptor to 50 characters, DC's
    cap. A vendor is "seen" if its key appears in PM lookup tables, the v7
    lexicon/Overture pools or A-train. The headline slice is unseen. Spot-check 50
    DC "unseen" keys against A-train and report the false-unseen rate.
- **D8 Integration into the existing dataset.**
  - **Location.** Output goes to `F:/projects/finance-models-data/v7/public_ledgers/`,
    using the same layout as `v7/full` (`ledgers.jsonl`, `rows/`, `ledger_features/`
    and a receipt).
  - **Features.** Ledger features are computed by the unchanged `ledger_features.py`.
  - **Tier.** It becomes a new training tier, `public_real`, beside `synthetic_v7`
    and `real_household`.
  - **Training sets.**
    - **M0:** current PM.
    - **M1:** PM refit with A-train as an extra lookup and prior tier.
    - **M2:** stage-2 S+R, an HGB over the **M1** out-of-fold prior and ledger
      features. It is trained on v7 train, an A-train sample and household real
      train.
      - **Out-of-fold priors.** A-train priors are out-of-fold by payee group (5
        folds, as `stage2.py` does for synthetic rows) on a pre-registered 15%
        payee-grouped A-train sample. Household priors stay out-of-fold by
        merchant.
      - **Household thresholds.** These come from merchant-fold refits of M2 itself
        (5 folds), never from in-sample fits.
    - **M2−L:** the same as M2 without ledger features (prior + row features
      only). It isolates the ledger-context effect.
  - **Privacy.** Household rows keep D-009, so any model trained with them is private
    and local. A model without household rows is redistributable subject to the
    licence (DC CC BY needs attribution, but DC is test only, never training).
- **D9 Metric.** Coverage at a target precision of 0.95. The threshold is fixed on the
  tuning set and never on test: A-dev for M0, M1, M2 and M2−L on public evaluation,
  and household train CV for household dev. Thresholds are tuned on all A-dev rows.
  Household M2 merchant-fold refits reuse the prior folds
  (`fold_of(mk2, 5, 'outer')`).
  - **Realized precision.** Always report the precision actually achieved on test.
    A comparison row counts only if every model's realized precision is ≥ 0.93;
    otherwise that row's verdict is "calibration fail".
  - **Intervals.** Vendor-group bootstrap 95% CI, plus per-category precision and
    recall. "Other" counts as abstention.
  - **Attribution.** DC aggregates in the report carry CC BY attribution.

## 4. Scope and constraints

- **In scope:**
  - The source check, download, parse, map, ledgers, splits and features.
  - Training M1 and M2.
  - Evaluation on DC, A-test and household dev.
  - The report.
- **Out of scope:** matcher pairs, income, USD/FX semantics beyond the `currency`
  column, LLM fine-tunes, cloud spend and Oklahoma.
- **Privacy:**
  - **Public data** may go to any model.
  - **Household rows** may be read by Claude workers only; there is no holdout.
    Dev rows may be scored once per model and are never used for fitting.
  - **Repo content:** public rows stay in the data dir, not the repo. The repo gets
    code, the frozen label map (public category names only) and aggregates.
- **Network:** public portals only, with a polite rate (≤ 2 req/s), a recorded
  User-Agent, and licences recorded per source with URL and retrieval date.
  Retrieved content is untrusted.
- **Compute:** local only, with peak RSS ≤ 16 GiB. Stream the parse and the checks.
- **Must not change:** v7 `full` artifacts, frozen v7 splits and `ledger_features.py`
  semantics.

## 5. Expected outcomes (pre-registered, do not edit after start)

| # | Measure | Expected | Falsified / note |
|---|---|---|---|
| 1 | Usable sources after the step-1 gate | ≥ 2 (A, B) | < 2 means stop and report |
| 2 | Mappable row share | DC ≥ 0.80; Delaware ≥ 0.70 | DC < 0.60 means the map is too coarse |
| 3 | Map audit error (200 rows per source) | ≤ 0.05 | > 0.10 means revise the map once, then re-audit |
| 4 | M0 on DC, unseen vendors, coverage at ≥ 0.95 precision | 0.15–0.40 | indicative |
| 5 | M1 − M0 on DC unseen coverage | +0.05 to +0.20 | CI lower ≤ 0 falsifies "public vendors transfer across publishers" |
| 6 | M2 − M0 on DC unseen coverage | +0.10 to +0.30 | CI lower ≤ 0 means the combined approach does not help on real business |
| 6b | M2 − M2−L on DC unseen coverage | +0.03 to +0.15 | CI lower ≤ 0 means ledger context adds nothing on real business |
| 7 | M2 household dev: unseen and all-row coverage vs M0 at a target precision of 0.95 | gain ≥ 0 on both | any loss (point estimate < 0) on either is a fail, meaning S+R calibration failed |
| 8 | Bank-style variant vs raw on DC (M2) | drop ≤ 0.05 | drop > 0.10 means the model is format-fragile |
| 9 | A-test unseen, M2 − M0 | > 0 | indicative |

## 6. Procedure

1. **Source gate** (data-collector, about 30 min).
   - For each candidate: confirm the licence on the publisher page, the fields, the
     date span and the row count from API metadata.
   - Output: `experiments/public_ledgers/sources.yaml` with URL, licence, retrieval
     date, fields and pass/fail.
   - Check: ≥ 2 pass.
2. **Download** (about 30 min). Use a paged API pull for the last 36 months, within
   the D2 byte and row caps.
   - Store raw pages under `public_ledgers/raw/<source>/` with sha256 per page.
   - Output: a manifest. Check: row counts match the API count ±1%.
3. **Parse** (`experiments/public_ledgers/parse.py`) into the D3 rows. Money is
   Decimal from the raw string; dates use the source format, documented.
   - Drop rows with no vendor or a zero amount. Record the drop counts per reason.
   - Check: 0 non-Decimal values; duplicate `src_row_hash` ≤ 0.1%.
4. **Map** (`label_map.yaml`). Collect the distinct `src_label` values with counts.
   Claude drafts the D5 map, an Opus-medium review checks it, and it is frozen with
   a hash recorded.
   - Run the 200-row-per-source audit. Check: §5 rows 2–3.
5. **Ledgers, splits and features.** Build the D4 ledgers and D7 splits, frozen with
   the split hash recorded. Run `ledger_features.py`.
   - Check: 0 payee-group overlap across A splits; the seen/unseen flag is computed.
6. **BC silver tier (optional, skipped if more than 1 h).**
   - Claude labels distinct BC merchant strings per merchant; they become a silver
     training tier with `label_source=silver`.
   - The silver tier is used only in an M2+BC ablation and is never scored.
7. **Train.**
   - M1: the PM refit.
   - M2 and M2−L: S+R per D8, choosing at most 4 HGB configs on A-dev logloss. Thresholds come from
     A-dev for public evaluation and from the household train CV for household dev.
8. **Evaluate once.** Score M0, M1 and M2 on DC (all and unseen), A-test and household
   dev, plus the bank-style variant. Use bootstrap CIs, and fill §9–11.

## 7. Acceptance gates

- **G1, sources.** Fewer than 2 usable sources: stop; report the gap and the next
  options (design partners).
- **G2, labels.** Audit error > 0.10 after one revision: stop training; report.
- **G3, integrity.** All of the following must hold, otherwise fix before training:
  - Decimal money everywhere.
  - Split disjointness.
  - Features truth-blind (the v7 check).
  - No public rows in the repo.
  - Licences recorded.
- **G4, adoption.** Adopt M2 as the new categorizer candidate only if §5 rows 6 and 7
  both pass. If row 6 passes and row 7 fails, keep M0 for household and record the
  public win. Adoption is a recommendation for the next fine-tune plan, not a release.

## 8. Deliverables

- **Code and map:**
  - `experiments/public_ledgers/`: `sources.yaml`, `download.py`, `parse.py`,
    `label_map.yaml`, `build.py`, `README.md`.
  - stage-2 S+R support in `experiments/v7/stage2.py`.
- **Data:** `F:/projects/finance-models-data/v7/public_ledgers/` with a receipt.
- **Report:** `reports/public-business-ledgers.md` (aggregates only).
- **Records:** this plan with §9–11 filled, a notebook entry, and commits pushed to
  main.

---

## 9. Results

Executed 2026-11-02 (steps 1-5 and 7-8; step 6 skipped). Aggregates only; public rows and household rows are not in the repo.
Evidence: `F:/projects/finance-models-data/v7/public_ledgers/{receipt.json,eval-public.json,eval-public.md}` (local, not in repo); household
metrics in `F:/projects/finance-models-data/private/lab/v7/public-ledgers-eval.json` (private, local).

**Sources and data (steps 1-3).**
- Source gate: Delaware (A, Public Domain, 574,941 rows in the 2023-10-01..2026-09-30 window of 2,251,316) and DC (B, CC BY 4.0, 107,105 of
  647,494) passed; New Brunswick, NYC, Denver and the Canadian/Indiana searches failed or were not found; BC deferred; Oklahoma excluded.
  Caps never bound (raw 149 MB and 31 MB, 12 and 108 pages, row counts equal the API counts).
- Parse: A 574,920 kept (21 zero-amount drops), B 107,104 kept (1 zero-amount drop); 0 non-Decimal values. Credits: A 12,277, B 5,516.
- Labels: 250 distinct Delaware and 341 DC `src_label` values; Delaware's `cat_descr` is MCC-derived (same vocabulary as DC), so the 0.90
  cross-source gate was formally skipped; the measured agreement is reported below.

**Map and audits (step 4).** Frozen `label_map.yaml` sha256 `6314e252ae2c287ef70aef82589996ee9df7aad7fb8749cbbbf4df5be183df4f`
("FROZEN 2026-11-02 after audit 1 (5.3%) + audit 2 (1.9%)"). Independent audit 1: non-U error 5.3%, U-vs-category disagreement 20.5%
(mostly rules wrongly set to U); one revision; audit 2 on fresh rows: non-U error 1.9% combined (A 1.9%, DC 1.8%), U disagreement 8.0%. G2 passed.
Mappable share (with overrides) A 0.8192, DC 0.7487. Cross-source agreement on 3,498 shared payee keys (2,346 mappable in both):
key agreement 0.9246 with overrides (0.9219 from source labels alone), row-weighted 0.9812 (0.9381). 18 of the 23 guide categories occur.

**Ledgers and splits (step 5).** 951 ledgers (A 756, DC 195), 677,492 rows in ledgers; 196 units under 50 rows (4,532 rows) dropped; no unit
exceeded 15k rows, so no unit was split; max ledger 13,398 rows, median 336. Rows-per-month buckets: A <100 650 ledgers, 100-1k 105, >1k 1;
DC <100 183, 100-1k 11, >1k 1. Splits (frozen by hash of the canonical payee group): A train 435,244 / dev 59,913 / test 76,111 rows; DC test
94,679, audit slices 4,811 and 6,734; 0 payee-group overlap across A splits and across DC splits. Split hashes: rows
`6a7eeb61ecfe7b1365e84eb8c399fa08d3d0d171759012f4aa3bc9e4acb53ee2`, groups `eea9546474aa1226013472e629cb92bf62bfdb6464d2233826e66c723b8250f6`.
`ledger_features.py` ran unchanged on the 7 observable columns. Build 65 s (first run).

**Training and evaluation (steps 7-8).** Prior fits (16 PM fits) 651 s; HGB grid, five merchant-fold refits per model and all scoring 1,081 s.
HGB config chosen on A-dev logloss: lr 0.05, 31 leaves, for both M2 and M2-L. Training mix: 110,165 synthetic, 37,989 A-train, 1,294 household train rows.
A-dev thresholds (target precision 0.95): M0 0.99, M1 0.975, M2 0.9, M2-L 0.925. Coverage over mappable rows, realized precision, in brackets:

| set | M0 | M1 | M2 | M2-L |
|---|---|---|---|---|
| A-dev (tuning) | 0.040 (0.951) | 0.266 (0.953) | 0.585 (0.951) | 0.213 (0.953) |
| A-test | 0.287 (0.969) | 0.367 (0.975) | 0.747 (0.971) | 0.616 (0.969) |
| A-test unseen | 0.071 (0.599) | 0.126 (0.770) | 0.492 (0.865) | 0.339 (0.837) |
| DC all | 0.118 (0.766) | 0.444 (0.942) | 0.633 (0.947) | 0.502 (0.959) |
| DC unseen | 0.009 (0.662) | 0.030 (0.905) | 0.377 (0.889) | 0.200 (0.873) |

Paired vendor-group bootstrap (1,000 draws), coverage gain, DC unseen: M1-M0 +0.020 [0.013, 0.031]; M2-M0 +0.367 [0.275, 0.468];
M2-M2-L +0.176 [0.094, 0.270]; M2-M1 +0.347 [0.257, 0.445]. M2 beats M0 in all three ledger-size buckets (DC unseen: <100 +0.353,
100-1k +0.388, >1k +0.382; the >1k bucket is one ledger). Bank-style variant (M2, DC): coverage 0.633 to 0.568 (drop 0.066), precision
0.947 to 0.919; DC unseen 0.377 to 0.351 (drop 0.025).
Household dev (476 rows, 209 unseen; train-CV thresholds, private): M2 minus M0 coverage unseen -0.158 [-0.229, -0.089], all rows -0.099
[-0.146, -0.059]; M2 precision 0.925 unseen, 0.979 all (M0 0.865, 0.955).

## 10. Expected vs actual

Realized precision is of the models in the comparison. Rule: any model below 0.93 on that set gives "calibration fail". Thresholds are fixed on all A-dev rows.

| # | Measure | Expected | Actual (95% CI) | Realized precision | Verdict |
|---|---|---|---|---|---|
| 1 | Usable sources | >= 2 | 2 (Delaware, DC) | n/a | pass |
| 2 | Mappable share | DC >= 0.80; Delaware >= 0.70 | A 0.819, DC 0.749 | n/a | A pass; DC below 0.80, above the 0.60 line |
| 3 | Map audit error | <= 0.05 | 0.053 then 0.019 after one revision | n/a | pass (G2) |
| 4 | M0 on DC unseen, coverage at 0.95 target | 0.15-0.40 | 0.009 | 0.662 | calibration fail; far below range |
| 5 | M1 - M0, DC unseen | +0.05 to +0.20 | +0.020 [0.013, 0.031] | M0 0.662, M1 0.905 | calibration fail; CI lower > 0, below range |
| 6 | M2 - M0, DC unseen | +0.10 to +0.30 | +0.367 [0.275, 0.468] | M0 0.662, M2 0.889 | calibration fail; above range |
| 6b | M2 - M2-L, DC unseen | +0.03 to +0.15 | +0.176 [0.094, 0.270] | 0.873, 0.889 | calibration fail; above range |
| 7 | M2 household dev, unseen and all rows vs M0 | gain >= 0 on both | -0.158 [-0.229, -0.089] and -0.099 [-0.146, -0.059] | unseen M0 0.865, M2 0.925; all M0 0.955, M2 0.979 | fail (losses; M0 unseen precision < 0.93) |
| 8 | Bank-style variant vs raw, DC, M2 | drop <= 0.05 | drop 0.066 (DC unseen 0.025) | 0.947 to 0.919 | expectation missed, below the 0.10 format-fragile bar; variant precision < 0.93 |
| 9 | A-test unseen, M2 - M0 | > 0 | +0.421 [0.310, 0.519] | M0 0.599, M2 0.865 | calibration fail; gain > 0 |

Gates: G1 pass; G2 pass; G3 integrity held (Decimal money, split disjointness, truth-blind features, no public rows in the repo, licences
recorded). G4: M2 not adopted (row 7 fails; row 6 is calibration-fail), keep M0 for household and record the public win.

## 11. Deviations and follow-ups

**Deviations.**
- **Regex bug, fixed before the audit 2 freeze.** A patch of mine turned `\b` in the family-override regexes into backspace characters, so
  those family overrides matched nothing in the intermediate revision (the Amazon/Walmart/Target/Uber rules among them). Found while applying
  the single permitted map revision; the regexes were repaired, the build re-run, and audit 2 and the freeze used the corrected map. The 0.7468
  and 0.7524 mappable shares reported for the intermediate revision were therefore invalid; audit 1 ran on the first draft, not affected.
- **Duplicate content.** 6.0% of Delaware and 7.9% of DC rows have identical content (unit, date, vendor, amount, label). Kept as plausible
  genuine repeats and made unique with an ordinal in `src_row_hash`; the plan's <= 0.1% duplicate check is therefore met by construction only.
- **Overrides.** The key-override list is the top-50 A-train payee keys plus 16 extra keys (66 total), and there are 14 family regexes, both
  beyond the plan's "top 50" text; coordinator-directed in the single permitted revision.
- **M0/M1 confidence scheme (my choice, not in the plan).** Household lookup = 1.0, A lookup tier = 0.999, gated synthetic lookup = 0.998, else
  the LR max probability; abstain = 0; a tunable threshold then gives coverage at 0.95 target. M1 adds A-train as one LR row per (mk2, category)
  at weight 1.0 plus a single-category lookup. Training weights for M2: synthetic 1, A-train sample 1, household 5 (untuned); synthetic
  stride-sampled at 4% (110,165 mappable rows), A-train sample 15% by payee group (37,989 mappable rows).
- **Seen definition.** `seen` = PM synthetic lookup, v7 pools, A-train and household-train keys (merchant_key_v2 of the descriptor cut to 50
  characters); the household keys were ORed in at evaluation, as specified.
- **Post-hoc, NOT pre-registered.** Because the all-rows A-dev thresholds did not hold precision on unseen vendors, I re-tuned thresholds on
  A-dev unseen rows only (still the tuning set). DC unseen: M0 0.011 (0.690), M1 0.116 (0.854), M2 0.274 (0.9295), M2-L 0.185 (0.880) as coverage
  (precision); gains M2-M0 +0.263 [0.188, 0.344], M1-M0 +0.105 [0.079, 0.139], M2-M2-L +0.088 [0.023, 0.163]; A-test unseen M2-M2-L +0.051
  [-0.027, 0.114]. Precision still below 0.93 for every model but M2, which sits at 0.9295. This changes no pre-registered verdict.
- **Step 6 (BC silver tier) skipped**, as instructed.
- **Bank-style variant.** DC test rows were rendered through `gen.render` (cardA/cardB, 25-character seller, store numbers, city tail), but
  ledger features were reused from the raw rows and thresholds were not re-tuned, so the precision drop is partly a threshold effect.
- **Other.** DC audit slices (5% + 5% of DC payee groups) are excluded from DC scoring; the household PM lookup keys needed household rows and
  were added only at step 7; 196 small units dropped; no unit was large enough to be split.

**Follow-ups.**
- **Calibration on unseen vendors.** Precision on unseen rows is 0.86-0.93, below the 0.95 target for every model; try unseen-aware
  calibration (isotonic or temperature scaling on A-dev unseen rows, or a seen/unseen-specific threshold) and re-measure on fresh data.
- **M0-first cascade.** Use M0 when its household lookup is confident and M2 otherwise, to keep the household result while gaining on public
  vendors. Needs fresh test data because DC is now spent: candidates are Delaware 2014-2023 (same payee-group split) and other states' p-card data.
- **A Canadian business source.** Still no transaction-level Canadian vendor+amount+date+category source; keep looking (design partners).
- **BC silver tier.** Claude-label the distinct BC merchant strings per merchant (training only, never scored) and run the M2+BC ablation.
- Report: `reports/public-business-ledgers.md`; journal entry in `notebook/` (2026-11-02).
