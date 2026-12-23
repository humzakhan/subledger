# M1 Consolidated plan

- Milestone: M1
- Status: ready
- Source: [INPUT.md](INPUT.md), [ADR-021](../../docs/adr/ADR-021-consolidated-m1.md) to [ADR-024](../../docs/adr/ADR-024-t2-isolation-windows-macos.md)
- Branch: built into `int/M1-A`; the owner merges to `main`

## Outcome

The owner drops in categorised transactions. An outside coding agent picks a recipe, plans, trains on the
local GPU and scores on the sealed holdout through the CLI or MCP. The owner promotes at a terminal and
batch-predicts.

## Scope

A requirement is in this M1 only when its tag names an `S-M1-nn` slice (142 requirements). Other `[M1]`
requirements (ledger, paid backends, teachers, other shapes, `spec_check` SC-02 to SC-09) are not built now.
Out: cloud backends, desktop, packaging.

REQ-002-26 (atomic write survives an interrupt) is built in S-M1-01 and REQ-003-21 (all task file issues in one
call) in S-M1-06. Both functions exist from M0; their triggers occur in this M1.

## Slices

| Slice | Title | Min | Depends | Sensitive | Specs | REQs |
|---|---|---|---|---|---|---|
| [S-M1-01](slices/S-M1-01-contracts.md) | Contracts: extras, lock, registration, protected tables, check runner | 60 | none | yes | SPEC-001, SPEC-002, SPEC-007, SPEC-009, SPEC-010 | 14 |
| [S-M1-02](slices/S-M1-02-job-runner.md) | Job runner | 55 | S-M1-01, S-M1-11 | yes | SPEC-008 | 19 |
| [S-M1-03](slices/S-M1-03-registry-hardware.md) | Model registry, hardware profile and model fetch | 45 | S-M1-01 | no | SPEC-010 | 15 |
| [S-M1-04](slices/S-M1-04-data-checks.md) | Data profile, later import, corrections and checks | 55 | S-M1-01 | yes | SPEC-005, SPEC-006 | 25 |
| [S-M1-05](slices/S-M1-05-promotion.md) | Console promotion, receipt, champion and serving-rung evaluation | 60 | S-M1-01 | yes | SPEC-007 | 13 |
| [S-M1-06](slices/S-M1-06-recipes.md) | Four Classify recipes, generators and preset list | 60 | S-M1-01, S-M1-03, S-M1-04 | no | SPEC-003, SPEC-004, SPEC-005, SPEC-014 | 11 |
| [S-M1-07](slices/S-M1-07-cuda.md) | CUDA backend: embedding head and LoRA | 60 | S-M1-03, S-M1-11 | yes | SPEC-009 | 5 |
| [S-M1-08](slices/S-M1-08-mlx.md) | MLX backend: LoRA with mlx-lm, embeddings on MPS | 45 | S-M1-03, S-M1-07, S-M1-11 | yes | SPEC-009 | 3 |
| [S-M1-09](slices/S-M1-09-planner-surfaces.md) | Planner, intake, run-start rungs, CLI and MCP tables | 60 | S-M1-02, S-M1-03, S-M1-04, S-M1-05, S-M1-06 | yes | SPEC-011, SPEC-013 | 18 |
| [S-M1-10](slices/S-M1-10-isolation.md) | T2 isolation: guard, setup and proof tests | 50 | S-M1-01, S-M1-05, S-M1-09 | yes | SPEC-001 | 7 |
| [S-M1-11](slices/S-M1-11-backend-conformance.md) | Fake backend and conformance suite | 45 | S-M1-01 | yes | SPEC-009 | 11 |
| [S-M1-12](slices/S-M1-12-e2e-smoke.md) | End-to-end flow and GPU smoke runs | 45 | S-M1-01, S-M1-02, S-M1-03, S-M1-04, S-M1-05, S-M1-06, S-M1-07, S-M1-08, S-M1-09, S-M1-11 | no | SPEC-013 | 1 |

