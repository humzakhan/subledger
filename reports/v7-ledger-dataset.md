# v7 ledger dataset report (aggregates only)

Plan: [`planning/plans/2026-11-02-v7-ledger-dataset.md`](../planning/plans/2026-11-02-v7-ledger-dataset.md). Date: 2026-11-02.
Everything below is synthetic-on-synthetic except the real-household comparisons, which use one household (1,294 train and
476 dev rows). No real descriptions, amounts or merchant names appear here. The dataset has not been tested on real business books.

## 1. What was built

| item | value |
|---|---|
| build | `F:/projects/finance-models-data/v7/full`, generator `v7-sim-1`, seed 7, 8 workers, 93 s wall, peak sampled RSS 3.06 GiB, 7.3 GB on disk |
| ledger records | 4,783 (4,000 requested, plus dropout copies): 3,822 business, 961 individual |
| rows | 5,049,391 (cap 6,000,000); 7,476,774 candidate pairs |
| rows by split | train 3,134,630; val 218,665; test_vendor 460,090; test_archetype 1,236,006 |
| ledgers by split | train 3,315; val 240; test_vendor 472; test_archetype 756 |
| archetypes | 15 business (B01-B15) and 4 individual (I1-I4); test_archetype = B11 daycare, B12 fitness studio, B13 auto repair |
| label layers | guide category (23 values; unmappable rows are `Other` with `guide_mappable=false`) and `biz_class` (23 values, `internal_transfer` added on 2026-11-02) |
| pair groups | 255,107: card_payment 101,662; transfer 37,886; payout_fee 85,363; chargeback 11,924; refund 6,828; loc_draw 5,487; loc_repay 5,136; reversal 821 (14.3% one-sided) |
| decoys | 19,393 equal-amount non-pair rows; 20% of ledgers also have a dropout copy |
| candidate-generation recall | card_payment 0.949, transfer 1.0, loc_draw 1.0, loc_repay 1.0, refund 0.990, reversal 0.949, chargeback 0.940, payout_fee 0.851 |

Individual profiles centre on the real-household rows-per-account-month targets; business ledgers use the YAML density times `density_scale` 0.3.

## 2. Gates

- **G1 (specs):** not re-assessed in this run; the specs were frozen in step 2.
- **G2 (fidelity):** passed. Recurrence and gap KS stayed below the 0.35 stop line (section 3). The shape-only fingerprint miss ships documented.
- **G3 (integrity), `check.py` on `full`: pass.**
  - Split disjointness by canonical payee group: 0 overlap, 0 wrong-side rows (25,966 train-side and 3,927 test-vendor groups).
  - All 255,107 pair groups balance within their recorded delta; all 53,176 card periods reconcile with unbroken opening/closing chains.
  - 0 non-Decimal money fields; features are truth-blind (0 recompute mismatches on 4 ledgers).
  - Determinism: two 20-ledger builds, 1 worker vs 8, have identical content hashes.
  - Not audited by `check.py`: absence of test groups from PM synthetic tiers; it was enforced in the stage-2 code (`stage2.py`).
  - Shortcut gap: **falsified** (section 5). Matcher rule: recorded deviation (section 6).

## 3. Fidelity (individual profiles I1-I4 vs real train, 93 real payee groups)

| held-out statistic | KS before fixes | after burst + density fixes | after D7 re-mix (fresh 200-ledger build, seed 10) |
|---|---|---|---|
| gap-CV | 0.392 | 0.214 | 0.195 |
| amount-CV | 0.194 | 0.152 | 0.125 |
| day-of-month spread | 0.144 | 0.131 | 0.146 |

Median gap-CV is 0.79 simulated against 0.975 real. The 0.214 gap-CV KS was accepted as a documented miss (target 0.20) before the re-mix.
Rows per account-month, p10 / p50 / p90 (individual profiles after fixes): chequing 14 / 20 / 26 against real 4.6 / 19 / 33 (7 real account-months);
credit card 15 / 31 / 57 against real 8.5 / 48 / 81 (26 real account-months). Card density is still low.

## 4. Fingerprint (v6 shape flags, English-account rows only, share of rows)

| flag | real | simulated | difference |
|---|---|---|---|
| digit | 0.369 | 0.258 | -11.1 pts (beyond the 10-pt falsified bound) |
| star | 0.128 | 0.077 | -5.1 |
| hash | 0.042 | 0.028 | -1.4 |
| url-like | 0.046 | 0.017 | -2.9 |
| province code | 0.136 | 0.154 | +1.8 |

Median descriptor length 22 characters against 29 real; median 3 tokens against 4. Shape-only misses ship documented under G2.

## 5. Shortcut gap (D7, cadence/amount-only HGB, guide category)

