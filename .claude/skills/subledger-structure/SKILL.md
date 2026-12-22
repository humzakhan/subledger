---
name: subledger-structure
description: Use when deciding where Subledger code goes: which package or module a new function belongs in, what may import what (import-linter layers), how big a module may grow, where tests and test helpers live, and how to name files. Load when adding a module, splitting a long file, moving code between packages, or when `lint-imports` fails. Applies to src/subledger, tools/ and tests/.
---

# Where code goes

A fixed shape lets a new reader find code without searching and lets a tool
check the boundaries. The contract is in
[SPEC-001](../../../docs/spec/SPEC-001-project-layout-and-storage.md) section 1.1
(layout) and section 1.2 (layers). This skill is the day-to-day version.

## Layers

Top to bottom. A higher layer may import a lower one. Never the reverse.

```
surfaces             (MCP manifest, server, launcher; S-M0-15)
cli
api
scoring
backends | data      (independent: they never import each other)
storage
taskspec
shapes
jobs
core
```

Enforced by `lint-imports` (SPEC-001 section 1.2). Why each rule exists:

- `core` imports nothing heavy (no `duckdb`, `pyarrow`, `sqlite3`, `typer`,
  `sklearn`), so `import subledger` works on a core-only install (REQ-001-01).
- `shapes` is below `taskspec`: shapes stay plain functions over dicts, and
  `taskspec` converts their issues.
- `backends` and `data` are siblings so two slices can build in the same wave
  without touching each other.
- `sklearn` appears only in `backends`, and only inside a function (lazy).
- `surfaces` imports `api` and `core`, and its launcher imports `cli.main`. The `mcp`
  package is imported only in `surfaces.mcp_server`, so the CLI runs without the extra.
- `subledger.testing` is test support. Tests import it. No other `src` package does.

If you need an import the layers forbid, the code is in the wrong package or a
shared type belongs lower. Move the type down (to `core` or `shapes`). Do not
add an exception to the contract. A contract change is a spec change.

## Shape of a module

- **CLI is thin.** `cli` parses arguments, calls one function in `api`, and
  prints the envelope. No business logic. Why: the same operation is reused by
  other surfaces (SPEC-013) and tested without a terminal.
- **One responsibility per module.** If you cannot say what a file does in one
  sentence without "and", split it.
- **Soft ceiling about 400 lines per module.** Split before you reach it, along
  a seam the layers already suggest (pure logic, IO, models). The predecessor
  had files of about 1,050 lines that nobody could review.
- **Never copy-version a file.** No `v2_*.py`, `*_new.py`, `*_old.py`,
  `script_final.py`. Change the file and use git history. Why: copies drift and
  the predecessor ended with dozens of near-duplicate scripts.
- **Absolute imports only** (`from subledger.core.money import Money`).
  Enforced by ruff `TID`.
- Public names go in `__all__`. A leading underscore means "not for other modules".

## Tests

- Tests mirror the package: `src/subledger/storage/runs.py` is tested in
  `tests/storage/test_runs.py`. Each slice owns `tests/<its package>/`.
- Name the test by requirement: `test_req_<spec>_<req>_<what>` (AGENTS section 6).
- Test helpers that other slices reuse live in `src/subledger/testing/`, one
  file per owner slice (SPEC-001 section 1.1 and the PLAN ownership table).
  A helper used by one test file stays in that test file or in the same
  directory's `conftest.py`.
- Fixtures are synthetic and say so in a header or manifest. Larger fixtures go
  under `tests/<package>/fixtures/`.

## Where to put new things

| You are adding | It goes in |
|---|---|
| A type every slice shares (envelope, error, money, ids) | `core` (S-M0-01 owns it; ask the coordinator) |
| A pure rule over a shape's config or rows | `shapes` |
| Loading or validating `task.yaml` | `taskspec` |
| Reading or writing project files, the run store, the protected store | `storage` |
| Import, carve, splits, row selection | `data` |
| Train, predict, thresholds, predictors | `backends` |
| Metrics, the evaluator, the report, the gate | `scoring` |
| An operation that wires services together | `api` |
| Argument parsing and printing | `cli` |

If the table does not fit, it is a design question. Write it in the hand-back
and ask the coordinator. Do not create a new top-level package: it needs the
layer order and the ownership table updated first.
