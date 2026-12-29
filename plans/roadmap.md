# Roadmap

Status: planning. Written 2026-12-21 from `plans/planning-brief.md` section 11 and revised
the same day for the decisions D1 to D15 in section 14 (reviews R-01 and R-02, ADR-016 to
ADR-019).

Only M0 is planned to slice level. M1 to M7 stay at outcome level and are planned when they
start. Each milestone names an outcome, exit criteria, the OUT IDs it proves or advances and
its dependencies. Exit criteria use no invented benchmark numbers. Thresholds are set in the
task specs and SPECs before the work starts, and recorded then.

Principle: **prove one task end to end before adding a platform**
([RISK-06](../docs/risks.md), [ADR-016](../docs/adr/ADR-016-proof-first-m0.md)). M0 therefore
ends in one real number from the owner's own data, not in a synthetic smoke test.

## Overview

```
M0 minimal core        M1 two presets        M2 batch predict       M3 five more presets
 CLI, MCP,        -->   Extract, MLX,    -->  runtime, full    -->   Match, Detect,
 Classify, number       promotion, MCP,       `use` profile,        pipelines, first
 (4-part gate)          T2 isolation,         hot-swap is an        cloud backend,
                        design partners       experiment            shape set closes
                              |                                          |
                              +--------------------+---------------------+
                                                   v
                                     M4 desktop v1 (Mac), after the CLI-guided trial
                                                   |
                          M5 Windows / NVIDIA / CPU-only (needs M1, M2)
                                                   |
                          M6 custom tasks, engineer agent (needs M3, M4)
                                                   |
                          M7 open-source release, model packs (needs M3-M6)
```

## Outcome by milestone

| OUT | Short form | Advanced at | Proven at |
|---|---|---|---|
| OUT-01 | Small local model beats baselines on a real holdout | M0 (first real number) | M1 |
| OUT-02 | New task needs no new core code | M0, M1 | M3 |
| OUT-03 | Local first | M0 | M0 (re-checked M4, M7) |
| OUT-04 | Reproducible lineage | M0 | M0 |
| OUT-05 | Agent native | M0 (agent-driven CLI test, MCP server) | M1 (MCP) |
| OUT-06 | Controlled spend | M0 (arithmetic only) | M3 (first paid backend) |
| OUT-07 | Non-technical user trains a preset | M1 (CLI-guided trial) | M4 |
| OUT-08 | New backend is a package | M1 (second backend) | M3 |

---

## M0 Minimal core: one real number

**Outcome.** The smallest set of contracts and code that runs one Classify task from spec
to report, honestly, and produces one number from real data. It keeps every hard constraint
that M0 can really exercise, and defers the rest with named triggers
([ADR-016](../docs/adr/ADR-016-proof-first-m0.md)).

**Scope.** About 6 slices and about 80 to 100 requirements. The slice files are in
[M0-foundation/](M0-foundation/PLAN.md).

1. Skeleton, result envelope, exit codes (including exit 1 for an internal error), `E_`
   error codes, money types and integer micro-USD, the privacy refusal (exit 8).
2. A task-spec loader that validates every shape name but implements Classify only. There is
   no plugin hook.
3. A human-run holdout carve with a secret salt, import, a sealed store, and time-based or
   group-based splits (`train | dev | holdout`). Isolation tier T1 ([ADR-017](../docs/adr/ADR-017-isolation-tiers.md)).
4. In-process train and predict behind the Backend method signatures, with baselines:
   majority class, keyword rules, TF-IDF with logistic regression.
5. The scorer and report: every field scored, exact counts, confidence intervals, a baselines
   table, accuracy at coverage, the `evidence` field (`smoke` or `real`), the isolation tier
   and the scorer code hash ([ADR-019](../docs/adr/ADR-019-metrics-gates-splits.md)).
6. About 9 CLI commands, all `--json`, plus `commands`, `schema` and `doctor`.
7. An MCP server over stdio with `use` and `research` profiles: a tool for every M0 operation
   except `model promote` ([ADR-020](../docs/adr/ADR-020-mcp-server-in-m0.md)).

**The M0 gate has four parts.**

1. **Synthetic, in CI.** The synthetic flow runs from a clean checkout in CI and is labelled
   `smoke`. The privacy refusal test (exit 8) and the "promoting a smoke result is refused"
   test pass.
2. **Real, owner-run.** The owner runs a real categorisation export from their own books
   with a time-based holdout. The report measures the **incremental automation of the
   candidate over a train-only recurring-payee lookup baseline** (D16): reviews saved and
   accepted errors per 100 transactions, with one frozen dev threshold used for both
   evaluation and prediction, intervals, the baselines table and repeat versus new payees
   where safe. The candidate is never its own baseline. This is not in CI, and the data is
   not in the repo. **A negative result still completes M0.** It is recorded as evidence
   for the decision below.
