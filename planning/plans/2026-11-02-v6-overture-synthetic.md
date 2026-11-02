# v6 Overture-grounded synthetic transactions for the categorizer

- Status: approved by Opus-high review with changes (applied, see "Review changes"); awaiting user go
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Sol (generator code, fictional-only inputs), Claude (real-data fitting/scoring), user (holdout)
- Related: research folder `F:/projects/finance-models-data/research/dataset-2026-11-02/` (BRIEF, R1–R5,
  P0-overture, SYNTHESIS); real baseline plan `2026-11-02-v5-realfull-train.md`; memory notes on v3.1/v5 stops.

## 1. Problem

Real gold has 1,770 work rows (1,294 train / 476 dev), 4 accounts, 558 merchant keys. 18% of rows and 57% of
merchants are seen once. The best real-only categorizer (arm aG) covers 10.8% of train rows in merchant-grouped
CV at precision 0.993 (every CV-held-out row is an unseen merchant); the oracle ceiling at p>=0.95 is 0.372.
v5 round 1 reported dev unseen-merchant coverage 0.043. Unseen-merchant coverage is the bottleneck. Two earlier
synthetic attempts did not transfer (renamed merchants per split, gibberish descriptors, synthetic-only matcher
precision 0.10).

## 2. First principles

- At inference the categorizer sees one descriptor (plus amount, sign, account type). Its only route to an unseen
  merchant is (a) the merchant's *name* carrying category evidence (BOULANGERIE, PHARMACY, PETRO, SUSHI) or (b) a
  known brand/processor token. Synthetic data can only help by teaching name→category for **real** merchant names
  rendered the way banks render them. Fake names teach nothing transferable (v3.1 lesson).
- Overture holds 1.63M real CA names (323k QC) and 13M US names with categories. That is the transferable signal.
  It lacks online/subscription merchants (13% of real rows); the v5 lexicon (3,112 brands) covers those.
- Labels come from the merchant's category through a reviewed map. Label quality is bounded by that map (Oyen:
  boundary noise is the damaging kind), so ambiguous Overture categories are excluded, not guessed.
- Realism that matters is descriptor *shape* (length, uppercase ASCII, store numbers, city/province tail, 14%
  processor `*`) and merchant *mix* (row-share weighted, Dining 33.6%). Household cadence never reaches a per-row
  classifier, so there is no persona simulator.
- Synthetic data can raise coverage; it cannot certify precision. Only real rows score anything.
- Matcher: the exact rule + 1:1 already gives 10/10 dev, 0 FP. A synthetic suggest tier cannot show measurable gain
  on 10 positives, and synthetic-only matcher precision was 0.10. **Matcher is out of this plan.**

## 3. Decisions

1. **Data version v6** for every artifact of this generation (unified-version rule).
2. **Merchant pool:** Overture CA (`canada_build.duckdb`, 1.63M; not `build.duckdb`, which has 28k CA) + v5 lexicon
   brands; US sample optional (lexicon covers US chains). Names are never renamed. Overture release pinned:
   2026-10-21.0.
3. **Category map:** Overture category → the 22 guide categories (guide v1 / taxonomy-v0, `docs/category-guide.md`
   @ a3b2d24; `Other` and mixed → EXCLUDE). Two independent blind Sonnet passes, each given the guide verbatim;
   agreement-only kept; disagreements → EXCLUDE. Committed to `experiments/v6/overture_map.json` with the agreement
   rate. Agreement measures consistency only; accuracy is measured by the row-weighted spot check (G1).
4. **Row-share-weighted sampling:** per-category targets from the real *train* category mix, each tail class gets
   min(2,000, 3 × its real-share row count) rows;
   training applies class weights so the effective synthetic prior equals the real-train mix. Zipf merchants within
   category, chains upweighted by location count.
5. **Renderer:** field-based (seller name, optional processor prefix, store id, city, province) through 1–2 bank
   profiles; ASCII uppercase fold by default; name 25 / city 13; SQ 20-char rule; processor share fit to the real
   share. Frozen pattern list in code; no LLM writes rows (Xu 2406.14541).
