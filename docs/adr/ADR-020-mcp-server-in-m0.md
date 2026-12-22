# ADR-020 MCP server in M0

- Status: accepted
- Date: 2026-12-22
- Deciders: project owner
- Serves: OUT-03, OUT-05
- Related: ADR-008, ADR-016, ADR-017, SPEC-013, RISK-04, RISK-05, S-M0-15
- Amends: ADR-016 decision 4 (decision D9 of `plans/planning-brief.md`); the milestone statement in ADR-008 "Consequences"

## Context

The planning brief (section 2) wants agents to be first class from M0, with the CLI and an MCP
server. Decision D9 (ADR-016, decision 4) moved the MCP server to M1 because the M0 tool manifest
had no consumer. M0 therefore shipped the CLI only.

On 2026-12-22 the owner decided: "Bring in the MCP server and make sure everything is a tool
call. We're building MCP as part of this."

Some operations stay away from agents because of the hard constraints (AGENTS.md section 3) and
the holdout rules (section 7). An MCP host is a cloud assistant whose transcript is a remote log
(ADR-008), so the privacy rules apply to every tool result.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Keep the MCP server in M1 (ADR-016) | Less M0 work. One surface to verify | The owner decided otherwise. MCP hosts without a shell cannot use M0 |
| B. M0 ships an MCP server with a tool for every M0 operation that an agent may call | One registry drives both surfaces. Agents without a shell can run the M0 flow. Parity can be tested now | One more slice and one optional dependency. A second surface to check for leaks |
| C. M0 ships only the `use` profile (`predict`) | Smallest addition | An agent cannot carve, run or evaluate through MCP, so not everything is a tool call |

## Decision

Take option B.

1. **M0 ships an MCP server alongside the CLI**, over stdio, with the official MCP Python SDK.
   It is started with `subledger mcp serve --profile use|research` (SPEC-013 section 1.9).
2. **Every M0 operation in `OPERATIONS` is one MCP tool**, except an operation that a hard
   constraint keeps away from agents: holdout rows or labels, approval issue, model promotion,
   and budget or ledger changes. In M0 the only excluded operation is `model.promote`. The
   `project_init` tool exists, but it takes no budget, evaluation quota or `min_cell_size`
   input, because those are protected controls.
3. **`use` holds `predict`. `research` holds the other tools.** ADR-008 stays in force: one
   server, a profile fixed at launch, and the list of things the server never exposes.
4. **The server is an agent session.** A real `data carve` stays a human step and is refused
   through MCP (REQ-006-25).
5. **Scope.** The MCP tools that need M1 operations (`submit_correction`, `task_plan`,
   `eval_report`, `job_*`) stay in M1, with their operations. No HTTP or other network
   transport is added.

## Consequences

- The tool list follows the M0 `OPERATIONS` and `COMMANDS` registry. A test compares them, so
  each new operation gets a tool unless it is on the excluded list (REQ-013-25).
- M0 gains slice S-M0-15 and the requirements REQ-013-25 to REQ-013-32, REQ-013-37 and REQ-013-38. The `mcp` extra
  is declared in M0 (SPEC-001 section 1.2). The core and the CLI still install and run without it.
- The M0 gate does not change. Gate part 3 still drives the CLI (REQ-004-23).
- MCP tool results can end up in a cloud model's transcript (RISK-04). The server uses the same
  `local_only` projection as the CLI, and tests plant sentinels.
- The refusal of a real carve rests on the declared `--provenance`. An agent that declares a
  real file as `synthetic` is not stopped by this check, through MCP or through the CLI. This is
  the T0 and T1 convention of ADR-017, and is not changed here.
- OUT-05 still closes at M1. M0 now shows the MCP surface for the M0 operations only.
