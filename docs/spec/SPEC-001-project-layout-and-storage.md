# SPEC-001 Project layout and storage

- ID: SPEC-001
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04), [OUT-05](../01-outcomes.md#out-05)
- Milestone: M0
- Built by: S-M0-01 (repository, tooling), S-M0-04 (project storage, protected store, leak-scan helper), S-M0-15 (the `mcp` extra and the script entry point)

Decisions behind this spec: [ADR-001](../adr/ADR-001-python-3-12-uv-core.md),
[ADR-003](../adr/ADR-003-project-dir-storage.md),
[ADR-011](../adr/ADR-011-apache-2-no-agpl.md),
[ADR-012](../adr/ADR-012-docs-as-spec-with-stable-ids.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md) (M0 scope, deferrals),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (isolation tiers, pinned protected path),
[ADR-018](../adr/ADR-018-one-project-per-entity.md) (one project is one bookkeeping entity).

M0 is the proof-first scope of ADR-016. A requirement that waits for a later
milestone carries a `Trigger:` note that names the event that starts it.

## 1 Contract

### 1.1 Repository layout (the code repo)

```
pyproject.toml            S-M0-01   all dependencies for M0 are declared here, once (S-M0-15 adds the `mcp` extra)
uv.lock                   S-M0-01
.python-version           S-M0-01   3.12
tools/check.py            S-M0-01   the check runner, section 1.4 (no GitHub Actions workflow)
LICENSE                   (exists; Apache-2.0)
src/subledger/__init__.py S-M0-01   defines __version__ = "0.1.0.dev0"
src/subledger/py.typed    S-M0-01
src/subledger/testing/    S-M0-01 creates __init__.py; later slices add own files
src/subledger/core/       S-M0-01   SPEC-002
src/subledger/jobs/budget.py S-M0-01 SPEC-008 (reserve_amount only; the rest of jobs/ is M1)
src/subledger/taskspec/   S-M0-03   SPEC-003
src/subledger/shapes/     S-M0-03   SPEC-004 (Classify only)
src/subledger/storage/    S-M0-04   this spec, section 1.5 onward
src/subledger/data/       S-M0-04   SPEC-006 (carve, import, splits)
src/subledger/testing/splits.py   S-M0-03   shared fixture: a tiny train and dev Parquet pair with the SPEC-006 section 1.7 columns
src/subledger/testing/leakscan.py S-M0-04   REQ-001-33
src/subledger/backends/   S-M0-09   SPEC-009 (in-process train and predict, baselines)
src/subledger/scoring/    S-M0-07   SPEC-007
src/subledger/api/        S-M0-10   SPEC-013 (core API: operations that wire services together)
src/subledger/cli/        S-M0-10   SPEC-013
src/subledger/surfaces/   S-M0-15   SPEC-013 section 1.9 (MCP manifest, stdio server, launcher)
src/subledger/checks/, registry/, hardware/    M1 (see the Trigger notes in SPEC-005, SPEC-010)
tools/spec_check/         S-M0-01   section 1.3
tools/banned_deps.txt, tools/licence_allowlist.txt, tools/licence_scan.py   S-M0-01
tools/synth_classify/     S-M0-13   synthetic data generator for the example
tasks/examples/           S-M0-13   example task specs
tools/agent_session/      S-M0-14   harness for the recorded agent session (gate part 3)
docs/exercises/           S-M0-14   the runbook (gate part 2) and the paper exercise (gate part 4)
tests/                    each slice owns tests/<module>/ for its module; S-M0-01 owns tests/conftest.py, tests/repo/, tests/tools/, tests/core/
```

Rule: a file belongs to exactly one slice. A slice never edits another slice's
files. If a slice needs a change in another slice's file, the builder stops and
reports it to the coordinator.

### 1.2 Dependencies (declared once, in S-M0-01)

| Group | Packages (minimum version) |
|---|---|
| core (`dependencies`) | `pydantic>=2.7`, `pyyaml>=6`, `typer>=0.12`, `jsonschema>=4.21`, `duckdb>=1.0`, `pyarrow>=16`, `numpy>=1.26`, `safetensors>=0.4`, `platformdirs>=4` |
| (`dependencies`, licence scan) | none beyond the standard library: `tools/licence_scan.py` uses `importlib.metadata` |
| extra `train` | `scikit-learn>=1.10` (CPU training for the local-cpu backend) |
| extra `mcp` | `mcp>=2.4,<3` (the MCP server, SPEC-013 section 1.9; added by S-M0-15) |
| dependency group `dev` (PEP 735, not an extra) | `pytest>=8`, `pytest-cov`, `ruff`, `pyright`, `import-linter>=2`, `types-PyYAML`, `types-jsonschema` |

Licence of the addition: `import-linter` is BSD-2-Clause. The S-M0-01 builder verifies it at the source on the day it
locks it (AGENTS.md section 10). It is dev-only and never ships in the wheel.

The extra `mcp` is declared in M0 ([ADR-020](../adr/ADR-020-mcp-server-in-m0.md)). S-M0-15 adds it to
`pyproject.toml` and `uv.lock`; until that slice merges, both hold only what S-M0-01 declared. `mcp` is the
official MCP Python SDK (MIT). The S-M0-15 builder verifies the licence at the source on the day it locks it
(AGENTS.md section 10). The environment for the checks is `uv sync --group dev --extra train --extra mcp`.

The extras `mlx` and `cuda` are **not declared in M0**: each is added by the milestone that first uses it, so the
M0 lock holds no platform-specific package that the licence scan (REQ-001-30) could not read (R-03 F-03-12). M1
adds both (table below, REQ-001-39). Test tooling is a dependency group so that the `core-only` job can install it
without the `train` extra.

M1 additions (ADR-021, ADR-022) to the dependency table above:

| Group | Packages |
|---|---|
| extra `cuda` (`sys_platform != 'darwin'`) | `torch` (CUDA build), `transformers`, `peft`, `accelerate`, `bitsandbytes` |
| extra `mlx` (`sys_platform == 'darwin' and platform_machine == 'arm64'`) | `mlx`, `mlx-lm`, `torch`, `transformers` |
| dependency group `dev` | adds `pytest-xdist` |

The builder verifies each licence at the source on the day it locks it (AGENTS.md section 10) and sets the
minimum versions. M1 supports Linux, Windows and macOS arm64.

- `torch`, `transformers`, `mlx` and `sentence-transformers` MUST NOT appear in `dependencies`.
- CLI framework: Typer ([ADR-013](../adr/ADR-013-cli-framework.md), accepted). Typer brings click.
- Python: `requires-python = ">=3.12,<3.13"`.

Entry points declared in `pyproject.toml`:

```toml
[project.scripts]
subledger = "subledger.cli.main:main"   # S-M0-15 changes this to "subledger.surfaces.launcher:main"

# Entry-point groups (subledger.backends, subledger.predictors, subledger.checks, subledger.shapes)
# are NOT declared in M0. The M0 backend registry is a plain dict in code (SPEC-009).
# Trigger: the second backend (M1) adds `subledger.backends` and `subledger.predictors`.
```

Tool configuration lives in `pyproject.toml`. Three tools enforce the code rules, so that a rule is
checked by a program and not only written in prose: `ruff` (style, bug patterns, banned APIs), `pyright`
(types) and `import-linter` (package layers). `[tool.pytest.ini_options]` sets markers `e2e` and `slow`,
`-ra` and `testpaths = ["tests"]`. The table gives the rule and the reason; the TOML after it is the
starting configuration. The S-M0-01 builder checks the key names against the locked tool versions.
If a key does not exist, the builder keeps the rule, changes the key and lists the change in the
hand-back.

**ruff.**

| Setting | Value | Why |
|---|---|---|
| `line-length` | 100 | One width for code and review diffs |
| `select` | `E, W, F, I, N, UP, B, A, C4, DTZ, T20, SIM, RET, PTH, PT, PL, PERF, RUF, S, BLE, TID` | Bug patterns (B, F, PL), naive datetimes (DTZ), stray `print` (T20), blind `except` (BLE), security smells (S), unused `noqa` (RUF100), banned imports (TID) |
| `ban-relative-imports` | `"all"` | Absolute imports only, so a module path is its import path and `import-linter` sees every edge |
| `banned-api` | `pickle`, `marshal`, `shelve`, `pandas`, `decimal.Decimal.from_float`, and the module-level functions of `random` and `numpy.random.seed` | No pickle in artifacts (REQ-009-13); no pandas (not a dependency); no float to `Decimal` for money (ADR-004) |
| per-file ignores for `tests/**` | `S101`, `PLR2004`, `S603`, `S607` | A test uses `assert` and literal expected values, and the CLI and e2e tests run `subledger` as a subprocess |

The `random` ban names functions, not the module: `random.random`, `random.randint`, `random.randrange`,
`random.choice`, `random.choices`, `random.sample`, `random.shuffle`, `random.uniform` and `random.seed`.
`random.Random(seed)` stays allowed, so the S-M0-13 generator may build one from its seed. Code takes an
injected `random.Random` or a numpy `default_rng(seed)` as a parameter. It never reads global random state.

"No float money" is **not** a ruff rule. It stays enforced by the money lint test (REQ-002-21), because
metrics may be floats (AGENTS.md section 9) and a linter cannot tell a money field from a metric.

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "W", "F", "I", "N", "UP", "B", "A", "C4", "DTZ", "T20", "SIM", "RET", "PTH", "PT", "PL", "PERF", "RUF", "S", "BLE", "TID"]

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101", "PLR2004", "S603", "S607"]

