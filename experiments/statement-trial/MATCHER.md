# Matcher source repair

Root cause: 12 separate world payments had identical observable inputs; other counterparts were labeled negative.
Future world fixtures vary amounts/dates. Existing stored worlds are not rewritten; this run samples existing non-fixture payment/transfer links.
Source: `synthetic/v3-pilot.before-world-r7`, read-only. Outputs: `synthetic/matcher-scratch/`. Active TK-124 world untouched after routing clarification.
Guards: unordered pair deduplication, conflicting-label rejection, registered-counterpart exclusion, and observable feature/label collision rejection.
Rows retain source/row IDs, accounts and signed direction. Model features use source type, account equality/types, direction, amount/date differences and descriptor similarity; opaque identities are not fitted.
Private-mix builder uses extracted PDF evidence, explicit row identities/account mapping and the same guards; patched but not run.
Public positives: identifiable exact-value same-currency transfers/payments, at most seven weekday business days apart. FX/partial/ambiguous assignment are outside this smoke.
12 positives per household; up to 5 hard and 4 easy negatives. Defensible negative shortages are recorded, never fabricated.
Task pairs: train 1783, val 233, test 357, OOD 466.

| Split | P | R | F1 | Hard-negative FPR | Positive / hard-negative n |
| --- | ---: | ---: | ---: | ---: | ---: |
| val | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 24 / 116 |
| test | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 36 / 178 |

Public guards: {'pair_label_conflicts': 0, 'linked_negative_pairs': 0, 'feature_label_conflicts': 0, 'duplicate_pairs_removed': 0}. Source checks and trainer guards completed; private/world code received syntax authoring checks only.
Offline LightGBM fit/evaluation wall: 0.301s. Model saved in `models/matcher-v3.joblib`; hashes/provenance in `reports/smoke_match.json` and `tasks/matcher/manifest.json`.
No LLM/categorizer run, private processing, commits or pushes.

## R7 integrated release
Registered FX, partial refunds, delayed payments and repeated-amount positives now accompany deliberate near misses. TK-122 pair/feature/label guards are retained. Canadian bank-calendar lags, amount ratio and currency pair are inference-visible features; case metadata is evaluation-only.
The final public matcher has 5,928 pairs. Test P/R/F1: 95.12% / 97.50% / 96.30%; hard-negative FPR 1.02%. Full per-scenario and negative-pattern metrics, including weak FX/partial-refund slices, are in the active pilot reports/smoke_match.json. Model: models/matcher-v4.joblib.

## Descriptor correction candidate (unpublished)
Matcher contract v5 labels every hard negative within ten calendar days, regardless of exact amount/descriptor similarity. Distant lookalikes are easy; shortages remain explicit. Final independent check: 3,780 world/public hard pairs, max gap 10, zero violations. Test P/R/F1 95.18% / 98.75% / 96.93%; hard-negative FPR 1.45%. Partial-refund test hard FPR remains 4/18. Full val/test/OOD scenario and negative-pattern metrics: candidate reports/smoke_match.json.
