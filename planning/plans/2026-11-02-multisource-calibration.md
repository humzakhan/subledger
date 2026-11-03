# Multi-source confidence calibration for M2, tested on fresh Delaware 2014-2019

- Status: frozen r2 (Opus-high review fixes applied 2026-11-02; F2 data build ran before r2, nothing scored)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet python-engineer subagents; Opus reviews
- Related: [cascade plan](2026-11-02-cascade-calibration.md) (§9-11), [public ledgers plan](2026-11-02-public-business-ledgers.md),
  `experiments/public_ledgers/{evaluate,fresh,cascade_eval}.py`

## 1. Problem

The cascade's M2 fill threshold, tuned to 0.95 on 2023-10+ unseen Delaware vendors, realized 0.868 on 2019-2023 unseen vendors
(cascade precision 0.874 on F-new unseen, G1 fail). Raw M2 max-probability is not a stable confidence across periods/sources.

## 2. First principles

A threshold tuned on one slice can only be trusted on slices with the same confidence-to-accuracy relation. With three already-spent
unseen-vendor slices (A-dev 2023+, F-new 2019-23, DC 2023+) we can fit a confidence model across them and *require* the chosen
threshold to hold on each slice when that slice is held out. If no threshold holds everywhere, the confidence is not portable and the
fresh test should not be spent.

## 3. Decisions

- **D1 Calibration pool (fitting only, never scored as test).** Unseen, mappable rows that miss M0's lookup tier (M0 conf < .998)
  from three sources: S_A = A-dev unseen (2023-10+), S_F = F-new unseen (2019-10..2023-09), S_DC = DC unseen (excluding DC audit
  slices). A 4th check-only source S_H = household train merchant-fold CV rows missing the lookup tier (as t_ii in the prior plan).
  M0/M1/M2 are refit exactly as in cascade_eval.py (equivalence check must pass again).
  S_A = split=='dev' mappable, ~seen (incl. household keys), M0 conf < .998 (= sel_i). S_F = F-new mappable, ~seenF, M0 conf < .998.
  S_DC = split=='test_dc' mappable, ~seen, M0 conf < .998. All recomputed in-process after the refit; row counts reported. Payee
  rows/months = existing `count`/`months_present`; ledger rows = new count by ledger_id (load ledger_id for F/F2).
- **D2 Confidence model K.** Logistic regression (sklearn, C=1.0, class_weight=None) predicting `M2 top-1 == gold` from: M2 top-1 prob,
  top1-top2 margin, M2 predicted category (one-hot), log1p(rows of this payee in its ledger), log1p(distinct months of this payee in its
  ledger), log1p(ledger rows). Sample weights make each source's total weight equal. Gold = frozen map label; U rows excluded.
  Before scoring any row (LOSO held-out, S_H, household dev, F2), clip each K feature to the [min, max] of the pooled public fit rows;
  report the clipped share per slice.
- **D3 LOSO check.** For each held-out s in {S_A, S_F, S_DC}: fit K_s on the other two; t_s = smallest t in thresholds_grid()
  whose source-weighted precision on the two fitting sources (K_s scores, Other = abstain) is >= 0.95; record K_s realized
  precision/coverage at t_s on s. LOSO passes iff every held-out realized precision >= 0.93 with coverage > 0. Final K = fit on all
  three; t_K = smallest t at which final-K precision >= 0.95 on each of S_A, S_F, S_DC separately. S_H is check-only: report final-K
  precision/coverage at t_K (if >= 30 covered rows); it never sets t_K.
- **D4 Early stop.** If LOSO fails, no t_K exists, or the final K at t_K covers < 0.10 of the pooled step-2 rows, stop:
  do not download/score the fresh test; record the result and go to the suggester-only fallback report (D6) on the pool via LOSO.
- **D5 Cascade C2.** Per row: (1) M0 lookup tier (conf >= .998) -> M0; (2) else K(M2) >= t_K and M2 pred != Other -> M2;
  (3) else M0 conf >= t_M0 (domain threshold from the prior eval, unchanged) -> M0; (4) else abstain.
