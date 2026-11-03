# rc2 cross-validation and dev check (aggregates only)

Plan: [rc2](../planning/plans/2026-11-03-rc2-categorizer-matcher.md) (frozen 975be30). Datasheet: [rc2](../docs/datasets/rc2.md). Counts and rates only; no real content.

**Scale warning.** Grouped-by-mk2 CV never fires the real lookup: every validation merchant is a first occurrence. CV rows below are unseen-merchant coverage on household train (1,294 rows, 389 merchants), Claude-policy labels, nested/cross-fitted selection (thresholds, gates and weights from inner CV only). Dev (476 rows, not fresh, looked at at least 6 times) is a regression check. There is no fresh evaluation. The holdout was not opened or scored.

Configurations tried: 1155 threshold/gate/weight evaluations, 250 LR fits (5 outer x 4 inner folds).

## Grouped CV on train (unseen-merchant scale)

| arm | coverage | precision | CP lower | group-weighted cov / prec | singleton cov / prec (n=207) | CV-projected overall |
| --- | --- | --- | --- | --- | --- | --- |
| A0 | 0.1082 (140/1294) | 0.9929 | 0.9608 | 0.1346 / 0.9809 | 0.1594 / 0.9697 | 0.6085 |
| A0p | 0.5000 (647/1294) | 0.9923 | 0.9821 | 0.3762 / 0.9863 | 0.3527 / 0.9863 | 0.7805 |
| A0p_nl | 0.4088 (529/1294) | 0.9868 | 0.9729 | 0.3209 / 0.9760 | 0.3092 / 0.9844 | 0.7405 |
| A1 | 0.2403 (311/1294) | 0.9936 | 0.9770 | 0.1834 / 0.9720 | 0.2271 / 0.9574 | 0.6665 |
| A1p | 0.5054 (654/1294) | 0.9908 | 0.9801 | 0.3891 / 0.9802 | 0.3671 / 0.9737 | 0.7829 |
| A3 | 0.4946 (640/1294) | 0.9922 | 0.9819 | 0.3806 / 0.9865 | 0.3671 / 0.9868 | 0.7781 |

CV-projected overall = 0.561 + 0.439 x unseen coverage (dev seen share 267/476, seen assumed fully covered). A projection, not a measurement.

Paired cluster bootstrap (by mk2, 1,000) of coverage gain over the better of A0/A0p (here A0p):

| arm | rows gain [95%] | group-weighted gain [95%] |
| --- | --- | --- |
| A0p_nl | -0.0912 [-0.1783, -0.0144] | -0.0553 [-0.0824, -0.0290] |
| A1 | -0.2597 [-0.3731, -0.1681] | -0.1928 [-0.2392, -0.1432] |
| A1p | +0.0054 [+0.0008, +0.0122] | +0.0129 [+0.0000, +0.0283] |
| A3 | -0.0054 [-0.0307, +0.0192] | +0.0044 [-0.0174, +0.0270] |

## Dev (not fresh), arms frozen from train-only inner CV, scored once each

| arm | all cov / prec [CP lower] | unseen (209) cov / prec [CP lower] | seen (267) cov / prec |
| --- | --- | --- | --- |
| A0 | 0.6155 / 0.9966 [0.9811] | 0.1244 (26) / 1.0000 [0.8677] | 1.0000 / 0.9963 |
| A0p | 0.7101 / 0.9852 [0.9658] | 0.3397 (71) / 0.9437 [0.8620] | 1.0000 / 0.9963 |
| A0p_nl | 0.7269 / 0.9884 [0.9707] | 0.3780 (79) / 0.9620 [0.8930] | 1.0000 / 0.9963 |
| A1 | 0.6176 / 0.9966 [0.9812] | 0.1292 (27) / 1.0000 [0.8723] | 1.0000 / 0.9963 |
| A1p | 0.7101 / 0.9852 [0.9658] | 0.3397 (71) / 0.9437 [0.8620] | 1.0000 / 0.9963 |
| A3 | 0.7500 / 0.9692 [0.9455] | 0.4306 (90) / 0.8889 [0.8051] | 1.0000 / 0.9963 |

Paired dev coverage gain vs A0p (95% cluster bootstrap):

| arm | all | unseen |
| --- | --- | --- |
| A0 | -0.0945 [-0.1263, -0.0630] | -0.2153 [-0.2850, -0.1542] |
| A0p | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| A0p_nl | +0.0168 [+0.0039, +0.0330] | +0.0383 [+0.0093, +0.0708] |
| A1 | -0.0924 [-0.1250, -0.0599] | -0.2105 [-0.2792, -0.1481] |
| A1p | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| A3 | +0.0399 [+0.0172, +0.0644] | +0.0909 [+0.0411, +0.1485] |

Selection (frozen rule, CV coverage among arms passing every criterion): **A0p**. A1p is the CV-best arm (+0.005 rows, +0.013 group-weighted) but gains 0.000 on dev because the places tier adds no dev row; A3 gains on dev but its unseen silent precision is 0.889 (< 0.90). No new lever passed G3. A0 (the rc1 equivalent) reproduces the earlier aG fold result (140/139).

## Places features

Distinct real keys 558; any candidate 64; mapped to a guide category at score >= 0.85: 31 (0.056); descriptor-only 28 (0.050), the cleaned key adds 4 more mapped keys. Lexicon-source exact matches with real keys: train 8 of 389, dev 6 of 270. In the frozen dev fit the places gate kept 3 categories.

## Matcher (all 1,770 work rows; rule candidates = 30; gold 26, model-labelled, not human-reviewed)

- Rule: tiebreak 22 TP / 4 FP / 4 FN; abstain 22 TP / 0 FP / 4 FN. Non-gold rule candidates 4, one-sided records 49 (same-account hard negatives never enter the generator).
- Metric 1, preselected (rule-unique AND p >= t): t=0.5 / 0.8 / 0.95 each 22 TP, 0 FP, 0 on one-sided legs.
- Metric 2, equal-lag tie groups (2 components, 4 gold pairs, 8 candidates): tiebreak 0/4 correct, LightGBM ranking 4/4, abstain 0/4, show-all-tied contains the gold in 4/4 (mean 4.0 candidates per group). Greedy ranking over all candidates: 26 TP / 0 FP / 0 FN.
- Metric 3, recall@3: model 26/26, rule order 26/26.
- Order invariance: 20/20 row shuffles identical (rule and candidate set).
- Caveat: 4 gold pairs in 2 tie components; leave-component-out; the ranking uses the same 6 hashed folds. Evidence of a tie-breaking signal, not a proof.
