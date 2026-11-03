# Public business ledgers report (aggregates only)

Plan: [`planning/plans/2026-11-02-public-business-ledgers.md`](../planning/plans/2026-11-02-public-business-ledgers.md). Date: 2026-11-02.
Full tables: `F:/projects/finance-models-data/v7/public_ledgers/eval-public.md` (local, not in repo). No public or household rows, descriptions,
amounts or merchant names appear here.

Data attribution: State of Delaware, State Employee Credit Card Transactions (Public Domain); Government of the District of Columbia, Office of
Contracting and Procurement, Purchase Card Transactions, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), used here as a
test set with aggregates only. Retrieved 2026-11-02, window 2023-10-01 to 2026-09-30.

## Headline

- The current categorizer (M0) covers about 1% of unseen US business vendors (DC unseen coverage 0.009 at its 0.95-target threshold, with
  realized precision 0.66).
- Ledger-aware M2 reaches 0.27 to 0.38 coverage on the same unseen DC vendors at 0.89 to 0.93 precision (0.377 at precision 0.889 with the
  pre-registered thresholds; 0.274 at 0.9295 with thresholds re-tuned post hoc on A-dev unseen rows).
- Ledger features add a measurable gain (M2 minus M2-L on DC unseen +0.176 [0.094, 0.270]; +0.088 [0.023, 0.163] post hoc), but no model
  reaches the 0.95 precision bar on unseen vendors. M2 is not adopted: household dev coverage drops (unseen -0.158, all rows -0.099) and every
  public comparison row is a calibration fail.

## What was built

Delaware (A, 574,920 rows) and DC (B, 107,104 rows) p-card transactions became 951 ledgers (677,492 rows) in the v7 format; labels come from a
category-level MCC-to-guide map (frozen, sha256 `6314e252ae2c287ef70aef82589996ee9df7aad7fb8749cbbbf4df5be183df4f`; independent audits: non-U
error 5.3%, then 1.9% after one revision). Mappable share: A 0.819, DC 0.749. Splits: A by payee group (train 435,244 / dev 59,913 / test
76,111 rows), DC entirely test. Labels describe the merchant, not the purchase, and both sources share the MCC vocabulary.

## Results (coverage over mappable rows, realized precision in brackets; A-dev thresholds, target 0.95)

| set | M0 | M1 | M2 | M2-L |
|---|---|---|---|---|
| A-dev (tuning) | 0.040 (0.951) | 0.266 (0.953) | 0.585 (0.951) | 0.213 (0.953) |
| A-test | 0.287 (0.969) | 0.367 (0.975) | 0.747 (0.971) | 0.616 (0.969) |
| A-test unseen | 0.071 (0.599) | 0.126 (0.770) | 0.492 (0.865) | 0.339 (0.837) |
| DC all | 0.118 (0.766) | 0.444 (0.942) | 0.633 (0.947) | 0.502 (0.959) |
| DC unseen | 0.009 (0.662) | 0.030 (0.905) | 0.377 (0.889) | 0.200 (0.873) |

Coverage gains with paired vendor-group bootstrap 95% CIs on DC unseen: M1-M0 +0.020 [0.013, 0.031]; M2-M0 +0.367 [0.275, 0.468];
M2-M2-L +0.176 [0.094, 0.270]. A-test unseen M2-M0 +0.421 [0.310, 0.519]. M2 beats M0 in all three ledger-size buckets (rows per month
< 100, 100-1k, > 1k), so the gain is not confined to dense ledgers (the > 1k bucket is a single ledger). Bank-style rendering of DC
descriptors lowers M2 coverage by 0.066 (DC unseen 0.025) and precision from 0.947 to 0.919.

## Section 5 verdicts

Rows 4, 5, 6, 6b and 9 are all "calibration fail" (a compared model's realized precision is below 0.93); row 7 (household dev) fails on
coverage loss; row 8 misses its 0.05 expectation but stays under the 0.10 format-fragile bar; rows 1 and 3 pass; row 2 passes for Delaware
and misses 0.80 for DC (0.749). G4: M2 is not adopted; keep M0 for household and record the public win.

## Limits and next steps

US government p-cards in USD with no income side, no Canadian bank formats and no small-business mix; this is not evidence of bank coverage.
The post-hoc unseen-threshold supplement was not pre-registered. Follow-ups: calibration on unseen vendors; an M0-first cascade tested on fresh
data (Delaware 2014-2023, other states), since DC is now spent; a Canadian business source; the BC silver tier.

## Addendum 2026-11-02: M0-first cascade on fresh Delaware years

Plan [2026-11-02-cascade-calibration](../planning/plans/2026-11-02-cascade-calibration.md). On 49,747 unseen fresh-vendor rows, the cascade
raised coverage from 0.072 to 0.303 (+0.231 [0.206, 0.255]) at realized precision 0.874 [0.822, 0.915], below the 0.94 gate; household dev
was unchanged (+0.002). Not adopted. The tuned fill threshold did not transfer across periods.

## Addendum 2026-11-02: multi-source calibration (early stop)

Plan [2026-11-02-multisource-calibration](../planning/plans/2026-11-02-multisource-calibration.md). A confidence model over M2 failed the
leave-one-source-out check (held-out precision 0.917 / 0.893 / 0.641 against 0.93), so fresh Delaware 2014-2019 was not scored. M2's top-3
contains the right category for 0.72-0.87 of the rows it does not auto-file.

## Addendum 2026-11-02: per-client three-tier simulation

Plan [2026-11-02-per-client-tiers](../planning/plans/2026-11-02-per-client-tiers.md). On fresh Delaware 2014-2019 clients (months 7-12):
silent 0.837 at 0.964 precision, review 0.064 at 0.961, ask 0.099 with top-3 0.863; per-client M2 silent tier 0.935 (not adopted);
business lookup 0.784. Memory cut questions by 57%. Labels are merchant-code derived, so memory precision is an upper bound.
