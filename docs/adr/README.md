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
| [ADR-005](ADR-005-six-shapes-custom-plugin.md) | Six shapes plus a custom-shape plugin (amended D8: defined by scoring contract, Classify first, set closes at M3) | accepted |
| [ADR-006](ADR-006-code-decides.md) | Code decides: checks, locked scorer, human promotion (refined by ADR-017) | accepted |
| [ADR-007](ADR-007-backends-entry-points-jobspec.md) | Backends as entry-point packages with one JobSpec | accepted |
| [ADR-008](ADR-008-mcp-server-profiles.md) | One MCP server with profiles | accepted |
| [ADR-009](ADR-009-desktop-tauri-sidecar.md) | Desktop: Tauri 2, TypeScript UI, Python sidecar | accepted |
| [ADR-010](ADR-010-9b-parameter-cap-qwen35.md) | 9B total-parameter cap; Qwen3.5 default generative family | accepted |
| [ADR-011](ADR-011-apache-2-no-agpl.md) | Apache-2.0, no AGPL dependencies | accepted |
| [ADR-012](ADR-012-docs-as-spec-with-stable-ids.md) | Docs-as-spec with stable IDs and spec_check | accepted |
| [ADR-013](ADR-013-cli-framework.md) | CLI framework: Typer | accepted |
| [ADR-014](ADR-014-local-api-protocol.md) | Local API protocol: HTTP plus SSE (applies from M4) | accepted |
| [ADR-015](ADR-015-job-runner-model.md) | Job runner model: in process in M0, subprocess per job from M1 (amended D5) | accepted |
| [ADR-016](ADR-016-proof-first-m0.md) | Proof-first M0 and MCP timing | accepted |
| [ADR-017](ADR-017-isolation-tiers.md) | Isolation tiers and the single approval design | accepted |
| [ADR-018](ADR-018-one-project-per-entity.md) | One project per entity | accepted |
| [ADR-019](ADR-019-metrics-gates-splits.md) | Metrics, gates and splits | accepted |
| [ADR-020](ADR-020-mcp-server-in-m0.md) | MCP server in M0, a tool for every operation an agent may call (amends ADR-016 decision 4) | accepted |
| [ADR-021](ADR-021-consolidated-m1.md) | Consolidated M1: recipes, intake, CUDA and MLX training on Windows and macOS | accepted |
| [ADR-022](ADR-022-cuda-wheel-licence-exception.md) | NVIDIA CUDA wheel licences for the optional `cuda` extra (amends ADR-011) | accepted |
| [ADR-023](ADR-023-windows-console-promotion.md) | Promotion on the Windows console | accepted |
| [ADR-024](ADR-024-t2-isolation-windows-macos.md) | T2 isolation on Windows (WSL) and macOS | accepted |
| [ADR-025](ADR-025-cuda-toolkit-undeclared-licence.md) | `cuda-toolkit` declares no licence | accepted |
| [ADR-026](ADR-026-composable-pipelines.md) | Typed blocks and static pipelines | proposed |
| [ADR-027](ADR-027-match-contract.md) | Match: cases, links and units | proposed |
| [ADR-028](ADR-028-chain-artifact.md) | A frozen chain is one artifact | proposed |
| [ADR-029](ADR-029-split-m3.md) | Build pipelines and Match before the rest of M3 (extends ADR-021) | proposed |
| [ADR-030](ADR-030-replay-and-out-of-sample-evidence.md) | Replay past months to choose between models | proposed |
| [ADR-031](ADR-031-payee-intervals-and-cannot-tell.md) | Wider intervals for repeat payees, and a "cannot tell" outcome (amends ADR-019) | proposed |

ADRs 013 to 015 were left open by the planning brief. Each compared the options and
recommended one. They were accepted on 2026-12-21 (`plans/planning-brief.md` section
14, D5), with ADR-014 applying from M4 and ADR-015 amended. ADR-016 to ADR-019 record
the decisions D1 to D15 taken after reviews R-01 and R-02. An accepted ADR may carry
an "Amendment" section that refines it. The amendment states what changed and why.
