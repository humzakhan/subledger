# SPEC-013 Surfaces: CLI, MCP, local API

- ID: SPEC-013
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-05](../01-outcomes.md#out-05), [OUT-07](../01-outcomes.md#out-07)
- Milestone: M0 (about ten CLI commands, the MCP manifest and the stdio server); M1 (more commands and tools); M4 (local API)
- Built by: S-M0-10 (API and CLI), S-M0-15 (MCP manifest and server)

All surfaces call one core API. There is no logic in a surface. This spec fixes
the CLI contract and the MCP tool list, and outlines the local API for the desktop.

Decisions behind this spec: [ADR-008](../adr/ADR-008-mcp-server-profiles.md),
[ADR-013](../adr/ADR-013-cli-framework.md), [ADR-014](../adr/ADR-014-local-api-protocol.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md) (proof-first M0; the gate proves agent-nativeness with a CLI test),
[ADR-020](../adr/ADR-020-mcp-server-in-m0.md) (the MCP server is in M0; every operation an agent may call is a tool),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (CLI output redaction for `local_only`).
Overview: [surfaces](../architecture/surfaces.md).

## 1 Contract

Code: `src/subledger/api/` (core API: one module per noun, plus `registry.py`
that holds `OPERATIONS`), `src/subledger/cli/` (`main.py`, `commands.py`,
`render.py`), `src/subledger/__main__.py`, and `src/subledger/surfaces/` (`mcp_manifest.py`,
`mcp_server.py`, `mcp_calls.py` (the tool and resource call helpers), and `launcher.py`, the script entry point of section 1.9).

### 1.1 Layers

```
surfaces/   MCP manifest and server, launcher; calls api.<operation>. imports: mcp, subledger.api, subledger.core; launcher.py also subledger.cli.main
cli/        parses argv, calls api.<operation>, prints the Envelope. imports: typer, click, json, sys, subledger.api, subledger.core
api/        one function per operation; wires services (data, jobs, scoring, ...) into OperationSpecs; no click, no printing
services    data/, scoring/, taskspec/, backends/, storage/   (M1 adds jobs/, checks/, registry/, hardware/)
core/       envelope, errors, privacy, money, ids
```

`api/registry.py` exports `OPERATIONS: dict[str, Operation]` where
`Operation = (OperationSpec, handler)`. The CLI and the MCP server both look
operations up there. The `local_only` projection (REQ-013-35) is applied by the handler in
`OPERATIONS`, not by the CLI, so every surface that calls an operation gets it. The in-process
functions that return `PredictResult` or a full `Report` for a `local_only` task are not in
`OPERATIONS`.

### 1.2 Global behaviour

| Item | Rule |
|---|---|
| Invocation | `subledger <noun> <verb> [args] [options]` |
| `--json` | Print the envelope as one JSON line on stdout. Without it, print a short human summary. Env `SUBLEDGER_JSON=1` has the same effect as `--json`. |
| stdout | In JSON mode only the envelope. Logs, progress and warnings from libraries go to stderr. |
| `--project PATH` | Project directory. Order of resolution: flag, env `SUBLEDGER_PROJECT`, upward search from the working directory. |
| `--dry-run`, `--idempotency-key KEY` | M1 (REQ-013-06 to REQ-013-08). M0 commands have neither flag. |
| Exit code | `exit_code_for(envelope.errors)` (SPEC-002). |
| Human mode errors | `error[CODE]: message` then `hint: ...` on stderr, same exit code. |
| Agent marker | Env `SUBLEDGER_AGENT=1` marks an agent session. It is a convention, not a barrier (SPEC-007). |
| Redaction | For a `local_only` task no output on any stream holds row content, labels, class names or an exception message; results are counts and references to protected files (REQ-013-35). |

### 1.3 Command table (M0)

All commands accept `--json` and `--project`. `Out` is the Pydantic type of `data`
(`subledger schema <out-kebab>` prints its JSON Schema). M0 has no `--dry-run` and no
`--idempotency-key`, so the table has no `Dry` or `Idem` column.

| Command | Arguments and options | Operation | Mut | Cost | Out |
|---|---|---|---|---|---|
| `project init` | `PATH`, `--name TEXT`, `--budget-usd DECIMAL`, `--eval-quota INT`, `--min-cell-size INT` | `project.init` | y | n | `ProjectInfo` |
| `data carve` | `--task`, `FILE` (omitted with `--resume`), `--provenance real\|synthetic`, `--mapping-file PATH`, `--resume` | `data.carve` | y | n | `ImportResult` |
| `run start` | `--task`, `--dataset ID` (repeatable), `--backend NAME` (default `local-cpu`), `--seed INT` (default 1337), `--rung NAME` (default `tfidf_logreg`), `--param KEY=VALUE` (repeatable, int, str or bool) | `run.start` | y | n | `RunStartResult` |
| `eval run` | `--task`, `--run` | `eval.run` | y | n | `Report` (`ReportRef` in `--json` and human output for a `local_only` task) |
| `model promote` | `--task`, `--run` | `model.promote` | y | n | M0: refusal only (`E_GATE_FAILED`, `E_GATE_EVIDENCE_NOT_REAL` or `E_APPROVAL_REQUIRED`; SPEC-007) |
| `predict run` | `--task`, `--run`, `--input JSON` or `--file PATH` (JSON object, JSON array, or JSON Lines) | `predict.run` | y (writes the protected output file) | n | `PredictSummary` for a `local_only` task, `PredictResult` otherwise |
| `commands` | | `meta.commands` | n | n | `CommandCatalog` |
| `schema` | `TYPE` | `meta.schema` | n | n | JSON Schema object |
| `doctor` | | `meta.doctor` | n | n | `DoctorReport` |

`data carve` is the human step of ADR-017: its help text says it must be run by a person before
any agent has seen the source file (an agent rehearses with `--provenance synthetic` only, REQ-006-25), and it prints the tier. M0 has no `--expose-to-host` flag: exposing client rows or labels to the host needs a protected human consent that does not exist until M1 (R-03 F-03-02). `model promote` has no
`--approval-token`: no token exists, and the human step is built in M1 on `/dev/tty`.

`subledger mcp serve` is not a command in this table or in `COMMANDS`. It starts a server, writes no
envelope and has no operation, so `commands --json` does not list it (section 1.9).

Deferred commands (M1), each with its trigger:

| Command | Trigger |
|---|---|
| `project info`, `version`, `task new`, `task validate`, `task show`, `task list`, `check list` | the first task authored by an agent or from a preset |
| `data import` (post-lock, human-only), `data profile`, `data list`, `run show`, `run list`, `eval report`, `model champion` | the first run that a second session must find again |
| `job status`, `job wait`, `job cancel`, `job events`, `job list` | the first detached job (ADR-015) |
| `model list`, `backend list`, `backend capabilities`, `hardware show` | the second backend or the first downloaded model |
| `ledger show` | the first paid backend |
| `approval issue` | never: removed by ADR-017 (one approval design, no token) |

### 1.4 Types

```python
class ArgSpec(BaseModel):      name: str; kind: Literal["argument","option","flag"]; type: Literal["str","int","path","bool","choice"]; required: bool; choices: list[str] | None; repeatable: bool; help: str
class CommandSpec(BaseModel):
    path: list[str]; summary: str; operation: str
    args: list[ArgSpec]
    mutating: bool; costly: bool; supports_dry_run: bool; supports_idempotency: bool; interactive_only: bool   # both supports_* are false in M0
    output_type: str; exit_codes: list[int]; mcp_tool: str | None
class CommandCatalog(BaseModel): catalog_version: Literal[1]; commands: list[CommandSpec]

class RungDev(BaseModel):       rung: str; dev_correct: int; n_dev: int; threshold: float | None     # threshold: the frozen dev threshold of SPEC-009 REQ-009-31
                                n_accepted: int; accepted_errors: int                      # dev rows at or above the threshold, and the wrong ones among them
class RunStartResult(BaseModel):
    run_id: str; backend: str; task: str; dataset_ids: list[str]; dataset_hash: str
    n_train: int; n_dev: int; rungs: list[RungDev]                    # four rungs, and `lookup_first` with that option (M1); dev results only, never the holdout
class BatchRun(BaseModel):      index: int; asked_rung: str; state: Literal["succeeded","failed"]; run_id: str | None; error_code: str | None; served: RungDev | None   # M1, REQ-013-46; index from 1
class RunBatchResult(BaseModel): task: str; n_failed: int; runs: list[BatchRun]
class PredictItem(BaseModel):   label: str; confidence: float; needs_review: bool          # needs_review = not decide(confidence, threshold); no input text is echoed
class PredictResult(BaseModel): run_id: str; rung: str; items: list[PredictItem]           # non-local_only tasks, and the in-process API
class PredictSummary(BaseModel):   run_id: str; rung: str; n_items: int; n_needs_review: int; result_ref: str   # local_only: counts and an opaque reference; the raw items are in <protected>/outputs/<task>/<result_ref>.jsonl
class ReportRef(BaseModel):     report_id: str; run_id: str; evidence: Literal["real", "smoke"]; tier: str; gate_passed: bool; reason_codes: list[str]; report_path: str   # report_path is relative to the project; metrics stay in report.json
class DoctorCheck(BaseModel):   id: str; status: Literal["ok","warn","fail"]; message: str; hint: str | None
class DoctorReport(BaseModel):  ok: bool; checks: list[DoctorCheck]
class ProjectInfo(BaseModel):   project_id: str; name: str; path: str; schema_version: int; created_at: str; default_privacy_class: str   # project init / project show
```

Schema names (REQ-013-10): `schema` serves the kebab-case name of every top-level output type in this block, including
`project-info`, `predict-summary` and `report-ref`. The nested types (`ArgSpec`, `CommandSpec`, `RungDev`,
`PredictItem`, `DoctorCheck`) appear inside their parent's schema and are not served on their own. `output_type` names the type a call returns for a task that is
not `local_only`; for a `local_only` task `predict run` returns `predict-summary` and `eval run` returns
`report-ref` (REQ-013-35). The `schema` command's own `output_type` is `json-schema`, which `schema` does not
serve; REQ-013-12 (M1) exempts it. `schema money` also serves the `$defs/money` definition that every task input schema uses (REQ-013-39). `champion` (`model promote`) is refused with `E_SCHEMA_UNKNOWN` until M1 defines
the type. The command list lives in `api/catalog.py` as `COMMANDS` (R-10).

`runs/<run_id>/config.json` content (written by `run start` through `RunStore.create`; no absolute path):

```json
{"task": "classify-expense", "task_version": 1, "task_spec_hash": "ts_...", "dataset_ids": ["ds_..."],
 "dataset_hash": "dh_...", "backend": "local-cpu", "rungs": ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"],
 "serving_rung": "tfidf_logreg", "candidate": "tfidf_logreg", "privacy_class": "local_only", "params": {}, "seed": 1337, "recipe_id": "classify/v1"}
```

`CommandSpec.mcp_tool` is the name of the section 1.9 tool that has the command's operation, and null
for `model promote`.

`schema TYPE` names (kebab-case of the class name): `envelope`, `error-item`, `task-spec`, `job-spec`,
`report`, `import-result`, `capabilities`, `artifact-manifest`, `project-config`, `predict-result`,
`command-catalog`, `run-start-result`, `doctor-report`; from M1 also `run-batch-result` and `comparison`
(SPEC-007 REQ-007-47).

### 1.5 `run start` order

`run start` runs in process (ADR-015 as amended). Steps, in order; it stops at the first failing
step with that step's error code:

1. Load and validate the task. 2. `require_implemented(shape)` (`E_SHAPE_NOT_IMPLEMENTED`). 3. Holdout carve complete, not pending (`E_HOLDOUT_NOT_LOCKED`). 4. `ProtectedStore.check_binding(task, privacy_class, dataset_id)`: the privacy class, project, task and carved dataset equal the frozen ones (`E_PRIVACY_REFUSED` exit 8 or `E_VALIDATION`). 5. Every dataset ID exists (`E_DATASET_NOT_FOUND`). 6. Backend loaded, and ready for every rung it will train: its readiness probe passes and the rung's weights are present (`E_BACKEND_UNAVAILABLE` with the backend's own message and hint, for example `model fetch`). 7. Privacy: `enforce_privacy` for the backend with the **frozen** class, exit 8. 8. `select_rows` (SPEC-006 section 1.7): a read-only, immutable `Selection` with its `dataset_hash`. A selection with no dev row fails here with `E_VALIDATION`, because no rung could be measured. 9. Build the config (SPEC-001 section 1.4 `config.json` keys, relative paths only, the `dataset_hash`, the candidate and the frozen privacy class). 10. `RunStore.create(task, config, key)`: it generates the run ID once and returns it in the record; nothing else computes a run ID. 11. `materialize(selection, runs/<run_id>/inputs)`: it re-checks each dataset file hash against the `Selection` (`dataset_changed`). 12. Build one `JobSpec` per rung (relative paths). 13. For each rung: `backend.submit` (trains in process), `fetch_artifacts` into `runs/<run_id>/artifacts/<rung>` (which writes `decision.json`), then dev metrics into `runs/<run_id>/dev_metrics.json`. Its shape is `{"rungs": [RungDev, ...]}` in rung order (R-10). A backend error raised after `submit` keeps its own code (for example `E_VALIDATION` for a bad `--param`), with the run ID and `failed.json`; `job wait` still reports `E_JOB_FAILED` (REQ-008-19).

