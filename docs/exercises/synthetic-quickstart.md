# Train and evaluate a classifier on your CPU

Use the transaction categorisation preset with 1,000 fictional transactions.
You will get an aggregate evaluation report that compares a TF-IDF logistic
regression classifier with simple baselines. This exercise uses no real data,
GPU, model weights or API key.

## 1. Get the source

With [uv](https://docs.astral.sh/uv/) installed, run these commands in Bash
or PowerShell. Subledger requires Python 3.12. If needed, install it with
`uv python install 3.12`. Skip the clone if you already have the checkout.

```sh
git clone https://github.com/humzakhan/subledger.git
cd subledger
uv sync --locked --no-dev --extra train
```

Package installation may need internet access. The remaining commands
use the installed packages and generate the input locally. Run them from the
checkout in your own terminal. They create a fresh project in a temporary
directory. The carve moves the generated CSV out of that project and locks
the holdout.

## 2. Run the exercise

Copy the block for your shell. It reads the dataset and run IDs from the JSON
results and opens the Markdown report after evaluation.

### Bash

```bash
(
  set -euo pipefail
  project="$(mktemp -d "${TMPDIR:-/tmp}/subledger-demo.XXXXXX")/books"
  task=transaction-categorisation

  uv run --locked --no-dev subledger project init "$project" --name synthetic-books
  uv run --locked --no-dev subledger task new --project "$project" --recipe "$task"
  uv run --locked --no-dev python -m tools.synth_classify \
    --profile "$task" --out "$project/synthetic.csv"

  carve=$(uv run --locked --no-dev subledger data carve "$project/synthetic.csv" \
    --project "$project" --task "$task" --provenance synthetic --json)
  dataset=$(uv run --locked --no-dev python -c \
    'import json, sys; print(json.load(sys.stdin)["data"]["ds_id"])' <<< "$carve")

  train=$(uv run --locked --no-dev --extra train subledger run start \
    --project "$project" --task "$task" --dataset "$dataset" \
    --backend local-cpu --rung tfidf_logreg --json)
  run=$(uv run --locked --no-dev python -c \
    'import json, sys; print(json.load(sys.stdin)["data"]["run_id"])' <<< "$train")

  status=0
  uv run --locked --no-dev --extra train subledger eval run \
    --project "$project" --task "$task" --run "$run" || status=$?
  if [ "$status" -ne 0 ] && [ "$status" -ne 4 ]; then
    exit "$status"
  fi
  report="$project/runs/$run/report.md"
  printf '\nReport: %s\n' "$report"
  cat "$report"
)
```

### PowerShell

```powershell
& {
    $demo = Join-Path ([System.IO.Path]::GetTempPath()) ("subledger-demo-" + [guid]::NewGuid().ToString("N"))
    $project = Join-Path $demo "books"
    $task = "transaction-categorisation"
    $source = Join-Path $project "synthetic.csv"

    uv run --locked --no-dev subledger project init $project --name synthetic-books
    if ($LASTEXITCODE -ne 0) { throw "Project creation failed." }
    uv run --locked --no-dev subledger task new --project $project --recipe $task
    if ($LASTEXITCODE -ne 0) { throw "Preset installation failed." }
    uv run --locked --no-dev python -m tools.synth_classify --profile $task --out $source
    if ($LASTEXITCODE -ne 0) { throw "Synthetic data generation failed." }

    $carve = uv run --locked --no-dev subledger data carve $source --project $project --task $task --provenance synthetic --json
    if ($LASTEXITCODE -ne 0) { throw $carve }
    $dataset = ($carve | ConvertFrom-Json).data.ds_id

    $train = uv run --locked --no-dev --extra train subledger run start --project $project --task $task --dataset $dataset --backend local-cpu --rung tfidf_logreg --json
    if ($LASTEXITCODE -ne 0) { throw $train }
    $run = ($train | ConvertFrom-Json).data.run_id

    uv run --locked --no-dev --extra train subledger eval run --project $project --task $task --run $run
    if ($LASTEXITCODE -notin 0, 4) { throw "Evaluation exited with code $LASTEXITCODE." }
    $report = Join-Path $project "runs/$run/report.md"
    Write-Output "Report: $report"
    Get-Content -LiteralPath $report
}
```

## 3. Read the result

- **Evidence and isolation.** The report marks the run as a smoke test and
  names the isolation tier and scorer code hash. The exercise tests the
  workflow. Promotion requires real evidence and human confirmation.
- **Gate.** Exit code 0 means the gate passed. Exit code 4
  (`E_GATE_FAILED`) means the gate failed and the report is still available.
  Read the gate reasons alongside the candidate and baseline metrics.
- **Automation.** In the incremental automation section, compare reviews
  saved and accepted errors per 100 transactions against the recurring-payee
  lookup. Check the confidence intervals before drawing a conclusion.

To try another Classify preset, make a fresh project and use the same ID
for `task new --recipe` and `tools.synth_classify --profile`. For your own
data, use the [real export runbook](real-export-runbook.md).