- **D6 Suggester metric (reported, not gated).** On scored rows not auto-filed, top-3 accuracy of M2 (gold in M2's top 3).
- **D7 Fresh test F2.** Delaware trans_dt in [2014-05-01, 2019-10-01) via the same fresh.py pipeline and frozen label_map.yaml
  (sha 6314e252...); ledgers = unit x Oct-1 12-month windows (first window partial). Rows split='F2', m2_prior_sample=false, written
  only under `fresh2/`. Scored = F2-new: payee groups absent from all Delaware 2019-10+ rows and DC. Unseen = not seen (frozen sets)
  and mk2 not in household train keys. Secondary ungated slice: F2-new unseen in units with no A-train ledger.
  Rows in the partial 2013-10..2014-09 window (data starts 2014-05) are built as context but excluded from all scored slices.
  G1 tests temporal portability within Delaware; source portability rests only on the S_DC LOSO result.
- Rejected: isotonic on top-1 prob alone (it cannot use ledger/margin signals and is what failed in spirit); per-source thresholds
  (the app cannot know the source).

## 4. Scope and constraints

In: refit, K, LOSO, F2 build (download may run before K results; it is scored only if D4 passes), C2 eval, close-out, STATUS update.
Out: model retraining beyond the refit, map edits, new sources. Privacy: household rows in-process only; stdout and committed files
counts/metrics only; holdout never opened; nothing real leaves the machine. Local desktop execution allowed. Budget ~1 hour.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Expected |
| --- | --- |
| LOSO feasible on all 3 public slices | yes (p ~ 0.6) |
| t_K binding slice | S_F or S_DC (older/other-source) |
| F2-new unseen mappable rows | 30k-150k |
| F2-new unseen: M0 coverage | 0.03-0.10 |
| F2-new unseen: C2 coverage / precision | 0.12-0.28 / 0.93-0.96 |
| C2 - M0 coverage on F2-new unseen | +0.08 to +0.22 |
| Household dev all: C2 - M0 coverage | -0.01 to +0.02 |
| Top-3 accuracy, not-auto-filed F2-new unseen | 0.65-0.85 |
| G1 pass | ~50% |

Falsified if C2 precision on F2-new unseen < 0.93 or D4 early-stops.

## 6. Procedure

1. Build F2 (D7) with `fresh.py` generalized by window args/output dir; checks as in the cascade plan (map sha, no F2-new group in
   later Delaware/DC, prior data files unchanged). Counts only.
2. Refit M0/M1/M2 + equivalence check (as cascade plan step 2). Compute M2 probs and K features on S_A, S_F, S_DC, S_H.
3. Fit K, run LOSO (D3), apply D4. Record each LOSO t, feasibility, held-out coverage.
4. If D4 passes: score F2-new unseen (primary), F2-new all, secondary slice, household dev with C2 and M0; vendor-group and ledger (unit x window)
   cluster bootstraps (1000 each; G1 lower bounds use the smaller of the two) for C2 precision and C2-M0 coverage; step-1/2/3 breakdown; D6 top-3.
5. Write `v7/public_ledgers/fresh2/eval-calib.{json,md}` (public) and `private/lab/v7/calib-eval.json` (household); fill §9-11.

## 7. Acceptance gates

- **G0 (pre-test):** D4 passes. Fail -> stop, F2 unscored, not adopted.
- **G1 (public):** F2-new unseen C2 precision >= 0.94 (point), bootstrap lower bound >= 0.90, C2-M0 coverage CI lower bound >= 0.08.
- **G2 (household):** household dev all-rows C2 precision >= M0 precision - 0.005 (coverage >= M0 by construction; reported, not
  gated). Differing rows: precision >= 0.93 if >= 30 rows; if < 30, G2 = 'no-harm only' (relaxed from the cascade plan's
  insufficient = fail) and any adoption is stated as public-ledger evidence only, household benefit unmeasured.
- Adopt C2 iff G0, G1, G2 pass. Never re-tune on F2.

## 8. Deliverables

Code under `experiments/public_ledgers/` (`calib_eval.py`, fresh.py window args), eval md/json, this plan completed, report addendum,
notebook entries, STATUS.md update; one results commit on main, pushed.

---

## 9. Results (filled after execution)

## 10. Expected vs actual

## 11. Deviations and follow-ups
