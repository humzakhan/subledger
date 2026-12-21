# Roadmap

Status: planning, written 2026-12-21. Source: `plans/planning-brief.md`, section 11.

Only M0 is planned to slice level. M1 to M7 stay at outcome level and are planned
when they start. Each milestone names an outcome, exit criteria, the OUT IDs it
proves or advances, and its dependencies. Exit criteria use no invented benchmark
numbers. Thresholds are set in the task specs and SPECs before the work starts, and
recorded then.

Principle: **prove one task end to end before adding a platform** ([RISK-06](../docs/risks.md)).

## Overview

```
M0 foundation --> M1 two presets --> M2 local runtime --> M3 four more presets
   (CPU, CLI)     (CPU + MLX,         (adapters,           + Match, pipelines,
                   real holdout)       swap latency)        first cloud backend*)
                        |                   |                      |
                        +-------------------+----------+-----------+
                                                       v
                                           M4 desktop v1 (Mac)
                                                       |
                         M5 Windows / NVIDIA / CPU-only (needs M1, M2)
                                                       |
                         M6 custom tasks, engineer agent (needs M3, M4)
                                                       |
                         M7 open-source release, model packs (needs M3-M6)

* provisional, see Open questions
```

## Outcome by milestone

| OUT | Short form | Advanced at | Proven at |
|---|---|---|---|
| OUT-01 | Small local model meets the gate on a real holdout | M0 (smoke test) | M1 |
| OUT-02 | New task needs no new core code | M0, M1 | M3 |
| OUT-03 | Local first | M0 | M0 (re-checked M4, M7) |
| OUT-04 | Reproducible lineage | M0 | M0 |
| OUT-05 | Agent native | M0 (CLI) | M1 (MCP) |
| OUT-06 | Controlled spend | M0 | M0 (real billing at the first cloud backend) |
| OUT-07 | Non-technical user trains a preset | M1 (CLI), M2 | M4 |
| OUT-08 | New backend is a package | M0 (`local-cpu`), M1 (`local-mlx`) | M3 |

---

## M0 Foundation

**Outcome.** Foundation contracts and code: storage, core API, task spec, checks,
data and splits, scorer, jobs and budget, backend interface with `local-cpu`, and
the CLI.

**Exit criteria.**

1. An example Classify task runs spec, then data, then train, then score, then
   report, on CPU, from a clean checkout, with one documented command sequence
   (S-M0-11).
2. All M0 SPECs (SPEC-001 to SPEC-010 as they apply to M0, SPEC-013 for the CLI) are
   `accepted`, and every REQ they list for M0 has a passing test named
   `test_req_<spec>_<req>_<what>`.
3. `tools/spec_check` runs in CI and passes (S-M0-01).
4. The privacy refusal (exit code 8), budget refusal (exit code 5) and approval
   requirement (exit code 6) are demonstrated by tests, including a `local_only` task
   refused by a cloud backend double with no network call.
5. The conformance suite passes for `local-cpu` and for the fake server.
6. A reproduction test rebuilds the example's dataset by hash and re-scores within the
   recipe's tolerance.
7. The synthetic result is labelled `smoke test` in the report.
8. Holdout labels are in the protected store. No core function returns them.

**Advances / proves.** OUT-03, OUT-04, OUT-06 proven. OUT-05 (CLI part), OUT-08
(`local-cpu` as first conformant backend) and OUT-02 (first evidence) advanced.
OUT-01 gets smoke-test evidence only.

**Depends on.** Nothing. This is the start.

**Slices.** Defined in [M0-foundation/](M0-foundation/). Only M0 links to slices.

| Slice | Title |
|---|---|
| S-M0-01 | Repo skeleton, tooling, CI, spec_check |
| S-M0-02 | Core API envelope, errors, exit codes |
| S-M0-03 | Task spec loader and validator |
| S-M0-04 | Project storage and run store |
| S-M0-05 | Checks library core |
| S-M0-06 | Data import, dataset versions, splits, holdout lock |
| S-M0-07 | Scorer and report |
| S-M0-08 | Jobs, budget ledger, events |
| S-M0-09 | Backend interface, local-cpu backend, conformance suite |
| S-M0-10 | CLI surface and `commands` / `schema` / `doctor` |
| S-M0-11 | End-to-end Classify example on synthetic data (the M0 gate) |

