# Work-split evaluation harness

Only a user-operated local process may consume real data. Agents develop on the
`fictional_step4.fixture` temporary root. The normal CLI exposes no gate parameter. The release-gate module alone calls the Python gate boundary. Shared
`check_split` and `check_path` guards precede reads; mixed ledger/label files are
refused. Prepare a frozen **work-only export**, not the mixed real-extract root.
The existing shared path guard is a path/split guard, not an OS privacy boundary
or proof of split-manifest provenance. This harness does not authorize holdout.

```powershell
python -m finlab.lab.evaluate --component categorizer --root $WORK_EXPORT --predictions $PREDICTIONS --baseline no_ml --out $OUT
python -m finlab.lab.evaluate --component matcher --root $WORK_EXPORT --predictions $PAIRS --out $OUT
python -m finlab.lab.evaluate --component extraction --root $WORK_EXPORT --predictions $LLM_JSONL --out $OUT
python -m finlab.lab.evaluate --component end_to_end --root $WORK_EXPORT --predictions $BUNDLES --out $OUT
```

## Input contracts

The root contains `ledger/receipt.json` with an `accounts` object and one
`ledger/<account>.jsonl` per account, in existing ledger_common format. Every
row must be work-only. CSV-only cycles use account + cycle as the statement
identity. All files are hashed from the bytes actually read (64 MiB/file,
100,000 rows/file). Keep exports immutable during a run. Hashes identify inputs;
they do not establish human review, reconciliation, or a frozen split.

Categorizer gold uses `labels/review.csv` rows with `reviewed=yes`. It checks
account/split/ID against the ledger; gold is `corrected_category` when nonempty,
otherwise the accepted value in `labels/categories.jsonl`, following apply_review.
Unreviewed rows are excluded and predictions outside this reviewed universe are
rejected. Predictions JSONL: `{txn_id, category, confidence?}`. Confidence is a
numeric [0,1] score. Missing predictions abstain and reduce coverage. Unknown or
unmapped classes count as attempted, incorrect predictions. The explicit
338-leaf L3 crosswalk is `taxonomy.py`; 130 ambiguous provider/place classes have
no mapping. The aggregate report enumerates those public taxonomy classes and
counts unmapped predictions without exporting unknown predictor strings.

Python callable interface:

```python
from finlab.lab.evaluate import evaluate
# predictor(row) returns {txn_id, category, confidence}; never logs rows.
evaluate('categorizer', predictor, root=work_export, out=output,
         baseline='no_ml', predictor_version='sha256-or-version-of-predictor')
```

Matcher gold is `labels/pairs.jsonl`: `{pair_id, txn_a, txn_b, label: bool,
split: "work"}`. Both endpoints must exist. This is a reviewed positive/negative
pair universe, including independently audited missed links. Predictions use
`{pair_id, label: bool, confidence?}` or match.py `{pair_ids, status, score}`.
Only `matched` predicts positive. Missing predictions are negative. Unlabelled
predicted pairs are refused. Recall is conditional on labelled pairs and does
not prove candidate-generation recall. Pair-connected statements bootstrap as
one group. Pair gold must be supplied by a reviewer; proposals are not gold.

Extraction predictions have one JSONL record per statement:
`{statement_id, transactions: [{account, posting_date, transaction_date,
description, amount, currency}], opening_balance: "...", closing_balance: "..."}`.
Ledger is the parser reference, which the operator must have reconciled. Row
identity reuses eval_protocol's exact multiset key with signed Decimal amounts;
missing and duplicate/spurious rows affect denominators. Signed amount accuracy
aligns on the other exact row-key fields, preserving multiplicities. Statements
reconcile only when finite opening + signed transaction sum equals closing.
`strict_json` checks the four-key envelope, not the full LLM schema-v2 contract.
A reconciled parser reference is not independent human gold. No claim of parser
accuracy follows from scoring against its own ledger.

End-to-end bundles: `{extraction: <above>, categories: [<category predictions>],
pairs: [<pair predictions>]}` per statement. All ledger rows must have reviewed
categories; pairs use the independently labelled universe. Reports measure the
fraction of statements with exact extraction, code reconciliation, all correct
categories and all correct labelled pairs. Pair failures affect both endpoints;
connected groups stay together in resampling.

## Estimates and privacy

All metric estimates and each fixed curve threshold use the shared bench cluster
bootstrap extended with a statistic callback: 2,000 resamples, seed 20261028,
percentile 95% intervals, undefined replicate counts. Candidate-minus-baseline
statistics recompute both sides on identical draws. Precision/coverage curves
have at most 50 observed thresholds; coverage at precision >=.95 is recomputed
using all thresholds in each replicate. This is a descriptive dev operating
point, not a frozen release threshold or acceptance verdict. Macro F1 uses gold
classes; Brier measures confidence against correctness. Missing confidence gives
no curve. Undefined precision remains null. Sparse slices (<20 independent
groups) carry denominators and `insufficient`, with no pass claim.

Slices use available flags: account type, seen/unseen exact merchant, language/FR,
refund, FX, transfer, fee/interest, truncation. Missing flags give empty slices;
absence is not evidence of no FR/truncation. Seen merchant means earlier work
row in this evaluation order; no external training-vocabulary claim is made.

`no_ml` uses an exact normalized descriptor lookup learned only from reviewed
rows in strictly earlier statement cycles and dates, excluding the target
statement; conflicting historical labels abstain to the generic categorize rules.
This simulates historical review availability, not actual reviewer timestamps.
Unresolved rows abstain. `--baseline places` optionally uses read-only
`data_root()/reference/places/places_v1.sqlite`, unique exact normalized name keys
and the explicit L3 mapping. No fuzzy lookup, cache or network. Missing DB skips
with a note. Its SHA256 is recorded; each SQLite query has a VM-step bound.

`report.json` and `report.md` contain only aggregates, input/code hashes, code
version and seed. Errors print a fixed content-free message. Error-shape features
contain only buckets, booleans, allowlisted account types/categories and method;
shapes under five rows are suppressed. No descriptors, IDs, paths or per-row
errors enter reports. `--keep-private-details` alone permits row files, always
under `lab_root()/runs/<generated_run_id>/private/`; never under `--out`.

## Verification scope (2026-10-30)

Syntax parsing plus a temporary fictional fixture exercise passed: 18 work rows,
6 groups, callable stub and CLI reports, no_ml paired comparison, 2,000 draws,
and HoldoutRefused for a holdout split and a review_holdout.csv path without
opening either. No test files, Ruff/mypy/pytest, real-data or model runs.
Extraction, matcher, end-to-end and present-DB places behavior were source-reviewed
only; no real benchmark performance or independent validation is claimed.

Release-gate integration adds optional current predictor pairing and a gate-only holdout split through Inputs. See [gate usage](../train/README.md#release-gate); the evaluation CLI remains work-only.
