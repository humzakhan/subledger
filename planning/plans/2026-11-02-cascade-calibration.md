# M0-first cascade with unseen-vendor calibration, tested on fresh Delaware years

- Status: completed 2026-11-02: cascade not adopted (G1 precision fail; G2 insufficient fill rows)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet python-engineer subagents; Opus reviews
- Related: [public business ledgers plan](2026-11-02-public-business-ledgers.md) §11, [report](../../reports/public-business-ledgers.md),
  `experiments/public_ledgers/`

## 1. Problem

On unseen US business vendors the current categorizer (M0) auto-files ~1% of rows. Ledger-aware M2 auto-files 0.27-0.37, but
(a) its realized precision on unseen vendors was 0.86-0.93, below the 0.95 target, because thresholds were set on all A-dev rows,
mostly seen vendors; and (b) replacing M0 with M2 lost 0.10-0.16 coverage on household dev. DC is a spent test set.

## 2. First principles

A merchant lookup hit is near-certain and already right on households; M2's value is only where M0 abstains. So M2 should only
fill M0's abstentions (additive by construction: M0's covered rows and decisions are unchanged). The threshold for that fill-in
must be tuned on rows that look like the deployment case (lookup misses on vendors not in any training tier), otherwise it is too loose.
Older Delaware years contain many payee groups that never appear in 2023-10+ data, so they are unseen by every model, fresh, and
labelled by the same frozen map.

## 3. Decisions

- **D1 Cascade C.** For each row: (1) if M0's confidence comes from a lookup tier (household lookup 1.0 or gated synthetic lookup .998,
  i.e. conf >= .998), output M0; (2) else if M2 conf >= t_fill and M2's prediction is not Other, output M2; (3) else if M0 conf >= t_M0,
  output M0; (4) else abstain. t_M0 is the prior eval's threshold for the scored domain: thr['M0'] (A-dev) for public sets, hthr['M0']
  (household train CV) for household dev, both reused unchanged. Coverage can never fall below M0's. M0 predictions of Other count as
  abstentions (as in apply_t). Report step-1, step-2 and step-3 rows separately (coverage, precision). "M0-abstain rows" in D2 means
  rows missing M0's lookup tier.
- **D2 t_fill.** Grid as `thresholds_grid()`, target precision 0.95, measured on rows where M0 abstains and the row is unseen
  (prior `seen` definition). Tuned twice: (i) A-dev unseen M0-abstain rows; (ii) household train merchant-fold CV M0-abstain rows
  (reuse prior fold refits). Deployed t_fill = max(t_i, t_ii) (stricter wins; one threshold ships). No isotonic/temperature step
  (rejected: extra moving part; threshold is the only lever that changes the realized-precision gap in this setup).
  If either side is infeasible, t_fill = 0.995 (grid max), record which side; cascade not adopted; F still scored once for reporting.
  Tuning and scoring use the same Other-as-abstention rule as apply_t.
- **D3 Fresh test F.** Delaware rows 2019-10-01..2023-09-30 (4 windows), same endpoint, parser and frozen `label_map.yaml`
  (sha 6314e252...). Ledgers = unit x 12-month window starting each Oct 1, same build rules. Scored rows = **F-new**: payee groups
  (`payee_group()`) that never occur in Delaware 2023-10+ (any split) or in DC. Rows of other groups stay in ledgers as context and
  are not scored. Primary slice: F-new unseen rows; secondary: all F-new rows.
  F rows are written only under fresh/, with split='F', m2_prior_sample=false, and are never read by load_public(). seen for F uses
  frozen sets: PM synthetic lookup, pools, A-train mk2 from the existing 2023-10+ data, and household train mk2 keys (same union as
  evaluate.py line 302). Report counts of F-new rows whose mk2 is in A-train or household keys. F tests fresh vendors inside Delaware
  units already seen in training; it is not a new-entity test like DC. Secondary ungated slice: F-new unseen rows from units with no
  A-train ledger, with its row count.
- **D4 Household dev** is scored with the same deployed t_fill (no separate threshold). M0 alone is the baseline.
- Rejected: other states (no source passed the licence/field gate on 2026-11-02); reusing A-test (results already seen).

## 4. Scope and constraints

In: download/parse/build F, cascade eval, report, plan close-out, STATUS.md update. Out: new models, map changes, BC tier.
Privacy: household rows read only in-process; stdout and committed files are counts/metrics only; holdout never opened; nothing
real leaves the machine. F labels/map are never edited after seeing F. Budget: ~1 hour wall clock. Local desktop execution allowed.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Expected |
| --- | --- |
| F-new rows (mappable) | 40k-200k; >= 2k payee groups |
| F-new unseen: M0 coverage | 0.00-0.05 |
| F-new unseen: cascade coverage | 0.15-0.35, realized precision 0.92-0.96 |
| F-new unseen: cascade - M0 coverage | +0.12 to +0.30, CI lower bound > 0 |
| Household dev all: cascade - M0 coverage | +0.00 to +0.05 (sanity: cannot be negative by construction) |
| Household dev all: cascade realized precision | >= 0.94 |
| t_fill binding side | household side (t_ii >= t_i) more likely than not |

Falsified if cascade precision on F-new unseen < 0.93 or its coverage gain CI includes 0.

## 6. Procedure

1. Download Delaware rows with trans_dt in [2019-10-01, 2023-10-01) to `v7/public_ledgers/fresh/raw/` (same download.py logic,
   new window args); parse; build rows + ledgers + ledger features for F with the frozen map; write F-new mask and counts. Check:
   map sha unchanged, no F row has a payee group in A/DC.