Notes:

- **No MCP server slice exists in M0.** The brief calls agents first class from M0.
  M0 delivers the agent-usable CLI and the core API the MCP server wraps. The MCP
  server is built in M1 (see Open questions).
- The ADRs left open (ADR-013 CLI framework, ADR-015 job runner) must be decided
  before S-M0-10 and S-M0-08 start.

---

## M1 Two presets end to end

**Outcome.** Two presets run end to end through the CLI, each with a starter model
and a real-holdout gate:

1. Transaction categorisation (Classify) on CPU.
2. Statement to transactions (Extract) on MLX.

The MCP server (`use` and `research` profiles) is built.

**Exit criteria.**

1. Each preset trains from a clean install on its target hardware and meets its gate
   on a real holdout owned by the project owner. The report states the holdout's
   origin, size, thresholds and results. The holdout data stays private and is not in
   the repo.
2. The scorer checks every output field of the statement extraction, including signs
   and amounts, and a deterministic code parser handles the known layouts first.
3. Training inputs are built through the production input path (RISK-01). A parity
   test passes.
4. A starter model for each preset, trained on synthetic or public data, is
   registered and labelled as such.
5. The MCP server passes parity tests against the CLI for every tool in both
   profiles, and a test proves no profile exposes holdout, promotion or budget
   increases.
6. `local-mlx` passes the conformance suite.
7. A scripted agent session completes one preset through the CLI, then through MCP,
   with no manual parsing.
8. The two real-data results are compared with the teacher baseline named in each
   task spec.

**Proves.** OUT-01, OUT-05. Advances OUT-02, OUT-07, OUT-08.

**Depends on.** M0.

---

## M2 Local runtime

**Outcome.** Shared base models plus per-task adapters served locally, with swap
latency measured. Mac first.

**Exit criteria.**

1. A runtime serves one base model with at least two task adapters and swaps between
   them without reloading the base model.
2. Swap latency and memory are measured on named reference machines and recorded.
   Targets are set in SPEC-012 before measuring (RISK-10).
3. Adapter conversion (MLX adapter and GGUF LoRA) passes the parity check against the
   original artifact.
4. Every served prediction passes the task's checks. A failing output is routed to
   review (exit code 6).
5. The serving runtime choice per platform (MLX or llama.cpp) is recorded in an ADR.

**Advances.** OUT-01 (latency and memory limits in gates), OUT-05, OUT-07.

**Depends on.** M1.

---

## M3 Four more presets, Match shape, pipelines

**Outcome.** More presets (the brief lists five: bank reconciliation (Match),
invoice and receipt extraction (Extract), sales tax code GST, QST, HST and US
(Classify), duplicate payments (Detect), vendor cleanup (Match), and calls the
milestone "four more"; see Open questions). The Match shape with rerankers. Task
chaining (pipelines). The first cloud backend package.*

**Exit criteria.**

1. Each new preset meets its gate on a real holdout.
2. The Match recipe, with rerankers, is built, and rungs from rules to reranker
   are scored on the same holdout.
3. A pipeline chains at least two tasks. Privacy class and budget carry through the
   chain and the lowest-permission class applies.
4. For every preset, the count of files changed in core paths is zero (OUT-02). A
   review of the shape set is recorded (RISK-07).
5. The first cloud backend package is added with no core change and passes
   conformance. Its real bill is reconciled with the ledger and the estimate error is
   recorded (OUT-06, OUT-08).
6. The cloud-backend privacy refusal is demonstrated against a real `local_only`
   task.

**Proves.** OUT-02, OUT-08. Advances OUT-01, OUT-06.

**Depends on.** M1. M2 is recommended before M4 but is not required for M3.

\* The brief does not assign cloud backends (`together`, `tinker`, `runpod`) to a
milestone. M3 is the provisional place.

---

## M4 Subledger Desktop v1 (Mac)

**Outcome.** The desktop app on Mac: preset gallery, import, review, train, use.

**Exit criteria.**

1. A packaging spike is done first. Installer size and first-launch budgets are
   recorded in SPEC-014 (RISK-09).
