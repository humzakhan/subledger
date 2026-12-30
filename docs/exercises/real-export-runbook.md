# Train and evaluate on a real export

Gate part 2 of M0 (REQ-004-22, [SPEC-004](../spec/SPEC-004-shapes-and-recipes.md) section 1.6).

**Run this yourself on your machine.** Keep the export, project and decision
record outside the checkout. Keep the export and protected store out of any
agent's reach. Start with the [synthetic quickstart](synthetic-quickstart.md)
to check your installation.

Run these commands from the checkout. Set the three paths to locations outside
the repository. Use an expendable copy at the export path. The carve moves it
into the protected store.

**Bash**

```bash
unset SUBLEDGER_AGENT
project="$HOME/subledger-books"
export_file="$HOME/subledger-export-copy.csv"
decision="$HOME/subledger-decision.json"
```

**PowerShell**

```powershell
Remove-Item Env:SUBLEDGER_AGENT -ErrorAction SilentlyContinue
$project = Join-Path $HOME "subledger-books"
$export_file = Join-Path $HOME "subledger-export-copy.csv"
$decision = Join-Path $HOME "subledger-decision.json"
```

Install the CPU training extra with `uv sync --locked --no-dev --extra train`.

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

1. Run `uv run --locked --no-dev subledger project init "$project" --name books`.
2. Create `tasks/classify-expense/task.yaml` in that project. Start from the
   [example task file](../../tasks/examples/classify-expense/task.yaml).
3. Set `shape_config.labels` and the `category` `enum` to your category names. Rows with another category are
   quarantined.
4. Keep `split.method: time`. The holdout is then your latest period.
5. Choose the `gate` numbers now. The example numbers are smoke values, not targets. The carve freezes them.
6. Keep `privacy.class: local_only`.

## 4. Carve (human step)

```sh
uv run --locked --no-dev subledger data carve "$export_file" --project "$project" --task classify-expense --provenance real
```

1. Note the dataset ID (`ds_...`) and check that the tier is `T1`.
2. Check the quarantine counts. A high count means the export does not match the task.
3. If the command is interrupted, run it again with `--resume` and omit the
   file argument. Keep `--provenance real`.

## 5. Run

```sh
uv run --locked --no-dev --extra train subledger run start --project "$project" --task classify-expense --dataset "ds_REPLACE_ME" --backend local-cpu --rung tfidf_logreg
```

Replace `ds_REPLACE_ME` with the dataset ID from step 4. Save the run ID
(`run_...`) from the output.

## 6. Evaluate

```sh
uv run --locked --no-dev --extra train subledger eval run --project "$project" --task classify-expense --run "run_REPLACE_ME"
```

Replace `run_REPLACE_ME` with your run ID here and in step 8.

1. If the gate fails, the command exits 4 (`E_GATE_FAILED`) and writes the report.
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

Save it at the decision path you set above. Copy `report_id` from
`runs/<run_id>/report.json`.

```json
{"decision": "test_higher_rung", "report_id": "rep_0123456789abcdef"}
```

## 8. Check the report and decision

This check uses the dev dependency group. Run it locally as the owner.

**Bash**

```bash
SUBLEDGER_REAL_REPORT="$project/runs/run_REPLACE_ME/report.json" \
SUBLEDGER_REAL_DECISION="$decision" \
uv run --locked --group dev pytest tests/e2e/test_real_report.py -q -rs
```

**PowerShell**

```powershell
$env:SUBLEDGER_REAL_REPORT = Join-Path $project "runs/run_REPLACE_ME/report.json"
$env:SUBLEDGER_REAL_DECISION = $decision
try {
    uv run --locked --group dev pytest tests/e2e/test_real_report.py -q -rs
} finally {
    Remove-Item Env:SUBLEDGER_REAL_REPORT, Env:SUBLEDGER_REAL_DECISION
}
```

The result must be `1 passed`. If the test skips because
`SUBLEDGER_REAL_REPORT` is unset, check the path setup in your shell.
Keep the original files local.