[tool.ruff.lint.flake8-tidy-imports]
ban-relative-imports = "all"

[tool.ruff.lint.flake8-tidy-imports.banned-api]
"pickle".msg = "No pickle (REQ-009-13). Use JSON, Parquet or safetensors."
"marshal".msg = "No marshal. Use JSON, Parquet or safetensors."
"shelve".msg = "No shelve (it uses pickle)."
"pandas".msg = "pandas is not a dependency. Use DuckDB or Arrow."
"decimal.Decimal.from_float".msg = "No float to Decimal. Parse a string (ADR-004)."
"random.random".msg = "Pass in a random.Random(seed) or numpy default_rng(seed)."
"random.randint".msg = "Pass in a random.Random(seed)."
"random.randrange".msg = "Pass in a random.Random(seed)."
"random.choice".msg = "Pass in a random.Random(seed)."
"random.choices".msg = "Pass in a random.Random(seed)."
"random.sample".msg = "Pass in a random.Random(seed)."
"random.shuffle".msg = "Pass in a random.Random(seed)."
"random.uniform".msg = "Pass in a random.Random(seed)."
"random.seed".msg = "No global seed. Pass in a random.Random(seed)."
"numpy.random.seed".msg = "No global seed. Pass in numpy default_rng(seed)."
```

**pyright.** `typeCheckingMode = "strict"`, `include = ["src", "tools"]`, `pythonVersion = "3.12"`, and these
rules set to `"error"` on top of strict: `reportUnnecessaryTypeIgnoreComment` (a `type: ignore` that no
longer hides an error fails), `reportImplicitOverride` (an override says `@override`),
`reportImportCycles`, `reportUninitializedInstanceVariable` and `reportPropertyTypeMismatch`.

**import-linter.** Root package `subledger`, `include_external_packages = true` (needed so a contract can
name `duckdb`, `sklearn` and the other external modules). The layer order below is derived from the
`Depends` and `Reads` of the slices and from the facts that follow it. A higher layer may import a lower
one. A lower layer must never import a higher one.

```
subledger.surfaces                     S-M0-15   MCP manifest, server, launcher
subledger.cli                          S-M0-10   thin surface
subledger.api                          S-M0-10   operations that wire services together
subledger.scoring                      S-M0-07   evaluator, metrics, report, gate
subledger.backends | subledger.data    S-M0-09 | S-M0-04   independent siblings
subledger.storage                      S-M0-04   project, run store, protected store
subledger.taskspec                     S-M0-03
subledger.shapes                       S-M0-03
subledger.jobs                         S-M0-01   budget.py only in M0
subledger.core                         S-M0-01   envelope, errors, money, ids, privacy
```

Facts behind the order:

- `S-M0-04` and `S-M0-09` build in the same wave and must not import each other, so `backends` and `data` are
  independent siblings.
- `shapes` must not import `taskspec` (S-M0-03): `taskspec` converts the issues of `shapes`.
- `storage`, `data`, `backends` and `scoring` import `shapes.payee_key`. `scoring` imports `backends`
  (`threshold.decide`, the predictors) and `storage` (`ProtectedStore`). Nothing below `scoring` imports it.
- `core.run_operation` receives its handlers as arguments and imports no service module.
- `subledger.testing` is test support and sits outside the layers. It may import any package.
  No other package under `src/` may import it (tests may).

Contracts:

`subledger.surfaces` is not in the starting configuration below, because S-M0-01 has no such package. The
integration task after S-M0-15 adds it as the top layer.

| Name | Type | Rule |
|---|---|---|
| `layers` | layers | The order above, nothing else listed |
| `cli_surface` | forbidden | `subledger.cli` imports no `subledger` package except `subledger.api` and `subledger.core` |
| `core_is_pure` | forbidden | `subledger.core` imports none of `duckdb`, `pyarrow`, `sqlite3`, `typer`, `sklearn` |
| `sklearn_only_in_backends` | forbidden | Only `subledger.backends` imports `sklearn`. There it is imported lazily (REQ-001-01 and its import test check that) |
| `testing_is_test_only` | forbidden | No package under `src/subledger` except `subledger.testing` imports `subledger.testing` |

```toml
[tool.importlinter]
root_package = "subledger"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "layers"
type = "layers"
layers = [
    "subledger.cli",
    "subledger.api",
    "subledger.scoring",
    "subledger.backends | subledger.data",
    "subledger.storage",
    "subledger.taskspec",
    "subledger.shapes",
    "subledger.jobs",
    "subledger.core",
]

