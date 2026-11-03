# rc1 not-fresh benchmark (not fresh: used for selection)

Counts and aggregates only. Every table below is **not fresh**: the household dev split, F2 and the work-split matcher gold were used for
selection or tuning. Artifacts: `household-cat-rc1`, `business-cat-rc1` (D-011 + B0), `matcher-rc1`; see their manifests under `private/lab/models/rc1/`.

## Household categorizer, dev (476 rows) - not fresh: used for selection

| slice | coverage | CP95 | precision | CP95 |
| --- | --- | --- | --- | --- |
| all | 276/476 = 0.5798 | [0.5341, 0.6246] | 275/276 = 0.9964 | [0.98, 0.9999] |
| seen | 267/267 = 1.0 | [0.9863, 1.0] | 266/267 = 0.9963 | [0.9793, 0.9999] |
| unseen | 9/209 = 0.0431 | [0.0199, 0.0802] | 9/9 = 1.0 | [0.6637, 1.0] |

## Business categorizer, F2 months 7-12, D-011 - not fresh: used for selection

Refit equivalence pass: True. Cells are share / precision; cluster-bootstrap 95% in brackets (silent, review).

| run | slice | rows | memory | lookup | review | silent | ask share / top3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| d011+none | all | 394173 | 0.5741/0.9986 | 0.0728/0.784 | 0.225/0.968 [0.9654, 0.9703] | 0.6469/0.9745 [0.9701, 0.9783] | 0.1281/0.878 |
| d011+none | new_unseen | 55017 | 0.4019/0.9976 | 0.0449/0.9607 | 0.2355/0.9279 [0.919, 0.935] | 0.4467/0.9939 [0.9913, 0.9958] | 0.3177/0.86 |
| d011+B0 | all | 394173 | 0.6225/0.9987 | 0/- | 0.2478/0.9699 [0.9676, 0.972] | 0.6225/0.9987 [0.9983, 0.999] | 0.1298/0.879 |
| d011+B0 | new_unseen | 55017 | 0.4086/0.9976 | 0/- | 0.2715/0.9358 [0.9279, 0.9421] | 0.4086/0.9976 [0.9962, 0.9986] | 0.3199/0.8609 |
| d011+B1 | all | 394173 | 0.6225/0.9987 | 0/- | 0.2632/0.9713 [0.9692, 0.9732] | 0.6225/0.9987 [0.9983, 0.999] | 0.1144/0.8754 |
| d011+B1 | new_unseen | 55017 | 0.4086/0.9976 | 0/- | 0.2715/0.9358 [0.9279, 0.9421] | 0.4086/0.9976 [0.9962, 0.9986] | 0.3199/0.8609 |

Row-level Clopper-Pearson (B0, all; rows are correlated within clients, so the bootstrap is primary): {"silent_precision": {"k": 245038, "n": 245357, "rate": 0.9987, "cp95": [0.9985, 0.9988]}, "review_precision": {"k": 94723, "n": 97663, "rate": 0.9699, "cp95": [0.9688, 0.971]}, "ask_top3": {"k": 44963, "n": 51153, "rate": 0.879, "cp95": [0.8761, 0.8818]}}

## Matcher rule on the work split - not fresh: used for selection

Variants are order-independent. The pair-rows-order line is order-dependent and superseded: it only reproduced 26/26 under one input order.

| variant | set | pred | gold | TP | FP | FN | precision CP95 lb | recall CP95 lb |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tiebreak | all_work_rows | 26 | 26 | 22 | 4 | 4 | 0.6513 | 0.6513 |
| tiebreak | dev | 10 | 10 | 9 | 1 | 1 | 0.555 | 0.555 |
| abstain | all_work_rows | 22 | 26 | 22 | 0 | 4 | 0.8456 | 0.6513 |
| abstain | dev | 9 | 10 | 9 | 0 | 1 | 0.6637 | 0.555 |
| order dependent superseded | all_work_rows | 26 | 26 | 26 | 0 | 0 | 0.8677 | 0.8677 |
| order dependent superseded | dev | 10 | 10 | 10 | 0 | 0 | 0.6915 | 0.6915 |

## Gate G1

| check | result |
| --- | --- |
| household_dev_coverage_0.580 | True |
| household_dev_precision_0.996 | True |
| household_276_275_of_476 | True |
| business_refit_eq_pass | True |
| business_B0_silent_0.623_at_0.9987 | True |
| business_B0_review_0.248_at_0.970 | True |
| business_B0_ask_top3_0.879 | True |
| business_B0_equals_prior_counts | True |
| matcher_26_of_26_0fp_order_dependent_superseded | True |
| all_pass | True |
