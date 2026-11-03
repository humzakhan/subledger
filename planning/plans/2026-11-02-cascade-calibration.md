# M0-first cascade with unseen-vendor calibration, tested on fresh Delaware years

- Status: frozen r2 (Opus-high review fixes applied 2026-11-02; step 1 data build ran before r2 but no scoring)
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

## 10. Expected vs actual

## 11. Deviations and follow-ups