3. **Agent-driven.** A fresh coding agent completes the flow from `subledger commands --json`
   alone, with no prior notes.
4. **Paper exercise.** The statement-to-transactions `task.yaml` and its metric definitions
   are written against the M0 contracts, and every gap is listed.

**Exit criteria.**

1. All four gate parts pass.
2. All M0 SPEC requirements tagged for M0 have a passing test named
   `test_req_<spec>_<req>_<what>`, and `tools/spec_check` runs in CI.
3. Holdout labels are in the protected store, and no core function returns them or lets a
   caller learn holdout membership. The leak-scan helper finds a planted sentinel in a
   compressed Parquet file.
4. A reproduction test rebuilds the example's dataset by hash and re-scores within the
   recipe's tolerance.
5. Every report names its isolation tier and scorer code hash.

**What the real result triggers.** The owner records one decision after part 2, with the
report attached (a safe copy, no row content):

| Result | Decision |
|---|---|
| The candidate saves reviews over the lookup at an acceptable accepted-error rate | Proceed to M1 as planned |
| The lookup already matches the candidate | Ship the payee rules as the first preset rung, and investigate missing context (for example memo or amount) before adding a model rung |
| Neither the lookup nor the candidate reaches an acceptable error rate | Test a higher rung or more context in a bounded experiment, or stop and revise the thesis. M1 does not start until the decision is recorded |

A negative result does not fail M0. M0 fails only if the measurement cannot be made.

**Advances / proves.** OUT-03 and OUT-04 proven. OUT-05 (agent-driven CLI), OUT-01 (first real
number) and OUT-02 (first evidence) advanced. OUT-06 has the arithmetic only.

**Depends on.** Nothing. This is the start. ADR-013 (Typer) and ADR-015 (in-process in M0) are
accepted.

### Deferred from M0, each with its trigger

Deferred requirements keep their IDs and are re-tagged with the milestone below. They are not
deleted. A trigger that fires and is ignored is a review finding.

| Deferred item | Moves to | Trigger |
|---|---|---|
| Detached runner, heartbeat, orphan recovery | M1 | The first job expected to run longer than about a minute (MLX LoRA) |
| Budget ledger, reservation hash chain (keyed MAC), in-flight cap, vendor-side cap | First paid backend (M3) | The first backend that can spend money |
| Entry-point backends, fake server, conformance suite | M1 | The second backend (`local-mlx`) |
| Model registry and hardware profile | M1 | The first downloaded model |
| Promotion and approval (`model promote` on `/dev/tty`) | M1 | The first real gate pass |
| Isolation tier T2 (separate OS user, container or VM) | M1 | Before any autonomous engineer loop, and for the owner's own use |
| MCP tools for M1 operations (`task_plan`, `eval_report`, `job_*`, `submit_correction`) | M1 | The operation each tool calls is built |
| Extract shape and recipe | M1 | The statement-extraction preset |
| Shape plugin hook | First task that does not fit | A task the built shapes cannot express |
| Match, Detect, Transform and Explain recipes | M3 or later | A preset that needs the shape |
| Context paths, task-spec history and versioning | M1 | The first task that uses context |
| Concurrent imports, `group_by` splits beyond the example | M1 | The first preset with grouped data |
| Encrypted holdout labels at rest | M1 | Decided in SPEC-001 and SPEC-006. T1 does not depend on it |

---

## M1 Two presets, promotion, MCP and T2

**Replaced on 2026-12-23** by the consolidated M1 ([ADR-021](../docs/adr/ADR-021-consolidated-m1.md),
[plan](M1-consolidated/PLAN.md)). The text below is the earlier scope.

**Outcome.** Two presets run end to end through the CLI, each with a real-holdout gate:

1. Transaction categorisation (Classify) on CPU.
2. Statement to transactions (Extract) on MLX.

Promotion, approval, the MCP tools for the M1 operations and tier T2 isolation are built here.

**Exit criteria.**

1. Each preset trains from a clean install on its target hardware and meets its gate on a
   real holdout, with the isolation tier stamped on the report. The holdout data stays private
   and is not in the repo.
2. Labels come from importing the user's history. A starter model is optional and
   `smoke`-labelled, not a requirement (D7).
3. The statement extraction scores every output field, including signs and amounts, and a
   deterministic code parser handles known layouts first. A production-input parity test
   passes (RISK-01).
4. **Promotion.** `model promote` reads `/dev/tty` and promotes in the same process. It
   refuses a smoke result, and refuses without a terminal (exit 6 `E_APPROVAL_REQUIRED`). No
   approval token exists. Budget increases use the same mechanism.
