# Local ledgers, provisional categories and candidate links

This step runs on the authorized Windows desktop through WSL using
`/home/humza/statement-trial/.venv/bin/python -I`. No commits are made. Real
descriptions, account identifiers, amounts, model requests and model responses
stay in local processes and private files. Console output contains only fixed
labels, account aliases, category names, counts, timing and pass/fail. Exceptions
emit only their type and a fixed stage ID; no traceback or exception text.

The code was developed and exercised with entirely fictional inputs first.
`fictional_step4.py` builds a temporary fictional extraction tree under the
synthetic data directory, exercises merging and failure guards, classifications,
cadence, matching ambiguity/coverage, Excel escaping and human review imports.
Its `--model` option also exercises both prompts on 16 invented transactions.
Each prompt returned valid structured output and the expected category for all
16; canonical merchant agreement was 7/16. This small plausibility exercise is
not an accuracy measurement on real transactions.

## Commands

```sh
PY=/home/humza/statement-trial/.venv/bin/python
CODE=/mnt/f/projects/finance-models-lab/experiments/real-extract
"$PY" -I "$CODE/ledger.py"
"$PY" -I "$CODE/categorize.py"
"$PY" -I "$CODE/match.py"
```

All commands accept `--root`; default is
`/mnt/f/projects/finance-models-data/private/real-v1`. There is one coordinator
process and at most one local llama-server process, with one inference request
at a time. The model binds to loopback; its stdout/stderr are discarded, and the
client bypasses proxy settings. No hosted inference is used. No new dependencies
or models are installed by this step.

## Ledger contract

`ledger.py` reads the manifest and extraction JSON artifacts, checks their
source identity and split, and writes CSV and JSONL for each account alias:

- `ledger/amex-credit-card.{csv,jsonl}`
- `ledger/tangerine-credit-card.{csv,jsonl}`
- `ledger/tangerine-chequing-01.{csv,jsonl}`
- `ledger/tangerine-chequing-02.{csv,jsonl}`
- `ledger/receipt.json`: manifest, extraction, implementation and output hashes;
  account counts and individual statement assertion results.

Cards keep **charges positive, credits negative**. Chequing keeps **money in
positive, money out negative**. Exact `Decimal` arithmetic from input strings
checks the sum against closing minus opening for every PDF account section;
there is zero monetary tolerance. CSV-only cycles have no invented balances.
Missing currencies remain null. FX original/posted amounts and printed rates
are kept separately; no conversion is inferred.

The transaction ID is SHA-256 of the version, source-folder account alias and primary source
row ID. A PDF row is primary where present, otherwise a CSV row. IDs are stable
for the same source set and rule version. They are not promised stable if a
CSV-only cycle later acquires a PDF. Source references retain the file ID,
row ID/index, format and source hash. The receipt also hashes extraction files.

Paired cycles require exact date/Decimal-amount multiset equality. Repeated
transactions keep their multiplicity. Equal-date/equal-amount rows first pair by
normalized exact description, then by source order. Indistinguishable repeats
or unresolved remaining multiple options set `merge_ambiguous=true`; this concerns
which secondary source row is attached, not whether a transaction is removed.
No unpaired row is silently discarded to make a paired cycle pass.

Rows are ordered by posting date, falling back to transaction date, with stable
tie breakers. `date_basis` documents this. Missing posting dates remain null;
the fallback is not a fabricated posting date. `posted_date_source_ref` identifies
whether a paired CSV supplied an otherwise missing date. Section IDs are kept,
including multiple printed chequing sections; no account number is needed in
the exported ledger. Canonical JSONL preserves original text. CSV text cells
that could execute Excel formulas receive an apostrophe escape.

The work-only metadata inventory found two distinct deposit-account identities
inside the `tangerine/chequing` source folder. They receive separate `-01` and
`-02` aliases, assigned by sorted opaque identity hashes. Numeric account identity
normalization and comparison happen locally; the ledger account field uses only
the opaque alias. Original private descriptions remain verbatim, so the ledger
files remain sensitive. No account number enters console output. The receipt
records only the opaque hash-to-alias map.
This mapping is frozen from work metadata, and holdout sections must match it.
Recurrence and cross-account matching use these separate accounts. Transaction
IDs remain tied to the source-folder alias and row, so partitioning does not
change them. The first incomplete work classification attempt was stopped and
archived in `step4-work-attempt-01/` before the corrected run; no holdout inference
had started, and no prompt was changed.

## Provisional taxonomy-v0

`categorize.py` uses the exact 23-category list in the task. Generic rules cover
card-payment prefixes, interest, fees, rewards, ATM, transfer prefixes and payroll.
Chequing BILL PAYMENT alone is insufficient evidence of a card payment; explicit
card/payment wording is required. Rules contain no observed merchant names.
Bank/product terms are limited to the banks named in the task and generic card
terms. Rule merchant labels are fixed generic names, not invented counterparties.

Other rows go through `localmodel.classify(..., structured=True,
prompt_variant=0|1)`. The original category-only classify API is preserved.
Each real model-classified transaction is submitted twice, in input order, with
description, sign and account type only. Amounts, dates and holdout membership
are not supplied to the model. Batches contain at most eight rows and at most
2,400 description characters. Descriptions longer than 1,200 characters are
truncated for inference, explicitly flagged, and forced to low confidence.
The original full description stays in the private ledger and review CSV.

