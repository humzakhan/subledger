# ADR-013 CLI framework

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D5). Recommended by the planning run, accepted 2026-12-21.
- Serves: OUT-05
- Related: ADR-001, ADR-002, SPEC-002, SPEC-013, ADR-016

## Context

The CLI is the first surface and the main one for coding agents. Requirements
that the framework must meet:

1. `subledger <noun> <verb>` command tree, `--json` on everything.
2. **Stdout carries only the result envelope.** Logs go to stderr. This must hold
   for usage errors too: with `--json`, a bad flag still yields an envelope with
   exit code 2.
3. Exit codes 0, 2, 3, 4, 5, 6, 7, 8 as defined in the brief, mapped from typed
   errors in one place.
4. Self-description: `subledger commands --json` must list every command, flag
   and type. The framework must expose its command tree for inspection.
5. No logic in the surface. Commands take typed arguments, build a Pydantic
   request, call the core and render the envelope.
6. Works under pyright strict. Shell completion is useful. Output must not depend
   on a terminal (no colour or progress control codes in `--json` mode).

## Options considered

| Option | For | Against |
|---|---|---|
| A. **Typer** (built on click) | Commands are plain typed functions, so a signature maps cleanly to a request model. Little boilerplate. Click underneath gives the command tree for `commands --json`, and an escape hatch to raw click. Usage errors already exit with code 2 (click's rule). Custom command classes can wrap error handling. Widely known, so agents write it well | Rich-formatted errors and pretty tracebacks are on by default and must be switched off. Typing of some advanced features is looser. One more layer over click. Behaviour of corner cases follows click |
| B. **click** directly | Explicit and stable. Full control of errors, groups and context. Command tree is first-class. No extra layer | More boilerplate. Parameter types are decorator-driven and less visible to pyright. The mapping to Pydantic models is manual for every command |
| C. **argparse** (stdlib) | No dependency. Stable | Verbose for a large command tree. Weak nested-command ergonomics. No built-in introspection for `commands --json`. Self-made completion |
| D. **Cyclopts** or similar newer libraries | Modern, typed, Pydantic-friendly | Smaller user base and fewer agent-known idioms. Younger project, risk for a stable contract |
| E. Generate the CLI from the Pydantic request models | Strongest "no drift" story | Own framework to maintain. Flag naming and help quality need work. A lot of design before proof (RISK-06) |

## Decision

Use **Typer**, with these rules:

1. Every command is a thin function: parse, build the Pydantic request, call one
   core function, render the envelope. No branching on business rules.
2. One custom Typer/click group class wraps `main` so that any exception,
   including click usage errors, is converted to the envelope and the exit code
   table. Under `--json` nothing else reaches stdout.
3. Turn off Rich markup, pretty exceptions and colour whenever `--json` is set or
   stdout is not a terminal.
4. `subledger commands --json` is generated from the click command tree
   (`typer.main.get_command`) joined with the Pydantic schemas. A test fails if a
   command lacks `--json` support, a help string or a typed request model.
5. The framework is hidden behind `subledger.cli` only. No other module imports
   Typer or click.
6. Exit 1 is an internal error (an uncaught exception), and error codes are
   UPPER_SNAKE with an `E_` prefix (SPEC-002). The group class maps both.

Why Typer over click: with every command a typed function, the signature to
request-model mapping is shorter and checkable, which fits ADR-002. Because
Typer compiles to click, dropping to click costs one module if Typer proves
wrong, and the CLI slice in M0 exposes any trouble early.

## Consequences

- A spike in the M0 CLI slice proves rules 2, 3 and 4 with tests before more commands are
  added: a usage error with `--json` produces a valid envelope and exit code 2, and
  no escape sequences appear on stdout.
- Pin Typer and click versions. A change in help or error formatting must not
  break the envelope.
- If the spike fails any of the three rules, switch to option B (click) and
  supersede this ADR. The command functions do not change, because they are thin.
- Shell completion comes from the framework, and is generated at install time.

## Open questions

- Whether the dependency is `typer` or `typer-slim` (no Rich), to avoid Rich in the
  core. Owner: M0 CLI slice author, due M0.
