# Real export runbook

Gate part 2 of M0 (REQ-004-22, [SPEC-004](../spec/SPEC-004-shapes-and-recipes.md) section 1.6).

**Who runs this: the owner, on the owner's machine.** No agent runs any step, and no agent sees the export, the
project directory or the protected store before the carve. Keep the export, the project and both result files
outside the repository checkout.

Run `unset SUBLEDGER_AGENT`, then `uv sync --group dev --extra train --locked` in the checkout. Run every command
below from the checkout.

## 1. Export

1. Export your categorised bank transactions from your books as one UTF-8 CSV file with a header row.
2. Name the columns `date`, `description`, `amount`, `currency`, `category`.
3. Write `date` as `YYYY-MM-DD`.
4. Write `amount` as a plain number with a dot as the decimal separator, with no symbol and no thousands separator.
5. Write `currency` as the ISO 4217 code, for example `USD`.
6. Save the file outside the checkout. The carve moves it and deletes the original, so keep your books as the source.

## 2. Column checklist

Tick every line before you carve. If a line fails, fix the export first.

- [ ] `date` is known before the transaction is posted.
- [ ] `description` is the bank's text, known before the transaction is posted. It holds no note that you or your
      software added when you categorised the row.
- [ ] `amount` is known before the transaction is posted.
- [ ] `currency` is known before the transaction is posted.
- [ ] No input column (`date`, `description`, `amount`, `currency`) is the label, a copy of it or a code derived
      from it.
- [ ] The only label column is `category`.

## 3. Set up the project and the task

1. `uv run subledger project init /path/outside/checkout/books --name books`
2. Create `tasks/classify-expense/task.yaml` in that project. Start from `tasks/examples/classify-expense/task.yaml`.
3. Set `shape_config.labels` and the `category` `enum` to your category names. Rows with another category are
   quarantined.
4. Keep `split.method: time`. The holdout is then your latest period.
5. Choose the `gate` numbers now. The example numbers are smoke values, not targets. The carve freezes them.
6. Keep `privacy.class: local_only`.

## 4. Carve (human step)

```
uv run subledger data carve --project /path/outside/checkout/books --task classify-expense \
  /path/outside/checkout/export.csv --provenance real
```

1. Note the dataset ID (`ds_...`) and check that the tier is `T1`.
2. Check the quarantine counts. A high count means the export does not match the task.
3. If the command is interrupted, run it again with `--resume` and no file.

## 5. Run

```
uv run subledger run start --project /path/outside/checkout/books --task classify-expense --dataset <ds_id>
```

Note the run ID (`run_...`).

## 6. Evaluate

```
uv run subledger eval run --project /path/outside/checkout/books --task classify-expense --run <run_id>
```

1. Exit code 4 (`E_GATE_FAILED`) is a result, not a broken run. The report is still written.
2. Open `runs/<run_id>/report.md` in the project. Read the tier line, the `Gate:` line, the metrics table and the
   incremental-automation block.
3. The number that decides is the increment over the recurring-payee lookup: reviews saved and accepted errors per
   100 transactions. A negative increment is a valid result and completes M0.
4. Each evaluation is charged against the holdout quota. Do not rerun to get a better number.

## 7. Decision record

Choose one:

| Decision | Meaning |
|---|---|
| `ship_lookup_rules` | The recurring-payee lookup and rules are enough. Ship those. |
| `investigate_missing_context` | Rows fail because the inputs lack information. Find what is missing. |
| `test_higher_rung` | The result justifies trying a stronger model. |
| `stop` | Do not invest more in this task. |

Save it as a JSON file outside the checkout. `report_id` is the `report_id` in `runs/<run_id>/report.json`.

```json
{"decision": "test_higher_rung", "report_id": "rep_0123456789abcdef"}
```

## 8. Check the two files and hand them back

```
SUBLEDGER_REAL_REPORT=/path/outside/checkout/books/runs/<run_id>/report.json \
SUBLEDGER_REAL_DECISION=/path/outside/checkout/decision.json \
uv run pytest tests/e2e/test_real_report.py -q -rs
```

1. The result must be `1 passed`. `1 skipped` means `SUBLEDGER_REAL_REPORT` was not set.
2. Attach `report.json` and the decision record to the M0 hand-back. The report holds no class name and no row
   content. Do not attach the export, the project or anything from the protected store.
