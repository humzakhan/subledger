# Local deterministic extraction results

Run on the authorized Windows desktop through WSL Ubuntu with
`~/statement-trial/.venv/bin/python -I`, sequentially. No commits. No cloud API,
OCR or VLM calls. Source content stayed inside local processes. The cloud model
inspected only work skeletons, manifest metadata, source code, fictional examples
and the permitted restricted diagnostic channel. No real content was printed.

The corrected manifest was re-read before the final work and holdout runs.
Holdout extraction and validation each ran once, after the code was frozen.
No code changed in response to holdout results. Both holdout receipts record
the extractor, validator and manifest hashes.

| Split | PDF account | Statements | Rows | Reconcile | Coverage passing | Unassigned words | Continuity passing / available links | Amex CSV match |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| work | Amex credit card | 20 | 1,112 | 20/20 | 20/20 | 0 | 16/16 | 1,112/1,112; 100% |
| work | Tangerine credit card | 7 | 436 | 7/7 | 7/7 | 0 | 6/6 | N/A |
| work | Tangerine chequing | 6 | 174 | 6/6 | 6/6 | 0 | 5/5 | N/A |
| holdout | Amex credit card | 6 | 208 | 6/6 | 6/6 | 0 | 5/5 | 208/208; 100% |
| holdout | Tangerine credit card | 3 | 345 | 3/3 | 3/3 | 0 | 3/3 | N/A |
| holdout | Tangerine chequing | 3 | 88 | 3/3 | 3/3 | 0 | 3/3 | N/A |

All PDF row-sanity, independent table-anchor and field-integrity checks passed.
Every card component check passed. Chequing also passed every printed running
balance check, with account sections reconciled separately. Exact monetary checks
use no tolerance. Missing-period gaps and first statements are N/A, not passes.
Work continuity has four N/A Amex statements, one N/A Tangerine card statement
and one N/A chequing statement. Holdout continuity has one Amex missing-period
gap; work predecessors are included where consecutive.

Amex CSV extraction: work 23 files / 1,252 rows; holdout 7 files / 245 rows.
All 30 CSVs passed coverage, row sanity and field integrity. Their balance and
continuity checks are N/A because those fields are absent from CSV. Comparisons
include only cycles containing both formats: 20 work cycles and 6 holdout cycles,
with zero CSV-only or PDF-only rows inside those paired cycles. Unpaired CSV
cycles are retained and explicitly N/A:

- work: `678b78511978`, `e38c77da9470`, `fc5c9b4b3103`.
- holdout: `dee387542468`.

Check failures: none. Remaining field states are explicit, not silently filled:

- `currency_unresolved`, work chequing: `155d9a93a215`, `59769ce72034`,
  `b7558b2882c0`, `d2f660594f6d`, `e151907e5200`, `e7cdd5b080ca`.
- `currency_unresolved`, holdout chequing: `316ba1122803`, `41f7abd6e8bf`,
  `bb64c7d74973`.
- `account_number_unresolved`, `currency_unresolved`: all 30 Amex CSVs,
  whose headers do not supply these fields. Each ID is recorded in the local
  validation report. No account or currency is copied from another source.

This is code-only validation, not human-reviewed gold. Residual-text type labels
are heuristics. An extraction can preserve all text without proving that every
semantic label is correct.

Files written below `finance-models-data/private/real-v1/`:

- 75 `extracted/<bank>/<account>/<id>.json` artifacts.
- 75 matching `<id>.transactions.csv` artifacts.
- 75 `validation/<id>.json` results.
- `validation/report-work.json`, `validation/report-holdout.json`,
  `validation/report.json`.
- `holdout-extraction-run.json`, `holdout-validation-run.json`.

Implementation: `extract.py`, `validate.py`. Restricted development helpers:
`layout_inspect.py`, `work_diagnostics.py`. Contract/runbook: `EXTRACTION.md`.
Three fictional PDF examples were written to
`finance-models-data/synthetic/real-extract-dev/` and passed reconciliation,
coverage, row sanity and table-anchor checks. Twelve fictional normalization
examples passed, including EN/FR separators, parentheses, CR/trailing-minus,
malformed amounts and December/January rollover. No test files were added.

The schema field names are documented in `EXTRACTION.md`; private artifacts
contain verbatim evidence and must not be opened or attached to a cloud session.
