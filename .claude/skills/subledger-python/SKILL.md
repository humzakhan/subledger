---
name: subledger-python
description: Use when writing or editing any Python in Subledger (src/, tools/, tests/): typed Python 3.12 under pyright strict and ruff, Pydantic v2 models, frozen dataclasses, Protocols, error handling with SubledgerError codes, money fields and sign conventions, regex, and how to edit files safely. Load before you write a new module, a model, a function that touches money, or a fix that needs `Any`, `cast`, `type: ignore` or `noqa`.
---

# Maintainable typed Python for Subledger

Subledger code is written mostly by agents and read mostly by other agents. The
goal is code a reviewer can check in one pass: types say what a value is, state
is explicit, and the checks catch the rest. Language target is Python 3.12
([ADR-001](../../../docs/adr/ADR-001-python-3-12-uv-core.md)).

## Types

- Write code so `pyright` strict passes with zero errors. Do not use `Any`.
  Do not use `cast` or `# type: ignore` unless a one-line reason follows it on
  the same line. Why: each one hides a real error from every later reader.
  Enforced by pyright (`reportUnnecessaryTypeIgnoreComment` fails a stale one).
- Use `JsonValue` for decoded JSON, not `dict[str, Any]`.
- Use `Literal` or an `Enum` for a state with a fixed set of values. Never let
  `None` mean `False`, "closed" or "unknown". Give each meaning its own value.
  Why: the predecessor lost ambiguous and missing states in normalisation.
- Use `typing.Protocol` for an interface that crosses modules (SPEC-009
  `BackendProtocol` is the model). The caller then depends on a shape, not on a
  concrete class in a package above or beside it.
- Mark overrides with `@override`. Enforced by pyright (`reportImplicitOverride`).

## Models and data

- **Boundaries use Pydantic v2** ([ADR-002](../../../docs/adr/ADR-002-pydantic-v2-contracts.md)):
  CLI input, files read from disk, config, envelopes. Use `extra="forbid"` and
  `frozen=True`. Why: unknown keys are errors, not silent drift.
- **Inside the code use `@dataclass(frozen=True, slots=True)`.** It is cheap and
  immutable. Validation already happened at the boundary.
- No module-level mutable state (no global dict or list that functions fill).
  Registries are the one exception that a SPEC names, and they are reset by tests.

## Pure core, IO shell

- Put decisions in pure functions: arguments in, value out. Put reading files,
  clocks, randomness and the network in a thin outer layer.
- Pass `now`, seeds and paths as parameters. Never call `datetime.now()` or read
  an environment variable deep inside logic. Why: tests then need no patching and
  runs repeat exactly. `datetime.now()` without a timezone is caught by ruff `DTZ`.
- Randomness: take a `random.Random` or numpy `default_rng` as a parameter.
  Enforced by ruff `banned-api` (global `random.*` functions are banned).

## Errors

- Raise `SubledgerError` with an `ErrorCode` from SPEC-002 section 1.3. Add a code
  only through the spec. One exception hierarchy, rooted in `SubledgerError`
  (and `OpFailure` where a handler returns errors with data).
- Never write a bare `except:` or `except Exception:` that swallows the error.
  Catch the narrow type, then either handle it fully or re-raise with context
  (`raise ... from err`). Enforced by ruff (`BLE`, `E722`). The one wide catch is
  `run_operation`, which turns any other exception into `E_INTERNAL` (REQ-002-09).
- Error messages hold no row text, amounts or identifiers (AGENTS section 8).

## Money

- Money is `Money(amount_minor: int, currency)` ([ADR-004](../../../docs/adr/ADR-004-money-as-integer-minor-units.md),
  AGENTS section 9). Parse with `parse_amount` (SPEC-002 section 1.6). Never use a float,
  never `Decimal.from_float`. Enforced by the money lint test (REQ-002-21) and ruff `banned-api`.
- Make sign meaning an explicit field, not a convention in a comment. The
  predecessor shipped two sign bugs (see
  [lessons](../subledger-course-correct/references/lessons.md)). If a column can be
  "debit positive" or "outflow negative", name the field after what it holds
  (`amount_minor` plus `direction: Literal["debit", "credit"]`) and test both signs.

## Small habits that prevent real bugs

- Public modules define `__all__`. Why: it is the list of names other slices may use.
- Regex patterns are raw strings: `re.compile(r"\b[a-z0-9]+\b")`. A scripted
  patch once turned `\b` into a backspace character (lessons, item 9).
- `from __future__` imports are not needed on 3.12. Use `X | None`, `list[str]`.
- Use `pathlib.Path`, not `os.path` (ruff `PTH`). Store paths relative to the
  project root in anything written to disk (SPEC-001).
- Do not leave `print` in library code (ruff `T20`). CLI output goes through the
  envelope.

## Editing files safely

- Use the Edit tool, not `sed` or a heredoc patch. Edit refuses an edit whose
  `old_string` does not match exactly once. Why: scripted patches silently
  matched twice or zero times and corrupted files.
- If you must script a change, count the matches first (`grep -c`) and assert the
  count is what you expect before you write.
- Run `uv run ruff format` after a large edit, then the checks in AGENTS section 11.

## Escape hatches need a reason

`Any`, `cast`, `type: ignore`, `noqa` and `# pragma: no cover` each need a
one-line reason on the same line. A reviewer rejects one without it. If the same
hatch appears three times, the design is wrong: fix the type, do not copy the
comment. Enforced by ruff `RUF100` (unused `noqa`) and pyright (unused ignore).