6. **Fit targets from real TRAIN only** (1,294 rows; dev never used for fitting or for city/region choices),
   stored privately at `private/lab/v6/targets.json`. Sol receives a schema with fictional defaults only; Claude
   fills in real targets. Tolerance: each shape share within ±5 points, length medians within ±3 chars; plus a
   30-row eyeball audit by Claude. Renderer iterations max 2.
7. **Arms (categorizer), all through the same nested U-selected threshold procedure:**
   R = real-only (aG); O = R + raw Overture names (fold, uppercase, cut 25) as low-weight rows (renderer control);
   M = R + rendered synthetic rows (real weight sweep); P = R + synthetic-derived merchant-key lookup tier, gated
   per category by U>0 in inner CV. Synthetic sizes {50k, 200k}; 1M only if 200k beats 50k by >= 0.02 coverage.
8. **Selection** on merchant-grouped CV over real train (U = correct − 19·wrong); dev scored once for R and the
   chosen arm on the same rows (paired); holdout scored once by the user. Dev is a confirmation set (seen twice).
9a. **Generality (user, 2026-11-02):** the user's statements are one sample; the product must categorize other
   people's and businesses' spending, including merchants that can never be matched exactly. Therefore: (i) the
   synthetic category mix is a 50/50 blend of the real-train mix and a broad prior (StatCan household spending
   shares for persons + CRA T2125 expense lines for sole proprietors/small businesses), not the user's mix alone;
   (ii) every guide category gets coverage, including ones absent from the sample; (iii) the generalizing signal is
   category-bearing name tokens and Overture categories, not exact merchant lookup; (iv) an extra *breadth* report
   on a synthetic merchant-disjoint, region-disjoint and bank-profile-disjoint held-out split (precision/coverage
   per category). Breadth numbers are indicative only; real rows remain the only acceptance evidence.
9. Rejected: CTGAN/TabDDPM (no evidence they preserve descriptor text); LLM-written transactions (Xu); fake brand
   names (v3.1); Overture place-count sampling (C1); accents in descriptors (C2, 0.6% real); personas and matcher
   synthesis (no signal reaches the evaluated metric).

## 4. Scope and constraints

- In scope: signal pre-check, map, generator, v6 synthetic categorizer dataset (pilot 50k, then 200k, maybe 1M),
  categorizer retrain, aggregate reports. Local CPU/GPU only (GPU <= ~90%). No spend, no uploads.
- Real rows and real-derived targets never go to Sol/Luna or the web.
- Holdout never read or tuned on. Models trained on real rows stay private (D-009).
- Generated data: `F:/projects/finance-models-data/v6/`; real-derived: `F:/projects/finance-models-data/private/lab/v6/`.

## 5. Expected outcomes (pre-registered, do not edit after start)

"Unseen" = merchant-grouped CV-held-out rows on train; on dev, rows whose mk2 is not in train. R(t*) = baseline
R re-run through the same nested U-selected procedure with the extended grid (value filled in step 0 before any
synthetic arm is scored, and frozen).

| metric (real) | baseline | expected best arm | falsified if |
|---|---|---|---|
| pre-check: CV-held-out train rows with exact/fuzzy Overture CA name match | — | 15–35% | < 10% → stop |
| pre-check: rows with a mapped category-bearing token | — | 20–40% | < 10% → stop |
| train grouped-CV coverage (= unseen coverage) | R(t*) | R(t*) + 0.10 to + 0.25 | gain < +0.05 |
| train grouped-CV precision | R(t*) prec | >= 0.95 | < 0.95 |
| dev coverage, paired vs R | R dev | > R dev | <= R dev |
| dev precision | R dev | >= 0.95, Wilson lower >= 0.92 | lower < 0.92 |
| dev unseen coverage (mk2 not in train) | R dev unseen | +0.10 or more | gain < +0.03 |
| M − O coverage | — | >= +0.02 (renderer earns its place) | < +0.02 → cut renderer, ship O if it passes |
| synthetic fingerprint fit | — | all shares within ±5 pts | any share > 10 pts off after 2 iterations |
| map agreement (two blind passes) | — | 0.75–0.90 | < 0.65 |
| row-weighted label error (spot check, n=60) | — | <= 3% | Wilson upper > 10% |

