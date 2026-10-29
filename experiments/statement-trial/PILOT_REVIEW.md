# Pilot review â€” final-pass synthetic world

## What changed

Prior r7 is invalid because its descriptors were gibberish; this review covers the newly published final-pass world.

## What was built

- 24 households, 144 accounts, 65,691 transactions, 4,293 statement cuts, and 3,963 statement truths.
- Renders: 3,414 PDFs, 1,204 captures, 4,285 CSVs, and 652 packages. Verification passed with zero round-trip failures; the Gate 5 set was 809/809 exact.
- Public task counts:

| Task | Train | Val | Test | OOD test | Total |
|---|---:|---:|---:|---:|---:|
| LLM | 2,000 | 128 | 269 | 197 | 2,594 |
| Categorizer | 49,771 | 4,803 | 7,524 | 3,593 | 65,691 |
| Matcher | 3,425 | 419 | 612 | 689 | 5,145 |

Private tasks-mix (train): LLM 3,065; categorizer 7,140; matcher 106 (26 linked positives, 40 hard negatives, 40 easy negatives); self-pairs 0; negative maximum gap 10 days. Variants: 145 used, 20 skipped; leakage guard 165/165.

## Pilot gates 1â€“8

The plan defines the gates in Â§6 and orders the work in Â§8.

| Gate | Status | Evidence |
|---|---|---|
| 1. Truth integrity | **Blocked** | World/render verification passed; human rendered-text judging remains deferred. |
| 2. Coverage | **Pass** | World verifier passed; published coverage checks passed. |
| 3. Split hygiene | **Pass** | Household, merchant, descriptor, matcher-split, and retained-row guards passed. |
| 4. Realism | **Marginal / fail** | Published with â€œmarginal: 4 real accounts / 17 comparison groupsâ€; shape JS remains unresolved. |
| 5. Extractor transfer | **Pass** | 809/809 real-like statements exact; no field mismatches or unassigned words. |
| 6. Model smoke | **Blocked** | The available LLM smoke used the earlier world. Retraining on this world is pending. |
| 7. Real holdout usefulness | **Blocked** | Owner review is needed for `real-v1/labels/review.csv` and `review_holdout.csv`. |
| 8. End to end | **Blocked** | Real holdout processing and reconciliation remain gated on reviewed labels and Gate 7. |

## Realism

The deterministic realism suite passed **32/32 gates**, with none failed or unevaluable. Descriptor plausibility passed across 65,691 transactions; the hard-negative-tight gate passed across 4,098 pairs with a 10-day maximum gap.

| Calibrated Gate 4 metric | Before | After |
|---|---:|---:|
| Account-month AUC | 0.735 | 0.752 |
| Row-shape AUC | 0.752 | 0.721 |

The release is labelled â€œmarginal: 4 real accounts / 17 comparison groups.â€ The report clarifies that the calibrated subset itself has 8 comparison groups. Shape JS remains high: **0.67 credit card / 0.74 chequing**. These realism gaps remain unresolved.

## Smoke results

The LLM smoke was trained on the earlier, invalid r7 descriptor world. Its scores are not current-world evidence; retraining on the final-pass tasks is pending.

Categorizer is now an honest benchmark: **98.48% overall test accuracy** and **76.17% on held-out merchants** (449 examples).

Matcher test overall: precision 98.75%, recall 98.75%, F1 98.75%, hard-negative false-positive rate 0.34%.

| Test scenario | Precision | Recall | F1 | Hard-negative FPR |
|---|---:|---:|---:|---:|
| Ordinary transfer (36 positives) | 97.30% | 100% | 98.63% | 1.09% |
| Delayed payment (18 positives) | 100% | 100% | 100% | 0% |
| Same-amount candidates (18 positives) | 100% | 100% | 100% | 0% |
| Converted FX (2 positives) | 100% | 50% | 66.67% | Not evaluable |
| Partial refund (6 positives) | 100% | 100% | 100% | 0% |

## Known weaknesses and full-build fixes

