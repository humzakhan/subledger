# Subledger

> [!WARNING]
> ## Research preview — under active development
>
> **Do not use Subledger for production accounting or rely on its predictions
> for financial decisions.** Features are incomplete, results can be wrong,
> and commands, APIs and stored project formats may change without notice.
>
> Start with **synthetic data**. A successful demo shows that the workflow
> runs. It does not establish accuracy on your books.

Subledger trains small local models on your accounting history. Start with a task
like categorising transactions, train on examples you already labelled, and
measure how many reviews the model can save at an acceptable error rate.

The CLI, Python API and MCP server are available from
this checkout. Start with the [synthetic CPU quickstart](docs/exercises/synthetic-quickstart.md)
on Linux, macOS or Windows. It runs without an API key, a GPU or model weights.

## Get started

Install [uv](https://docs.astral.sh/uv/) and use Python 3.12. Run these commands
from Bash or PowerShell.

```sh
git clone https://github.com/humzakhan/subledger.git
cd subledger
uv run --locked --no-dev subledger doctor
uv run --locked --no-dev subledger preset list
```

The [quickstart](docs/exercises/synthetic-quickstart.md) generates fictional
transactions, trains a CPU classifier and opens the evaluation report. For an
owner-operated trial on your own books, follow the
[real export runbook](docs/exercises/real-export-runbook.md).

## What you can do today

- **Train a Classify preset.** Install transaction categorisation
  (`transaction-categorisation`), sales tax code (`sales-tax-code`), business
  or personal (`business-or-personal`), or capitalise or expense
  (`capitalise-or-expense`) with `task new --recipe`. Presets supply task
  specs. Train them on labelled history. The sales tax and capitalisation
  examples use fictional labels and provide no tax or accounting advice.
- **Match transfers.** Use the example Match task to link transactions across
  accounts. Compose a YAML pipeline from rule, candidate-pair, scoring and
  assignment blocks. The examples include a date-gap rule, a CPU pair
  classifier and a CUDA reranker. The bank reconciliation preset and real
  Match validation remain roadmap work. [Match examples](tasks/examples/match-transfers/)
- **Measure before using a model.** Train and tune on the train and dev
  splits. Evaluate on a locked holdout using deterministic checks and
  compare with simple baselines such as a recurring-payee lookup. Review
  accepted errors and coverage together. Promotion requires real gate
  evidence and a person at the terminal. Synthetic results carry the
  `smoke` label.
- **Get next steps.** `improve diagnose` reads a finished run or monthly
  replay. [Replay advice and paired exercise](docs/exercises/replay-advice.md).
  Coding agents can load the
  [`subledger-improve` skill](.claude/skills/subledger-improve/SKILL.md).
- **Export a monthly replay.** Save a finished Classify replay as local
  aggregate JSON and Markdown. [Replay export command and schema](docs/spec/SPEC-016-replay-and-label-review.md#117-local-aggregate-experiment-report)
- **Run locally.** CPU baselines use scikit-learn. Optional CUDA and MLX
  backends train supported accelerator rungs. The registry caps every model
  at 9B total parameters. Use `subledger hardware show` and `subledger preset list`
  to see what your machine can run.

Statement and invoice extraction, Detect, the desktop app, a paid cloud
backend and model packs remain on the [roadmap](plans/roadmap.md).

### Optional dependencies

Add an extra with `uv sync --locked --no-dev --extra <name>`. When invoking a
feature with `uv run`, include the same `--extra` flag. Extras can be combined.

| Extra | Use |
| --- | --- |
| `train` | CPU training with scikit-learn. Use this for the quickstart. |
| `mcp` | The local stdio MCP server. Add `train` for CPU training through MCP. |
| `cuda` | Training on supported NVIDIA GPUs on Linux and Windows. This extra installs software under NVIDIA's terms, which you accept by installing it. Subledger's wheel ships no NVIDIA libraries. [ADR-022](docs/adr/ADR-022-cuda-wheel-licence-exception.md) |
| `mlx` | Training on Apple silicon macOS. |

## CLI and Python

```sh
uv run --locked --no-dev subledger commands --json
uv run --locked --no-dev subledger schema task-spec
uv run --locked --no-dev subledger run start --help
```

| To | Commands |
| --- | --- |
| Set up a task | `project init`, `preset list`, `task new`, `data carve` |
| Choose and train a candidate | `task plan`, `run start`, `run batch` |
| Assemble a pipeline | `block list`, `block show`, `pipeline check`, `pipeline run` |
| Evaluate and use a model | `eval run`, `eval report`, `predict run`, `model promote` |

The CLI's `--json` option writes one result envelope to stdout. Python callers
can use typed requests with the same core API. Run this example with
`uv run --locked --no-dev python` from the checkout.

```python
from subledger.api.meta import run_doctor
from subledger.api.models import DoctorRequest

result = run_doctor(DoctorRequest())
if result.data is not None:
    print(result.data.model_dump_json(indent=2))
```

## MCP and privacy

Use the `research` profile to plan, run and evaluate tasks. Use the `use`
profile for prediction and corrections. Start the stdio server from your MCP
client. For a client that accepts `mcpServers` configuration, this example
attaches the research tools to your synthetic project. Replace the two paths
with absolute paths on your machine.

```json
{
  "mcpServers": {
    "subledger": {
      "command": "uv",
      "args": [
        "run", "--directory", "<subledger checkout>", "--locked", "--no-dev",
        "--extra", "train", "--extra", "mcp", "subledger", "mcp", "serve",
        "--profile", "research"
      ],
      "env": {
        "SUBLEDGER_PROJECT": "<synthetic project>",
        "SUBLEDGER_AGENT": "1"
      }
    }
  }
}
```

- Keep real data and project directories outside the checkout. Use one project
  per bookkeeping entity. Give the agent access only to data you intend it to
  see. Treat its transcript as a remote log.
- `local_only` tasks refuse destinations that would send task data off the
  machine. The CLI JSON and MCP results redact row content by default.
- Neither MCP profile exposes holdout rows, promotion or budget changes.
  `SUBLEDGER_AGENT=1` enables agent restrictions, including refusal to carve a
  file declared real. The caller declares provenance. The server cannot detect
  real rows misdeclared as synthetic.
- `SUBLEDGER_PROJECT` sets a default. Some tools accept an explicit project
  path. Limit the server process's OS access to the intended project. The
  isolation tier in the report describes how the scorer and holdout are
  protected. [Security and privacy](docs/architecture/security-privacy.md)

## Documentation

| I want to | Start here |
| --- | --- |
| Try it on fictional transactions | [Synthetic CPU quickstart](docs/exercises/synthetic-quickstart.md) |
| Try it on my own export or compare with my current model | [Owner runbooks](docs/README.md#use-your-own-data) |
| Understand the design or see what is planned | [Documentation index](docs/README.md), [roadmap](plans/roadmap.md) |
| Get help or contribute | [Support](SUPPORT.md), [contributing](CONTRIBUTING.md), [security policy](SECURITY.md) |

Apache-2.0. See the [licence](LICENSE), [third-party licences](docs/licensing.md)
and [changelog](CHANGELOG.md).
