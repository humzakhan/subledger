# ADR-023 Promotion on the Windows console

- Status: accepted
- Date: 2026-12-23
- Deciders: project owner
- Serves: OUT-05
- Related: ADR-017, ADR-021, ADR-024, SPEC-007
- Amends: ADR-017 (the approval step, for Windows only)

## Context

ADR-017 makes promotion one human step: `model promote` opens `/dev/tty` itself and
reads a typed confirmation in the same process, with no token. Windows has no
`/dev/tty`. Promotion must work on the owner's Windows console with the same
guarantees.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Read stdin on Windows | Simple | A pipe or an agent could confirm. Rejected |
| B. Open `CONIN$` and `CONOUT$` directly | The console device, like `/dev/tty`; stdin is not read | Same pseudo-terminal limit as `/dev/tty` |
| C. A GUI dialog | Hard for a script to drive | A new dependency and a second approval path |

## Decision

Take option B. On Windows, `promote` opens `CONIN$` and `CONOUT$` and behaves as
ADR-017 says for `/dev/tty`: the typed text `promote <run_id>`, one process, no token,
never stdin, `E_APPROVAL_REQUIRED` when either device cannot be opened, and no MCP
tool. An agent process (`SUBLEDGER_AGENT=1`) is refused even with a console.

## Consequences

- The limit is the one ADR-017 already accepts below T2: a program with the owner's
  rights can allocate a pseudo console or inject console input. ADR-024 closes it for
  a confined agent.
- A process with no console cannot promote.