Privacy, binding and every validation step come before `RunStore.create`, so a refused run leaves no
`runs/<run_id>` directory (REQ-004-16). A failure after step 10 writes `runs/<run_id>/failed.json`
with the error code and nothing else.

### 1.6 After `run start`

`run start` returns when all four rungs have finished. There are no job IDs and no `job` commands in M0.
`eval run` loads the four predictors from `runs/<run_id>/artifacts/` and scores them on the holdout, after `check_binding` (REQ-013-36).

### 1.7 `predict run`

`check_binding` first (REQ-013-36), then it requires the run's `config.json` `task` to equal `--task`. It loads
`load_predictor(runs/<run_id>/artifacts/<serving_rung>)`, validates each input against `input_schema` (failure:
`E_VALIDATION`, whose message holds the JSON pointer and the keyword only, never the value) and predicts. An item needs
review when `decide(confidence, threshold)` is false, using the `decision.json` threshold that `eval run` uses. For a
`local_only` task the raw items go to `<protected>/outputs/<task>/<result_ref>.jsonl` and the command returns a
`PredictSummary` (counts and `result_ref`) and no label; the in-process API still returns `PredictResult` for tests and
for a person's own code. When any item needs review `ok` is false and the error is `E_NEEDS_REVIEW` (exit 6): this is how
abstention is routed to review. The envelope `data` still holds the `PredictSummary` (SPEC-002 section 1.2 allows `data` when `ok` is false). Output checks (SPEC-005) are M1. No input text is echoed.

