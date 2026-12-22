# ADR-008 One MCP server with profiles

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 8)
- Serves: OUT-03, OUT-05
- Related: ADR-002, ADR-006, RISK-04, RISK-05

## Context

Coding agents and assistants are first-class users. Two jobs differ in power:
using a trained model (low power) and developing one (higher power: it can plan
runs and spend a budget). The MCP host is a cloud assistant whose transcript is a
remote log, and document text is untrusted. Tools exposed to a model are an
attack surface and a privacy surface.

## Options considered

| Option | For | Against |
|---|---|---|
| A. One server, started with a profile (`use` or `research`) that selects the tool set | One package to install and document. Capabilities per profile are explicit and testable. The agent cannot raise its own profile | Profile choice is a config the user must get right |
| B. Two servers | Hard separation | Two things to ship, configure and version. Shared code duplicated |
| C. One server with all tools and per-call permissions | Flexible | Easy to over-grant. Permission logic would live in the surface, against the "no logic in surfaces" rule |
| D. No MCP, CLI only | Less to build | Many assistants speak MCP, not a shell. OUT-05 needs both |

## Decision

Ship **one MCP server** (official MCP Python SDK, stdio transport first) with
**profiles** chosen at launch:

- `use`: `predict`, `submit_correction`.
- `research`: `task_plan`, `task_run`, `eval_report`, `job_*`.

In every profile the server **never exposes** holdout labels, per-row holdout
output, promotion, approval or budget increases. Resources are JSON Schemas and
run reports. Document text is returned in a delimited data field marked
untrusted. Tool descriptions are static and never built from data. The tool list
is generated from core API functions (ADR-002), so no tool has logic of its own.

For `local_only` tasks, results returned to the host are references and redacted
summaries by default. See `docs/architecture/security-privacy.md`, section 6.

## Consequences

- The profile is fixed for the life of the server process. A host that needs both
  starts two processes with different profiles.
- Parity tests check that each tool returns the same data as the core function and
  the CLI command.
- A conformance test enumerates the tool list per profile and fails if a
  forbidden capability appears.
- stdio first means one local process per host. A networked transport needs its
  own ADR with authentication.
- The M1 milestone builds the server. M0 builds the CLI and the core API it
  wraps (see the roadmap).

## Amendment (2026-12-22)

[ADR-020](ADR-020-mcp-server-in-m0.md) moves the server from M1 to M0. The M0 tools cover the M0 operations; the tools named in the
decision above that need M1 operations stay in M1. The profiles and the never-exposed list do not change.
