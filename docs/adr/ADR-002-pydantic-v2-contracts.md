# ADR-002 Pydantic v2 contracts, JSON Schema generated

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, sections 2 and 7)
- Serves: OUT-02, OUT-05
- Related: ADR-001, ADR-004, ADR-008, ADR-013, ADR-014

## Context

Three surfaces (CLI, MCP, local API) and a TypeScript desktop UI must see the
same contracts. Coding agents need machine-readable contracts to call the tool
correctly without a manual. A contract defined in several places will drift.
The core API is "Pydantic models in, Pydantic models out" with no logic in the
surfaces.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Pydantic v2 models as the source; generate JSON Schema, OpenAPI, MCP tool schemas and TypeScript types | One definition. Validation at the boundary. Works with pyright strict. Large ecosystem. JSON Schema output is built in | Pydantic version coupling. Schema output has quirks that need snapshot tests |
| B. Dataclasses plus a separate JSON Schema | Light | Two sources of truth. Hand-maintained schema drifts |
| C. msgspec | Fast, small | Smaller ecosystem for schema generation and MCP and web tooling |
| D. Protobuf or other IDL | Strong cross-language | Heavy. Awkward for a Python-first, JSON-first tool. Poor fit with MCP and CLI JSON |
| E. Hand-written JSON Schema | Language neutral | Drift, double work |

## Decision

Define every core API request, response, event, task spec and config as a
**Pydantic v2** model. **JSON Schema is generated** from the models. The CLI
(`subledger schema <type>`), the MCP tool and resource schemas, the local API's
OpenAPI document and the desktop UI's TypeScript types all derive from them.

Defaults for contract models:

- `extra="forbid"`: unknown fields are an error.
- Strict mode on for money and IDs: no silent coercion (ADR-004).
- Models are immutable where they represent recorded facts (events, ledger
  entries).
- Every public model has a stable name and a contract version.

## Consequences

- Schema snapshot tests in CI fail on any unversioned contract change. This is
  what makes the contracts "stable" for OUT-05.
- Surfaces cannot add capabilities, because they have no models of their own.
- The TypeScript types are generated, never hand-written.
- Upgrading Pydantic is a deliberate change, with snapshots reviewed.
- Task specs are YAML on disk but validated through the same models, so a spec
  error is a normal validation error (exit code 2).