### 1.8 `doctor` checks

| id | fail when |
|---|---|
| `python_version` | not Python 3.12 |
| `core_imports` | `import subledger` fails |
| `extra_train` | `sklearn` missing (status `warn`) |
| `project_found` | no project (status `warn`) |
| `protected_store` | missing, not mode 0700 and 0600, inside the project, or the binding record, `project.toml` and `meta` disagree on path or `project_id` (REQ-001-31) |
| `tier` | never `fail`; the message names the tier of each task (`T0` with no completed carve, `pending` for an unfinished carve, `T1` after a complete carve with the source file in `sealed/` and its digest matching) and says what that tier does and does not stop |
| `banned_packages` | `fitz` or `pymupdf` is importable |

`doctor` is `ok` when no check is `fail`. Otherwise it returns `E_CHECK_FAILED` (exit 3).

### 1.9 MCP tool manifest and server

The manifest and the stdio server are built in M0 by S-M0-15 (ADR-020). Every M0 operation is one
tool, except the excluded ones.

`surfaces/mcp_manifest.py` holds `TOOLS: tuple[McpTool, ...]`, `EXCLUDED_OPERATIONS` and
`FORBIDDEN_WORDS`. It does not import the MCP SDK.

```python
class McpTool(BaseModel):
    name: str; profile: Literal["use", "research"]; operation: str      # key in OPERATIONS
    cli_path: list[str]; input_type: str; output_type: str; milestone: str; description: str
EXCLUDED_OPERATIONS = frozenset({"model.promote", "approval.issue", "ledger.show", "data.import", "data.readiness", "eval.compare"})
FORBIDDEN_WORDS = ("holdout", "promote", "promotion", "approval", "approve", "token", "budget", "ledger", "secret")
```

M0 tools:

| Tool | Profile | Operation | CLI path | Input | Output (`data`) |
|---|---|---|---|---|---|
| `predict` | use | `predict.run` | `predict run` | `{task, run, input?, file?, project?}` | `PredictSummary` for a `local_only` task, `PredictResult` otherwise |
| `project_init` | research | `project.init` | `project init` | `{path, name?}` | `ProjectInfo` |
| `data_carve` | research | `data.carve` | `data carve` | `{task, file?, provenance, mapping_file?, resume?, project?}` | `ImportResult` |
| `task_run` | research | `run.start` | `run start` | `{task, datasets, backend?, seed?, rung?, params?, project?}` (`rung`: as `--rung`; `params`: a list of `"KEY=VALUE"` strings, as `--param`; R-10 F-10-10) | `RunStartResult` |
| `eval_run` | research | `eval.run` | `eval run` | `{task, run, project?}` | `ReportRef` for a `local_only` task, `Report` otherwise |
| `commands` | research | `meta.commands` | `commands` | `{}` | `CommandCatalog` |
| `schema` | research | `meta.schema` | `schema` | `{type}` | JSON Schema object |
| `doctor` | research | `meta.doctor` | `doctor` | `{project?}` | `DoctorReport` |

A field with `?` is optional. `predict` takes exactly one of `input` and `file`, as the CLI does.

Excluded operations:

| Operation or action | Why it has no tool |
|---|---|
| `model.promote` (M0: refusal only) | Model promotion is a human step (ADR-017) |
| `approval.issue` (never built) | Approval issue (ADR-017) |
| `data.readiness` | A command for the owner. No tool is specified (SPEC-016 section 1.12) |
| `ledger.show` (M1) | The budget ledger |
| Any operation that returns holdout rows or labels (none exists) | The holdout boundary (AGENTS.md section 7) |
| Any operation that changes a budget or the ledger (none exists in M0) | The budget is a human control (REQ-001-32) |

`project_init` takes no `budget_usd`, `eval_quota` or `min_cell_size`: they are protected controls
(REQ-001-32). The server passes none of them, so the defaults of `project.init` apply (SPEC-001 section 1.5: the budget is 0, so no spend is allowed).

