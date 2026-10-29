# Step 4 local run: aggregate results

Authorized Windows desktop / WSL run with `~/statement-trial/.venv/bin/python -I`.
No commits. One local inference request at a time. No real content, model
prompts or model outputs were displayed to the cloud agent. Real labels
remain provisional; no real human review was performed by this task.

## Ledgers

| Account alias | Work | Holdout | Total | Merged PDF+CSV | PDF only | CSV only | Ambiguous secondary ref |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| amex-credit-card | 1252 | 245 | 1497 | 1320 | 0 | 177 | 21 |
| tangerine-credit-card | 436 | 345 | 781 | 0 | 781 | 0 | 0 |
| tangerine-chequing-01 | 22 | 12 | 34 | 0 | 34 | 0 | 0 |
| tangerine-chequing-02 | 152 | 76 | 228 | 0 | 228 | 0 | 0 |

Ledger balance assertions: **45/45 PDF statements pass**,
across **54 account sections**. Exact Decimal arithmetic; zero tolerance.
CSV-only cycles have no invented balance assertion. Secondary-reference
ambiguity retains transaction multiplicity and both source references.
Cards use debit-positive signs; chequing uses credit-positive signs.
Chequing posting dates are absent on 262 rows; transaction dates remain
the explicit fallback. Missing currencies remain unresolved.

## Category counts by account

| Category | amex-credit-card | tangerine-credit-card | tangerine-chequing-01 | tangerine-chequing-02 |
| --- | ---: | ---: | ---: | ---: |
| Income | 4 | 11 | 13 | 12 |
| Internal transfer | 0 | 0 | 14 | 72 |
| Credit card payment | 38 | 24 | 7 | 42 |
| Groceries | 89 | 62 | 0 | 3 |
| Dining & coffee | 541 | 188 | 0 | 15 |
| Transportation | 131 | 168 | 0 | 0 |
| Fuel | 16 | 9 | 0 | 0 |
| Shopping & retail | 138 | 99 | 0 | 9 |
| Housing | 5 | 0 | 0 | 0 |
| Utilities & telecom | 10 | 14 | 0 | 5 |
| Subscriptions & software | 216 | 26 | 0 | 0 |
| Entertainment | 45 | 17 | 0 | 1 |
| Travel | 61 | 26 | 0 | 0 |
| Health & pharmacy | 34 | 17 | 0 | 0 |
| Personal care | 3 | 5 | 0 | 0 |
| Education | 0 | 0 | 0 | 0 |
| Insurance | 0 | 0 | 0 | 18 |
| Fees & interest | 17 | 9 | 0 | 0 |
| Government & taxes | 1 | 1 | 0 | 1 |
| Gifts & donations | 22 | 10 | 0 | 0 |
| Professional services | 2 | 0 | 0 | 0 |
| Cash & ATM | 0 | 0 | 0 | 13 |
| Other | 124 | 95 | 0 | 37 |

## Method and confidence

| Account alias | Rule | Model (two passes) | Low | Med | High |
| --- | ---: | ---: | ---: | ---: | ---: |
| amex-credit-card | 55 | 1442 | 376 | 178 | 943 |
| tangerine-credit-card | 42 | 739 | 267 | 85 | 429 |
| tangerine-chequing-01 | 8 | 26 | 19 | 0 | 15 |
| tangerine-chequing-02 | 122 | 106 | 55 | 0 | 173 |

- Category AND merchant agreement: **1851/2313 (80.03%)**.
- Category agreement: **2086/2313 (90.19%)**.
- Merchant agreement: **2031/2313 (87.81%)**.

Work review: **661 rows** = 496 low-confidence + 165 stratified sample.
Holdout review: **678 rows**, every holdout transaction.
Each non-low-confidence work stratum contributes ceil(10%), so small strata
raise the realized sample rate. All disagreements force low confidence.
Neither a label nor agreement is evaluation gold without human review.

Local inference request time: **1412.20 seconds (23.54 minutes)**.  
Model stage wall time including server startup/shutdown: **1446.29 seconds (24.10 minutes)**.  

The paused work-only attempt used 294.28 inference seconds.
Recorded completed inference requests including that attempt: **1706.48 seconds (28.44 minutes)**.
It was archived after a work-only metadata check identified two distinct
deposit accounts inside the chequing PDFs. Ledgers were separated and
the same prompts were rerun after fictional verification. No holdout
classification had started in the paused attempt.

## Candidate matches

| Type | Matched pairs | Ambiguous pairs | Out-of-coverage rows | Unmatched rows | Ambiguous transactions |
| --- | ---: | ---: | ---: | ---: | ---: |
| payment | 32 | 8 | 25 | 1 | 10 |
| transfer | 10 | 1 | 0 | 64 | 2 |
| refund | 7 | 0 | 0 | 16 | 0 |

Matches require equal absolute amounts and a directed 0–7 day lag. Multiple
candidates stay explicit; scores are ranking heuristics, not probabilities.
A unique candidate is not human-verified. Coverage comes from statement
periods. Earlier card payments outside chequing coverage are counted as
out_of_coverage. Confirmed currency conflicts reject links; unresolved
currency remains explicit. A refund older than the seven-day matching
window stays unmatched.

## Files written

Under `finance-models-data/private/real-v1/`:

- `ledger/amex-credit-card.csv` and `.jsonl`
- `ledger/tangerine-credit-card.csv` and `.jsonl`
- `ledger/tangerine-chequing-01.csv` and `.jsonl`
- `ledger/tangerine-chequing-02.csv` and `.jsonl`
- `ledger/receipt.json`
- `labels/categories.jsonl`
- `labels/review.csv`
- `labels/review_holdout.csv`
- `labels/matches.jsonl`
- `labels/categorization-freeze.json`
- `labels/model-checkpoints.jsonl`
- `labels/category-report.json`
- `labels/match-report.json`

The paused work attempt is retained privately in `step4-work-attempt-01/`.

Implementation: `ledger_common.py`, `ledger.py`, `categorize.py`,
`apply_review.py`, `match.py`, and the backward-compatible structured
extension in `localmodel.py`. Fictional exercise: `fictional_step4.py`.
Aggregate renderer: `step4_report.py`. Contract/runbook: `LEDGERS.md`.
Human review imports were exercised on fictional inputs only. Real
review corrections and reviewed holdout gold await the user.