2. Refit M0 full and M1 full with fit_m on identical inputs; refit M2 with the prior chosen config (hgb.M2.chosen in eval-public.json),
   no re-grid, from the cached priors1.npz mix; plus the 5 household merchant-fold refits. Equivalence check before scoring F: refit
   M2 on A-dev reproduces prior a_dev_thresholds.M2 t and tune stats, and DC_unseen M2 coverage/precision match eval-public.json to
   4 dp. If not, stop and record a deviation. Then score F.
3. Tune t_fill per D2; record t_i, t_ii, feasibility.
4. Score F-new (unseen, all) and household dev: coverage, realized precision, vendor-group bootstrap CIs (1000) for cascade - M0.
5. Write `v7/public_ledgers/fresh/eval-cascade.{md,json}` (public) and `private/lab/v7/cascade-eval.json` (household); fill §9-11.

## 7. Acceptance gates

- **G1 (public):** F-new unseen cascade realized precision >= 0.94 (point) and vendor-group bootstrap lower bound >= 0.90, and
  cascade - M0 coverage CI lower bound >= 0.10.
- **G2 (household):** household dev fill rows (cascade-covered rows whose decision differs from M0's) precision >= 0.93, counted only
  if >= 30 such rows (else 'insufficient' = not passed); and all-rows cascade precision >= M0 all-rows precision - 0.005.
- Adopt cascade C as the categorizer decision rule iff G1 and G2 pass. On failure: record it, do not re-tune on F.

## 8. Deliverables

`experiments/public_ledgers/fresh.py` (or added subcommands), eval md/json, this plan completed, report section, notebook entry,
STATUS.md scoreboard update; one commit on main, pushed.

---

## 9. Results (filled after execution)

- F (fresh/): 672,847 API rows (count matched), 668,562 rows in 989 ledgers, 539,361 mappable; F-new 117,343 rows (93,820 mappable,
  45,559 payee groups); F-new unseen mappable 49,747. Map sha 6314e252... unchanged. Runtime: build 2m44s, cascade eval 8m10s.
- Equivalence: M0/M1 refit equals cached priors (drift 0.0); A-dev M2 t 0.90 with identical tune stats; DC_unseen M2 0.3766 / 0.889 exact.
- Thresholds: t_i 0.955 (feasible, 33,302 rows), t_ii 0.900 (feasible, 1,066 rows), t_fill 0.955 (public side binds). t_M0 0.99 public, 0.695 household.

| Slice | Rows | M0 cov / prec | Cascade cov / prec [CI] | Cov gain [CI] | Step 1/2/3 cov (prec) |
| --- | --- | --- | --- | --- | --- |
| F-new unseen (primary) | 49,747 | 0.072 / 0.937 | 0.303 / 0.874 [0.822, 0.915] | +0.231 [0.206, 0.255] | 0.036 (0.955) / 0.262 (0.868) / 0.005 (0.623) |
| F-new all | 93,820 | 0.049 / 0.896 | 0.615 / 0.962 [0.947, 0.975] | +0.565 [0.536, 0.591] | 0.028 / 0.582 / 0.004 |
| F-new unseen, no A-train unit (ungated) | 816 | 0.025 / 0.900 | 0.129 / 0.914 [0.827, 0.977] | +0.104 [0.054, 0.194] | 0.010 / 0.116 / 0.003 |
| Household dev all | 476 | 0.790 / 0.955 | 0.792 / 0.955 | +0.002 [0.000, 0.007] | 0.546 (1.0) / 0.130 (0.984) / 0.116 (0.709) |

Household metrics: `private/lab/v7/cascade-eval.json` (local). Public: `v7/public_ledgers/fresh/eval-cascade.{json,md}` (local).

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| F-new rows (mappable) | 40k-200k; >= 2k groups | 93,820; 45,559 groups | hit |
| F-new unseen M0 coverage | 0.00-0.05 | 0.072 | miss (higher) |
| F-new unseen cascade cov / prec | 0.15-0.35 / 0.92-0.96 | 0.303 / 0.874 | coverage hit, precision miss |
| Cascade - M0 coverage | +0.12 to +0.30, CI lb > 0 | +0.231 [0.206, 0.255] | hit |
| Household dev all gain | +0.00 to +0.05 | +0.002 | hit |
| Household dev cascade precision | >= 0.94 | 0.955 | hit |
| t_fill binding side | household more likely | public (0.955 vs 0.900) | miss |
| G1 | - | precision 0.874 < 0.94, lb 0.822 < 0.90 | **fail** |
| G2 | - | 1 differing row (< 30) | **insufficient = fail** |

Falsified per §5 (precision < 0.93). The fill step held 0.95 on A-dev unseen (2023-10+) but realized 0.868 on older-year unseen
vendors: M2 confidence does not transfer across time/vendor mix, so a threshold tuned on one unseen slice is not a calibration. The
cascade fixes the household loss (it no longer changes household decisions) but adds nothing there either.

## 11. Deviations and follow-ups

- Step 1 used the literal `conf >= .998` (1,904 F rows are high-confidence LR, not lookup hits). Tuning set (ii) = household train CV
  rows with M0 conf < .998, no extra unseen filter. Equivalence checked on A-dev and DC only. F existing-group set built from full
  parsed files (stricter F-new); A-train seen keys from `split_of('A', pg) == 'train'` on parsed 2023-10+ rows.
- Step 1 ran before the r2 review fixes were applied; r2 changed no step-1 rule except the seen/source tagging, which matched r2.
- Follow-ups: (1) calibrate M2 on a multi-period unseen pool (e.g. isotonic over several years of unseen vendors) and test on another
  held-out period; (2) investigate why older-year fill precision drops (label-map drift vs vendor mix); (3) Canadian business source.
  DC and Delaware F are now both spent as tests for this cascade.
