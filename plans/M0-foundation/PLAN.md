# M0 Foundation plan

- Milestone: M0
- Status: built (all 9 slices and the integration fixes are merged to main on 2026-12-22; gate reviews R-GATE-opus and R-GATE-fable passed with fixes, fixed in PR #14; gate part 2, the real-export number, is the owner's next step)
- Roadmap row: [M0](../roadmap.md)
- Scope decision: [ADR-016](../../docs/adr/ADR-016-proof-first-m0.md) (proof-first M0, decisions D1 to D15 of the planning brief section 14), amended by [ADR-020](../../docs/adr/ADR-020-mcp-server-in-m0.md) (the MCP server is in M0)

## Outcome

M0 produces **one real number**. A Classify task runs spec, carve, train, score and report on CPU
through the real CLI, with every hard constraint that M0 can exercise enforced in code: the privacy
refusal (exit 8), integer money, the reservation arithmetic with its 30% buffer, the 9B parameter cap
at task load, and a holdout that is carved by a human with a secret salt into a sealed store. The report
judges the candidate (TF-IDF with logistic regression) against three comparators (majority class, keyword rules and a train-only recurring-payee lookup), shows confidence intervals and accuracy at one frozen dev threshold, and states its isolation tier and scorer hash. Its headline number is the **incremental automation over the payee lookup**: reviews saved and accepted errors per 100 transactions (D16). A negative result completes M0.

The synthetic flow in the check run is a smoke test, labelled so, and promotion is refused for it
([RISK-01](../../docs/risks.md#risk-01)). The real number comes from the owner's own categorisation
export, with a time-based holdout (gate part 2).

Outcomes advanced: [OUT-01](../../docs/01-outcomes.md#out-01) (first real number against baselines),
[OUT-03](../../docs/01-outcomes.md#out-03) (local first), [OUT-04](../../docs/01-outcomes.md#out-04) (lineage),
[OUT-05](../../docs/01-outcomes.md#out-05) (agent-driven CLI test, MCP server), [OUT-06](../../docs/01-outcomes.md#out-06)
(budget arithmetic only; real billing is M3).

## Scope

In scope: 115 requirements in 9 slices (specs: SPEC-001 to SPEC-004, SPEC-006, SPEC-007, SPEC-009,
SPEC-013 and one requirement of SPEC-008):

1. Skeleton and contracts: repository, the check runner `tools/check.py` with a licence scan, `spec_check` limited to REQ to AC links,
   envelope, error and exit codes, money and micro-USD types, the privacy refusal, `reserve_amount`.
2. Task-spec loader for Classify. Every shape name is validated; only Classify is implemented; no plugin hook.
3. Human-run, staged and resumable `data carve` (secret salt, sealed source file, lock written last, frozen gate and privacy binding), the protected store
   outside the project, the leak-scan helper, time-based, group-based and (flagged) random splits.
4. In-process train and predict behind the Backend method signatures: three comparators (majority, keyword rules, payee lookup), the TF-IDF candidate and the dev threshold each rung freezes.
5. Scorer and report: intervals on payee units, accuracy at the frozen threshold, candidate and comparator rows, incremental automation, pure `replay_gate`, tier and scorer-hash stamp, frozen gate, and the refusals of `model promote` in one precedence order.
6. Nine CLI commands (`project init`, `data carve`, `run start`, `eval run`, `model promote`, `predict run`, `commands`, `schema`, `doctor`), then the example task, the synthetic generator and the end-to-end flow, then the gate files (see below).
7. An MCP server over stdio with `use` and `research` profiles: every M0 operation is one tool, except `model.promote` ([ADR-020](../../docs/adr/ADR-020-mcp-server-in-m0.md)).

Deferred, not deleted (141 requirements re-tagged with a milestone and a `Trigger:` note in their spec; 42
withdrawn into other requirements; all IDs stay). The triggers:

| Deferred | Milestone | Trigger |
|---|---|---|
| Ledger, hash chain, reservation checks, budget caps | M1 | the first paid backend |
| Detached worker, events, heartbeat, orphan rules | M1 | the first job longer than about a minute |
| Entry points, conformance suite, fake backend | M1 | the second backend |
| Registry and hardware profile | M1 | the first downloaded model |
| Checks library (SPEC-005) | M1 | the first Extract task or output check |
| Approval and promotion (one human-only `/dev/tty` step, no token), promotion receipt (REQ-007-39) | M1 | the first real gate pass |
| Post-lock `data import` with exclusion (human-only), `ProtectedStore.filter_excluded` (REQ-006-07, REQ-006-14, REQ-006-15) | M1 | the first second file for a locked task |
| Exposing labels or rows of a `local_only` task to the host, relocating a protected store | M1 | a protected human consent step exists |
| Shape plugin hook, task history, templates, idempotency, dry run | M1 | see the `Trigger:` on each requirement |
| MCP tools for M1 operations (`submit_correction`, `task_plan`, `eval_report`, `job_*`) | M1 | the operation each tool calls is built |
| Isolated tier T2 (separate OS user, container or VM) | M1 | the owner's first autonomous loop |

## Slices

9 slices. Requirement counts come from the slice files. Slice IDs are never reused.

| Slice | Title | Size | Depends | Specs | M0 REQs |
|---|---|---|---|---|---|
| [S-M0-01](slices/S-M0-01.md) | Skeleton, envelope, exit codes, money types, privacy refusal | M | none | SPEC-001, SPEC-002, SPEC-008 | 17 |
| [S-M0-03](slices/S-M0-03.md) | Task-spec loader (Classify only) | M | 01 | SPEC-003, SPEC-004 | 13 |
| [S-M0-04](slices/S-M0-04.md) | Holdout carve, import, sealed store, splits | M | 01, 03 | SPEC-001, SPEC-006 | 22 |
| [S-M0-07](slices/S-M0-07.md) | Scorer and report | M | 01, 03, 04, 09 | SPEC-007 | 18 |
| [S-M0-09](slices/S-M0-09.md) | In-process train and predict, baselines | M | 01, 03 | SPEC-009 | 13 |
| [S-M0-10](slices/S-M0-10.md) | API and CLI | M | 01, 03, 04, 07, 09 | SPEC-013 | 12 |
| [S-M0-13](slices/S-M0-13.md) | Example task, synthetic generator and e2e | M | 10 | SPEC-004 | 7 |
| [S-M0-14](slices/S-M0-14.md) | Gate files | S | 13 | SPEC-004 | 3 |
| [S-M0-15](slices/S-M0-15.md) | MCP manifest and stdio server | M | 10 | SPEC-013 | 10 |
| | **Total** | | | | **115** |

Every M0 REQ is built by exactly one slice. `S-M0-04` and `S-M0-07` carry the most requirements. S-M0-10 was split on 2026-12-22:
the earlier slice held the API, every CLI command, the generator, the e2e tests and the gate files, which is too
much for one builder session. If a slice review finds another one over M, the coordinator splits it before more work lands.

### Retired slice IDs

These IDs existed in plan v0.1. Their files are deleted and the IDs are never reused.

| ID | v0.1 title | Where its content went |
|---|---|---|
| S-M0-02 | Core API envelope, errors, exit codes | merged into S-M0-01 |
| S-M0-05 | Checks library core | deferred to M1 (SPEC-005, trigger: first Extract task or output check) |
| S-M0-06 | Data import, dataset versions, splits, holdout lock | merged into S-M0-04 (now with the carve step) |
| S-M0-08 | Jobs, budget ledger, events | deferred to M1 (SPEC-008; `reserve_amount` moved to S-M0-01) |
| S-M0-11 | End-to-end Classify example (the M0 gate) | merged into S-M0-10 first, then split out on 2026-12-22; its content is now S-M0-13 (example task, generator, e2e) and S-M0-14 (gate files) |
| S-M0-12 | Model registry and hardware profile | deferred to M1 (SPEC-010, trigger: first downloaded model) |

S-M0-11 and S-M0-12 stay retired. The two slices split from S-M0-10 take the next free numbers, S-M0-13 and S-M0-14.

## Execution override (2026-12-22)

The owner authorised maximum parallel lanes. It changes when a slice may start, not how it merges.

- Slices build against the spec contracts from a base of `main`.
- An upstream slice pushes its interface commits first, so that a downstream slice can build against them.
- Merges stay in dependency order. Each needs a slice review and a green `python -m tools.check` on a fresh Linux Boat VM.

Integration fix **S-M0-INT-C** (no slice file; coordinator-run on branch `int/M0-C`): REQ-013-39, found by the
first agent-session recording. It changed `src/subledger/api/meta.py`, `src/subledger/api/predict.py`,
`src/subledger/api/catalog.py`, `tools/agent_session/harness.py`, `tests/cli/test_meta.py`,
`tests/e2e/test_agent_session.py` and `tests/e2e/fixtures/agent_session.jsonl`, and was reviewed by the M0 gate
reviews (R-GATE-opus, R-GATE-fable).

While it applies, it replaces the two-slice limit below and the "dependencies are merged" condition for starting a slice.

## Slice DAG

An arrow means "must be merged first". Rows are build waves. Without the override, at most two slices build at once.

```
Wave 1   S-M0-01
Wave 2   S-M0-03
Wave 3   S-M0-04  ||  S-M0-09
Wave 4   S-M0-07
Wave 5   S-M0-10
Wave 6   S-M0-13  ||  S-M0-15
Wave 7   S-M0-14
```

Edges, generated from the `Depends` section of each slice file: 01>03; 01, 03>04; 01, 03, 04, 09>07; 01, 03>09; 01, 03, 04, 07, 09>10; 10>13; 13>14; 10>15.

## Parallel waves and disjoint ownership

Waves 3 and 6 hold two slices each (S-M0-04 and S-M0-09; S-M0-13 and S-M0-15). The two slices of a wave share no file and neither imports the other.

| Slice | Owned paths |
|---|---|
| S-M0-01 | `pyproject.toml`, `uv.lock`, `.python-version`, `tools/check.py`, `src/subledger/__init__.py`, `src/subledger/py.typed`, `src/subledger/testing/__init__.py`, `src/subledger/core/**`, `src/subledger/jobs/__init__.py`, `src/subledger/jobs/budget.py`, `tools/__init__.py`, `tools/spec_check/**`, `tools/banned_deps.txt`, `tools/licence_scan.py`, `tools/licence_allowlist.txt`, `tests/conftest.py`, `tests/repo/**`, `tests/tools/**`, `tests/core/**`, `tests/jobs/test_budget.py` |
| S-M0-03 | `src/subledger/taskspec/**`, `src/subledger/shapes/**`, `src/subledger/testing/splits.py`, `tests/taskspec/**`, `tests/shapes/**` |
| S-M0-04 | `src/subledger/storage/**`, `src/subledger/data/**`, `src/subledger/testing/project.py`, `src/subledger/testing/leakscan.py`, `tests/storage/**`, `tests/data/**` |
| S-M0-07 | `src/subledger/scoring/**`, `tests/scoring/**` |
| S-M0-09 | `src/subledger/backends/**`, `tests/backends/**` |
| S-M0-10 | `src/subledger/api/**`, `src/subledger/cli/**`, `src/subledger/__main__.py`, `tests/cli/**` |
| S-M0-13 | `tasks/examples/classify-expense/**`, `tools/synth_classify/**`, `tests/e2e/conftest.py`, `tests/e2e/test_generator.py`, `tests/e2e/test_example_task.py`, `tests/e2e/test_gate_flow.py` |
| S-M0-14 | `docs/exercises/**`, `tools/agent_session/**`, `tests/e2e/test_real_report.py`, `tests/e2e/test_agent_session.py`, `tests/e2e/test_paper_exercise.py` |
| S-M0-15 | `src/subledger/surfaces/**`, `tests/surfaces/**`; by named exception, the `mcp` extra in `pyproject.toml`, `uv.lock` and the matching assertion in `tests/repo/test_core_only.py` |

No path appears twice, with one named exception. S-M0-15 may change three files that S-M0-01 owns, for the `mcp` extra only: `pyproject.toml` (the extra and the `subledger` script entry point), `uv.lock` and `tests/repo/test_core_only.py` (the optional-dependencies assertion). `.claude/**`, `AGENTS.md`, `CLAUDE.md`, `docs/`, `plans/` and `reviews/` are coordinator-owned: a builder does not edit them and reports a needed change in the hand-back. The one exception is `docs/exercises/**`, which S-M0-14 owns although it sits under `docs/`. `tests/e2e/fixtures/agent_session.jsonl` belongs to no slice: the coordinator records it (see the closing steps). `src/subledger/testing/` is shared by directory only: each file has one owner
(`__init__.py` S-M0-01, `splits.py` S-M0-03, `project.py` and `leakscan.py` S-M0-04). `src/subledger/jobs/` holds only
`__init__.py` and `budget.py` in M0, owned by S-M0-01. A slice that needs a change in a file it does
not own stops and reports. A pair is merged one at a time, the one with fewer dependents first.

## The M0 gate

The gate has four parts. All four must hold for M0 to close ([ADR-016](../../docs/adr/ADR-016-proof-first-m0.md)).

1. **Synthetic flow in the check run, labelled smoke.** On a fresh Linux VM on Boat (Python 3.12,
   `uv sync --group dev --extra train --locked`; macOS is untested, see Open items): `pytest -m e2e` runs the real CLI as a subprocess through
   the flow in SPEC-004 section 1.6. The report has `evidence` `smoke`, `promotable` false, the tier and
   scorer hash, the candidate and comparator rows and the incremental-automation block; the verdict equals the
   one `replay_gate` recomputes from the report, and the gate rules are tested with predetermined win, loss, tie and
   missing-comparator cases. `model promote` on that run exits 4 with `E_GATE_EVIDENCE_NOT_REAL` (the smoke check
   comes first, so there is one expected outcome) and writes no champion. A run against a backend with `data_leaves_machine = true` or
   `requires_network = true` exits 8 and leaves nothing under `runs/`. `subledger.testing.leakscan` finds no
   holdout sentinel in the project directory or in any command output. Two runs in two directories give the
   same `dataset_hash`, metric counts, `holdout_hash`, artifact manifest hash and `report_id`.
   Also: `python -m tools.check` passes. Its jobs are `lint` (`ruff`), `types` (`pyright`, strict), `boundaries` (`lint-imports`),
   `test` (`pytest -m "not e2e and not slow"`), `slow`, `spec` (`python -m tools.spec_check`), `licence` (`python -m tools.licence_scan`),
   `e2e` and `core-only` (SPEC-001 section 1.4). GitHub Actions is disabled by owner decision.
2. **Owner-run real number (not in the check run).** The owner exports a real categorisation history from their own
   books, runs `data carve` themselves (a human step, never an agent) with a time-based holdout, then `run start` and
   `eval run` by the runbook `docs/exercises/real-export-runbook.md` (REQ-004-22). The report shows the candidate against
   the three comparators with intervals, evidence `real`, the tier, and the **reviews saved and accepted errors per
   100 transactions against the recurring-payee lookup** (REQ-007-38). The owner records one decision: `ship_lookup_rules`,
   `investigate_missing_context`, `test_higher_rung` or `stop`. A negative result still completes M0: it is the evidence for
   whether more model investment is justified. The attached report is `report.json` (it holds no class name or row content).
3. **Agent-driven CLI test.** A fresh coding agent, given only the output of `subledger commands --json` and
   the generator command, completes init, carve (synthetic data only), run, eval, predict and the refused promote in a
   provisioned scratch directory. The harness and the validating test are built by S-M0-14. The coordinator records the
   session after S-M0-14 merges (closing step 2); the test of REQ-004-23 then checks it.
4. **Paper exercise.** The statement-to-transactions task is written against the M0 contracts, with every gap
   listed and each gap citing a SPEC or REQ ID (REQ-004-24). The gaps feed the M1 specs.

One Opus gate review of the whole M0 diff closes the milestone (severities: blocker, major, minor, nit; see
`reviews/README.md`). Each blocker and major finding is fixed and confirmed once. Each minor and nit finding is recorded
as an open question with an owner (see "Open items"). Minor and nit findings do not block M0 from closing.

### Closing steps (coordinator)

Gate parts 2 and 3 are not in the done-when list of any slice. The coordinator runs them after the slices merge.

1. **Slices.** All nine slices are merged and their reviews closed. S-M0-14 is last.
2. **Record the agent session (gate part 3).** Run `python -m tools.agent_session.harness` with a fresh coding agent that
   is given only the output of `subledger commands --json` and the generator command, on synthetic data. Save the log as
   `tests/e2e/fixtures/agent_session.jsonl` (format: SPEC-004 section 1.7) and commit it. Run the REQ-004-23 test on a fresh
   Boat verify VM. It must pass and must not be skipped.
3. **Owner-run real number (gate part 2).** The owner follows `docs/exercises/real-export-runbook.md`. This step is
   owner-only (see "When a slice fails", the owner halt). The owner attaches `report.json` and the decision record.
4. **Integration tasks.** Any edit another slice's files need is done first, as in "When a slice fails".
5. **Gate review.** One Opus gate review of the whole M0 diff (see below).

## Definition of done for M0

- All 9 slices merged, each with its slice review closed.
- Every M0 REQ has an AC, and every AC test exists and passes. Spec statuses move from `draft` to `built`
  for the M0 requirements of SPEC-001 to SPEC-004, SPEC-006, SPEC-007, SPEC-009 and SPEC-013 in the commit that
  merges the last slice. The deferred specs (SPEC-005, SPEC-008 except REQ-008-04, SPEC-010) stay `draft`.
- The four gate parts above hold, and the owner's real report and the recorded agent session are attached to
  the hand-back note.
- `docs/risks.md` is updated for every finding closed as accepted risk.
- The hand-back notes of all builders are read, and every spec ambiguity they list is either fixed in the spec
  or recorded as an open question with an owner.
- Nothing from M1 or later exists in `src/`.

## Build and review protocol

1. Before a slice starts: the specs it cites have status `accepted`, its open questions are answered or deferred in writing, and its dependencies are merged.
2. Builder (Sonnet 5.5) gets the slice file and the specs it cites. It writes tests from the ACs first, then the code.
3. Slice review (Sonnet) checks the diff against the slice file only: REQs covered, ACs present, owned paths only, no spec edits.
4. The coordinator verifies the merge candidate on a fresh Boat verify VM with `python -m tools.check` and merges only on green (see "When a slice fails"). It then starts the next wave.
5. Fixes go back to the same builder by message. A fix that touches a path the slice does not own is an integration task, or goes to the owner's slice.
6. When a slice fails, the coordinator follows "When a slice fails". The run halts for the owner only in the cases listed there.
7. After S-M0-14 and the closing steps: Opus gate review of the full M0 diff against the specs and the brief's hard constraints.

### When a slice fails

The M0 build is automatic: Opus coordinates, Sonnet builders run on Boat cloud VMs, and a fresh Boat VM verifies each
merge candidate. The run must not stop for the owner over a minor issue. The steps below say what happens instead.

1. **The builder corrects itself.** The builder follows the `subledger-course-correct` skill: it stops on a stop trigger
   and reports, and it does not patch a third time on a guess.
2. **One diagnosis.** After two failed attempts on the same subtask, the coordinator sends it to one Fable diagnosis (model-routing).
   The builder then gets one more attempt with the diagnosis.
3. **The coordinator re-plans.** If that attempt also fails, the coordinator re-plans without the owner. It may split the
   slice, re-brief the builder, move a fix to the slice that owns the file, or clarify spec wording. It records each step in
   the run ledger (the coordinator's record of every launch, attempt and decision of this build) and in a review finding.
4. **Owner halt.** The run stops and waits for the owner in these cases only:
   - a change to an [AGENTS.md section 3](../../AGENTS.md#3-hard-constraints) hard constraint, to a MUST in a REQ, to a golden vector, to a gate threshold, to the scorer, to the privacy rules or to the holdout boundary;
   - the owner-only gate steps: gate part 2 (the real export, `data carve`, the real run and the decision record).

   For everything else the run continues. The coordinator decides and writes the decision in the run ledger.
5. **Nothing is weakened to get green.** No test, check, threshold, gate or scorer is loosened, skipped or deleted to pass
   ([AGENTS.md section 6](../../AGENTS.md#6-tests-are-named-by-requirement) and [section 7](../../AGENTS.md#7-never-touch-the-holdout-or-the-scorer)).
   A change to a requirement goes through the spec process and, if it touches step 4, to the owner.

**Merge check.** The tests run on the merge candidate before merge, on a fresh Boat verify VM, with `python -m tools.check`
(SPEC-001 section 1.4). The coordinator merges only on green. If main breaks after a merge, the coordinator reverts that merge
and sends the slice back to its builder.

**Integration tasks.** An edit that a later slice makes necessary in another slice's files is not made by the coordinator and
not by the slice that needs it. It goes to a small integration task that the coordinator briefs, with the exact paths and
the change. A Sonnet worker does it. It is checked like a slice: a review, then the merge check. Two known examples: completing the
import-linter layers and adding `cli_surface` in `pyproject.toml` once S-M0-10 has merged, and removing the exit-5 allowances of
the `slow` and `e2e` jobs from `tools/check.py` once S-M0-09 and S-M0-13 have merged. A third follows S-M0-15: adding `subledger.surfaces` as the top import-linter layer in `pyproject.toml`. The core-only `uv sync` in `tools/check.py` stays without extras.

**Minute budgets.** Every slice file has a "Budget: N agent minutes" line. A builder that reaches 1.5 times that budget stops and
reports its progress, the blocker and a revised estimate. The coordinator then re-plans as in step 3. It does not wait for the owner. S-M0-15 has a budget of 45 agent minutes.

## Risks watched

| Risk | What we watch in M0 | Where it is handled |
|---|---|---|
| [RISK-01](../../docs/risks.md#risk-01) Synthetic-to-real gap | The synthetic result is labelled smoke and cannot be promoted. The owner's real export is part of the gate. | REQ-007-14, REQ-007-33, REQ-004-22 |
| [RISK-02](../../docs/risks.md#risk-02) Holdout leakage | Carve with a secret salt, staged and resumable sealing, protected store outside the project found through an owner-controlled binding record, gate and privacy class frozen at lock, no post-lock import so no membership oracle, tier stamped on every report. Residual: same-OS-user reads at T0 and T1. | REQ-001-28, REQ-001-31, REQ-001-32, REQ-006-23, REQ-006-25, REQ-007-29, REQ-007-32 |
| [RISK-03](../../docs/risks.md#risk-03) Budget overrun | Reservation arithmetic with the 30% buffer. Ledger and caps are M1. | REQ-008-04 |
| [RISK-04](../../docs/risks.md#risk-04) Real data leaks | Privacy check before any run, fail closed, `requires_network` counts as leaving; CLI output is counts and references for `local_only`, with no exposure flag; privacy class bound at carve. MCP results use the same projection. | REQ-002-22, REQ-002-24, REQ-004-16, REQ-013-31, REQ-013-35, REQ-013-36 |
| [RISK-06](../../docs/risks.md#risk-06) Scope sprawl | 9 slices, one backend, one shape, no daemon, no network server (MCP is a local stdio process). Every deferral has a trigger. | this plan |
| [RISK-08](../../docs/risks.md#risk-08) Hardware variance | `local-cpu` pins single-thread math. Byte equality is claimed only on the same machine. | REQ-009-12 |
| [RISK-15](../../docs/risks.md#risk-15) Gates that do not predict production | Gate relative to the best comparator (never the candidate) on interval lower bounds, one frozen dev threshold for eval and predict, payee units; time-based split by default. | REQ-007-12, REQ-007-36, REQ-007-37, REQ-007-40, REQ-006-24 |

## Decisions the specs made that the brief left open

Each is also in the spec named.

- Classify ladder has four M0 rungs: majority class, keyword rules (built by counting), a train-only recurring-payee lookup, and the candidate TF-IDF with logistic regression on a feature-hashed featurizer. The candidate is never its own comparator (R-03 F-03-01). SPEC-004, SPEC-009.
- **R-03 choices (D16, simpler option kept).** No post-lock `data import` in M0 (it is M1 and human-only), so no membership oracle exists; the dev threshold is chosen from `gate.max_accepted_error` and frozen in each rung's `decision.json`; Wilson stays row-level and a unit count (`gate.min_units`) guards it, with unit-bootstrap for `macro_f1` and the increments (Q-007-4); the CLI never exposes labels for a `local_only` task (no flag).
- Money in USD cost is integer micro-USD; the envelope's `cost_usd` is a 6-place decimal string. Metrics are floats with exact counts beside them (ADR-019). SPEC-002, SPEC-007.
- The split method is `time`, `group` or flagged `random`; the salt is secret and lives in the protected store. SPEC-006.
- Budget, evaluation quota, `min_cell_size`, the gate, the metric and the split are frozen or kept in the protected store, not in `project.toml` or `task.yaml`. SPEC-001, SPEC-007.
- `model promote` in M0 is a set of refusals; the single human-only `/dev/tty` step is M1. SPEC-007.
- CLI framework is Typer, per ADR-013. Exit code 1 is for uncaught exceptions. Approval refusal is `E_APPROVAL_REQUIRED`, exit 6. SPEC-002.
- M0 trains in process; ADR-015 is amended. SPEC-009, SPEC-013.

## Open items

None block the first slice.

- **macOS is untested.** M0 is checked on Linux only, on Boat VMs. GitHub Actions is disabled by owner decision, so the earlier
  ubuntu and macos matrix is gone. Nothing in M0 is known to depend on macOS, but a macOS result for any M0 command is not known.
  Owner: project owner. Due: M1, before the `local-mlx` backend work starts (it is macOS only).
- The owner's choice of export, and where the sealed source file goes, is recorded in the runbook (REQ-004-22) when the owner runs gate part 2.
- Minor and nit findings of the gate review are added here as open questions, each with an owner, when that review closes.