If the 50k pilot misses the CV gain gate, stop and report; no larger build.

## 6. Procedure

0. **Baseline + pre-check (Claude, private, counts only):** run R through the nested procedure → freeze R(t*).
   Count CV-held-out train rows matching an Overture CA name (exact after fold, then fuzzy) and rows carrying a
   category-bearing token. Count real-train rows whose likely Overture category falls in EXCLUDE. Gate G0.
1. **Map:** export Overture category list with counts (no real data) → two blind Sonnet passes with the guide →
   agreement map. Row-weighted spot check: 60 rendered (name, label) synthetic rows sampled by synthetic share,
   reviewed by the user (about 5 min). Gate G1.
2. **Targets (Claude, private):** recompute fingerprint on train only, plus category by account type, store-id and
   city-tail shares, amount quantiles all categories → `private/lab/v6/targets.json`.
3. **Generator (Sol):** `experiments/v6/gen.py` given map + target *schema with fictional defaults* + Overture paths
   + lexicon; deterministic seed; outputs categorizer rows + receipt with input hashes. Claude runs it with the
   real targets. Pilot 50k.
4. **Fit (Claude):** fingerprint synthetic vs targets; <= 2 renderer iterations; 30-row eyeball audit. Gate G2.
5. **Train/select:** arms R/O/M/P at 50k on real-train grouped CV; gate G3; then 200k (and 1M per rule 7).
6. **Dev once** for R and the chosen arm (paired), with slices: dev mk2 overlap with the synthetic pool vs train
   overlap; dev unseen split in-pool vs not-in-pool; number of configurations searched. Gate G4. Fit final on all
   real + synthetic → `models/v6/categorizer-<arm>` (private).
7. Report, plan results, journal, memory; commit and push; user runs `realfull_holdout_score.py` on holdout.

## 7. Acceptance gates

- G0 both pre-check shares >= 10%; else stop (Overture cannot carry the signal) and report.
- G1 map agreement >= 0.65 and row-weighted spot-check Wilson upper error <= 10%; else redo map once, then stop.
- G2 fingerprint within tolerance and audit finds no gibberish; else iterate (max 2), then stop.
- G3 pilot CV: coverage >= R(t*) + 0.05 at precision >= 0.95; else stop, keep R.
- G4 dev: chosen arm's Wilson lower precision >= 0.92 AND dev coverage > R dev coverage on the same rows; else ship R.

## 8. Deliverables

`experiments/v6/{overture_map.json, gen.py, fingerprint.py, train_v6.py}`, private `targets.json`, v6 dataset +
receipt, `reports/v6-synthetic.md` (aggregates only), models under `models/v6/` (private), this plan completed.

## Review changes (Opus 5.5 high, 2026-11-02)

1. Same operating point: all arms through one nested U-selected procedure; baseline R(t*) frozen in step 0.
2. "Unseen" defined consistently; dev unseen = mk2 not in train; v5 dev unseen 0.043 noted.
3. G4 requires paired dev coverage > R and Wilson lower >= 0.92 (no shipping a worse model).
4. Tail floor capped at 3× real share and class weights restore the real prior; renamed "row-share weighted".
5. Map: guide given verbatim, row-weighted spot check with Wilson bound, 22 categories + Other/EXCLUDE reconciled,
   Overture release pinned.
6. Targets from train only, stored privately; Sol gets fictional defaults only.
7. Signal pre-check (G0) before any build.
8. Arm O (raw Overture names) isolates the renderer.
9. Dev overlap slices and configuration count reported; dev called a confirmation set.
Optional cuts adopted: matcher deferred, personas cut, sizes {50k, 200k} (+1M rule), 1–2 bank profiles, US optional,
2 renderer iterations max.

---

## 9. Results (filled after execution)

(pending)

## 10. Expected vs actual

(pending)

## 11. Deviations and follow-ups

(pending)