| side | accuracy | majority baseline | relative gap vs real |
|---|---|---|---|
| real household, merchant-grouped 5-fold CV | 0.376 | 0.342 | - |
| individual profiles, before re-mix | 0.595 | 0.185 | +58% |
| individual profiles, after the single re-mix | 0.520 | 0.197 | +38% (+0.143 absolute) |
| individual profiles after re-mix, trained on 1,035 rows (matched to real) | 0.537 | - | +43% |
| business ledgers, `test_vendor` (information only) | 0.621 | 0.365 | no real counterpart |
| business ledgers, `test_archetype` (information only) | 0.644 | 0.587 | no real counterpart |

Falsified (> +0.10 after the re-mix). Business archetypes keep their cadence structure by design. The re-mix lowered the gap but could not remove
it; a stronger setting on a 1,600-ledger trial build did not help (0.477 vs 0.468).

## 6. Matcher rule (v5 exact rule on synthetic test pairs)

Overall: precision 0.848, recall over all true groups 0.402 (0.506 on `test_vendor` alone), hard-decoy precision 0.502.

| pair type | rule recall |
|---|---|
| card_payment | 0.938 |
| transfer, loc_draw, loc_repay | 1.0 |
| refund, chargeback, payout_fee, reversal | 0.0 |

The exact-amount, different-account rule cannot match same-account or fee-banded types, which are about 60% of true groups. Recall under 0.50 is
therefore a property of the criterion, not broken data (candidate generation reaches 0.85 to 1.0 per type).

## 7. Usefulness (step 7, variant S)

Variant S is an HGB over the PM out-of-fold prior plus truth-blind ledger features, trained on a 10% synthetic train sample (313,006 rows);
real train supplies out-of-fold priors and thresholds; real dev is scored once. Details: `F:/projects/finance-models-data/v7/usefulness-public.md`.

| measure | expected (section 5) | actual (95% CI) | verdict |
|---|---|---|---|
| real dev, unseen merchants (209 rows), coverage gain | +0.05 to +0.20; falsified if CI lower <= 0 | PM 0.368 cov / 0.961 prec; S 0.201 / 0.976; gain -0.167 [-0.248, -0.089] | falsified |
| real dev, all rows (476), coverage gain | +0.01 to +0.08 (reported) | PM 0.723 / 0.988; S 0.506 / 0.992; gain -0.216 [-0.281, -0.159] | not met |
| independent business set (12 ledgers, ads rows excluded), coverage gain | > 0 | PM 0.232 / 0.776; S 0.547 / 0.957; gain +0.315 [+0.240, +0.400] | passes |
| `test_archetype` biz_class macro-F1, ledger features vs row-only | +0.10 or more (indicative) | 0.180 vs 0.368, gain -0.188 [-0.198, -0.177]; lighter HGB 0.556 vs 0.614 | not met |
| v5 rule: precision / recall / hard-decoy precision | >= 0.95 / 0.70-0.90 / < 0.80 | 0.848 / 0.402 / 0.502 | deviation (section 6) |

PM re-run with the original v6 tiers reproduces the quoted baseline (0.383 at 0.950 unseen; 0.729 at 0.986 all). The 180 ads-label-convention rows in
the independent set (labelled Professional services by the author, unmappable in our schema) are reported separately: PM covers 0.289 and S 0.150, all
wrong by construction.

Stage-2 S is not adopted.

## 8. What failed and why

- **Calibration from synthetic data.** Stage-2 top-1 accuracy on real train is 0.711 against PM's 0.641, so the ledger features help ranking. But
  probabilities learned on synthetic rows are over-confident on real rows: S reaches only 0.914 precision at its best real-train CV point (PM:
  0.983), so precision could not be matched and S's coverage fell below PM's. A PM-first, stage-2-fallback tier cannot hold PM's CV precision either.
- **Single-household real side.** The real data is one household of 1,294 train rows. The shortcut-gap comparison, the fidelity targets and the dev
  usefulness all rest on it, and chequing rows-per-account-month quantiles come from 7 account-months. The independent business set passes against
  a weak PM baseline and was written by a different synthetic author, so it does not measure real business books.
- **biz_class on unseen archetypes.** Ledger features hurt macro-F1 on `test_archetype`; the headline HGB was also unstable (learning rate 0.1 diverged
  on validation), so the number is indicative only.

## 9. Next steps

1. S+R: calibrate stage-2 on real train (fit with out-of-fold real priors) instead of thresholds alone.
2. Find public sample business statements to measure real business transfer.
3. A learned matcher for the same-account pair types (refund, chargeback, payout_fee, reversal).
4. Card density and digit-share fixes (card p50 31 vs 48; digit share 0.258 vs 0.369), and a more regular-structure re-mix for the shortcut gap.

## 10. Leftover build directories (deletable; not deleted)

Under `F:/projects/finance-models-data/v7/`: `det_w1`, `det_w8`, `smoke20`, `smoke20b`, `time200`, `time200b`, `time200c`, `time200d`.
(`cache` and `indep_biz` are inputs; keep them.)