5. **T2.** The scorer and holdout run in an isolated environment (separate OS user,
   container or VM, for example a Boat sandbox), and a test shows an agent running outside it
   cannot read the store. The pty bypass test passes at T2. Only then is an autonomous engineer
   loop allowed.
6. **MCP.** Every tool, M0 and M1, passes parity tests against the CLI. No
   profile exposes holdout, promotion or budget increases. For `local_only` tasks, MCP and CLI
   output redact row content unless a human has set `expose_to_host`.
7. The Backend entry points, the fake server and the conformance suite exist, and `local-cpu`
   and `local-mlx` pass.
8. The detached runner passes the lost-worker and cancel tests.
9. **Design partners.** One or two design-partner accountants are recruited, and their books
   (handled by the owner through the CLI) provide a second set of books for at least the
   categorisation preset. A preset counts as proven only when it passes on more than one
   unrelated set of books, or its report says it is a single-entity result.
10. A scripted agent session completes one preset through the CLI and then through MCP.

**Proves.** OUT-01, OUT-05. Advances OUT-02, OUT-07, OUT-08.

**Depends on.** M0.

---

## M2 Batch predict runtime

**Outcome.** A simple local runtime that applies a champion to a batch of inputs: one model per
process, loaded on demand, trained and served in the same framework (D14). Mac first. Adapter
hot-swap on a shared base is a measured experiment, not a commitment.

**Exit criteria.**

1. A batch of inputs runs through a champion locally. Every prediction passes the task's
   checks, and a failing output is routed to review (exit 6 `E_NEEDS_REVIEW`).
2. Load time and memory are measured on named reference machines and recorded. Targets are
   set in SPEC-012 before measuring.
3. The MCP `use` profile (`predict` since M0, and `submit_correction`) runs on this runtime, with the
   same exposure rules.
4. **Hot-swap experiment.** If a measured workflow needs it, a runtime serves one base with at
   least two adapters and records swap latency and memory. If no workflow needs it, the
   experiment is recorded as not needed and nothing is built (RISK-10).
5. The serving runtime choice per platform (MLX or llama.cpp) is recorded in an ADR.
6. More real books are added to the categorisation and extraction results.

**Advances.** OUT-01, OUT-05, OUT-07.

**Depends on.** M1.

---

## M3 Five more presets, Match and Detect, pipelines, first cloud backend

**Outcome.** The five remaining presets from the brief (section 10): bank reconciliation
(Match), invoice and receipt extraction (Extract), sales tax code GST, QST, HST and US
(Classify), duplicate payments (Detect) and vendor cleanup (Match). Together with the two M1
presets this makes seven. The Match shape with rerankers. Task chaining (pipelines). The first
cloud backend package. The shape set closes at the M3 review.

The brief's milestone table says "four more presets" while its section 10 lists five. This
roadmap uses the section 10 list. The count is corrected here, and the brief's table is
superseded on this point.

[ADR-029](../docs/adr/ADR-029-split-m3.md) (proposed) splits this milestone. Part one is pipelines, plugin blocks, the Match shape
and rerankers. Part two is the presets, Detect and the first cloud backend. M3 closes when both are done.

**Exit criteria.**

1. Each new preset meets its gate on a real holdout, with intervals and baselines.
2. The Match recipe, with rerankers, is built, and the rungs from rules to reranker are scored
   on the same holdout. Match is defined by its scoring contract (candidate set and alignment
   rule), not by "pair to score" alone (ADR-005 amended).
3. A pipeline chains at least two tasks. Privacy class and budget carry through the chain, and
   the most restrictive class applies.
4. For every preset, the count of files changed in core paths is zero (OUT-02). A review of
   the shape set is recorded and the set is closed (RISK-07).
5. The first cloud backend package is added with no core change and passes conformance. The
   full ledger is built here: reservation, hash chain (keyed MAC), in-flight cap and vendor-side
   cap. Its real bill is reconciled with the ledger and the estimate error recorded
   (OUT-06, OUT-08).
6. The cloud-backend privacy refusal is demonstrated against a real `local_only` task.

**Proves.** OUT-02, OUT-06, OUT-08. Advances OUT-01.

**Depends on.** M1. M2 is recommended before M4 and is not required for M3.

---

## M4 Subledger Desktop v1 (Mac)

**Outcome.** The desktop app on Mac: preset gallery, import, review, train, use.

**Gate before work starts.** The CLI-guided trial with the design-partner accountants (D15)
has run, and its result is recorded. M4 proceeds as planned only if the trial shows that a
non-developer can complete a preset with guidance. Otherwise the plan is revised first.