The JSON schema requires merchant name, allowed category and low/med/high
confidence. The client checks the returned length, keys, types and enums too.
Descriptions are untrusted data, never instructions. Merchant cleanup is a model
prediction; code does not pretend that schema conformance verifies its accuracy.
The second prompt is separately phrased and does not receive the first answer.
Category or normalized merchant disagreement forces low confidence; otherwise
the lower of the two confidences is used. The first answer remains the primary
prediction and the second is preserved as `alternate` in private labels.

`is_refund` is determined from account sign and generic refund/reversal wording,
excluding payments, transfers and income. `is_fx` comes from preserved extracted
FX evidence. `is_business_candidate` is a provisional flag for professional
services or explicit generic business/professional wording; it is not a tax
determination. `is_recurring` is computed from at least three distinct dates in
a regular run for the same normalized merchant, account, category and split.
Cadence windows in days: weekly 5–9, fortnightly 11–17, monthly 26–35, quarterly
80–100, yearly 350–380. Only participating dates are marked. Unknown merchants,
transfers, card payments and ATM groups are excluded. This is a conservative
candidate flag, not proof of a subscription.

The code, prompt/rule versions, taxonomy and ledger receipt are frozen before
classification, including before any holdout classification. Work is processed
before holdout. The code never adapts a rule or prompt from real outputs. Work
and holdout recurrence are computed separately. An interrupted run can resume
only with the identical frozen code, ledger and model hash; completed per-item
prompt calls are privately checkpointed. Existing final labels/review queues are
protected from accidental replacement.

Private labeling files:

- `labels/categories.jsonl`: txn ID, split, merchant/category/confidence, method,
  flags, agreement results, alternate answer, versions and model SHA-256.
- `labels/categorization-freeze.json`, `labels/model-checkpoints.jsonl`:
  frozen implementation/input identity and resumable per-prompt private results.
- `labels/category-report.json`: aggregate categories, methods, confidence,
  agreement, review sizes, inference duration and total model-stage wall time.
- `labels/review.csv`: every work low-confidence row plus a stable stratified
  sample of remaining work rows. Strata are account/category/method/confidence;
  each samples ceil(10%), so small strata raise the realized sampling rate.
- `labels/review_holdout.csv`: every holdout row, kept separate from work review.

Review CSVs sort by account, category, merchant and date. They include the source
description and signed amount for the user's local Excel review. They must not
be opened by or attached to a cloud session.

## Human review

Enter exact taxonomy category names in `corrected_category` and a canonical name
in `corrected_merchant`. Leave a correction cell blank to keep that prediction.
For an unchanged accepted row, set `reviewed=yes`. For holdout, `reviewed=yes`
is required even when supplying a correction, confirming the complete row.

```sh
ROOT=/mnt/f/projects/finance-models-data/private/real-v1
"$PY" -I "$CODE/apply_review.py" --review "$ROOT/labels/review.csv" --reviewer local-user
"$PY" -I "$CODE/apply_review.py" --review "$ROOT/labels/review_holdout.csv" --reviewer local-user
# Recompute candidate links after corrected categories/merchants are applied:
"$PY" -I "$CODE/match.py"
```

Only corrected or explicitly accepted rows become `method=human`. IDs,
account/split identity, correction enums and duplicate rows are checked before
writing. Original pre-human labels remain in `categories.pre-human.jsonl`;
`review-history/` records local before/after changes. Recurrence is recomputed
from corrected merchants, still split-isolated. `holdout-human-reviewed.jsonl`
contains only explicitly reviewed holdout rows, and
`review-application-report.json` states reviewed/total counts and completeness.
Predictions and balanced ledgers do not become gold automatically. No review
has been performed by the implementation agent on real content.

## Candidate matches

`match.py` writes `labels/matches.jsonl` and `labels/match-report.json` using
exact absolute `Decimal` amount equality and a directed lag of 0–7 days:

- Chequing debit precedes credit-card payment credit.
- Transfer source debit precedes destination credit across account aliases.
- Original card purchase precedes same-card refund.

Dates use the same documented posting/transaction fallback as ledger ordering.
Confirmed different currencies reject a candidate; unknown currencies remain
explicitly unresolved. A score combines exact amount, shorter lag, agreement of
canonical merchant and explicit currency agreement. It is a ranking heuristic,
not a calibrated probability. No merchant restriction hides otherwise plausible
equal-amount candidates. Ambiguity therefore remains explicit.

Every candidate has pair IDs, type, lag, score and status. If either transaction
has multiple candidates, every involved pair is ambiguous. A single unique
candidate is `matched` under the rule, not human-verified. All candidates are
retained; no greedy selection conceals alternatives. Unmatched anchor rows have
a singleton ID list and null score/lag. Transfers account for unmatched incoming
as well as outgoing rows. Pair counts and unmatched row counts are distinguished
in the report, including ambiguous transaction counts.

Coverage comes from statement periods, not observed transaction min/max. Card
payments whose possible debit window misses all chequing periods are
`out_of_coverage`, not failed matches. Overlap with a covered period and no
candidate remains `unmatched`. Refunds outside the requested seven-day window
remain unmatched; the script does not extend the window to force a link.
Cross-split candidate links are explicitly flagged and never change label splits
or tune classification. Human corrections stale the old match input hash; rerun
matching after an import.