[[tool.importlinter.contracts]]
name = "core_is_pure"
type = "forbidden"
source_modules = ["subledger.core"]
forbidden_modules = ["duckdb", "pyarrow", "sqlite3", "typer", "sklearn"]

[[tool.importlinter.contracts]]
name = "sklearn_only_in_backends"
type = "forbidden"
source_modules = ["subledger"]
forbidden_modules = ["sklearn"]
allow_indirect_imports = true
ignored_imports = ["subledger.backends.** -> sklearn"]
unmatched_ignored_imports_alerting = "none"

[[tool.importlinter.contracts]]
name = "testing_is_test_only"
type = "forbidden"
source_modules = ["subledger"]
forbidden_modules = ["subledger.testing"]
allow_indirect_imports = true
ignored_imports = ["subledger.testing.** -> subledger.testing.**"]
unmatched_ignored_imports_alerting = "none"
```

`import-linter` fails on a module that does not exist yet, and the later slices create `cli`, `api`,
`scoring`, `backends`, `data`, `storage`, `taskspec` and `shapes`. The S-M0-01 builder therefore marks the
layers that do not exist at its merge as optional (the parenthesis syntax of the locked version, for
example `"(subledger.cli)"`), omits `cli_surface`, and lists both in the hand-back. After S-M0-10 merges, an
integration task (`plans/M0-foundation/PLAN.md`, "When a slice fails") removes the parentheses and adds `cli_surface`
(`source_modules = ["subledger.cli"]`, `forbidden_modules` = every other `subledger` package except `subledger.api` and
`subledger.core`, with `allow_indirect_imports = true`). `pyproject.toml` stays the one file S-M0-01 owns; the integration
task is briefed by the coordinator, done by a Sonnet worker and checked like a slice.

### 1.3 `tools/spec_check`

Invocation: `python -m tools.spec_check [--root PATH] [--json]`.
Exit 0 when no violations, 1 when any. Output with `--json`:

```json
{"ok": false, "violations": [{"rule": "SC-01", "file": "docs/spec/SPEC-003-...md", "line": 57, "id": "REQ-003-04", "message": "REQ has no AC"}]}
```

Rules. M0 builds SC-01 only (ADR-016). SC-02 to SC-09 are `[M1]` and have the trigger in REQ-001-07 to REQ-001-12. Until then `docs/` is checked by the structural script that the planning run keeps outside the repository.

| Rule | Violation |
|---|---|
| SC-01 | A `REQ-nnn-nn` has no `AC-nnn-nn` that names it. A REQ tagged `[withdrawn]` is exempt |
| SC-02 | An AC names a test (file::function) that does not exist; checked only when the spec status is `built` |
| SC-03 | A slice file has no REQ in its `Builds` section |
| SC-04 | A relative markdown link or a bare ID (`SPEC-`, `ADR-`, `RISK-`, `OUT-`, `S-M`, `REQ-`, `AC-`, `Q-`) points to something that does not exist. An anchor `#risk-nn` or `#out-nn` resolves to the heading that starts with `RISK-nn` or `OUT-nn`, because the headings carry a title after the ID. |
| SC-05 | A `RISK-nn` section in `docs/risks.md` has no `Mitigation` line with text |
| SC-06 | A document cites an ADR whose status is `superseded` (except in that ADR's own supersession note and in `docs/adr/` files) |
| SC-07 | Duplicate ID definitions (two `REQ-003-01` lines, two slice files with one ID) |
| SC-08 | An M0 REQ is built by zero slices or by more than one slice |
| SC-09 | Two slices list overlapping `Owns` paths (glob prefix overlap) |

Parse formats the tool relies on (every spec and slice file MUST follow them):

- REQ line: `- **REQ-nnn-nn** \`[Mx · S-Mx-nn]\` text` (a REQ for a later milestone has `[Mx]` only and a `Trigger:` note; a withdrawn REQ has `[withdrawn]` and no AC).
- AC line: `- **AC-nnn-nn** \`[REQ-nnn-nn]\` \`tests/path.py::test_name\`` (more than one test: separate with `, `).
- Spec header lines `- ID:`, `- Status:`, `- Milestone:`.
- Slice sections `## Builds`, `## Owns`, `## Depends`, each a bullet list. `Builds` bullets start with a REQ ID. `Owns` bullets are backticked paths or globs.
- Risks: `docs/risks.md` has one `## RISK-nn <title>` heading per risk, and each risk section has a bullet that contains `**Mitigation:**` (or a line starting `Mitigation:`) followed by text on the same line or in the bullets under it.

### 1.4 The check runner (`tools/check.py`)

GitHub Actions is disabled by owner decision. No `.github/workflows/` file exists or is created. "CI" in this
repository means the check runner, run on a fresh ext4 clone in WSL Ubuntu, where the merge candidate of each slice is
verified before merge (`plans/M1-consolidated/PLAN.md`, "Gate"). M0 supported Linux only. M1 supports Linux,
native Windows and macOS arm64 (ADR-021, REQ-001-42).

Invocation: `python -m tools.check`, after `uv sync --group dev --extra train --extra mcp --locked` with Python 3.12
(without `--extra mcp` until S-M0-15 has added the extra). The runner is
`tools/check.py` (S-M0-01). It runs these jobs in this order, each in its own subprocess:

| Job | Command |
|---|---|
| `lint` | `ruff check .`, then `ruff format --check .` |
| `types` | `pyright` |
| `boundaries` | `lint-imports` (the contracts in section 1.2) |
| `test` | `pytest -m "not e2e and not slow"` |
| `slow` | `pytest -m slow` |
| `spec` | `python -m tools.spec_check` |
| `licence` | `python -m tools.licence_scan` (REQ-001-30), run after the full sync so every locked M0 package is installed |
| `e2e` | `pytest -m e2e`: the synthetic flow, labelled smoke |
| `core-only` | see below |

The runner prints one line per job (its name and `pass` or `fail`), then exits non-zero if any job failed. It runs every job
even after a failure, so one run shows all of them. It uses no secret and no network service other than the package index.

- **Exit 5.** pytest exits 5 when it collects no tests. Every job treats exit 5 as a failure. (Until S-M0-09 and S-M0-13
  merged, `slow` and `e2e` accepted it; M0 integration part B2 removed that allowance.)
- **`core-only`.** It creates a separate environment with `uv sync --locked --group dev`, with the environment variable
  `UV_PROJECT_ENVIRONMENT` set to a new temporary directory, so there is no `train` extra in it. In that environment it runs
  `python -c "import subledger"` and `pytest tests/repo`. It then deletes the temporary directory.

### 1.5 Project directory (the user's data directory)

One project is one bookkeeping entity: one client's books, with one chart of
accounts and one set of vendors ([ADR-018](../adr/ADR-018-one-project-per-entity.md)).
Several clients are several projects. Nothing is shared between projects.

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
  data/<task>/<ds_id>/rows.parquet      train and dev rows only; never holdout rows
  data/<task>/<ds_id>/quarantine.parquet
  runs/<run_id>/config.json             written once, then mode 0444; holds paths relative to the project root only
  runs/<run_id>/inputs/{train.parquet,dev.parquet}
  runs/<run_id>/predictions.parquet     dev predictions only
  runs/<run_id>/metrics.json            aggregate metrics (SPEC-007)
  runs/<run_id>/report.json, report.md  SPEC-007
  runs/<run_id>/artifacts/              backend output: weights, manifest
```

Protected store (outside the project directory):

```
<protected_home>/<project_id>/          mode 0700
  protected.sqlite                      mode 0600: meta (project_id, pinned path, salt), controls, frozen gate and bindings, carves, evals, champions
  holdout/<task>/rows.jsonl             mode 0600: holdout input + label rows
  holdout/<task>/predictions/<run_id>.jsonl   mode 0600
  outputs/<task>/<ref>.jsonl            mode 0600: raw predictions of `predict run` for `local_only` tasks (REQ-013-35)
  staging/<task>/                       mode 0700: carve staging, removed at finalize (REQ-006-23)
  sealed/<task>/<source file>           mode 0600: the source file moved here by `data carve`
  logs/<id>.log                         mode 0600: the traceback of an `E_INTERNAL` (SPEC-002 section 1.3)
```

`<protected_home>` = `$SUBLEDGER_PROTECTED_HOME` if set, else
`platformdirs.user_data_dir("subledger") + "/protected"`. The code resolves both
paths with `Path.resolve()` and refuses with `E_VALIDATION` (hint: "protected
store must be outside the project directory") if the protected path is inside
the project directory or the other way round.

**Binding record (R-03 F-03-07).** The protected store cannot establish its own identity, so
`project init` also writes an owner-controlled binding at a fixed location that depends on neither
`project.toml` nor `SUBLEDGER_PROTECTED_HOME`:
`<platformdirs.user_data_dir("subledger")>/bindings/<sha256(canonical project root)[:16]>.json`
(mode 0600) holding `{project_id, protected_path, root}`. `Project.open` finds the store only through
this record, then checks that `project.toml`, the record and `protected.sqlite` `meta` name the same
`project_id` and the same path (REQ-001-31). The environment variable is read at `project init` only.
A missing record, store or schema fails closed with `E_VALIDATION`; `open` never creates anything.
Relocating a store is not supported in M0 (a moved project is a new project); a human-only relocation
command is M1. The same-OS-user caveat stays: a process with the owner's rights can edit the record.

Isolation tier of this layout: **T1 sealed** when the holdout was carved by a
human with `data carve` and the source file sits in `sealed/`. Without the carve
step the project is **T0 convention** ([ADR-017](../adr/ADR-017-isolation-tiers.md)).
A process running as the same OS user can still read these files. T2 (M1) is the
tier that holds against such a process.

### 1.6 `project.toml`

```toml
[project]
schema_version = 1                  # int
project_id = "prj_0f3a9c1d5b7e2468" # "prj_" + 16 hex, random at init
name = "acme-books"
created_at = "2026-12-21T06:00:00Z" # UTC, seconds, trailing Z

[privacy]
default_class = "local_only"        # "local_only" | "cloud_allowed" | "public"
```

`project.toml` holds identity and a default privacy class only. It holds **no**
budget, no evaluation quota, no `min_cell_size`, no approval timeout and no gate:
an agent can edit this file, so a value read from it cannot protect anything.
`project init` takes `--budget-usd`, `--eval-quota` and `--min-cell-size` flags and
writes them into the protected store (`controls` table, REQ-001-32). Defaults:
budget 0, evaluation quota 20 (a placeholder, see Q-007-2) and `min_cell_size` 10. A budget of 0 means
"no spend allowed", not "no limit".

Unknown keys are rejected, so a budget or quota key in this file is an error.

### 1.7 Python API (`subledger.storage`)

```python
# storage/project.py
class ProjectConfig(BaseModel):            # mirrors project.toml; extra="forbid"
    schema_version: Literal[1]
    project_id: str                        # ^prj_[0-9a-f]{16}$
    name: str
    created_at: str
    default_privacy_class: PrivacyClassName      # local_only | cloud_allowed | public

class Project:
    root: Path
    config: ProjectConfig
    @classmethod
    def init(cls, path: Path, name: str, *, protected_home: Path | None = None,
             controls: ProtectedControls | None = None,                 # from `project init` flags
             default_privacy_class: PrivacyClassName = "local_only") -> "Project": ...
             # E_PROJECT_EXISTS when project.toml exists, or a binding record still points at an existing store
    @classmethod
    def open(cls, path: Path | None = None) -> "Project": ...   # upward search for project.toml
    def paths(self) -> "ProjectPaths": ...   # task_dir(name), dataset_dir(task, ds_id), run_dir(run_id), job_dir(job_id)
    def index(self) -> "Index": ...                 # M1 (REQ-001-22)
    def protected(self) -> "ProtectedStore": ...
    def lock(self, timeout_s: int = 30) -> ContextManager[None]: ...   # M1 (REQ-001-25)

# storage/runs.py
class RunStore:
    # run_id = content_id("run", {"config": config, "key": idempotency_key or random_id("n")})
    # config holds only paths relative to the project root, so run_id never depends on an absolute path.
    # create() generates the id once and returns it in the RunRecord; callers never compute a run_id themselves (F-03-09).
    def create(self, task: str, config: dict[str, JsonValue], idempotency_key: str | None) -> "RunRecord": ...
    def get(self, run_id: str) -> "RunRecord": ...
    def list(self, task: str | None = None) -> list["RunRecord"]: ...
    # Each run's record is `runs/<run_id>/record.json` (canonical JSON).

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
    frozen: "FrozenControls | None"                     # gate, metric, split, spec_hash, privacy class and bindings copied at lock (REQ-001-32)
    carve_state: Literal["none", "pending", "complete"]   # REQ-006-23, REQ-006-25

class FrozenControls(BaseModel):
    gate: dict[str, JsonValue]; metric: dict[str, JsonValue]; split: dict[str, JsonValue]   # split: {method, train, dev, holdout, cutoff, group_by, evaluation_kind, first_record}
    spec_hash: str; scorer_hash: str
    project_id: str; task: str; privacy_class: str; dataset_id: str   # the carve binding: later calls are checked against it (REQ-001-32)

class ProtectedControls(BaseModel):        # initial values come from `project init` flags
    budget_total_micro_usd: int; holdout_eval_quota: int; min_cell_size: int

class ProtectedStore:
    root: Path
    @classmethod
    def create(cls, protected_home: Path, project_id: str, controls: ProtectedControls, *, project_root: Path) -> "ProtectedStore"   # project init only; creates the schema
    @classmethod
    def open(cls, binding: "StoreBinding") -> "ProtectedStore"        # never creates; E_VALIDATION when the store, schema or meta is missing or differs
    def connect(self) -> sqlite3.Connection                    # protected.sqlite
    def holdout_state(self, task: str) -> HoldoutState
    # filter_excluded (post-lock import) is M1 (REQ-006-15): M0 has no membership question to answer after the lock.
    def check_binding(self, task: str, *, privacy_class: str, dataset_id: str | None = None) -> None   # E_PRIVACY_REFUSED or E_VALIDATION on any mismatch (REQ-001-32)
    def controls(self) -> ProtectedControls
    def freeze(self, task: str, frozen: FrozenControls) -> None       # called by holdout_lock; once only
    def holdout_label_counts(self, task: str, label_field: str) -> dict[str, int]   # aggregate; used by lock warnings only
    def holdout_append(self, task: str, rows: Sequence[HoldoutRow]) -> None   # E_HOLDOUT_LOCKED if locked
    def holdout_lock(self, task: str, frozen: FrozenControls) -> HoldoutState
    def holdout_read(self, task: str) -> list[HoldoutRow]      # ONLY subledger.scoring may call this (SPEC-007)
    def holdout_write_predictions(self, task: str, run_id: str, rows: Sequence[dict[str, JsonValue]]) -> None
    def bucket(self, key: str) -> int                          # bucket(salt, key); the salt never leaves the store (SPEC-006 section 1.4)
    def write_outputs(self, task: str, ref: str, rows: Sequence[dict[str, JsonValue]]) -> None   # outputs/<task>/<ref>.jsonl (REQ-013-35)
    def write_traceback(self, text: str) -> None               # logs/<id>.log (SPEC-002 section 1.3); called once, by api.registry.invoke
    # Carve staging (SPEC-006 section 1.6). Only subledger.data.holdout calls these. No method returns a protected path (REQ-001-28).
    def carve_record(self, task: str) -> "CarveRecord | None"   # the `carves` row
    def carve_context(self, task: str) -> dict[str, JsonValue]  # meta key `carve:<task>`: provenance, mapping, split, privacy class, source path, summary
    def begin_carve(self, task: str, *, source_name: str, source_sha256: str, ds_id: str, context: dict[str, JsonValue]) -> None   # a second pending row: E_HOLDOUT_NOT_LOCKED
    def stage_holdout(self, task: str, rows: Sequence[HoldoutRow]) -> None
    def has_holdout_rows(self, task: str) -> bool
    def seal_source(self, task: str, source: Path, sha256: str) -> None
    def sealed_matches(self, task: str) -> bool | None          # None: no sealed copy; False: digest differs
    def verify_holdout_rows(self, task: str, holdout_hash: str) -> None   # E_VALIDATION unless the staged or final rows have this hash
    def promote_holdout(self, task: str, holdout_hash: str) -> None       # verifies, then moves staging to holdout/<task>/rows.jsonl
```

### 1.7b `protected.sqlite` schema (version 1)

S-M0-04 owns this DDL. Other slices read and write these tables through their
own services (SPEC-007) and never alter the DDL.

```sql
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);           -- schema_version, project_id, protected_path, root, salt (hex, random at init), carve:<task> (carve context while pending)
CREATE TABLE controls(key TEXT PRIMARY KEY, value INTEGER NOT NULL CHECK (typeof(value) = 'integer'));   -- budget_total_micro_usd, holdout_eval_quota, min_cell_size
CREATE TABLE frozen(task TEXT PRIMARY KEY, gate_json TEXT NOT NULL, metric_json TEXT NOT NULL, split_json TEXT NOT NULL,
  spec_hash TEXT NOT NULL, scorer_hash TEXT NOT NULL, privacy_class TEXT NOT NULL, project_id TEXT NOT NULL,
  dataset_id TEXT NOT NULL, locked_at TEXT NOT NULL);                                               -- SPEC-006, SPEC-007