- Remove household-ID tokens such as `H00044`, found in about 0.7% of descriptors.
- Make reference numbers appended to bank boilerplate realistic; this pattern appears in about 5% of descriptors (for example, â€œPAYROLL #6743â€ and â€œPAYMENT THANK YOU 5â€).
- Descriptor-shape JS remains unresolved at 0.67/0.74.
- Gate 4 is marginal on a small real sample. The calibrated AUC is near 0.75, while only four real accounts inform the comparison.
- Matcher FX recall is 50% on two test positives; expand FX and partial-refund evaluation cases.
- The earlier-world LLM smoke must be rerun after retraining on final-pass tasks.

## Proposed full-build recipe

Use the plan ceiling: 1,000 households, about 80,000 synthetic statements, at most 10,000 rendered PDFs, about 990 real-anchored variants (33Ã—30), up to 20,000 LLM examples, 3 million categorizer rows, and 300,000 matcher pairs. Scaling 65,691 transactions across 80,000 truths gives about **1.33 million transaction rows**.

Render verification took 359 seconds for 3,963 truths. Linear scaling to 80,000 truths gives about **2 hours for verification only**; generation and task-building time is not in these reports. The pilot render output occupied about 380 MB. At 10,000 PDFs and the pilot mix, the document estimate is about **1.1 GB**; scaling every truth at the pilot artifact rate gives about **7.7 GB**, before tasks, checkpoints, and temporary files.

Before scaling, remove household-ID tokens, make appended reference numbers realistic, and continue reducing descriptor-shape JS.

## Decisions for the owner

1. Review both label files locally so Gate 7 can proceed.
2. Accept a marginal Gate 4 (AUC â‰ˆ 0.75 on small real n) to start the full build?
3. Set the descriptor-shape JS target to apply after the listed descriptor fixes are measured.

## Fictional samples from the final-pass world

Ledger row:

```text
2021-07-06 | 2021-07-06 | LARCH COFFEE MONTRÃ‰AL QC | -35.35 CAD | purchase
```

LLM task excerpt (first 15 lines):

```text
Extract all visible metadata, summary fields and complete transactions.
Page 1 excerpt; only this excerpt is available.
Printed header context for interpreting row dates only:
<date_context>
Identifiant Compte Date comptable Date opÃ©ration Devise LibellÃ© Montant
</date_context>
<document>
Identifiant  Compte      Date comptable  Date opÃ©ration  Devise  LibellÃ©                           Montant
h00036-t0002728 h00036-a0 10/01/2020     10/01/2020      CAD     PRODUCT ACCOUNT FEE                -4,00
h00036-t0002743 h00036-a0 10/01/2020     10/01/2020      CAD     PAIE4386                           2230,79
h00036-t0002768 h00036-a0 10/01/2020     10/01/2020      CAD     SQ *CLOVE COFFEE 5692 OTTAWA       -0,73
h00036-t0002841 h00036-a0 10/01/2020     10/01/2020      CAD     9217-5807 QUEBEC INC               -4,99
h00036-t0002783 h00036-a0 10/02/2020     10/01/2020      CAD     SNOWBERRY 2498 REGINA SK            -1,65
h00036-t0002798 h00036-a0 10/02/2020     10/02/2020      CAD     CEDAR THEATRE                       -9,59
h00036-t0002874 h00036-a0 10/02/2020     10/01/2020      CAD     ASPEN MARKET VANCOUVER BC           -1,90
```

Matcher hard-negative pair (three calendar days apart):

```text
DEBIT  -4.39 USD  2020-09-28  FOXHOLLOW#1522 TORO
CREDIT +4.11 USD  2020-09-25  PAYMENT THANK YOU
Label: negative; hardness: hard; date gap: 3 days
```

Sources: pilot results from `final_pass_handoff.json` and linked reports; recipe ceilings from `V3_PLAN_REAL.md`; descriptor rates as supplied; examples from the published synthetic world. The current-world handoff marks LLM retraining as not run.



