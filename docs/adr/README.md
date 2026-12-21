# Architecture decision records

An ADR records one decision: its context, the options considered, the decision and
its consequences. ADRs are append-only. To change a decision, write a new ADR that
supersedes the old one. A superseded ADR must not be cited by live docs
(`spec_check` enforces this).

Template: [../templates/adr.md](../templates/adr.md). Process rule:
[ADR-012](ADR-012-docs-as-spec-with-stable-ids.md).

| ID | Decision | Status |
|---|---|---|
| [ADR-001](ADR-001-python-3-12-uv-core.md) | Python 3.12 and uv core | accepted |
| [ADR-002](ADR-002-pydantic-v2-contracts.md) | Pydantic v2 contracts, JSON Schema generated | accepted |
| [ADR-003](ADR-003-project-dir-storage.md) | Project-dir storage: Parquet, SQLite index, content hashes | accepted |
| [ADR-004](ADR-004-money-as-integer-minor-units.md) | Money as integer minor units | accepted |
| [ADR-005](ADR-005-six-shapes-custom-plugin.md) | Six shapes plus a custom-shape plugin | accepted |
| [ADR-006](ADR-006-code-decides.md) | Code decides: checks, locked scorer, human promotion | accepted |
| [ADR-007](ADR-007-backends-entry-points-jobspec.md) | Backends as entry-point packages with one JobSpec | accepted |
| [ADR-008](ADR-008-mcp-server-profiles.md) | One MCP server with profiles | accepted |
| [ADR-009](ADR-009-desktop-tauri-sidecar.md) | Desktop: Tauri 2, TypeScript UI, Python sidecar | accepted |
| [ADR-010](ADR-010-9b-parameter-cap-qwen35.md) | 9B total-parameter cap; Qwen3.5 default generative family | accepted |
| [ADR-011](ADR-011-apache-2-no-agpl.md) | Apache-2.0, no AGPL dependencies | accepted |
| [ADR-012](ADR-012-docs-as-spec-with-stable-ids.md) | Docs-as-spec with stable IDs and spec_check | accepted |
| [ADR-013](ADR-013-cli-framework.md) | CLI framework (recommend Typer) | proposed |
| [ADR-014](ADR-014-local-api-protocol.md) | Local API protocol (recommend HTTP plus SSE) | proposed |
| [ADR-015](ADR-015-job-runner-model.md) | Job runner model (recommend subprocess per job) | proposed |

ADRs 013 to 015 were left open by the planning brief. Each compares the options and
recommends one. The project owner confirms or changes the choice, and the status
then becomes `accepted`.