CREATE TABLE carves(task TEXT PRIMARY KEY, state TEXT NOT NULL CHECK (state IN ('pending','complete')),
  source_name TEXT NOT NULL, source_sha256 TEXT NOT NULL, ds_id TEXT NOT NULL, started_at TEXT NOT NULL);   -- REQ-006-23, REQ-006-25
CREATE TABLE holdout_evals(seq INTEGER PRIMARY KEY AUTOINCREMENT, task TEXT NOT NULL, run_id TEXT NOT NULL,
  ts TEXT NOT NULL, spec_hash TEXT NOT NULL, holdout_hash TEXT NOT NULL, scorer_hash TEXT NOT NULL,
  report_id TEXT NOT NULL);              -- SPEC-007: one row per disclosed evaluation, failed gates included (REQ-007-03)
-- M1 tables, created when their trigger fires: ledger_entries (SPEC-008, first paid backend) and approvals
-- (audit rows only; ADR-017 keeps no token). Their DDL is in SPEC-008 section 1.4 and SPEC-007 section 1.6.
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
| `E_VALIDATION` | 2 | `project.toml` names a different `project_id` than the store, or the protected path differs from the pinned path (REQ-001-31) |

## 2 Requirements

Repository and tooling (S-M0-01). SC-02 to SC-09 and the other `[M1]` items are deferred with a trigger:

- **REQ-001-01** `[M0 · S-M0-01]` A core-only install (no extras) MUST import `subledger` successfully when `torch`, `transformers`, `mlx` and `sklearn` are made unimportable, `pyproject.toml` MUST declare exactly the M0 groups and packages in section 1.2, and `dependencies` MUST NOT contain `torch`, `transformers`, `mlx` or `sentence-transformers`. From M1 the declared extras are those of REQ-001-39.
- **REQ-001-02** `[withdrawn]` Withdrawn, merged into REQ-001-01. The ID stays so links and tests keep resolving.
- **REQ-001-03** `[M0 · S-M0-01]` No package named in `tools/banned_deps.txt` (it MUST list `pymupdf`, `fitz`, `mupdf`) MAY appear in `uv.lock`, and the test MUST fail if one is added.
- **REQ-001-04** `[M0 · S-M0-01]` `tools/check.py`, run as `python -m tools.check`, MUST run the jobs `lint`, `types`, `boundaries`, `test`, `slow`, `spec`, `licence`, `e2e` and `core-only` in that order, each in its own subprocess, MUST print one line per job and MUST exit non-zero when any job failed; its source MUST NOT reference a token, key or secret; the repository MUST contain no `.github/workflows/` file; and `pyright` in strict mode MUST report zero errors on `src/` and `tools/`.
- **REQ-001-05** `[withdrawn]` Withdrawn, merged into REQ-001-04. The ID stays so links and tests keep resolving.
- **REQ-001-06** `[M0 · S-M0-01]` `spec_check` MUST report SC-01 for a REQ that no AC names (a `[withdrawn]` REQ is exempt), and `python -m tools.spec_check --json` MUST exit 0 and print `{"ok": true, ...}` on this repository's `docs/` and `plans/` at the commit that adds it.
- **REQ-001-07** `[M1]` `spec_check` MUST report SC-02 for an AC whose test function does not exist, only when the spec status is `built`. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-08** `[M1]` `spec_check` MUST report SC-03 for a slice file with no REQ under `Builds`. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-09** `[M1]` `spec_check` MUST report SC-04 for a dangling relative link or a dangling bare ID. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-10** `[M1]` `spec_check` MUST report SC-05 for a `RISK-nn` section with no `Mitigation` text. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-11** `[M1]` `spec_check` MUST report SC-06 when a document cites a superseded ADR. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-12** `[M1]` `spec_check` MUST report SC-07, SC-08 and SC-09 as defined in section 1.3. Trigger: a second author edits `docs/`, or the first spec reaches status `built`.
- **REQ-001-13** `[withdrawn]` Withdrawn, merged into REQ-001-06. The ID stays so links and tests keep resolving.
- **REQ-001-14** `[withdrawn]` Withdrawn, merged into REQ-001-30. The ID stays so links and tests keep resolving.
- **REQ-001-30** `[M0 · S-M0-01]` The repository MUST contain an Apache-2.0 `LICENSE` file and `pyproject.toml` MUST declare `license = "Apache-2.0"`. The `licence` job of the check runner (`tools/licence_scan.py`) MUST read every `name==version` pair in `uv.lock` and the licence metadata of the installed distribution of exactly that version (`importlib.metadata`), MUST fail with `licence_metadata_missing` for a locked package that is not installed or whose installed version differs (so an uninstalled dependency is a failure, never a skip), and MUST fail when a package is AGPL or GPL (LGPL is not matched) or has no licence metadata. `tools/licence_allowlist.txt` MAY exempt a package with a review note, but it MUST NOT exempt an AGPL package (AGENTS.md section 10). The name list in REQ-001-03 stays. From M1, REQ-001-40 replaces the uninstalled-package rule for a locked package that the current platform cannot install.

