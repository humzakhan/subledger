# SPEC-001 Project layout and storage

- ID: SPEC-001
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04), [OUT-05](../01-outcomes.md#out-05)
- Milestone: M0
- Built by: S-M0-01 (repository, tooling), S-M0-04 (project storage)

Decisions behind this spec: [ADR-001](../adr/ADR-001-python-3-12-uv-core.md),
[ADR-003](../adr/ADR-003-project-dir-storage.md),
[ADR-011](../adr/ADR-011-apache-2-no-agpl.md),
[ADR-012](../adr/ADR-012-docs-as-spec-with-stable-ids.md).

## 1 Contract

### 1.1 Repository layout (the code repo)

```
pyproject.toml            S-M0-01   all dependencies for M0 are declared here, once
uv.lock                   S-M0-01
.python-version           S-M0-01   3.12
.github/workflows/ci.yml  S-M0-01
LICENSE                   (exists; Apache-2.0)
src/subledger/__init__.py S-M0-01   defines __version__ = "0.1.0.dev0"
src/subledger/py.typed    S-M0-01
src/subledger/testing/    S-M0-01 creates __init__.py; later slices add own files
src/subledger/core/       S-M0-02   SPEC-002
src/subledger/taskspec/   S-M0-03   SPEC-003
src/subledger/shapes/     S-M0-03   SPEC-004
src/subledger/storage/    S-M0-04   this spec, section 1.5 onward
src/subledger/checks/     S-M0-05   SPEC-005
src/subledger/data/       S-M0-06   SPEC-006
src/subledger/scoring/    S-M0-07   SPEC-007
src/subledger/jobs/       S-M0-08   SPEC-008
src/subledger/backends/   S-M0-09   SPEC-009
src/subledger/registry/   S-M0-12   SPEC-010
src/subledger/hardware/   S-M0-12   SPEC-010
src/subledger/api/        S-M0-10   SPEC-013 (core API: operations that wire services together)
src/subledger/cli/        S-M0-10   SPEC-013
src/subledger/surfaces/   S-M0-10   SPEC-013 (MCP tool manifest)
tools/spec_check/         S-M0-01   section 1.3
tools/banned_deps.txt     S-M0-01
tools/synth_classify/     S-M0-11   synthetic data generator for the example
tasks/examples/           S-M0-11   example task specs
tests/                    each slice owns tests/<module>/ for its module; S-M0-01 owns tests/conftest.py, tests/repo/, tests/tools/
```

Rule: a file belongs to exactly one slice. A slice never edits another slice's
files. If a slice needs a change in another slice's file, the builder stops and
reports it to the coordinator.

### 1.2 Dependencies (declared once, in S-M0-01)

| Group | Packages (minimum version) |
|---|---|
| core (`dependencies`) | `pydantic>=2.7`, `pyyaml>=6`, `typer>=0.12`, `jsonschema>=4.21`, `duckdb>=1.0`, `pyarrow>=16`, `numpy>=1.26`, `safetensors>=0.4`, `platformdirs>=4` |
| extra `train` | `scikit-learn>=1.5` (CPU training for the local-cpu backend) |
| extra `mcp` | `mcp>=1.0` (M1; declared now so the lock is stable) |
| extra `mlx` | `mlx-lm` (M1; Apple silicon only; marker `sys_platform == 'darwin'`) |
| extra `cuda` | `peft`, `unsloth` (M5; Linux only) |
| extra `dev` | `pytest>=8`, `pytest-cov`, `ruff`, `pyright`, `types-PyYAML`, `types-jsonschema` |

- `torch`, `transformers`, `mlx` and `sentence-transformers` MUST NOT appear in `dependencies`.
- CLI framework: Typer, as recommended in [ADR-013](../adr/ADR-013-cli-framework.md). Typer brings click. If ADR-013 is not accepted, this line changes before S-M0-01 starts (see Q-001-1).
- Python: `requires-python = ">=3.12,<3.13"`.

Entry points declared in `pyproject.toml`:

```toml
[project.scripts]
subledger = "subledger.cli.main:main"

[project.entry-points."subledger.backends"]
local-cpu = "subledger.backends.local_cpu:LocalCpuBackend"

[project.entry-points."subledger.predictors"]
tfidf_logreg = "subledger.backends.local_cpu.predictor:TfidfLogregPredictor"

[project.entry-points."subledger.checks"]      # built-ins are imported directly; group is for plugins
[project.entry-points."subledger.shapes"]      # plugins only
```

Tool configuration lives in `pyproject.toml`: `[tool.ruff]` (line length 100,
rules `E,F,I,UP,B,SIM,RUF`), `[tool.pyright]` (`typeCheckingMode = "strict"`,
include `src`, `tools`), `[tool.pytest.ini_options]` (markers `e2e`, `slow`; `-ra`;
`testpaths = ["tests"]`).

### 1.3 `tools/spec_check`

Invocation: `python -m tools.spec_check [--root PATH] [--json]`.
Exit 0 when no violations, 1 when any. Output with `--json`:

```json
{"ok": false, "violations": [{"rule": "SC-01", "file": "docs/spec/SPEC-003-...md", "line": 57, "id": "REQ-003-04", "message": "REQ has no AC"}]}
```

Rules:

| Rule | Violation |
|---|---|
| SC-01 | A `REQ-nnn-nn` has no `AC-nnn-nn` that names it |
| SC-02 | An AC names a test (file::function) that does not exist; checked only when the spec status is `built` |
| SC-03 | A slice file has no REQ in its `Builds` section |
| SC-04 | A relative markdown link or a bare ID (`SPEC-`, `ADR-`, `RISK-`, `OUT-`, `S-M`, `REQ-`, `AC-`, `Q-`) points to something that does not exist. An anchor `#risk-nn` or `#out-nn` resolves to the heading that starts with `RISK-nn` or `OUT-nn`, because the headings carry a title after the ID. |
| SC-05 | A `RISK-nn` section in `docs/risks.md` has no `Mitigation` line with text |
| SC-06 | A document cites an ADR whose status is `superseded` (except in that ADR's own supersession note and in `docs/adr/` files) |
| SC-07 | Duplicate ID definitions (two `REQ-003-01` lines, two slice files with one ID) |
| SC-08 | An M0 REQ is built by zero slices or by more than one slice |
| SC-09 | Two slices list overlapping `Owns` paths (glob prefix overlap) |

Parse formats the tool relies on (every spec and slice file MUST follow them):

- REQ line: `- **REQ-nnn-nn** \`[Mx · S-Mx-nn]\` text` (a REQ for a later milestone has `[Mx]` only).
- AC line: `- **AC-nnn-nn** \`[REQ-nnn-nn]\` \`tests/path.py::test_name\`` (more than one test: separate with `, `).
- Spec header lines `- ID:`, `- Status:`, `- Milestone:`.
- Slice sections `## Builds`, `## Owns`, `## Depends`, each a bullet list. `Builds` bullets start with a REQ ID. `Owns` bullets are backticked paths or globs.
- Risks: `docs/risks.md` has one `## RISK-nn <title>` heading per risk, and each risk section has a bullet that contains `**Mitigation:**` (or a line starting `Mitigation:`) followed by text on the same line or in the bullets under it.

### 1.4 CI (`.github/workflows/ci.yml`)

Matrix: `ubuntu-latest` and `macos-latest`, Python 3.12, `uv sync --extra dev --extra train --locked`.
Jobs: `lint` (`ruff check .`, `ruff format --check .`), `types` (`pyright`),
`test` (`pytest -m "not e2e and not slow"`), `slow` (`pytest -m slow`),
`spec` (`python -m tools.spec_check`), `e2e` (`pytest -m e2e`; exit code 5, "no tests collected", is accepted only until S-M0-11 lands, and the workflow carries a comment saying so), `core-only` (`uv sync --locked` without extras, then `python -c "import subledger"` and `pytest tests/repo`). No job uses secrets or network services other than the package index.

### 1.5 Project directory (the user's data directory)

Created by `subledger project init <path>`:

```
<project>/
  project.toml                          section 1.6
  .subledger/
    project.sqlite                      index, rebuildable (section 1.8)
    lock                                advisory lock file (fcntl.flock)
  tasks/<task>/task.yaml                SPEC-003
  tasks/<task>/history/v<N>.yaml        immutable copy per saved version
  data/<task>/<ds_id>/manifest.json     SPEC-006
  data/<task>/<ds_id>/rows.parquet      train and val rows only; never holdout rows
  data/<task>/<ds_id>/quarantine.parquet
  runs/<run_id>/config.json             written once, then mode 0444
  runs/<run_id>/inputs/{train.parquet,val.parquet}
  runs/<run_id>/predictions.parquet     validation predictions only
  runs/<run_id>/metrics.json            aggregate metrics (SPEC-007)
  runs/<run_id>/report.json, report.md  SPEC-007
  runs/<run_id>/events.jsonl            SPEC-008
  runs/<run_id>/cost.json               SPEC-008
  runs/<run_id>/artifacts/              backend output: weights, manifest
  jobs/<job_id>/{jobspec.json,state.json}   SPEC-008
```

Protected store (outside the project directory):

```
<protected_home>/<project_id>/          mode 0700
  protected.sqlite                      mode 0600: ledger, holdout state, evals, approvals, champions
  holdout/<task>/rows.jsonl             mode 0600: holdout input + label rows
  holdout/<task>/predictions/<run_id>.jsonl   mode 0600
```

`<protected_home>` = `$SUBLEDGER_PROTECTED_HOME` if set, else
`platformdirs.user_data_dir("subledger") + "/protected"`. The code resolves both
paths with `Path.resolve()` and refuses with `E_VALIDATION` (hint: "protected
store must be outside the project directory") if the protected path is inside
the project directory or the other way round.

### 1.6 `project.toml`

```toml
[project]
schema_version = 1                  # int
project_id = "prj_0f3a9c1d5b7e2468" # "prj_" + 16 hex, random at init
name = "acme-books"
created_at = "2026-12-21T06:00:00Z" # UTC, seconds, trailing Z

[budget]
total_usd = "50.00"                 # string decimal, up to 6 places; TOML floats rejected
reserve_buffer_pct = 30             # int, minimum 30 (SPEC-008)

[privacy]
default_class = "local_only"        # "local_only" | "cloud_ok"

[scoring]
holdout_eval_quota = 20             # int; placeholder default, see Q-007-2
min_cell_size = 10                  # int; per-class suppression threshold (SPEC-007)
approval_ttl_minutes = 15           # int
```

Unknown keys are rejected. Any numeric key whose name ends in `_usd` MUST be a string.

### 1.7 Python API (`subledger.storage`)

```python
# storage/project.py
class ProjectConfig(BaseModel):            # mirrors project.toml; extra="forbid"
    schema_version: Literal[1]
    project_id: str                        # ^prj_[0-9a-f]{16}$
    name: str
    created_at: str
    budget_total_micro_usd: int            # parsed from total_usd
    reserve_buffer_pct: int                # >= 30
    default_privacy_class: PrivacyClassName
    holdout_eval_quota: int
    min_cell_size: int
    approval_ttl_minutes: int

class Project:
    root: Path
    config: ProjectConfig
    @classmethod
    def init(cls, path: Path, name: str, *, protected_home: Path | None = None) -> "Project": ...
    @classmethod
    def open(cls, path: Path | None = None) -> "Project": ...   # upward search for project.toml
    def paths(self) -> "ProjectPaths": ...   # task_dir(name), dataset_dir(task, ds_id), run_dir(run_id), job_dir(job_id)
    def index(self) -> "Index": ...
    def protected(self) -> "ProtectedStore": ...
    def lock(self, timeout_s: int = 30) -> ContextManager[None]: ...

# storage/runs.py
class RunStore:
    # run_id = content_id("run", {"config": config, "key": idempotency_key or random_id("n")})
    def create(self, task: str, config: dict[str, JsonValue], idempotency_key: str | None) -> "RunRecord": ...
    def get(self, run_id: str) -> "RunRecord": ...
    def list(self, task: str | None = None) -> list["RunRecord"]: ...

# storage/index.py
class Index:   # SQLite wrapper; WAL; foreign_keys=ON
    def upsert_task(...); def upsert_dataset(...); def upsert_run(...); def upsert_job(...)
    def reindex(self) -> "ReindexReport": ...
    idempotency: "SqliteIdempotencyStore"       # implements core.operation.IdempotencyStore

# storage/protected.py
class HoldoutRow(BaseModel): row_id: str; input_hash: str; group_key: str; input: dict[str, JsonValue]; label: dict[str, JsonValue]; provenance: Literal["real","synthetic"]
class HoldoutState(BaseModel):
    task: str; locked: bool; n_rows: int; holdout_hash: str | None   # holdout_hash = content_id("hh", sorted row_ids)
    evidence: Literal["real","smoke","empty"]; locked_at: str | None
    split: dict[str, JsonValue] | None                  # {train,val,holdout,seed,group_by} recorded at lock

class ProtectedStore:
    root: Path
    def connect(self) -> sqlite3.Connection                    # protected.sqlite, schema created on first use
    def holdout_state(self, task: str) -> HoldoutState
    def holdout_group_keys(self, task: str) -> frozenset[str]  # group keys only, no content
    def holdout_label_counts(self, task: str, label_field: str) -> dict[str, int]   # aggregate; used by lock warnings only
    def holdout_append(self, task: str, rows: Sequence[HoldoutRow]) -> None   # E_HOLDOUT_LOCKED if locked
    def holdout_lock(self, task: str, split: dict[str, JsonValue]) -> HoldoutState
    def holdout_read(self, task: str) -> list[HoldoutRow]      # ONLY subledger.scoring may call this (SPEC-007)
    def holdout_write_predictions(self, task: str, run_id: str, rows: Sequence[dict[str, JsonValue]]) -> None
```

### 1.7b `protected.sqlite` schema (version 1)

S-M0-04 owns this DDL. Other slices read and write these tables through their
own services (SPEC-007, SPEC-008) and never alter the DDL.

```sql
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);           -- schema_version
CREATE TABLE ledger_entries(                                            -- SPEC-008
  seq INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL,
  task TEXT NOT NULL, run_id TEXT, job_id TEXT,
  kind TEXT NOT NULL CHECK (kind IN ('reserve','release','settle')),
  micro_usd INTEGER NOT NULL CHECK (typeof(micro_usd) = 'integer' AND micro_usd >= 0),
  note TEXT, prev_hash TEXT NOT NULL, entry_hash TEXT NOT NULL);
CREATE TRIGGER ledger_no_update BEFORE UPDATE ON ledger_entries BEGIN SELECT RAISE(ABORT, 'ledger is append-only'); END;
CREATE TRIGGER ledger_no_delete BEFORE DELETE ON ledger_entries BEGIN SELECT RAISE(ABORT, 'ledger is append-only'); END;
CREATE TABLE holdout_evals(seq INTEGER PRIMARY KEY AUTOINCREMENT, task TEXT NOT NULL, run_id TEXT NOT NULL,
  ts TEXT NOT NULL, spec_hash TEXT NOT NULL, holdout_hash TEXT NOT NULL, report_id TEXT NOT NULL);   -- SPEC-007
CREATE TABLE approvals(token_hash TEXT PRIMARY KEY, task TEXT NOT NULL, run_id TEXT NOT NULL, report_id TEXT NOT NULL,
  issued_at TEXT NOT NULL, expires_at TEXT NOT NULL, used_at TEXT);                                   -- SPEC-007
CREATE TABLE champions(seq INTEGER PRIMARY KEY AUTOINCREMENT, task TEXT NOT NULL, run_id TEXT NOT NULL,
  report_id TEXT NOT NULL, spec_hash TEXT NOT NULL, promoted_at TEXT NOT NULL);                       -- SPEC-007
```

### 1.8 `project.sqlite` schema (version 1)

```sql
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);           -- schema_version
CREATE TABLE tasks(name TEXT PRIMARY KEY, version INTEGER NOT NULL, spec_hash TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE datasets(ds_id TEXT PRIMARY KEY, task TEXT NOT NULL, provenance TEXT NOT NULL, n_rows INTEGER NOT NULL, n_quarantined INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE runs(run_id TEXT PRIMARY KEY, task TEXT NOT NULL, config_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE jobs(job_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(run_id), backend TEXT NOT NULL, state TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE idempotency(key TEXT NOT NULL, command TEXT NOT NULL, request_hash TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(key, command));
```

The index is a cache of files, except `idempotency`, which is the only
authoritative table in it. Everything else MUST be rebuildable by `reindex()`.

### 1.9 Error codes used here

| Code | Exit | When |
|---|---|---|
| `E_PROJECT_NOT_FOUND` | 2 | no `project.toml` found walking up from the start path |
| `E_PROJECT_EXISTS` | 2 | `init` on a directory that already has `project.toml` |
| `E_PROJECT_VERSION_UNSUPPORTED` | 2 | `schema_version` in `project.toml` or `project.sqlite` is newer than this build supports |
| `E_PROJECT_LOCKED` | 7 | the project lock was not obtained within the timeout |
| `E_HOLDOUT_LOCKED` | 2 | `holdout_append` after lock |

## 2 Requirements

Repository and tooling (S-M0-01):

- **REQ-001-01** `[M0 · S-M0-01]` A core-only install (no extras) MUST import `subledger` successfully when `torch`, `transformers`, `mlx` and `sklearn` are made unimportable.
- **REQ-001-02** `[M0 · S-M0-01]` `pyproject.toml` MUST declare exactly the groups and packages in section 1.2, and `dependencies` MUST NOT contain `torch`, `transformers`, `mlx` or `sentence-transformers`.
- **REQ-001-03** `[M0 · S-M0-01]` No package named in `tools/banned_deps.txt` (it MUST list `pymupdf`, `fitz`, `mupdf`) MAY appear in `uv.lock`, and the test MUST fail if one is added.
- **REQ-001-04** `[M0 · S-M0-01]` The CI workflow MUST define the jobs listed in section 1.4 and MUST NOT reference any secret.
- **REQ-001-05** `[M0 · S-M0-01]` `pyright` in strict mode MUST report zero errors on `src/` and `tools/`.
- **REQ-001-06** `[M0 · S-M0-01]` `spec_check` MUST report SC-01 for a REQ that no AC names.
- **REQ-001-07** `[M0 · S-M0-01]` `spec_check` MUST report SC-02 for an AC whose test function does not exist, only when the spec status is `built`.
- **REQ-001-08** `[M0 · S-M0-01]` `spec_check` MUST report SC-03 for a slice file with no REQ under `Builds`.
- **REQ-001-09** `[M0 · S-M0-01]` `spec_check` MUST report SC-04 for a dangling relative link or a dangling bare ID.
- **REQ-001-10** `[M0 · S-M0-01]` `spec_check` MUST report SC-05 for a `RISK-nn` section with no `Mitigation` text.
- **REQ-001-11** `[M0 · S-M0-01]` `spec_check` MUST report SC-06 when a document cites a superseded ADR.
- **REQ-001-12** `[M0 · S-M0-01]` `spec_check` MUST report SC-07, SC-08 and SC-09 as defined in section 1.3.
- **REQ-001-13** `[M0 · S-M0-01]` `python -m tools.spec_check --json` MUST exit 0 and print `{"ok": true, ...}` on this repository's `docs/` and `plans/` at the commit where S-M0-01 is merged.
- **REQ-001-14** `[M0 · S-M0-01]` The repository MUST contain an Apache-2.0 `LICENSE` file at the root and `pyproject.toml` MUST declare `license = "Apache-2.0"`.

Project directory and protected store (S-M0-04):

- **REQ-001-15** `[M0 · S-M0-04]` `Project.init` MUST create exactly the directories and files in section 1.5 that exist at init time (`project.toml`, `.subledger/`, `tasks/`, `data/`, `runs/`, `jobs/`) and a protected store directory with mode 0700.
- **REQ-001-16** `[M0 · S-M0-04]` `Project.init` on a directory that already holds `project.toml` MUST raise `E_PROJECT_EXISTS` and MUST NOT change any file.
- **REQ-001-17** `[M0 · S-M0-04]` `Project.open` MUST find `project.toml` by walking up from the start path and MUST raise `E_PROJECT_NOT_FOUND` when none exists.
- **REQ-001-18** `[M0 · S-M0-04]` `project.toml` parsing MUST reject unknown keys, a TOML float in any `*_usd` key, and `reserve_buffer_pct` below 30.
- **REQ-001-19** `[M0 · S-M0-04]` `Project.init` MUST refuse a protected path inside the project directory (or the project inside the protected path) with `E_VALIDATION`.
- **REQ-001-20** `[M0 · S-M0-04]` Every file the protected store creates MUST have mode 0600 and every directory 0700.
- **REQ-001-21** `[M0 · S-M0-04]` `RunStore.create` MUST write `runs/<run_id>/config.json` once and set it read-only (0444), a second `create` with the same idempotency key and the same config MUST return the existing record, and with the same key and a different config MUST raise `E_IDEMPOTENCY_CONFLICT`.
- **REQ-001-22** `[M0 · S-M0-04]` `Index.reindex` on a deleted `project.sqlite` MUST rebuild the `tasks`, `datasets`, `runs` and `jobs` tables so that their rows equal the pre-delete rows.
- **REQ-001-23** `[M0 · S-M0-04]` Every SQLite connection MUST set `journal_mode=WAL` and `foreign_keys=ON`, and opening a database whose `schema_version` is newer than supported MUST raise `E_PROJECT_VERSION_UNSUPPORTED`.
- **REQ-001-24** `[M0 · S-M0-04]` `SqliteIdempotencyStore` MUST implement `core.operation.IdempotencyStore` and keep entries across process restarts.
- **REQ-001-25** `[M0 · S-M0-04]` `Project.lock` MUST give one holder at a time across processes, and a second holder that cannot obtain it within the timeout MUST raise `E_PROJECT_LOCKED`.
- **REQ-001-26** `[M0 · S-M0-04]` `ProtectedStore.holdout_append` after `holdout_lock` MUST raise `E_HOLDOUT_LOCKED` and leave `rows.jsonl` byte-identical.
- **REQ-001-27** `[M0 · S-M0-04]` `ProtectedStore.holdout_state` MUST report `evidence = "smoke"` when any stored holdout row has provenance `synthetic`, `"real"` when all rows are `real`, and `"empty"` with no rows.
- **REQ-001-28** `[M0 · S-M0-04]` `ProtectedStore` MUST be the only module in `src/subledger/` that opens paths under the protected home (checked by scanning for `protected_home` and `holdout/` string use outside `storage/`).
- **REQ-001-29** `[M0 · S-M0-04]` `ProtectedStore.connect` MUST create the tables in section 1.7b with `schema_version = 1`, and an `UPDATE` or `DELETE` on `ledger_entries` MUST fail with an SQLite error.

## 3 Acceptance

- **AC-001-01** `[REQ-001-01]` `tests/repo/test_core_only.py::test_req_001_01_import_without_ml_packages`
- **AC-001-02** `[REQ-001-02]` `tests/repo/test_pyproject.py::test_req_001_02_declared_groups_match_spec`
- **AC-001-03** `[REQ-001-03]` `tests/repo/test_pyproject.py::test_req_001_03_lock_has_no_banned_packages`
- **AC-001-04** `[REQ-001-04]` `tests/repo/test_ci.py::test_req_001_04_ci_jobs_and_no_secrets`
- **AC-001-05** `[REQ-001-05]` `tests/repo/test_static.py::test_req_001_05_pyright_strict_clean`
- **AC-001-06** `[REQ-001-06]` `tests/tools/test_spec_check.py::test_req_001_06_req_without_ac`
- **AC-001-07** `[REQ-001-07]` `tests/tools/test_spec_check.py::test_req_001_07_ac_without_test_when_built`
- **AC-001-08** `[REQ-001-08]` `tests/tools/test_spec_check.py::test_req_001_08_slice_without_req`
- **AC-001-09** `[REQ-001-09]` `tests/tools/test_spec_check.py::test_req_001_09_dangling_links`
- **AC-001-10** `[REQ-001-10]` `tests/tools/test_spec_check.py::test_req_001_10_risk_without_mitigation`
- **AC-001-11** `[REQ-001-11]` `tests/tools/test_spec_check.py::test_req_001_11_superseded_adr_cited`
- **AC-001-12** `[REQ-001-12]` `tests/tools/test_spec_check.py::test_req_001_12_duplicates_coverage_and_overlap`
- **AC-001-13** `[REQ-001-13]` `tests/tools/test_spec_check.py::test_req_001_13_passes_on_repo_docs`
- **AC-001-14** `[REQ-001-14]` `tests/repo/test_pyproject.py::test_req_001_14_apache_licence_present`
- **AC-001-15** `[REQ-001-15]` `tests/storage/test_project.py::test_req_001_15_init_creates_layout`
- **AC-001-16** `[REQ-001-16]` `tests/storage/test_project.py::test_req_001_16_init_twice_errors_without_change`
- **AC-001-17** `[REQ-001-17]` `tests/storage/test_project.py::test_req_001_17_open_walks_up`
- **AC-001-18** `[REQ-001-18]` `tests/storage/test_project.py::test_req_001_18_rejects_unknown_keys_floats_low_buffer`
- **AC-001-19** `[REQ-001-19]` `tests/storage/test_project.py::test_req_001_19_protected_path_not_inside_project`
- **AC-001-20** `[REQ-001-20]` `tests/storage/test_protected.py::test_req_001_20_modes_0600_0700`
- **AC-001-21** `[REQ-001-21]` `tests/storage/test_runs.py::test_req_001_21_config_written_once_read_only_and_key_rules`
- **AC-001-22** `[REQ-001-22]` `tests/storage/test_index.py::test_req_001_22_reindex_rebuilds_rows`
- **AC-001-23** `[REQ-001-23]` `tests/storage/test_index.py::test_req_001_23_wal_fk_and_version_guard`
- **AC-001-24** `[REQ-001-24]` `tests/storage/test_index.py::test_req_001_24_idempotency_store_persists`
- **AC-001-25** `[REQ-001-25]` `tests/storage/test_project.py::test_req_001_25_lock_excludes_second_process`
- **AC-001-26** `[REQ-001-26]` `tests/storage/test_protected.py::test_req_001_26_append_after_lock_refused`
- **AC-001-27** `[REQ-001-27]` `tests/storage/test_protected.py::test_req_001_27_evidence_from_provenance`
- **AC-001-28** `[REQ-001-28]` `tests/storage/test_protected.py::test_req_001_28_only_storage_touches_protected_paths`
- **AC-001-29** `[REQ-001-29]` `tests/storage/test_protected.py::test_req_001_29_ddl_and_append_only_triggers`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage. The protected store is outside the project directory and has no read path except `holdout_read`. Residual risk: a process running as the same OS user can read the files directly. M0 does not stop that. The engineer-agent sandbox (M6) must run the agent under a separate OS user or a filesystem sandbox. This is recorded here so nobody treats file modes as a security boundary against the same user.
- [RISK-04](../risks.md#risk-04) Real data leaks. Project and protected paths never overlap (REQ-001-19), and logs carry counts only (SPEC-008).
- [RISK-06](../risks.md#risk-06) Scope sprawl. One SQLite file, no server, no queue service.
- Crash during write. All JSON, YAML, TOML and Parquet writes go through `core.fsio.atomic_write_bytes` (REQ-002-26), so a partial file is never visible.
- Two processes mutate at once. `Project.lock` serialises mutating commands. Read-only commands do not take it.
- `project.sqlite` deleted or corrupt. `reindex` rebuilds it, except `idempotency`, which is lost (replays then run again; commands are content-hashed, so repeats are no-ops).

## 5 Out of scope

- Task spec content (SPEC-003), dataset content (SPEC-006), event content (SPEC-008).
- Encryption at rest, OS user separation and keychain storage (M6 and M4).
- Multi-user projects and remote storage.
- Project migration tooling. M0 supports `schema_version = 1` only.

## 6 Open questions

- **Q-001-1** ADR-013 recommends Typer (status: proposed). This spec assumes it. S-M0-01 must not start until ADR-013 is accepted or changed. Owner: coordinator. Due: before S-M0-01 starts.
- **Q-001-2** `docs/risks.md` uses headings `## RISK-nn <title>` and a `- **Mitigation:**` bullet. SC-05 must accept that exact form: a heading starting `RISK-nn` and, inside it, a bullet or line containing `**Mitigation:**` or `Mitigation:` followed by text. Owner: S-M0-01 builder. Due: at build.
