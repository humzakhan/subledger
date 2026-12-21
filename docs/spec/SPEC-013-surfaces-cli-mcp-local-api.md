# SPEC-013 Surfaces: CLI, MCP, local API

- ID: SPEC-013
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-05](../01-outcomes.md#out-05), [OUT-07](../01-outcomes.md#out-07)
- Milestone: M0 (CLI and the MCP tool manifest); M1 (MCP server); M4 (local API)
- Built by: S-M0-10 (M0 items)

All surfaces call one core API. There is no logic in a surface. This spec fixes
the CLI contract and the MCP tool list, and outlines the local API for the desktop.

Decisions behind this spec: [ADR-008](../adr/ADR-008-mcp-server-profiles.md),
[ADR-013](../adr/ADR-013-cli-framework.md), [ADR-014](../adr/ADR-014-local-api-protocol.md).
Overview: [surfaces](../architecture/surfaces.md).

## 1 Contract

Code: `src/subledger/api/` (core API: one module per noun, plus `registry.py`
that holds `OPERATIONS`), `src/subledger/cli/` (`main.py`, `commands.py`,
`render.py`), `src/subledger/surfaces/mcp_manifest.py`, `src/subledger/__main__.py`.

### 1.1 Layers

```
cli/        parses argv, calls api.<operation>, prints the Envelope. imports: typer, click, json, sys, subledger.api, subledger.core
api/        one function per operation; wires services (data, jobs, scoring, ...) into OperationSpecs; no click, no printing
services    data/, jobs/, scoring/, checks/, taskspec/, backends/, registry/, hardware/, storage/
core/       envelope, errors, privacy, money, ids
```

`api/registry.py` exports `OPERATIONS: dict[str, Operation]` where
`Operation = (OperationSpec, handler)`. The CLI and the MCP server both look
operations up there.

### 1.2 Global behaviour

| Item | Rule |
|---|---|
| Invocation | `subledger <noun> <verb> [args] [options]` |
| `--json` | Print the envelope as one JSON line on stdout. Without it, print a short human summary. Env `SUBLEDGER_JSON=1` has the same effect as `--json`. |
| stdout | In JSON mode only the envelope. Logs, progress and warnings from libraries go to stderr. |
| `--project PATH` | Project directory. Order of resolution: flag, env `SUBLEDGER_PROJECT`, upward search from the working directory. |
| `--dry-run` | Present on every command with `supports_dry_run`. Returns `data = {plan, estimate}` and changes nothing. |
| `--idempotency-key KEY` | Present on every command with `supports_idempotency` (all mutating commands). |
| Exit code | `exit_code_for(envelope.errors)` (SPEC-002). |
| Human mode errors | `error[CODE]: message` then `hint: ...` on stderr, same exit code. |
| Agent marker | Env `SUBLEDGER_AGENT=1` marks an agent session. `approval issue` refuses when it is set (SPEC-007). |

### 1.3 Command table (M0)

All commands accept `--json`, `--project`. `Dry` = has `--dry-run`. `Idem` = has `--idempotency-key`.
`Out` is the Pydantic type of `data` (`subledger schema <out-kebab>` prints its JSON Schema).

| Command | Arguments and options | Operation | Mut | Cost | Dry | Idem | Out |
|---|---|---|---|---|---|---|---|
| `project init` | `PATH`, `--name TEXT` | `project.init` | y | n | y | y | `ProjectInfo` |
| `project info` | | `project.info` | n | n | | | `ProjectInfo` |
| `task new` | `NAME`, `--shape classify` | `task.new` | y | n | y | y | `SavedTask` |
| `task validate` | `NAME_OR_PATH` | `task.validate` | n | n | | | `TaskValidation` (`{ok, issues[]}`; errors if not ok) |
| `task show` | `NAME` | `task.show` | n | n | | | `TaskShow` (`{spec, spec_hash}`) |
| `task list` | | `task.list` | n | n | | | `list[TaskSummary]` |
| `check list` | | `check.list` | n | n | | | `list[CheckInfo]` |
| `data import` | `--task`, `FILE`, `--provenance real\|synthetic`, `--mapping-file PATH`, `--strict` | `data.import` | y | n | y | y | `ImportResult` |
| `data lock-holdout` | `--task` | `data.lock-holdout` | y | n | y | y | `LockResult` |
| `data profile` | `--task`, `--dataset` | `data.profile` | n | n | | | `DatasetProfile` |
| `data list` | `--task` | `data.list` | n | n | | | `list[DatasetSummary]` |
| `run start` | `--task`, `--dataset ID` (repeatable), `--backend NAME` (default `local-cpu`), `--base-model ID` (default `classical-tfidf-logreg`), `--seed INT` (default `split.seed`), `--param KEY=VALUE` (repeatable, int, str or bool) | `run.start` | y | y | y | y | `RunStartResult` |
| `run show` | `RUN_ID` | `run.show` | n | n | | | `RunRecord` |
| `run list` | `--task` | `run.list` | n | n | | | `list[RunRecord]` |
| `job status` | `JOB_ID` | `job.status` | n | n | | | `JobRecord` |
| `job wait` | `JOB_ID`, `--timeout SECONDS` | `job.wait` | n | n | | | `JobRecord` |
| `job cancel` | `JOB_ID` | `job.cancel` | y | n | y | y | `JobRecord` |
| `job events` | `JOB_ID`, `--since SEQ`, `--follow` | `job.events` | n | n | | | `list[Event]` |
| `job list` | `--run` | `job.list` | n | n | | | `list[JobRecord]` |
| `eval run` | `--task`, `--run` | `eval.run` | y | n | y | y | `Report` |
| `eval report` | `RUN_ID`, `--format json\|md` | `eval.report` | n | n | | | `Report` or markdown text in `data.markdown` |
| `approval issue` | `--task`, `--run` | `approval.issue` | y | n | | | `IssuedApproval` (interactive terminal only) |
| `model promote` | `--task`, `--run`, `--approval-token TOKEN` (or env `SUBLEDGER_APPROVAL_TOKEN`) | `model.promote` | y | n | y | y | `Champion` |
| `model champion` | `--task` | `model.champion` | n | n | | | `Champion` or `null` |
| `model list` | `--shape`, `--all` | `model.list` | n | n | | | `list[ModelEntry]` |
| `ledger show` | `--task` | `ledger.show` | n | n | | | `LedgerSummary` |
| `backend list` | | `backend.list` | n | n | | | `list[str]` |
| `backend capabilities` | `NAME` | `backend.capabilities` | n | n | | | `Capabilities` |
| `hardware show` | | `hardware.show` | n | n | | | `HardwareProfile` |
| `predict run` | `--task`, `--run`, `--input JSON` or `--file PATH` (JSON object, JSON array, or JSON Lines) | `predict.run` | n | n | | | `PredictResult` |
| `commands` | | `meta.commands` | n | n | | | `CommandCatalog` |
| `schema` | `TYPE` | `meta.schema` | n | n | | | JSON Schema object |
| `doctor` | | `meta.doctor` | n | n | | | `DoctorReport` |
| `version` | | `meta.version` | n | n | | | `{version}` |

`approval issue` is the only command that cannot run without a terminal.

`task.validate` returns the issues of `validate_task_file` (SPEC-003) plus those of `validate_check_refs` (SPEC-005), and its `ok` is true only when both lists are empty.

### 1.4 Types

```python
class ArgSpec(BaseModel):      name: str; kind: Literal["argument","option","flag"]; type: Literal["str","int","path","bool","choice"]; required: bool; choices: list[str] | None; repeatable: bool; help: str
class CommandSpec(BaseModel):
    path: list[str]; summary: str; operation: str
    args: list[ArgSpec]
    mutating: bool; costly: bool; supports_dry_run: bool; supports_idempotency: bool; interactive_only: bool
    output_type: str; exit_codes: list[int]; mcp_tool: str | None
class CommandCatalog(BaseModel): catalog_version: Literal[1]; commands: list[CommandSpec]

class RunStartResult(BaseModel):
    run_id: str; job_id: str; backend: str; task: str; dataset_ids: list[str]; dataset_hash: str
    n_train: int; n_val: int; quote_usd: str; reserved_usd: str          # 6-place decimal strings
class RunRecord(BaseModel):
    run_id: str; task: str; created_at: str; config_hash: str; job_ids: list[str]
    state: JobState | None; evaluated: bool; report_id: str | None
class PredictItem(BaseModel):   output: dict[str, JsonValue]; checks_ok: bool; failed_checks: list[str]    # check codes only
class PredictResult(BaseModel): run_id: str; items: list[PredictItem]
class DoctorCheck(BaseModel):   id: str; status: Literal["ok","warn","fail"]; message: str; hint: str | None
class DoctorReport(BaseModel):  ok: bool; checks: list[DoctorCheck]
```

`run.config.json` content (written by `run start` through `RunStore.create`):

```json
{"task": "classify-expense", "task_version": 1, "task_spec_hash": "ts_...", "dataset_ids": ["ds_..."],
 "dataset_hash": "dh_...", "backend": "local-cpu", "base_model": "classical-tfidf-logreg",
 "method": "tfidf_logreg", "params": {}, "seed": 1337, "recipe_id": "classify/v1"}
```

`schema TYPE` names (kebab-case of the class name): `envelope`, `error-item`, `task-spec`, `job-spec`,
`job-record`, `event`, `report`, `check-report`, `import-result`, `lock-result`, `dataset-profile`,
`hardware-profile`, `model-entry`, `capabilities`, `artifact-manifest`, `project-config`, `champion`,
`predict-result`, `command-catalog`, `run-start-result`, `doctor-report`.

### 1.5 `run start` order

1. Load and validate the task (`task.validate`). 2. `require_implemented(shape)` (`E_SHAPE_NOT_IMPLEMENTED`). 3. Holdout locked (`E_HOLDOUT_NOT_LOCKED`). 4. Every dataset ID exists (`E_DATASET_NOT_FOUND`). 5. `resolve_for_job(base_model)` (`E_MODEL_UNKNOWN`, `E_MODEL_UNVERIFIED`). 6. Backend loaded (`E_BACKEND_UNAVAILABLE`). 7. Privacy (`enforce_privacy`, exit 8; in dry-run too). 8. `materialize`. 9. Build `JobSpec` (params from `shape_config` plus `--param`; `budget_cap_micro_usd` = the task's `budget_micro_usd`). 10. `RunStore.create`. 11. `submit_job`. In dry-run, steps 8 to 11 are replaced by counting rows and returning `SubmitPlan`, and nothing is written.

### 1.6 After a job succeeds

The job worker (SPEC-008) fetches and verifies the artifacts into `runs/<run_id>/artifacts`, writes `predictions.parquet`, and only then appends the terminal event. `job.status` and `job.wait` call `refresh` and never fetch. `run start` returns as soon as the worker has started, so the CLI can exit.

### 1.7 `predict run`

Loads `load_predictor(runs/<run_id>/artifacts)`, validates each input against `input_schema`
(failure: `E_VALIDATION`), predicts, and runs the task's `output` checks. If any item fails a check,
the result still returns all items, `ok` is false and the error is `E_NEEDS_REVIEW` (exit 6).
Only check codes are returned for failures, not check detail.

### 1.8 `doctor` checks

| id | fail when |
|---|---|
| `python_version` | not Python 3.12 |
| `core_imports` | `import subledger` fails |
| `extra_train` | `sklearn` missing (status `warn`) |
| `project_found` | no project (status `warn`) |
| `project_version` | project schema version newer than supported |
| `project_index` | `project.sqlite` cannot open or has no WAL |
| `protected_store` | missing, not mode 0700 and 0600, or inside the project |
| `ledger_chain` | `Ledger.verify` not ok |
| `registry` | registry does not load or `check_ladders` not empty |
| `backends` | an entry point does not load |
| `hardware` | detection raises |
| `banned_packages` | `fitz` or `pymupdf` is importable |
| `interrupted_jobs` | `recover_jobs` would fail a job (status `warn`) |

`doctor` is `ok` when no check is `fail`. Otherwise it returns `E_CHECK_FAILED` (exit 3).

### 1.9 MCP tool manifest (data only in M0; the server is M1)

`surfaces/mcp_manifest.py` holds `TOOLS: tuple[McpTool, ...]` and `FORBIDDEN_WORDS`. It does not import the MCP SDK.

```python
class McpTool(BaseModel):
    name: str; profile: Literal["use", "research"]; operation: str      # key in OPERATIONS
    cli_path: list[str]; input_type: str; output_type: str; milestone: str; description: str
FORBIDDEN_WORDS = ("holdout", "promote", "promotion", "approval", "approve", "token", "budget", "ledger", "secret")
```

| Tool | Profile | Operation | Input | Output | Milestone |
|---|---|---|---|---|---|
| `predict` | use | `predict.run` | `{task, input}` | `PredictResult` | M1 |
| `submit_correction` | use | `data.correct` | `{task, input, correct_output}` | `CorrectionResult` | M1 |
| `task_plan` | research | `task.plan` | `{task}` | `Plan` (SPEC-011) | M1 |
| `task_run` | research | `run.start` | `{task, datasets, backend?}` | `RunStartResult` | M1 |
| `eval_report` | research | `eval.report` | `{run}` | `Report` | M1 |
| `job_status` | research | `job.status` | `{job}` | `JobRecord` | M1 |
| `job_wait` | research | `job.wait` | `{job, timeout_s?}` | `JobRecord` | M1 |
| `job_events` | research | `job.events` | `{job, since?}` | `list[Event]` | M1 |
| `job_cancel` | research | `job.cancel` | `{job}` | `JobRecord` | M1 |
| `job_list` | research | `job.list` | `{run?}` | `list[JobRecord]` | M1 |

The server never exposes holdout rows or labels, promotion, approval or budget changes. Server rules (M1):

- stdio first; one server with `--profile use` (default) or `--profile research`.
- Resources: JSON Schemas of the output types, and `report.json` of runs.
- Document text and any row text in a result is wrapped in a delimited data field:

```
<<<SUBLEDGER_DATA id=NONCE>>>
...text...
<<<END_SUBLEDGER_DATA id=NONCE>>>
```

  `NONCE` is 16 random hex digits per response and is regenerated until the text does not contain the end marker. Instructions never contain document text.
- For a `local_only` task, a tool result contains no row text except the caller's own input echoed back inside the delimited field.

### 1.10 Local API (M4; outline)

Bound to `127.0.0.1` on a random port chosen by the desktop shell. Every request carries
`Authorization: Bearer <per-session token>`, generated at sidecar start and passed to the UI over
a private channel. Routes map one to one to `OPERATIONS` (`POST /v1/ops/<operation>` with the request model,
response is an `Envelope`). Events stream at `GET /v1/jobs/<id>/events` (protocol per ADR-014). The same
privacy, holdout and approval rules apply; approval is a native dialog in the shell, not an API call.

## 2 Requirements

- **REQ-013-01** `[M0 · S-M0-10]` The Typer/click command tree MUST be generated from `COMMANDS`, and `subledger commands --json` MUST return the same list, with `catalog_version = 1`.
- **REQ-013-02** `[M0 · S-M0-10]` The set of command paths MUST equal the table in section 1.3, and each command's `operation`, `mutating`, `costly`, `supports_dry_run` and `supports_idempotency` MUST match the table.
- **REQ-013-03** `[M0 · S-M0-10]` With `--json`, every command MUST write exactly one envelope line to stdout (two or more only for `job events --follow`, each a full envelope), and nothing else.
- **REQ-013-04** `[M0 · S-M0-10]` The process exit code MUST equal `exit_code_for` of the envelope, for success and for each error code that the commands in the table can return.
- **REQ-013-05** `[M0 · S-M0-10]` Library warnings, `print` calls and log records MUST go to stderr or be suppressed, so that stdout parses as JSON even when a dependency emits a warning.
- **REQ-013-06** `[M0 · S-M0-10]` For every command with `supports_dry_run`, running with `--dry-run` MUST return `data.plan` and a `dry_run` warning, and MUST leave the project directory and the protected store byte-identical.
- **REQ-013-07** `[M0 · S-M0-10]` A command without `supports_dry_run` MUST reject `--dry-run` with `E_USAGE` and exit code 2.
- **REQ-013-08** `[M0 · S-M0-10]` For every mutating command, a repeat with the same `--idempotency-key` and arguments MUST return the first envelope plus an `idempotent_replay` warning, and with different arguments MUST return `E_IDEMPOTENCY_CONFLICT`.
- **REQ-013-09** `[M0 · S-M0-10]` The project MUST be resolved in the order flag, `SUBLEDGER_PROJECT`, upward search, and a command that needs a project MUST return `E_PROJECT_NOT_FOUND` when none resolves.
- **REQ-013-10** `[M0 · S-M0-10]` `subledger schema TYPE` MUST return `model_json_schema()` of the named type for every name in section 1.4 and `E_SCHEMA_UNKNOWN` for any other name.
- **REQ-013-11** `[M0 · S-M0-10]` `doctor` MUST return the check ids in section 1.8, and MUST return `E_CHECK_FAILED` when any check has status `fail`.
- **REQ-013-12** `[M0 · S-M0-10]` Every `CommandSpec` MUST carry `output_type` that is a name accepted by `schema`, and `exit_codes` that list only codes from SPEC-002.
- **REQ-013-13** `[M0 · S-M0-10]` Modules under `subledger.cli` MUST import only `typer`, `click`, the standard library, `subledger.api` and `subledger.core`; modules under `subledger.api` MUST NOT import `typer` or `click`; and modules under `subledger.cli` or `subledger.api` MUST NOT import `pyarrow`, `duckdb`, `sklearn`, `numpy` or `sqlite3`.
- **REQ-013-14** `[M0 · S-M0-10]` `run start` MUST perform the steps of section 1.5 in order and MUST stop at the first failing step with that step's error code.
- **REQ-013-15** `[M0 · S-M0-10]` `run start` MUST write `config.json` with the keys in section 1.4 and return `run_id`, `job_id`, and `quote_usd` and `reserved_usd` as 6-place decimal strings.
- **REQ-013-16** `[M0 · S-M0-10]` `run start` MUST fail with `E_HOLDOUT_NOT_LOCKED` when the task's holdout is not locked, and MUST NOT materialize a dataset in that case.
- **REQ-013-17** `[M0 · S-M0-10]` After `job wait` returns ok for a `run start` job, `runs/<run_id>/artifacts/manifest.json` and `runs/<run_id>/predictions.parquet` MUST exist, and a further `job status` call MUST change no file.
- **REQ-013-18** `[M0 · S-M0-10]` `eval run` MUST fail with `E_JOB_NOT_FINISHED` when the run's job has not succeeded.
- **REQ-013-19** `[M0 · S-M0-10]` `predict run` MUST validate inputs against `input_schema`, run the output checks, and return `E_NEEDS_REVIEW` (exit 6) with all items when any item fails a check, with check codes and no check detail.
- **REQ-013-20** `[M0 · S-M0-10]` `approval issue` MUST call `confirm_on_tty`, so it fails with `E_APPROVAL_DENIED` (exit 4) when stdin is piped, when stdout is not a terminal, or when `SUBLEDGER_AGENT` is set.
- **REQ-013-21** `[M0 · S-M0-10]` After a project with a locked holdout containing sentinel strings is created, no command in the table MUST print a sentinel on stdout or stderr, in `--json` or human mode.
- **REQ-013-22** `[M0 · S-M0-10]` In human mode a command MUST print a one-line summary on success, MUST print `error[CODE]: message` and `hint: ...` on stderr on failure, and MUST use the same exit code as JSON mode.
- **REQ-013-23** `[M0 · S-M0-10]` `job events --follow --json` MUST print one envelope per event as it is read and a final envelope with `data.done = true` and the terminal state.
- **REQ-013-24** `[M0 · S-M0-10]` `model list` MUST return verified entries by default and all entries with `--all`, and `hardware show` and `backend capabilities` MUST return the types in the table.
- **REQ-013-25** `[M0 · S-M0-10]` `TOOLS` in `mcp_manifest.py` MUST list exactly the ten tools in section 1.9, with exactly `predict` and `submit_correction` in profile `use` and the other eight in profile `research`.
- **REQ-013-26** `[M0 · S-M0-10]` Tool names and input field names in `TOOLS` MUST NOT contain a word in `FORBIDDEN_WORDS`, and tools MUST NOT map to `approval.issue`, `model.promote`, `ledger.show`, or any operation that returns holdout rows.
- **REQ-013-27** `[M0 · S-M0-10]` Every tool whose operation exists in `OPERATIONS` MUST have the same `cli_path` as a command in `COMMANDS` with that operation.
- **REQ-013-28** `[M0 · S-M0-10]` `mcp_manifest.py` MUST NOT import the `mcp` package.
- **REQ-013-29** `[M1]` `subledger mcp serve` MUST serve the manifest tools of the chosen profile over stdio with the official MCP Python SDK, default profile `use`.
- **REQ-013-30** `[M1]` The MCP server MUST wrap document and row text in the delimited data field of section 1.9 with a fresh nonce per response.
- **REQ-013-31** `[M1]` For a `local_only` task, MCP results MUST contain no row text other than the caller's own input.
- **REQ-013-32** `[M1]` MCP resources MUST be limited to output-type JSON Schemas and `report.json` files.
- **REQ-013-33** `[M4]` The local API MUST bind to `127.0.0.1` only and MUST reject a request without the per-session bearer token.
- **REQ-013-34** `[M4]` The local API MUST return `Envelope` bodies for every route and MUST NOT offer a route for approval.

## 3 Acceptance

- **AC-013-01** `[REQ-013-01]` `tests/cli/test_registry.py::test_req_013_01_tree_generated_from_registry`
- **AC-013-02** `[REQ-013-02]` `tests/cli/test_registry.py::test_req_013_02_command_set_matches_table`
- **AC-013-03** `[REQ-013-03]` `tests/cli/test_output.py::test_req_013_03_one_envelope_on_stdout`
- **AC-013-04** `[REQ-013-04]` `tests/cli/test_output.py::test_req_013_04_exit_code_matches_envelope`
- **AC-013-05** `[REQ-013-05]` `tests/cli/test_output.py::test_req_013_05_stdout_clean_with_library_warnings`
- **AC-013-06** `[REQ-013-06]` `tests/cli/test_dry_run.py::test_req_013_06_dry_run_changes_nothing_for_every_command`
- **AC-013-07** `[REQ-013-07]` `tests/cli/test_dry_run.py::test_req_013_07_dry_run_rejected_where_unsupported`
- **AC-013-08** `[REQ-013-08]` `tests/cli/test_idempotency.py::test_req_013_08_replay_and_conflict`
- **AC-013-09** `[REQ-013-09]` `tests/cli/test_project_resolution.py::test_req_013_09_resolution_order`
- **AC-013-10** `[REQ-013-10]` `tests/cli/test_meta.py::test_req_013_10_schema_command`
- **AC-013-11** `[REQ-013-11]` `tests/cli/test_meta.py::test_req_013_11_doctor_checks_and_exit`
- **AC-013-12** `[REQ-013-12]` `tests/cli/test_registry.py::test_req_013_12_output_types_and_exit_codes_valid`
- **AC-013-13** `[REQ-013-13]` `tests/cli/test_layers.py::test_req_013_13_no_logic_in_surfaces`
- **AC-013-14** `[REQ-013-14]` `tests/cli/test_run_start.py::test_req_013_14_step_order_and_codes`
- **AC-013-15** `[REQ-013-15]` `tests/cli/test_run_start.py::test_req_013_15_config_json_and_result`
- **AC-013-16** `[REQ-013-16]` `tests/cli/test_run_start.py::test_req_013_16_requires_locked_holdout`
- **AC-013-17** `[REQ-013-17]` `tests/cli/test_jobs.py::test_req_013_17_artifacts_present_after_wait`
- **AC-013-18** `[REQ-013-18]` `tests/cli/test_jobs.py::test_req_013_18_eval_needs_finished_job`
- **AC-013-19** `[REQ-013-19]` `tests/cli/test_predict.py::test_req_013_19_predict_checks_and_needs_review`
- **AC-013-20** `[REQ-013-20]` `tests/cli/test_approval.py::test_req_013_20_approval_issue_needs_terminal`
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
- **AC-013-31** `[REQ-013-31]` `tests/surfaces/test_mcp_server.py::test_req_013_31_local_only_results_have_no_row_text`
- **AC-013-32** `[REQ-013-32]` `tests/surfaces/test_mcp_server.py::test_req_013_32_resources_limited`
- **AC-013-33** `[REQ-013-33]` `tests/surfaces/test_local_api.py::test_req_013_33_localhost_and_token`
- **AC-013-34** `[REQ-013-34]` `tests/surfaces/test_local_api.py::test_req_013_34_envelope_bodies_no_approval_route`

## 4 Failure modes

- [RISK-04](../risks.md#risk-04) Real data leaks through an MCP host transcript. In M0 the manifest forbids holdout, approval and budget tools (REQ-013-26). In M1 the server returns no row text for `local_only` tasks except the caller's own input (REQ-013-31). Any MCP tool result can end up in a cloud model's transcript, so tools return aggregates and IDs by default.
- [RISK-05](../risks.md#risk-05) Prompt injection through document content. Document text goes only into the delimited data field with a per-response nonce (REQ-013-30). Tool descriptions and system text never include document text. The delimiter reduces the risk and does not remove it: a host model can still be talked into following text it was told is data. The model that reads documents in this project is the small local model, which has no tools.
- [RISK-02](../risks.md#risk-02) Holdout leakage through any surface. REQ-013-21 runs a sentinel test across the whole command table.
- [RISK-06](../risks.md#risk-06) Scope sprawl. M0 ships the CLI and a manifest, not an MCP server or an API (M1, M4).
- [RISK-09](../risks.md#risk-09) Desktop sidecar fragility. The local API is the same `OPERATIONS` table behind HTTP, so the desktop does not need a second code path (REQ-013-34).
- Flag drift between CLI and MCP. Both are generated from `OPERATIONS` and `COMMANDS` (REQ-013-01, REQ-013-27).
- An agent calls `approval issue` through a pty. A terminal check is a speed bump, not a lock. SPEC-007 failure modes record the residual risk.
- Stdout polluted by a library. Output is checked per command (REQ-013-05) and the CLI redirects `sys.stdout` for the duration of the operation, writing the envelope to the real stdout at the end.
- `--dry-run` that writes. The test runs over the whole table and hashes both trees (REQ-013-06).

## 5 Out of scope

- The MCP server implementation, `mcp serve`, `data correct` and `task plan` (M1).
- The local API and the desktop shell (M4).
- Shell completion, a TUI and colour themes.
- Authentication for multi-user setups.
- `subledger serve` for runtime inference (SPEC-012).

## 6 Open questions

- **Q-013-1** ADR-013 recommends Typer and this spec assumes it. The contract is framework-neutral: `COMMANDS` is the source of truth and the framework only binds it, so a switch to plain click touches `cli/` only. Owner: coordinator. Due: before S-M0-10 starts.
- **Q-013-2** Should `task_run` in the `research` profile be able to start paid backends, or only after a human sets a budget? M1 proposal: budgets are set by the human in `project.toml`, never by a tool. Owner: coordinator. Due: M1 planning.
- **Q-013-3** The stdout redirect in REQ-013-05 can hide output from subprocess children. Do we need a pipe for them? Owner: S-M0-10 builder. Due: at build.