**Exit criteria.**

1. A packaging spike is done first. Installer size and first-launch budgets are recorded in
   SPEC-014 (RISK-09).
2. The app runs the Tauri 2 shell and the Python sidecar over the localhost API (HTTP and SSE,
   [ADR-014](../docs/adr/ADR-014-local-api-protocol.md), accepted for M4) with a per-session
   token. Security tests for token, Host and Origin pass.
3. A usability session with non-developer testers completes preset training without code and
   without an API key. The plan and thresholds were recorded before the sessions.
4. Promotion and budget approval happen in the app, in a confirmation dialog the agent cannot
   drive. The app blocks promotion when the gate fails.
5. Training runtimes are downloaded on first use and checksummed. A checksum mismatch stops
   the run.
6. The app is signed and notarised.
7. The OUT-03 egress and sentinel tests pass for the app.

**Proves.** OUT-07. Re-checks OUT-03.

**Depends on.** M1 (presets), M2 (runtime), SPEC-013 and SPEC-014 accepted.

---

## M5 Windows, NVIDIA and CPU-only

**Note (2026-12-23):** Windows and NVIDIA training, Windows process control and T2 on Windows moved
to the consolidated M1 (ADR-021). CPU-only presets, measured memory and the desktop on Windows stay here.

**Outcome.** The product works on Windows, on NVIDIA GPUs and on CPU-only machines.

**Exit criteria.**

1. The hardware profile detects NVIDIA and CPU-only configurations. The planner offers only
   rungs the machine can run.
2. A local NVIDIA backend (Unsloth/PEFT) passes conformance.
3. The two M1 presets meet their gates on a Windows or Linux NVIDIA machine, and the
   categorisation preset on CPU only.
4. The job runner's process control (spawn, detach, cancel) and the T2 isolation mechanism
   work on Windows.
5. The desktop app runs on Windows.
6. Measured memory per quantisation is recorded in the registry for the new hardware.

**Advances.** OUT-07, OUT-08. Addresses RISK-08.

**Depends on.** M1, M2. The desktop part depends on M4.

---

## M6 Custom tasks with the engineer agent

**Outcome.** The engineer agent drafts task specs from plain English. The user brings their own
API key in the app.

**Exit criteria.**

1. For a set of tasks written in plain English (set before the trial), the engineer agent
   drafts a valid task spec. A human approves it.
2. The engineer agent runs experiments inside the budget and permissions sandbox, at tier T2.
   It cannot read the holdout, change the scorer, promote or raise a budget. Tests attempt each
   and fail.
3. The data exposure levels (L0, L1, L2) are enforced. A `local_only` task exposes no raw text
   to a cloud engineer agent.
4. The share of tasks needing a custom-shape plugin is measured (RISK-07). The plugin hook, if
   it exists by then, keeps plugin metric code out of the scorer's trusted path.
5. Key storage is in the OS keychain, never in project files.
6. At least one custom task, not a preset, meets its gate on a real holdout with no core
   change. This also gives evidence for the Transform or Explain shapes.

**Advances.** OUT-02, OUT-01, OUT-07. Addresses RISK-02 and RISK-05 at higher exposure.

**Depends on.** M3 (shapes closed), M4 (the app and BYO key).

---

## M7 Open-source release, model packs, community presets

**Outcome.** A public release. Model-pack import and export. Community presets.

**Exit criteria.**

1. A model pack exports and imports. Import verifies checksum, lineage and base-model licence,
   and the user re-scores the pack on their own holdout before adopting it.
2. A pack built from `local_only` data needs a human decision to export (OUT-03).
3. A contribution guide, `NOTICE` and a third-party licence report exist. The dependency
   licence scan shows no AGPL or GPL dependency.
4. A call-site review of every outbound network call is complete (OUT-03).
5. A third-party exercise: a backend and a preset are built by someone who did not write core,
   from the public docs, with no core change (OUT-02, OUT-08).
6. All SPECs for shipped features are `built`, and `spec_check` passes.

**Advances.** OUT-02, OUT-03, OUT-04, OUT-08 (final checks).

**Depends on.** M3, M4, M5, M6.

---

## Open questions

| Question | Owner | Due |
|---|---|---|
| Which exact export and holdout carve procedure does the owner use for the M0 real number, and where does the sealed source file go? | Project owner, with SPEC-006 author | Before M0 slice 3 starts |
| Which T2 mechanism is built first for the owner: Boat sandbox, container or separate OS user? | Project owner | Start of M1 |
| Who are the one or two design-partner accountants, and what data-handling terms apply to their books? | Project owner | Start of M1 |
| Should M7 depend on M6, or can the release happen without custom tasks? | Project owner | Before M5 planning |