Two contract fields were added after the S-M1-01 builder started from ad28588: `ModelEntry.file_sha256`
(REQ-010-17) and the `Lineage` environment fields (REQ-007-46). A S-M1-01 follow-up adds them if missing.
The path confinement of REQ-001-37 also moved to S-M1-01 and goes in the same follow-up.

## Waves

Up to four builders run at once. Twelve launches. IDs do not give the build order; "Depends" does.

```
W0  S-M1-01
W1  S-M1-11  ||  S-M1-03  ||  S-M1-04  ||  S-M1-05
W2  S-M1-02  ||  S-M1-06  ||  S-M1-07
W3  S-M1-08  ||  S-M1-09
W4  S-M1-10  ||  S-M1-12
```

## Owned paths

Paths are disjoint inside a wave. A later slice may own a file that an earlier, merged slice wrote. A slice
that needs a file it does not own stops and reports.

Shared expectation files. A slice that owns a feature module (`src/subledger/api/features/<name>.py`)
registers that module's operations itself. It may add the expected entries those operations create to
`tests/cli/test_command_registry.py`, `tests/cli/test_holdout_isolation.py` and
`tests/surfaces/test_mcp_manifest.py`. It may also add its operations' output types to `src/subledger/api/schemas.py`, their entries to
`src/subledger/surfaces/mcp_manifest.py` and their expected entries to `tests/surfaces/test_mcp_server.py`.
When it adds an output type to `schema`, it may update the known and unknown type names in `tests/cli/test_meta.py`.
It edits only these entries, never the test logic. The coordinator
resolves merge conflicts in these files. S-M1-09 keeps the test logic.

| Slice | Paths |
|---|---|
| S-M1-01 | `pyproject.toml`, `uv.lock`, `.gitattributes`, `tools/check.py`, `tools/licence_scan.py`, `tools/licence_allowlist.txt`, `tools/banned_deps.txt`, `src/subledger/core/**`, `src/subledger/storage/**`, `src/subledger/api/features/**`, `src/subledger/api/catalog.py`, `src/subledger/api/registry.py`, `src/subledger/api/meta.py`, `src/subledger/api/predict.py`, `src/subledger/api/schemas.py` (import-cycle break only), `tests/backends/test_registry.py`, `README.md` (NVIDIA note only), `src/subledger/surfaces/mcp_manifest.py`, `src/subledger/backends/registry.py`, `src/subledger/backends/base.py`, `src/subledger/scoring/models.py`, `src/subledger/registry/models.py`, `src/subledger/checks/__init__.py`, `src/subledger/registry/__init__.py`, `src/subledger/hardware/__init__.py`, `src/subledger/planner/__init__.py`, `src/subledger/presets/__init__.py`, `tests/conftest.py`, `tests/repo/**`, `tests/core/**`, `tests/storage/**` |
| S-M1-02 | `src/subledger/jobs/**`, `src/subledger/api/features/jobs.py`, `tests/jobs/**` |
| S-M1-03 | `src/subledger/registry/**`, `src/subledger/hardware/**`, `src/subledger/api/features/hardware.py`, `tests/registry/**`, `tests/hardware/**` |
| S-M1-04 | `src/subledger/data/**`, `src/subledger/checks/**`, `src/subledger/api/data.py`, `src/subledger/api/features/data.py`, `tests/data/**`, `tests/checks/**` |
| S-M1-05 | `src/subledger/scoring/**`, `src/subledger/api/evaluation.py`, `src/subledger/api/model.py`, `src/subledger/api/predict.py`, `src/subledger/api/features/promotion.py`, `tests/scoring/**` |
| S-M1-06 | `presets/**`, `src/subledger/presets/**`, `src/subledger/shapes/**`, `src/subledger/taskspec/**`, `src/subledger/api/features/presets.py`, `tools/synth_classify/**`, `tests/presets/**`, `tests/shapes/**`, `tests/taskspec/**` |
| S-M1-07 | `src/subledger/backends/local_cuda/**`, `src/subledger/backends/torch_common/**`, `tests/backends/test_local_cuda.py`, `tests/backends/test_torch_common.py` |
| S-M1-08 | `src/subledger/backends/local_mlx/**`, `tests/backends/test_local_mlx.py` |
| S-M1-09 | `src/subledger/planner/**`, `src/subledger/api/run.py`, `src/subledger/api/features/planning.py`, `src/subledger/cli/**`, `src/subledger/surfaces/**`, `tests/planner/**`, `tests/cli/**`, `tests/surfaces/**`, `src/subledger/api/models.py`, `src/subledger/api/schemas.py`, `src/subledger/api/evaluation.py`, `src/subledger/api/features/jobs.py`, `pyproject.toml` |
| S-M1-10 | `tools/isolation/**`, `tests/isolation/**` |
| S-M1-11 | `src/subledger/backends/base.py`, `src/subledger/backends/conformance.py`, `src/subledger/backends/proc.py`, `src/subledger/backends/local_cpu/**`, `src/subledger/testing/fake_backend.py`, `tests/backends/**` |
| S-M1-12 | `tests/e2e/**`, `tools/agent_session/**` |