M1 tools, built with their operations:

| Tool | Profile | Operation | Input | Output |
|---|---|---|---|---|
| `submit_correction` | use | `data.correct` | `{task, row_id, correct_output}` | `CorrectionResult` |
| `task_plan` | research | `task.plan` | `{task, family?}` (as `--family`) | `Plan` (SPEC-011) |
| `eval_report` | research | `eval.report` | `{run}` | `Report` |
| `job_status` | research | `job.status` | `{job}` | `JobRecord` |
| `job_wait` | research | `job.wait` | `{job, timeout_s?}` | `JobRecord` |
| `job_events` | research | `job.events` | `{job, since?}` | `{events: list[Event]}`, backend log text withheld for every privacy class (REQ-013-30) |
| `job_cancel` | research | `job.cancel` | `{job}` | `JobRecord` |
| `job_list` | research | `job.list` | `{run?}` | `{jobs: list[JobRecord]}` |

Any other operation that a later milestone adds to `OPERATIONS` also gets a tool, unless it is on the
excluded list.

The server never exposes holdout rows or labels, promotion, approval or budget changes. Server rules:

- stdio first; one server with `--profile use` (default) or `--profile research`. The profile is fixed
  for the life of the process, so a host that needs both starts two servers.
- Every tool call runs its operation through `run_operation` and returns the same `Envelope` as the
  CLI. The server does not use SDK input validation or SDK exception text, which can repeat argument
  values.
- The server is an agent session: it sets `SUBLEDGER_AGENT=1` for its own process.
- The project of a call is its `project` field, resolved in the order of section 1.2 (field, env
  `SUBLEDGER_PROJECT`, upward search).
- Tool descriptions are static text in `TOOLS`. They never hold document or project data.
- Only protocol messages go to stdout. Library logs are dropped; for an unexpected error only its class name reaches stderr (R-15 F-15-01).
- A call with an argument that is not in the tool's input fields is refused with `E_VALIDATION` (REQ-013-37).
- Resources: `subledger://schema/<TypeName>`, the JSON Schema of an output type, in both profiles; and
  `subledger://runs/<run_id>/report`, the `report.json` of a run, in `research` only. A report is read from
  the project that section 1.2 resolves when the server starts (`SUBLEDGER_PROJECT`, then upward search).
  A `run_id` that names no run directory under `runs/` is refused. For a `local_only` task the report
  resource is refused with `E_PRIVACY_REFUSED`: the host gets the `ReportRef` from `eval_run`, as the CLI
  does, and the full report stays under `runs/` (REQ-013-35). No other file is served and no directory
  outside `runs/` is listed.
- Document text and any row text in a result is wrapped in a delimited data field:

```
<<<SUBLEDGER_DATA id=NONCE>>>
...text...
<<<END_SUBLEDGER_DATA id=NONCE>>>
```

  `NONCE` is 16 random hex digits per response and is regenerated until the text does not contain the end marker. Instructions never contain document text. The one row-derived value in an M0 tool result is
  `PredictItem.label` of a non-`local_only` `predict` result, and the server wraps it. The wrapper is
  built in M0 so that a later tool cannot skip it.
- For a `local_only` task, a tool result contains no row text except the caller's own input echoed back inside the delimited field. The CLI follows the same rule (REQ-013-35).

**Launcher.** The `subledger` script points to `subledger.surfaces.launcher:main`. For `mcp serve [--profile
use|research]` it starts the server. For every other argument list it calls `subledger.cli.main:main`
unchanged. It imports the server, and the `mcp` package, only for `mcp serve`, so a core-only install runs
every CLI command. Without the `mcp` extra, `mcp serve` exits 2 and names the extra on stderr (REQ-013-38).
Only the `subledger` script serves MCP: `python -m subledger mcp serve` goes to the CLI, which has no such
command.

### 1.10 Local API (M4; outline)

Bound to `127.0.0.1` on a random port chosen by the desktop shell. Every request carries
`Authorization: Bearer <per-session token>`, generated at sidecar start and passed to the UI over
a private channel. Routes map one to one to `OPERATIONS` (`POST /v1/ops/<operation>` with the request model,
response is an `Envelope`). Events stream at `GET /v1/jobs/<id>/events` (protocol per ADR-014). The same
privacy, holdout and approval rules apply; approval is a native dialog in the shell, not an API call.

### 1.11 M1 commands and tools (ADR-021)

| Command | Operation | Mutating | MCP tool |
|---|---|---|---|
| `preset list` | `preset.list` | no | `preset_list` |
| `task new` | `task.new` | yes | `task_new` |
| `task plan` | `task.plan` | no | `task_plan` |
| `data profile` | `data.profile` | no | `data_profile` |
| `data import` | `data.import` | yes | none (a person only) |
| `data correct` | `data.correct` | yes | `submit_correction` |
| `eval report` | `eval.report` | no | `eval_report` |
| `eval compare` | `eval.compare` | yes | none (a person only) |
| `run batch` | `run.batch` | yes | `task_batch` |
| `model list` | `model.list` | no | `model_list` |
| `model fetch` | `model.fetch` | yes | `model_fetch` |
| `model champion` | `model.champion` | no | `model_champion` |
| `hardware show` | `hardware.show` | no | `hardware_show` |
| `job status`, `job wait`, `job events`, `job list` | `job.*` | no | `job_status`, `job_wait`, `job_events`, `job_list` |
| `job cancel` | `job.cancel` | yes | `job_cancel` |

### 1.12 M3 commands and tools (ADR-026, SPEC-015)

| Command | Operation | Mutating | MCP tool |
|---|---|---|---|
| `block list` | `block.list` | no | `block_list` |
| `block show` | `block.show` | no | `block_show` |
| `pipeline check` | `pipeline.check` | no | `pipeline_check` |
| `pipeline run` | `pipeline.run` | yes | `pipeline_run` |
| `pipeline show` | `pipeline.show` | no | `pipeline_show` |
| `pipeline cancel` | `pipeline.cancel` | yes | `pipeline_cancel` |
| `data readiness` | `data.readiness` | no | none |

The six `block` and `pipeline` tools are in the profile `research`. SPEC-015 defines their input and output.

SPEC-016 section 1.12 defines `data readiness`.