Project directory and protected store (S-M0-04):

- **REQ-001-15** `[M0 · S-M0-04]` `Project.init` MUST create exactly the directories and files in section 1.5 that exist at init time (`project.toml`, `.subledger/`, `tasks/`, `data/`, `runs/`) and a protected store directory with mode 0700, MUST write `project.toml` with only the keys in section 1.6, and `Project.open` MUST reject any other key (including `budget`, `scoring` and any `*_usd` key) with `E_VALIDATION`.
- **REQ-001-16** `[M0 · S-M0-04]` `Project.init` on a directory that already holds `project.toml` MUST raise `E_PROJECT_EXISTS` and MUST NOT change any file.
- **REQ-001-17** `[M0 · S-M0-04]` `Project.open` MUST resolve the project in the order flag, `SUBLEDGER_PROJECT`, then an upward search for `project.toml` from the start path, and MUST raise `E_PROJECT_NOT_FOUND` when none exists.
- **REQ-001-18** `[M1]` `project.toml` parsing MUST reject unknown keys, a TOML float in any `*_usd` key, and `reserve_buffer_pct` below 30. Trigger: the first `project.toml` key that is not a pointer or default (rejection of unknown keys is part of REQ-001-15).
- **REQ-001-19** `[withdrawn]` Withdrawn, merged into REQ-001-31. The ID stays so links and tests keep resolving.
- **REQ-001-20** `[M0 · S-M0-04]` Every file the protected store creates MUST have mode 0600 and every directory 0700.
- **REQ-001-21** `[M0 · S-M0-04]` `RunStore.create` MUST write `runs/<run_id>/config.json` once and set it read-only (0444), `config.json` MUST hold no absolute path, a second `create` with the same idempotency key and the same config MUST return the existing record, and with the same key and a different config MUST raise `E_IDEMPOTENCY_CONFLICT`.
- **REQ-001-22** `[M1]` `Index.reindex` on a deleted `project.sqlite` MUST rebuild the `tasks`, `datasets`, `runs` and `jobs` tables so that their rows equal the pre-delete rows. Trigger: a second process uses one project at the same time (two agents, or a worker beside the CLI).
- **REQ-001-23** `[M1]` Every SQLite connection MUST set `journal_mode=WAL` and `foreign_keys=ON`, and opening a database whose `schema_version` is newer than supported MUST raise `E_PROJECT_VERSION_UNSUPPORTED`. Trigger: a second process uses one project at the same time (two agents, or a worker beside the CLI).
- **REQ-001-24** `[M1]` `SqliteIdempotencyStore` MUST implement `core.operation.IdempotencyStore` and keep entries across process restarts. Trigger: the first command whose retry spends money or changes many files (first paid backend).
- **REQ-001-25** `[M1]` `Project.lock` MUST give one holder at a time across processes, and a second holder that cannot obtain it within the timeout MUST raise `E_PROJECT_LOCKED`. Trigger: a second process uses one project at the same time (two agents, or a worker beside the CLI).
- **REQ-001-26** `[M0 · S-M0-04]` `ProtectedStore.holdout_append` after `holdout_lock` MUST raise `E_HOLDOUT_LOCKED` and leave `rows.jsonl` byte-identical, and `holdout_lock` MUST be callable once only per task.
- **REQ-001-27** `[M0 · S-M0-04]` `ProtectedStore.holdout_state` MUST report `evidence = "smoke"` when any stored holdout row has provenance `synthetic`, `"real"` when all rows are `real`, and `"empty"` with no rows.
- **REQ-001-28** `[M0 · S-M0-04]` `ProtectedStore` MUST be the only module in `src/subledger/` that opens paths under the protected home, and no module outside `storage/` MUST import `platformdirs` (both checked by scanning for `protected_home`, `holdout/`, `sealed/` and `platformdirs` outside `storage/`).
- **REQ-001-29** `[withdrawn]` Withdrawn, merged into REQ-001-32. The ID stays so links and tests keep resolving.
- **REQ-001-31** `[M0 · S-M0-04]` `Project.init` MUST write the binding record of section 1.5 (outside the project and independent of `project.toml` and `SUBLEDGER_PROTECTED_HOME`) and MUST write the `project_id` and resolved path into `protected.sqlite` `meta`, and MUST refuse a protected path inside the project directory (or the project inside the protected path) with `E_VALIDATION`. `Project.open` MUST find the store only through the binding record and MUST raise `E_VALIDATION`, creating nothing, when the record, the store or its schema is missing, when `project.toml`, the record and `meta` do not all name the same `project_id` and path, and when two projects have exchanged `project_id` values. A fresh process MUST reopen a project that was initialised with a custom `SUBLEDGER_PROTECTED_HOME` after that variable is unset or changed. The override works at `project init` only.
- **REQ-001-32** `[M0 · S-M0-04]` The budget, `holdout_eval_quota` and `min_cell_size` MUST live in the protected `controls` table (set by `project init` flags), and `project.toml` MUST NOT hold them. `holdout_lock` MUST copy the task's gate, metric, split, `spec_hash`, the effective privacy class, the `project_id`, the task name, the carved `ds_id` and the scorer code hash into the `frozen` table. `ProtectedStore.check_binding` MUST then raise `E_PRIVACY_REFUSED` (exit 8) when the task's current privacy class differs from the frozen one (relaxing or tightening; changing it needs the M1 human step) and `E_VALIDATION` when the task, project or dataset differs, and `run start`, `eval run` and `predict run` MUST call it before they read, train on, score or print anything. There is no post-lock import in M0 (REQ-006-15).
- **REQ-001-33** `[M0 · S-M0-04]` `subledger.testing.leakscan.scan(root, sentinels)` MUST decode every Parquet file under `root` with pyarrow, dump every SQLite file with `iterdump`, read every other file as raw bytes, and return a hit for each sentinel substring found in any field or value. It MUST also check the stdout, stderr, log records and warnings that a caller passes in. A self-test MUST plant a sentinel in a snappy-compressed Parquet file and in a SQLite row and MUST find both.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-001-34** `[M1 · S-M1-10]` On Windows, the T2 setup script MUST create a store user and a dedicated agent user without administrator rights (in none of `admin`, `sudo`, `wheel`) in one WSL2 distro, set `[interop] enabled = false`, `appendWindowsPath = false` and `[automount] enabled = false`, and give the agent user a `sudo` rule for `subledger-guard` as the store user and no other (ADR-024).
- **REQ-001-35** `[M1 · S-M1-10]` On macOS, the T2 setup script MUST create a separate store account and a dedicated agent account without administrator rights (in none of `admin`, `sudo`, `wheel`), with the same single `sudo` rule, and the protected home, binding records and installed package of the store account MUST be mode 0700 (ADR-024).
- **REQ-001-36** `[M1 · S-M1-10]` `subledger-guard` MUST set `SUBLEDGER_AGENT=1`, MUST run only the commands on its fixed allowlist, and MUST refuse `model promote`, a real `data carve`, `data import` and every other argument list without running it.
- **REQ-001-37** `[M1 · S-M1-01]` `core.inputs.open_caller_file(path, root, *, store=None)` (read) and its output twin `core.inputs.open_caller_output(path, root, *, store=None)` (write), where a caller with an open project passes `store=project.protected().root`, MUST be the way every caller-named path is opened; with `SUBLEDGER_AGENT=1` each MUST refuse a path that, after links, is not inside the project directory and outside the protected home, MUST apply the check to the opened file, so a swapped link cannot redirect a read or a write, and the output twin MUST NOT truncate or write a file before the check passes.
- **REQ-001-38** `[M1 · S-M1-10]` On each of Windows (WSL) and macOS, a test run as the agent user MUST fail to read the protected store and the installed scorer and MUST fail to promote, MUST assert that its uid is in none of `admin`, `sudo`, `wheel` and cannot write the guard's interpreter path, and on WSL MUST assert the interop and mount conditions of REQ-007-43; it MUST be skipped with a stated reason when T2 is not set up (ADR-024).
- **REQ-001-39** `[M1 · S-M1-01]` `pyproject.toml` MUST declare the extras `cuda` and `mlx` with the packages and platform markers of section 1.2, `uv.lock` MUST resolve for Linux, Windows and macOS arm64, `mlx-embeddings` MUST be in `tools/banned_deps.txt`, and no extra's package MUST be importable from a core-only install.
- **REQ-001-40** `[M1 · S-M1-01]` The `licence` job MUST apply ADR-022: an NVIDIA-licensed package passes only when allowlisted and reachable from `cuda` alone, and a locked package that the current platform cannot install MUST have a reviewed `name==version` licence entry, else the job fails. That entry's licence text (before the `|`) MUST be either a licence expression the job can classify or exactly `none declared` (case ignored); any other text, `undeclared` for example, fails the job. This replaces the uninstalled-package rule of REQ-001-30 for such packages only.
- **REQ-001-41** `[M1 · S-M1-01]` `.gitattributes` MUST set `eol=lf` for every text file, and no tracked text file MUST contain a CR byte after a fresh checkout on Windows with `core.autocrlf=true`.
- **REQ-001-42** `[M1 · S-M1-01]` `python -m tools.check` MUST run on Linux, native Windows and macOS, MUST run tests in parallel with `pytest-xdist` (MIT), and MUST exclude tests marked `gpu` unless `--gpu` is given.
- **REQ-001-43** `[M1 · S-M1-01]` The protected schema MUST add the `approvals` and `receipts` tables of SPEC-007 section 1.6, and opening a store of an earlier version MUST add them without changing an existing row.
- **REQ-001-44** `[M1 · S-M1-01]` Each feature MUST register its operations, commands and MCP tools in its own module under `subledger.api.features`, and `OPERATIONS`, `COMMANDS` and `TOOLS` MUST be built from those modules and MUST refuse a duplicate name.
- **REQ-001-45** `[M1 · S-M1-10]` `subledger-guard` MUST run its Python by an absolute interpreter path with `-I`, in a cleared environment that holds only the variables the guard defines, so a caller's `PATH`, `HOME`, `PYTHON*`, `LD_*` or `DYLD_*` value and a module in the caller's directory have no effect.
- **REQ-001-46** `[M1 · S-M1-10]` `subledger-guard` MUST run nothing when its interpreter, its own file, any `sys.path` entry or a parent directory of one is owned by a user other than the store user or root, is writable by group or others, or (for the interpreter and the guard file) has more than one hard link. The T2 setup script MUST NOT grant access recursively over a directory the agent can write; it sets the `tasks/` access on that directory only, with inherited entries, when the project is first made.
- **REQ-001-47** `[M1 · S-M1-10]` Every `sudo` rule the T2 setup script writes MUST keep `env_reset`, and MUST NOT hold `SETENV`, `env_keep` or `!env_reset`.

