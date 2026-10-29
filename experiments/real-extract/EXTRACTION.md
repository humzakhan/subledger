# Deterministic local extraction

This task is authorized on Humza-Desktop in WSL Ubuntu. Run only with
`/home/humza/statement-trial/.venv/bin/python -I`. The scripts have no network,
model, OCR, or subprocess calls. They process one input at a time. No commits
are made by this task. Other existing files in this directory belong to the
parallel intake/model work.

```sh
PY=/home/humza/statement-trial/.venv/bin/python
CODE=/mnt/f/projects/finance-models-lab/experiments/real-extract
"$PY" -I "$CODE/extract.py" --split work
"$PY" -I "$CODE/validate.py" --split work
# Only after work is complete and code is frozen:
"$PY" -I "$CODE/extract.py" --split holdout
"$PY" -I "$CODE/validate.py" --split holdout
```

The default data root is
`/mnt/f/projects/finance-models-data/private/real-v1`. `--root` can select another
local root with the same contract. Every invocation re-reads the manifest. Source
hashes must match. A manifest change during a run fails the run. Holdout extraction
and validation each create an exclusive receipt and refuse a second invocation.
The extraction receipt freezes both source files and the manifest. Validation
rejects source changes, stale extractions and stale work continuity context.

Console output is a restricted channel: aggregate counts, IDs, fixed reason
labels and field names only. Exceptions emit their type, ID and unknown location;
exception messages and tracebacks are suppressed. PDF logging and warnings are
suppressed. Do not print, open in a cloud tool, or attach private outputs. The
optional `--diagnostics` mode is work-only and also uses this restricted channel.
`layout_inspect.py` opens only the authorized content-free skeleton schema.
`work_diagnostics.py` emits only work field names, fixed label flags and shapes.

## Artifact fields

Each extraction JSON has `schema: real-statement-1` and these fields:

- `parser`, `parser_version`, `parser_source_sha256`, `id`, `input_sha256`,
  `split`, `bank`, `account`.
- `statement`: `institution`, `product`, `statement_date`, `period_start`,
  `period_end`, `account_number`, `currency`, `currency_raw`, `currency_status`,
  `page_count`, `field_evidence`, `metadata_source`, `unresolved_fields`.
- `summary[]`: `field`, `label`, `raw`, `value`, `unit`, `section`, `page`,
  `bbox`, `word_ids`, `value_evidence`; dates use `date`; points include `name`;
  interest tables include `rate_category`, `rate_type`; remittance uses `box`.
- `transactions[]`: `transaction_date`, `posting_date`, `raw_transaction_date`,
  `raw_posting_date`, `description`, `lines`, `raw_amount`, `amount`,
  `sign_convention`, `currency`, `foreign_currency`, `section`, `row_index`,
  `kind`, `page`, `bbox`, `word_ids`, `date_evidence`, `amount_evidence`.
  Chequing adds `running_balance_raw`, `running_balance`,
  `running_balance_evidence`; Tangerine cards add `reward`, `reward_category`;
  page-spanning Amex descriptions can add `continuation_fragments`.
- `foreign_currency[]`: `raw`, `currency_raw`, `currency`, `raw_amount`,
  `amount`, `raw_rate`, `rate`, `page`, `bbox` and available `word_ids`.
- `account_sections[]`: `id`, `heading`, `account_number`, `product`, `page`,
  `bbox`, `word_ids`.
- `other_text[]`: `text`, `type`, `page`, `bbox`, `word_ids`. Types are
  `header`, `footer`, `notice`, `legal`, `marketing`, `address`, `other`.
- `evidence`: `coordinate_system`, `pages`, `words`; CSV adds `csv_rows`,
  `csv_columns`. Each word retains its text, font, geometry, page, stable ID
  and primary owner. CSV rows have no invented PDF geometry.
- `issues[]`: fixed `label` with available `page`, `row_index`.

All monetary/rate values are Decimal strings. The raw string remains separate.
PDF coordinates can be floats; they are never used to construct monetary values.
Account numbers remain exactly as printed, including the printed masking. The
private artifact must remain private even when an account is printed unmasked.
No amount, balance, account identifier, name or description is returned to the
cloud model by these scripts.

`description` joins the per-line text with spaces. `lines[]` retains the separate
lines and their word evidence. Every word is referenced by a statement field,
summary, transaction, account heading or residual text block. Residual types are
deterministic heuristics; their text is retained regardless of classification.
These are extraction artifacts, not human-reviewed gold.

## Exact rules and limits

Card debits increase the balance and credits decrease it. Amex merchant refunds
reduce purchases in their printed purchase section; other-activity credits remain
separate. Chequing signs come from fixed bank transaction prefixes. Running
balances are used only for an independent check and never choose row signs.
Unknown prefixes remain unresolved. No reconciliation value is adjusted to force
a balance.

Yearless dates must have exactly one candidate around the statement period,
including December/January rollover. Transaction dates may precede the period
start by at most seven days. Posting dates have a fixed seven-day tolerance.
Monetary reconciliation and component comparisons have zero tolerance.

The dollar symbol alone does not identify an ISO currency. Chequing currency
stays unresolved when the document supplies no stronger currency evidence. CSV
files do not print an account number or currency, so those fields remain null;
the manifest supplies account/cycle metadata. CSV files have no balance summary:
reconciliation and continuity are explicitly not applicable to them.

Limits per input: 80 MiB, 100 PDF pages, 500,000 native words, 100,000 CSV rows.
PDF pages/file handles and CSV streams are closed locally. There is no local
VLM fallback in these deterministic scripts; a missing text layer is a failed
coverage check with `no_text_layer`, not an invented extraction.

## Validation and files

`validate.py` checks `reconcile`, `components`, `coverage`, `row_sanity`,
`table_rows`, `field_integrity`, `continuity`, `csv_crosscheck`. It independently
checks printed running balances, table date/amount anchors, source field parsing
and description assembly. Merely placing missed rows in residual text cannot
pass `table_rows`. Continuity compares each printed account section separately,
skips genuine missing-period gaps and includes work predecessors for holdout.

Amex CSV/PDF comparison uses multisets of transaction date and Decimal amount,
preserving duplicate multiplicity. Match rate is
`matched / (matched + CSV-only + PDF-only)`, with a fixed 99% pass threshold.
Cycles without the other format are not applicable rather than failed matches.
Component checks normalize the printed debit/credit component direction and
compare exact signed values. Unresolved metadata is reported separately from
arithmetic/check failures with IDs and fixed field labels.

Private files written:

- `extracted/<bank>/<account>/<id>.json`
- `extracted/<bank>/<account>/<id>.transactions.csv`
- `validation/<id>.json`
- `validation/report-work.json`, `validation/report-holdout.json`,
  `validation/report.json`
- `holdout-extraction-run.json`, `holdout-validation-run.json`

Three entirely fictional PDF development examples are under
`finance-models-data/synthetic/real-extract-dev/`: `amex-fictional.pdf`,
`tangerine-card-fictional.pdf`, `tangerine-chequing-fictional.pdf`.
They exercise refunds, wrapped text, FX evidence, ledger directions and year
rollover without introducing real data into the coding checkout.