`data correct` and `submit_correction` take a `row_id`. Only a train or dev row ID that the caller can already see is
applied. Every other ID is queued for a person and not applied. The response is the same in both cases
(REQ-006-26), so it does not tell whether an ID is in the holdout.

No command is `costly`: this M1 has no paid backend. All new tools are in profile `research`. `predict` stays
in profile `use` and its `run` input becomes optional (the champion).

## 2 Requirements

- **REQ-013-01** `[M0 · S-M0-10]` The Typer/click command tree MUST be generated from `COMMANDS`, and `subledger commands --json` MUST return the same list, with `catalog_version = 1`, so that an agent can find every M0 command, its arguments, its output type and its exit codes from that one call.
- **REQ-013-02** `[M0 · S-M0-10]` The command paths, with each command's `operation`, `mutating` and `costly`, MUST match the M0 table in section 1.3, and `supports_dry_run` and `supports_idempotency` MUST be false for every M0 command. From M1 the rule that the set equals that table is replaced by REQ-013-40.
- **REQ-013-03** `[M0 · S-M0-10]` With `--json`, every command MUST write exactly one envelope line to stdout (compact JSON, one trailing newline, no NaN) and nothing else, and library warnings, `print` calls and log records MUST go to stderr or be suppressed so that stdout parses as that one line.
- **REQ-013-04** `[M0 · S-M0-10]` The process exit code MUST equal `exit_code_for` of the envelope, for success and for each error code that the commands in the table can return.
- **REQ-013-05** `[withdrawn]` Withdrawn, merged into REQ-013-03. The ID stays so links and tests keep resolving.
- **REQ-013-06** `[M1]` For every command with `supports_dry_run`, running with `--dry-run` MUST return `data.plan` and a `dry_run` warning, and MUST leave the project directory and the protected store byte-identical. Trigger: the first command that spends money or rewrites many files (first paid backend).
- **REQ-013-07** `[M1]` A command without `supports_dry_run` MUST reject `--dry-run` with `E_USAGE` and exit code 2. Trigger: the first command that spends money or rewrites many files (first paid backend).
- **REQ-013-08** `[M1]` For every mutating command, a repeat with the same `--idempotency-key` and arguments MUST return the first envelope plus an `idempotent_replay` warning, and with different arguments MUST return `E_IDEMPOTENCY_CONFLICT`. Trigger: the first command whose retry spends money or changes many files (first paid backend).
- **REQ-013-09** `[withdrawn]` Withdrawn, merged into REQ-001-17. The ID stays so links and tests keep resolving.
- **REQ-013-10** `[M0 · S-M0-10]` `subledger schema TYPE` MUST return `model_json_schema()` of the named type for every name in section 1.4 and `E_SCHEMA_UNKNOWN` for any other name.
- **REQ-013-11** `[M0 · S-M0-10]` `doctor` MUST return the check ids in section 1.8, MUST return `E_CHECK_FAILED` when any check has status `fail`, and its `tier` check MUST name `T0` for a task with no carve and `T1` for a carved task.
- **REQ-013-12** `[M1 · S-M1-09]` Every `CommandSpec` MUST carry `output_type` that is a name accepted by `schema`, and `exit_codes` that list only codes from SPEC-002. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-13** `[M1 · S-M1-09]` Modules under `subledger.cli` MUST import only `typer`, `click`, the standard library, `subledger.api` and `subledger.core`; modules under `subledger.api` MUST NOT import `typer` or `click`; and modules under `subledger.cli` or `subledger.api` MUST NOT import `pyarrow`, `duckdb`, `sklearn`, `numpy` or `sqlite3`. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-14** `[M0 · S-M0-10]` `run start` MUST perform the steps of section 1.5 in order, MUST stop at the first failing step with that step's error code, MUST run the binding check (step 4), privacy (step 7) and every validation before `RunStore.create`, MUST NOT write any file under `runs/` for a failure in steps 1 to 9, MUST write `runs/<run_id>/failed.json` for a failure after `RunStore.create`, and MUST let `RunStore.create` generate the only run ID.
- **REQ-013-15** `[M1]` `run start` MUST write `config.json` with the keys in section 1.4 and return `run_id`, `job_id`, and `quote_usd` and `reserved_usd` as 6-place decimal strings. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-16** `[M0 · S-M0-10]` `run start`, `eval run` and `predict run` MUST fail with `E_HOLDOUT_NOT_LOCKED` when the task has no completed carve (including a pending one), and `run start` MUST NOT materialize a dataset in that case.
- **REQ-013-17** `[M1 · S-M1-09]` After `job wait` returns ok for a `run start` job, `runs/<run_id>/artifacts/<rung>/manifest.json` and `runs/<run_id>/predictions.parquet` MUST exist, and a further `job status` call MUST change no file. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-18** `[M1 · S-M1-09]` `eval run` MUST fail with `E_JOB_NOT_FINISHED` when the run's job has not succeeded. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-19** `[M0 · S-M0-10]` `predict run` MUST validate inputs against `input_schema` (an error message never holds an input value), MUST flag `needs_review` with the same `decide` function and the same stored dev threshold that `eval run` uses, MUST return `E_NEEDS_REVIEW` (exit 6) when any item is flagged, and for a `local_only` task MUST return a `PredictSummary` with counts and a `result_ref` and print no label or input text, writing the raw items only under the protected `outputs/` directory (REQ-013-35).
- **REQ-013-20** `[withdrawn]` Withdrawn, merged into REQ-007-19 (ADR-017). The ID stays so links and tests keep resolving.
- **REQ-013-21** `[M0 · S-M0-10]` After a project with a locked holdout containing sentinel strings is created, no command in the table MUST print a sentinel on stdout or stderr, in `--json` or human mode, checked with `subledger.testing.leakscan` (REQ-001-33) over the captured output of every command and the project directory.
- **REQ-013-22** `[M1 · S-M1-09]` In human mode a command MUST print a one-line summary on success, MUST print `error[CODE]: message` and `hint: ...` on stderr on failure, and MUST use the same exit code as JSON mode. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-23** `[M1 · S-M1-09]` `job events --follow --json` MUST print one envelope per event as it is read and a final envelope with `data.done = true` and the terminal state. Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-24** `[M1 · S-M1-09]` `model list` MUST return verified entries by default and all entries with `--all`, `hardware show` MUST return a `HardwareProfile`, and `schema capabilities` MUST return the `Capabilities` schema. `backend list` and `backend capabilities` stay deferred (section 1.3). Trigger: the first built command that agents retry or that prints long output.
- **REQ-013-25** `[M0 · S-M0-15]` `TOOLS` in `mcp_manifest.py` MUST hold one tool for each M0 operation in `OPERATIONS` except those in the excluded list of section 1.9, with the names, operations, CLI paths, inputs and profiles of the M0 table there (`predict` alone in profile `use`, the other seven in profile `research`), and the `project_init` tool MUST NOT accept `budget_usd`, `eval_quota` or `min_cell_size`. From M1 the rule that `TOOLS` holds exactly those tools is replaced by REQ-013-41.
- **REQ-013-26** `[M0 · S-M0-15]` Tool names and input field names in `TOOLS` MUST NOT contain a word in `FORBIDDEN_WORDS`, and tools MUST NOT map to `approval.issue`, `model.promote`, `ledger.show`, or any operation that returns holdout rows.
- **REQ-013-27** `[M0 · S-M0-15]` Every tool whose operation exists in `OPERATIONS` MUST have the same `cli_path` as a command in `COMMANDS` with that operation, and that command's `mcp_tool` MUST equal the tool's name and MUST be null for a command with no tool.
- **REQ-013-28** `[M0 · S-M0-15]` `mcp_manifest.py` MUST NOT import the `mcp` package.
- **REQ-013-29** `[M0 · S-M0-15]` `subledger mcp serve --profile use|research` MUST serve the manifest tools of the chosen profile, and no other tool, over stdio with the official MCP Python SDK (`mcp`, MIT licence), default profile `use`, and MUST set `SUBLEDGER_AGENT=1` for its process, so that `data_carve` with provenance `real` refuses with `E_APPROVAL_REQUIRED` (REQ-006-25).
- **REQ-013-30** `[M0 · S-M0-15]` The MCP server MUST wrap document and row text in the delimited data field of section 1.9 with a fresh nonce per response, including each `PredictItem.label` of a `predict` result.
- **REQ-013-31** `[M0 · S-M0-15]` For a `local_only` task, MCP results MUST contain no row text other than the caller's own input (the protocol `id`, `method` and `protocolVersion` the SDK echoes back count as the caller's input, R-15 F-15-02), and no MCP result, on success or failure, MUST contain an exception message, a traceback or an input value taken from an error.
- **REQ-013-32** `[M0 · S-M0-15]` MCP resources MUST be limited to output-type JSON Schemas and `report.json` files, as section 1.9 states them, and MUST refuse a `report.json` resource for a `local_only` task with `E_PRIVACY_REFUSED`.
- **REQ-013-33** `[M4]` The local API MUST bind to `127.0.0.1` only and MUST reject a request without the per-session bearer token.
- **REQ-013-34** `[M4]` The local API MUST return `Envelope` bodies for every route and MUST NOT offer a route for approval.
- **REQ-013-35** `[M0 · S-M0-10]` For a `local_only` task, no output of any M0 command on stdout or stderr, in `--json` or human mode, on success or failure, MUST contain row content, a label value or a class name (visible or holdout), or an exception message or traceback: results are counts and references (`PredictSummary`, `ReportRef`), validation errors carry a JSON pointer and keyword only, and an unexpected exception prints its class name only (`E_INTERNAL`, exit 1). M0 has no flag that relaxes this; exposure to the host needs the M1 human consent. Raw predictions and the full report stay under the protected `outputs/` and `runs/` directories. The MCP resources and tools (S-M0-15) use the same projection. Where a later command prints row text (M1), it MUST sit in a delimited untrusted field with a fresh nonce (section 1.9). Tests MUST plant sentinels in labels, headers, invalid inputs and exception text and scan both streams and every hand-back file.
- **REQ-013-36** `[M0 · S-M0-10]` `run start`, `eval run` and `predict run` MUST call `ProtectedStore.check_binding` before they read, train on, score, print or write any data, and MUST refuse with `E_PRIVACY_REFUSED` (exit 8) when the task's privacy class differs from the frozen class (a `local_only` carve followed by an edited class, relaxed or tightened), and with `E_VALIDATION` for a mismatched task, project, dataset or run, with no file written and no output before the refusal.
- **REQ-013-37** `[M0 · S-M0-15]` The MCP server MUST reject a tool call that holds an argument not in the tool's input fields in `TOOLS` with `E_VALIDATION`, naming the argument only, and MUST NOT call the operation.
- **REQ-013-38** `[M0 · S-M0-15]` With the `mcp` package unimportable, `subledger.surfaces.launcher.main` MUST pass every argument list that does not start with `mcp serve` to `subledger.cli.main.main` unchanged, and `mcp serve` MUST exit 2 with a stderr line that names the `mcp` extra.
- **REQ-013-39** `[M0 · S-M0-INT-C]` `subledger schema money` MUST return `taskspec.schemas.money_schema()`, and the hint of an `E_VALIDATION` error whose pointer names a field declared as `$ref: "#/$defs/money"` MUST name `subledger schema money`, and so MUST the help of the `--input` argument of `predict run` in the `commands` table. The hint is fixed text; it carries no input value (REQ-013-35). Found by the first agent-session recording: the subject could not learn the money shape from the command list.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-013-40** `[M1 · S-M1-09]` The command paths MUST equal the M0 table of section 1.3 plus the M1 table of section 1.11, with matching `operation`, `mutating` and `costly`; this replaces the set rule of REQ-013-02.
- **REQ-013-41** `[M1 · S-M1-09]` `TOOLS` MUST hold the M0 tools plus the tools of section 1.11, `model.promote`, `approval.issue`, `ledger.show`, `data.import` and `eval.compare` MUST have none, and REQ-013-26 and REQ-013-31 MUST hold for every new tool; this replaces the set rule of REQ-013-25.
- **REQ-013-42** `[M1 · S-M1-09]` `run start` MUST take `--rung` (default `tfidf_logreg`), record it as `serving_rung`, submit the job through the job runner to the backend the plan names, and refuse a blocked rung before any file is written. The MCP `task_run` tool MUST take the same `rung`, and `task_plan` MUST take `family` as `task plan --family` does, so an agent can train every rung the plan allows.
- **REQ-013-43** `[M1 · S-M1-09]` `task new` MUST write `tasks/<name>/task.yaml` from a recipe or from a custom Classify description, MUST NOT carve or lock anything, and its help and result MUST say that the owner approves the file by running `data carve` at a terminal.
- **REQ-013-44** `[M1 · S-M1-12]` An end-to-end test MUST run intake, carve, plan, train, eval, promote (test console seam) and champion predict on synthetic data for each of the four recipes, labelled smoke, using only CPU rungs. Promotion refuses evidence that is not `real` (REQ-007-33), so the test MUST assert that refusal on the smoke project, then run promote and champion predict in a second test-only project whose same synthetic rows are stamped `real`; that result is still a smoke result and MUST NOT be presented as evidence on real data.
- **REQ-013-45** `[M1 · S-M1-09]` When `SUBLEDGER_AGENT=1` is already in its environment at start, as under `subledger-guard` (REQ-001-36), `mcp serve` MUST NOT list or run `project_init`: a call to it returns `E_APPROVAL_REQUIRED` and creates nothing, so an agent cannot create a project as the store user.
- **REQ-013-46** `[M1 · S-M1-09]` `run batch` MUST read a YAML or JSON file with `runs`, a list of 1 to 50 items with only the keys `rung`, `backend`, `seed`, `params` and `lookup_first`, MUST validate the whole file before the first run, and MUST then do one `run start` per item in order, going on after a failure. The result MUST hold for each item its state, and for a run that succeeded its run id and the dev result of its serving rung, for a failed one the error code (`E_INTERNAL` for an unexpected error, without its text) and no run id; when any item failed the command MUST return the first error code with the full result as `data`. Trigger: the first comparison of more than two settings.
- **REQ-013-47** `[M1 · S-M1-09]` `eval compare` MUST refuse an agent session (`SUBLEDGER_AGENT` is set) with `E_APPROVAL_REQUIRED` before it opens the file, because the file holds the labels of holdout rows; MUST match its rows to the split through the import pipeline and the mapping of the carve; MUST refuse an accepted value other than true or false, in any letter case; and MUST print the totals of REQ-007-47 only, for a `local_only` task too.