## 3 Acceptance

- **AC-001-01** `[REQ-001-01]` `tests/repo/test_core_only.py::test_req_001_01_import_without_ml_packages`
- **AC-001-03** `[REQ-001-03]` `tests/repo/test_pyproject.py::test_req_001_03_lock_has_no_banned_packages`
- **AC-001-04** `[REQ-001-04]` `tests/repo/test_check_runner.py::test_req_001_04_check_runner_jobs_order_and_no_secrets`
- **AC-001-06** `[REQ-001-06]` `tests/tools/test_spec_check.py::test_req_001_06_req_without_ac`
- **AC-001-07** `[REQ-001-07]` `tests/tools/test_spec_check.py::test_req_001_07_ac_without_test_when_built`
- **AC-001-08** `[REQ-001-08]` `tests/tools/test_spec_check.py::test_req_001_08_slice_without_req`
- **AC-001-09** `[REQ-001-09]` `tests/tools/test_spec_check.py::test_req_001_09_dangling_links`
- **AC-001-10** `[REQ-001-10]` `tests/tools/test_spec_check.py::test_req_001_10_risk_without_mitigation`
- **AC-001-11** `[REQ-001-11]` `tests/tools/test_spec_check.py::test_req_001_11_superseded_adr_cited`
- **AC-001-12** `[REQ-001-12]` `tests/tools/test_spec_check.py::test_req_001_12_duplicates_coverage_and_overlap`
- **AC-001-15** `[REQ-001-15]` `tests/storage/test_project.py::test_req_001_15_init_creates_layout`
- **AC-001-16** `[REQ-001-16]` `tests/storage/test_project.py::test_req_001_16_init_twice_errors_without_change`
- **AC-001-17** `[REQ-001-17]` `tests/storage/test_project.py::test_req_001_17_open_walks_up`
- **AC-001-18** `[REQ-001-18]` `tests/storage/test_project.py::test_req_001_18_rejects_unknown_keys_floats_low_buffer`
- **AC-001-20** `[REQ-001-20]` `tests/storage/test_protected.py::test_req_001_20_modes_0600_0700`
- **AC-001-21** `[REQ-001-21]` `tests/storage/test_runs.py::test_req_001_21_config_written_once_read_only_and_key_rules`
- **AC-001-22** `[REQ-001-22]` `tests/storage/test_index.py::test_req_001_22_reindex_rebuilds_rows`
- **AC-001-23** `[REQ-001-23]` `tests/storage/test_index.py::test_req_001_23_wal_fk_and_version_guard`
- **AC-001-24** `[REQ-001-24]` `tests/storage/test_index.py::test_req_001_24_idempotency_store_persists`
- **AC-001-25** `[REQ-001-25]` `tests/storage/test_project.py::test_req_001_25_lock_excludes_second_process`
- **AC-001-26** `[REQ-001-26]` `tests/storage/test_protected.py::test_req_001_26_append_after_lock_refused`
- **AC-001-27** `[REQ-001-27]` `tests/storage/test_protected.py::test_req_001_27_evidence_from_provenance`
- **AC-001-28** `[REQ-001-28]` `tests/storage/test_protected.py::test_req_001_28_only_storage_touches_protected_paths`
- **AC-001-30** `[REQ-001-30]` `tests/repo/test_licence.py::test_req_001_30_scan_denies_agpl_gpl_unknown_and_uninstalled`
- **AC-001-31** `[REQ-001-31]` `tests/storage/test_protected.py::test_req_001_31_binding_record_reopen_and_exchanged_ids`
- **AC-001-32** `[REQ-001-32]` `tests/storage/test_protected.py::test_req_001_32_controls_and_frozen_gate_in_protected_store`
- **AC-001-33** `[REQ-001-33]` `tests/storage/test_leakscan.py::test_req_001_33_finds_sentinel_in_snappy_parquet_and_sqlite`
- **AC-001-34** `[REQ-001-34]` `tests/isolation/test_t2_setup.py::test_req_001_34_wsl_setup_plan`, `tests/isolation/test_t2_setup.py::test_req_001_34_apply_stops_when_the_agent_has_another_rule`, `tests/isolation/test_t2_setup.py::test_req_001_34_a_second_apply_grants_nothing`, `tests/isolation/test_t2_setup.py::test_req_001_34_a_broken_wsl_conf_is_a_usage_error`
- **AC-001-35** `[REQ-001-35]` `tests/isolation/test_t2_setup.py::test_req_001_35_macos_setup_plan`
- **AC-001-36** `[REQ-001-36]` `tests/isolation/test_guard.py::test_req_001_36_allowlist_and_agent_mode`
- **AC-001-37** `[REQ-001-37]` `tests/core/test_inputs.py::test_req_001_37_paths_confined`, `tests/cli/test_task_paths.py::test_req_001_37_task_files_confined`, `tests/cli/test_task_paths.py::test_req_001_37_leftover_temp_does_not_block`, `tests/cli/test_task_paths.py::test_req_001_37_missing_and_new_folders`
- **AC-001-38** `[REQ-001-38]` `tests/isolation/test_t2_proof.py::test_req_001_38_agent_cannot_read_holdout_or_scorer`
- **AC-001-39** `[REQ-001-39]` `tests/repo/test_pyproject.py::test_req_001_39_extras_markers_and_banned`
- **AC-001-40** `[REQ-001-40]` `tests/repo/test_licence.py::test_req_001_40_cuda_exception_and_other_platforms`
- **AC-001-41** `[REQ-001-41]` `tests/repo/test_line_endings.py::test_req_001_41_lf_everywhere`
- **AC-001-42** `[REQ-001-42]` `tests/repo/test_check_runner.py::test_req_001_42_parallel_and_gpu_marker`
- **AC-001-43** `[REQ-001-43]` `tests/storage/test_protected.py::test_req_001_43_new_tables_and_upgrade`
- **AC-001-44** `[REQ-001-44]` `tests/core/test_feature_registry.py::test_req_001_44_features_compose_without_duplicates`
- **AC-001-45** `[REQ-001-45]` `tests/isolation/test_guard.py::test_req_001_45_isolated_interpreter_and_clean_environment`
- **AC-001-46** `[REQ-001-46]` `tests/isolation/test_guard.py::test_req_001_46_refuses_a_writable_sys_path`
- **AC-001-47** `[REQ-001-47]` `tests/isolation/test_t2_setup.py::test_req_001_47_no_setenv_rule`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage. The protected store is outside the project directory and has no read path except `holdout_read`. Residual risk: a process running as the same OS user can read the files directly. M0 does not stop that (tiers T0 and T1, ADR-017). Tier T2 (M1) runs the scorer and holdout under a separate OS user, container or VM. This is recorded here so nobody treats file modes as a security boundary against the same user. Every report stamps its tier.
- [RISK-04](../risks.md#risk-04) Real data leaks. Project and protected paths never overlap (REQ-001-31), and logs carry counts only (REQ-001-33 scans for it).
- [RISK-06](../risks.md#risk-06) Scope sprawl. One SQLite file, no server, no queue service.
- Crash during write. All JSON, YAML, TOML and Parquet writes go through `core.fsio.atomic_write_bytes` (REQ-002-26, `[M1]` as a tested requirement; the function is still built in S-M0-01), so a partial file is never visible.
- Two processes mutate at once. M0 has one process per project at a time; `Project.lock` (REQ-001-25) is built when a second process appears.
- `project.sqlite` deleted or corrupt. `reindex` rebuilds it, except `idempotency`, which is lost (replays then run again; commands are content-hashed, so repeats are no-ops).

## 5 Out of scope

- Task spec content (SPEC-003), dataset content (SPEC-006), event content (SPEC-008).
- Encryption at rest and keychain storage (M4). OS user separation is tier T2 (M1).
- Multi-user projects and remote storage.
- Project migration tooling. M0 supports `schema_version = 1` only.

## 6 Open questions

- **Q-001-2** `docs/risks.md` uses headings `## RISK-nn <title>` and a `- **Mitigation:**` bullet. SC-05 must accept that exact form: a heading starting `RISK-nn` and, inside it, a bullet or line containing `**Mitigation:**` or `Mitigation:` followed by text. Owner: S-M0-01 builder. Due: at build.