2. The app runs the Tauri 2 shell and the Python sidecar over the localhost API with a
   per-session token. Security tests for token, Host and Origin pass (ADR-014).
3. A usability session with non-developer testers completes preset training without
   code and without an API key. The plan and thresholds were recorded before the
   sessions.
4. Promotion and budget approval happen in the app by the user. The app blocks
   promotion when the gate fails.
5. Training runtimes are downloaded on first use and checksummed. A checksum mismatch
   stops the run.
6. The app is signed and notarised.
7. The OUT-03 egress and canary tests pass for the app.

**Proves.** OUT-07. Re-checks OUT-03.

**Depends on.** M1 (presets), M2 (runtime), SPEC-013 and SPEC-014 accepted. ADR-009
and ADR-014 confirmed.

---

## M5 Windows, NVIDIA and CPU-only

**Outcome.** The product works on Windows, on NVIDIA GPUs and on CPU-only machines.

**Exit criteria.**

1. The hardware profile detects NVIDIA and CPU-only configurations. The planner offers
   only rungs the machine can run.
2. A local NVIDIA backend (Unsloth/PEFT) passes conformance.
3. The two M1 presets meet their gates on a Windows or Linux NVIDIA machine, and the
   categorisation preset on CPU only.
4. The job runner's process control (spawn, detach, cancel) works on Windows
   (ADR-015).
5. The desktop app runs on Windows.
6. Measured memory per quantisation is recorded in the registry for the new hardware.

**Advances.** OUT-07, OUT-08. Addresses RISK-08.

**Depends on.** M1, M2. The desktop part depends on M4.

---

## M6 Custom tasks with the engineer agent

**Outcome.** The engineer agent drafts task specs from plain English. The user brings
their own API key in the app.

**Exit criteria.**

1. For a set of tasks written in plain English (set before the trial), the engineer
   agent drafts a valid task spec. A human approves it.
2. The engineer agent runs experiments inside the budget and permissions sandbox. It
   cannot read the holdout, change the scorer, promote or raise a budget. Tests
   attempt each and fail.
3. The privacy-class exposure levels (L0, L1, L2) are enforced. A `local_only` task
   exposes no raw text to a cloud engineer agent.
4. The share of tasks needing a custom-shape plugin is measured (RISK-07).
5. Key storage is in the OS keychain, never in project files.
6. At least one custom task, not a preset, meets its gate on a real holdout with no
   core change. This also gives evidence for the Transform or Explain shapes.

**Advances.** OUT-02, OUT-01, OUT-07. Addresses RISK-02, RISK-05 at higher exposure.

**Depends on.** M3 (shapes proven), M4 (the app and BYO key).

---

## M7 Open-source release, model packs, community presets

**Outcome.** A public release. Model-pack import and export. Community presets.

**Exit criteria.**

1. A model pack exports and imports. Import verifies checksum, lineage and base-model
   licence, and the user re-scores the pack on their own holdout before adopting it.
2. A pack built from `local_only` data needs a human decision to export (OUT-03).
3. A contribution guide, `NOTICE` and a third-party licence report exist. The licence
   scan shows no AGPL dependency.
4. A call-site review of every outbound network call is complete (OUT-03).
5. A third-party exercise: a backend and a preset are built by someone who did not
   write core, from the public docs, with no core change (OUT-02, OUT-08).
6. All SPECs for shipped features are `built`, and `spec_check` passes.

**Advances.** OUT-02, OUT-03, OUT-04, OUT-08 (final checks).

**Depends on.** M3, M4, M5, M6.

---

## Open questions

| Question | Owner | Due |
|---|---|---|
| Where do the cloud backends (`together`, `tinker`, `runpod`) land? M3 is provisional. | Project owner | Before M1 exit |
| The brief says "four more presets" in M3 but lists five (reconciliation, invoice and receipt extraction, tax code, duplicate payments, vendor cleanup). Which set is in M3? | Project owner | Before M3 planning |
| The brief says agents are first class from M0, but no M0 slice builds the MCP server. Confirm the MCP server is built in M1. | Project owner | Before M0 planning is final |
| Should M7 depend on M6, or can the release happen without custom tasks? | Project owner | Before M5 planning |