## 3 Acceptance

- **AC-013-01** `[REQ-013-01]` `tests/cli/test_command_registry.py::test_req_013_01_tree_generated_from_registry`
- **AC-013-02** `[REQ-013-02]` `tests/cli/test_command_registry.py::test_req_013_02_command_set_matches_table`
- **AC-013-03** `[REQ-013-03]` `tests/cli/test_output.py::test_req_013_03_one_envelope_on_stdout`
- **AC-013-04** `[REQ-013-04]` `tests/cli/test_output.py::test_req_013_04_exit_code_matches_envelope`
- **AC-013-06** `[REQ-013-06]` `tests/cli/test_dry_run.py::test_req_013_06_dry_run_changes_nothing_for_every_command`
- **AC-013-07** `[REQ-013-07]` `tests/cli/test_dry_run.py::test_req_013_07_dry_run_rejected_where_unsupported`
- **AC-013-08** `[REQ-013-08]` `tests/cli/test_idempotency.py::test_req_013_08_replay_and_conflict`
- **AC-013-10** `[REQ-013-10]` `tests/cli/test_meta.py::test_req_013_10_schema_command`
- **AC-013-11** `[REQ-013-11]` `tests/cli/test_meta.py::test_req_013_11_doctor_checks_and_exit`
- **AC-013-12** `[REQ-013-12]` `tests/cli/test_command_registry.py::test_req_013_12_output_types_and_exit_codes_valid`
- **AC-013-13** `[REQ-013-13]` `tests/cli/test_layers.py::test_req_013_13_no_logic_in_surfaces`
- **AC-013-14** `[REQ-013-14]` `tests/cli/test_run_start.py::test_req_013_14_step_order_and_codes`, `tests/cli/test_run_start.py::test_req_013_14_model_rung_not_ready`, `tests/cli/test_run_start.py::test_req_013_14_no_dev_rows`
- **AC-013-15** `[REQ-013-15]` `tests/cli/test_run_start.py::test_req_013_15_config_json_and_result`
- **AC-013-16** `[REQ-013-16]` `tests/cli/test_run_start.py::test_req_013_16_requires_locked_holdout`
- **AC-013-17** `[REQ-013-17]` `tests/cli/test_jobs.py::test_req_013_17_artifacts_present_after_wait`
- **AC-013-18** `[REQ-013-18]` `tests/cli/test_jobs.py::test_req_013_18_eval_needs_finished_job`
- **AC-013-19** `[REQ-013-19]` `tests/cli/test_predict.py::test_req_013_19_predict_checks_and_needs_review`
- **AC-013-21** `[REQ-013-21]` `tests/cli/test_holdout_isolation.py::test_req_013_21_no_command_prints_holdout_sentinels`
- **AC-013-22** `[REQ-013-22]` `tests/cli/test_output.py::test_req_013_22_human_mode`
- **AC-013-23** `[REQ-013-23]` `tests/cli/test_jobs.py::test_req_013_23_follow_stream`
- **AC-013-24** `[REQ-013-24]` `tests/cli/test_meta.py::test_req_013_24_model_hardware_backend_outputs`
- **AC-013-25** `[REQ-013-25]` `tests/surfaces/test_mcp_manifest.py::test_req_013_25_tool_list_and_profiles`
- **AC-013-26** `[REQ-013-26]` `tests/surfaces/test_mcp_manifest.py::test_req_013_26_forbidden_words_and_operations`
- **AC-013-27** `[REQ-013-27]` `tests/surfaces/test_mcp_manifest.py::test_req_013_27_tools_map_to_cli_paths`
- **AC-013-28** `[REQ-013-28]` `tests/surfaces/test_mcp_manifest.py::test_req_013_28_no_mcp_import`
- **AC-013-29** `[REQ-013-29]` `tests/surfaces/test_mcp_server.py::test_req_013_29_stdio_server_profiles`
- **AC-013-30** `[REQ-013-30]` `tests/surfaces/test_mcp_server.py::test_req_013_30_delimited_data_field`
- **AC-013-31** `[REQ-013-31]` `tests/surfaces/test_mcp_server.py::test_req_013_31_local_only_results_have_no_row_text`, `tests/jobs/test_commands.py::test_req_013_31_job_events_withholds_backend_log_text`
- **AC-013-32** `[REQ-013-32]` `tests/surfaces/test_mcp_server.py::test_req_013_32_resources_limited`
- **AC-013-33** `[REQ-013-33]` `tests/surfaces/test_local_api.py::test_req_013_33_localhost_and_token`
- **AC-013-34** `[REQ-013-34]` `tests/surfaces/test_local_api.py::test_req_013_34_envelope_bodies_no_approval_route`
- **AC-013-35** `[REQ-013-35]` `tests/cli/test_redaction.py::test_req_013_35_local_only_output_has_no_row_content`
- **AC-013-36** `[REQ-013-36]` `tests/cli/test_binding.py::test_req_013_36_binding_checked_before_any_output`
- **AC-013-37** `[REQ-013-37]` `tests/surfaces/test_mcp_server.py::test_req_013_37_unknown_arguments_rejected` sends `budget_usd`, `eval_quota` and `min_cell_size` to `project_init`; each call returns `E_VALIDATION` and no project is created.
- **AC-013-38** `[REQ-013-38]` `tests/surfaces/test_launcher.py::test_req_013_38_cli_runs_without_mcp_extra` blocks the `mcp` import in a subprocess, as `tests/repo/test_core_only.py` does.
- **AC-013-39** `[REQ-013-39]` `tests/cli/test_meta.py::test_req_013_39_money_schema_and_hint` reads `schema money`, then sends `predict run` an input whose money field is the string `"42.50"` and checks the hint, and checks the `--input` help in `commands --json`.
- **AC-013-40** `[REQ-013-40]` `tests/cli/test_command_registry.py::test_req_013_40_m1_command_set`
- **AC-013-41** `[REQ-013-41]` `tests/surfaces/test_mcp_manifest.py::test_req_013_41_m1_tool_set`
- **AC-013-42** `[REQ-013-42]` `tests/cli/test_run_start.py::test_req_013_42_rung_selection`
- **AC-013-43** `[REQ-013-43]` `tests/cli/test_intake.py::test_req_013_43_task_new_never_carves`
- **AC-013-44** `[REQ-013-44]` `tests/e2e/test_m1_flow.py::test_req_013_44_four_recipes`
- **AC-013-45** `[REQ-013-45]` `tests/surfaces/test_mcp_server.py::test_req_013_45_no_project_init_under_guard`
- **AC-013-46** `[REQ-013-46]` `tests/cli/test_real_data_loop.py::test_req_013_46_run_batch` and `tests/pipelines/test_match_run.py::test_req_013_46_match_task_batch_is_refused`
- **AC-013-47** `[REQ-013-47]` `tests/cli/test_real_data_loop.py::test_req_013_47_eval_compare`