`docs/`, `plans/`, `AGENTS.md` and `.claude/` stay with the coordinator.

## Build and review protocol

- One branch per slice from `int/M1-A`, one PR into `int/M1-A`, Conventional Commits, no AI attribution.
- Claude Fable reviews, one review at a time. A sensitive slice does not merge with an open finding.
- A failed slice gets one fix round. After that the coordinator cuts scope by the cut order or stops.
- Merge the slices of a wave one at a time; rebase each next one and run the check run again.

## Gate

1. WSL Ubuntu, fresh ext4 clone: `uv sync --frozen --all-extras && uv run --no-sync python -m tools.check`.
2. Native Windows run of the same check, and `pytest -m gpu` on the RTX 3080 Ti.
3. Mac mini: the four-recipe smoke flow with `local-mlx`.
4. T2 proof tests on WSL and macOS after the owner runs the setup. Not run means not claimed: report T1.

## Definition of done

Gate parts 1 to 3 pass, the protections of ADR-021 decision 8 hold, and every in-scope REQ has a passing test
or is listed as cut with its reason. Results on synthetic data are smoke, not evidence.

## Risks watched

RISK-02 (holdout leakage), RISK-03 (not applicable without paid backends), RISK-04 (real data), RISK-06 (scope:
one night), RISK-08 (platforms).

## Open gaps

The specs already carry the recommended answer for each. The owner can overrule.

| # | Gap in INPUT.md | Recommended answer (in the specs) |
|---|---|---|
| 1 | The planner "stops at the cheapest rung that passes the gate", but it must never read holdout results | It stops on dev metrics that meet the gate; the chosen candidate is scored on the holdout once (REQ-011-15) |
| 2 | T2 on Windows: `wsl -u root` and Windows drive mounts bypass it, and a Windows-side agent cannot be confined | Claim T2 only for an agent inside WSL as the agent user, interop and automount off; otherwise report T1 (ADR-024) |
| 3 | "Custom recipes on the six shapes", but only Classify is implemented | Custom recipes are Classify only in this M1 |
| 4 | Pinned encoder fine-tune and reranker have no backend in scope | The planner reports them `not_available` (REQ-011-16) |
| 5 | Data profile before the carve can leak holdout label counts by subtraction | Aggregate-only pre-carve profile with a balance band (REQ-006-27) |
| 6 | Weights must be downloaded, but `local_only` training must not use the network | Explicit `model fetch`, pinned and hashed; training runs offline (REQ-010-14, REQ-009-35) |
| 7 | How the owner "approves task.yaml" | Running `data carve` at a terminal is the approval (REQ-013-43) |
| 8 | Planner plateau defaults (Q-011-1) are not set | Placeholder `window = 2`, `min_gain = 0.01` (saturation: climb) and `plateau_rungs = 2` (plateau: stop); change after the first real runs |