## 4 Failure modes

- [RISK-04](../risks.md#risk-04) Real data leaks through an MCP host transcript. The CLI transcript is as exposed as the MCP host: the CLI redacts row content for `local_only` tasks (REQ-013-35). The MCP server does the same (REQ-013-31) and its manifest forbids holdout, approval and budget tools (REQ-013-26). Any MCP tool result can end up in a cloud model's transcript, so tools return aggregates and IDs by default.
- [RISK-05](../risks.md#risk-05) Prompt injection through document content. Document text goes only into the delimited data field with a per-response nonce (REQ-013-30). Tool descriptions and system text never include document text. The delimiter reduces the risk and does not remove it: a host model can still be talked into following text it was told is data. The model that reads documents in this project is the small local model, which has no tools.
- [RISK-02](../risks.md#risk-02) Holdout leakage through any surface. REQ-013-21 runs a sentinel test across the whole command table.
- [RISK-06](../risks.md#risk-06) Scope sprawl. M0 ships the CLI and a thin stdio MCP server over the same operations. No new operation, no network transport and no local API (M4).
- [RISK-09](../risks.md#risk-09) Desktop sidecar fragility. The local API is the same `OPERATIONS` table behind HTTP, so the desktop does not need a second code path (REQ-013-34).
- Flag drift between CLI and MCP. Both use `OPERATIONS`, and tests compare `TOOLS` with `OPERATIONS` and `COMMANDS` (REQ-013-25, REQ-013-27).
- An agent allocates a pty to reach the M1 promote step. Accepted risk at T0 and T1, closed at T2 (ADR-017, SPEC-007).
- Stdout polluted by a library. Output is checked per command (REQ-013-03) and the CLI redirects `sys.stdout` for the duration of the operation, writing the envelope to the real stdout at the end.
- `--dry-run` that writes. Built with the first command that has a dry run (REQ-013-06, M1); the test hashes both trees.

## 5 Out of scope

- `data correct`, `task plan` and the other M1 operations, and therefore their tools (M1).
- An MCP transport other than stdio.
- The local API and the desktop shell (M4).
- Shell completion, a TUI and colour themes.
- Authentication for multi-user setups.
- `subledger serve` for runtime inference (SPEC-012).

## 6 Open questions

- **Q-013-2** Should `task_run` in the `research` profile be able to start paid backends, or only after a human sets a budget? M1 proposal: budgets are set by the human in the protected store (REQ-001-32), never by a tool. Owner: coordinator. Due: M1 planning.
- **Q-013-4** What is the default of `project init --budget-usd`? Resolved (2026-12-22, coordinator decision): 0, which means no spend is allowed (SPEC-001 section 1.5). Owner: coordinator. Due: M0, before S-M0-15 builds (done).
- **Q-013-3** The stdout redirect in REQ-013-03 can hide output from subprocess children. Do we need a pipe for them? Resolved (2026-12-22, R-10): the redirect is at file-descriptor level, so children inherit it; no M0 operation needs a pipe.
- **Q-013-5** The `E_INTERNAL` traceback file of SPEC-002 section 1.3 (mode 0600 under the protected `logs/`) is not built in S-M0-10. Owner: coordinator, M0 integration task (a `ProtectedStore` method plus one call in `registry.invoke`). Due: before the M0 gate. Resolved (2026-12-22, M0 integration): `ProtectedStore.write_traceback`, called from `registry.invoke`.
- **Q-013-6** MCP tool calls run the operation synchronously on the server's event loop, so a long `task_run` blocks other requests. Should M1 run operations in a worker thread? Owner: coordinator. Due: M1 planning (R-15 F-15-04, accepted for M0).
- Ruling (R-10 F-10-06): a source column name is schema metadata, not row content. It may appear in a `local_only` error message; a row value never may.
