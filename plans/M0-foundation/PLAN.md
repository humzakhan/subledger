# M0 Foundation plan

- Milestone: M0
- Status: planned (specs are `draft`; slices start after the plan review accepts them)
- Roadmap row: [M0](../roadmap.md)

## Outcome

An example Classify task runs spec, data, train, score, report on CPU, from a clean checkout,
through the real CLI, with every hard constraint enforced in code: privacy refusal (exit 8),
holdout isolation, integer money, budget reservation with a 30% buffer, and no float in any
money or metric value.

M0 proves the pipeline. It does not prove a model. The example runs on synthetic data, so
its score is a smoke test, its report says so, and promotion is refused for it
([RISK-01](../../docs/risks.md#risk-01), brief section 3.8).

Outcomes advanced: [OUT-03](../../docs/01-outcomes.md#out-03) (local first),
[OUT-04](../../docs/01-outcomes.md#out-04) (lineage), [OUT-05](../../docs/01-outcomes.md#out-05) (CLI `--json` contracts),
[OUT-06](../../docs/01-outcomes.md#out-06) (controlled spend). [OUT-08](../../docs/01-outcomes.md#out-08) gets its
conformance suite.

## Scope

In scope (specs: SPEC-001 to SPEC-010 and SPEC-013 M0 items, plus the M0 gate in SPEC-004 section 1.6):

- Repository, tooling, CI and `tools/spec_check`.
- Envelope, error and exit codes, IDs, money, privacy check.
- Task spec loader, shape registry (six shapes and the plugin hook), Classify recipe descriptor.
- Project directory, SQLite index, run store, protected store.
- Checks library (six checks), runner, report.
- Data import, quarantine, deterministic split, holdout routing and lock, materialization.
- Scorer, gate, report, approval token, promotion (smoke evidence refused).
- Jobs, budget ledger, event stream, detached worker.
- Backend protocol, `local-cpu` backend, predictor, conformance suite, fake backend.
- Model registry and hardware profile.
- CLI with `--json` everywhere, `commands`, `schema`, `doctor`, and the MCP tool manifest (data only).
- The end-to-end Classify example (the gate).

Out of scope (later milestones, listed so nobody builds them early):

- MCP server, local API, desktop, presets, model packs (M1 to M7).
- Paid or GPU backends, HTTP fixture harness, runtime serving (M1, M2).
- Planner and engineer agent (M1, M6).
- Extract, Match, Detect, Transform and Explain recipes (M1 and later).
- Real-data evaluation. M0 has no real holdout; REQ-007-27 (designated evidence) is M1.

## Slices

12 slices. The brief names S-M0-01 to S-M0-11. S-M0-12 was added to keep S-M0-09 at size M
(SPEC-010 split out). If the coordinator rejects the extra ID, merge S-M0-12 into S-M0-09 and
re-size it (not recommended).

| Slice | Title | Size | Depends | Specs | M0 REQs |
|---|---|---|---|---|---|
| [S-M0-01](slices/S-M0-01.md) | Repo skeleton, tooling, CI, spec_check | M | none | SPEC-001 | 14 |
| [S-M0-02](slices/S-M0-02.md) | Core API envelope, errors, exit codes | M | 01 | SPEC-002 | 27 |
| [S-M0-03](slices/S-M0-03.md) | Task spec loader and validator | M | 02 | SPEC-003, SPEC-004 | 38 |
| [S-M0-04](slices/S-M0-04.md) | Project storage and run store | M | 02 | SPEC-001 | 15 |
| [S-M0-05](slices/S-M0-05.md) | Checks library core | M | 02, 03 | SPEC-005 | 20 |
| [S-M0-06](slices/S-M0-06.md) | Data import, dataset versions, splits, holdout lock | M | 02, 03, 04, 05 | SPEC-006 | 22 |
| [S-M0-07](slices/S-M0-07.md) | Scorer and report | M | 02, 03, 04, 05, 06, 09 | SPEC-007 | 26 |
| [S-M0-08](slices/S-M0-08.md) | Jobs, budget ledger, events | M | 02, 03, 04, 09 | SPEC-008 | 29 |
| [S-M0-09](slices/S-M0-09.md) | Backend interface, local-cpu backend, conformance suite | M | 02, 03 | SPEC-009 | 23 |
| [S-M0-10](slices/S-M0-10.md) | CLI surface and `commands`/`schema`/`doctor` | M | 02 to 09, 12 | SPEC-013 | 28 |
| [S-M0-11](slices/S-M0-11.md) | End-to-end Classify example on synthetic data (the M0 gate) | S | 10 | SPEC-004 section 1.6 | 10 |
| [S-M0-12](slices/S-M0-12.md) | Model registry and hardware profile | S | 02, 03 | SPEC-010 | 13 |

Slices S-M0-03, S-M0-08 and S-M0-10 carry the most requirements. If a slice review finds one of them
over M, the coordinator splits it before more work lands (S-M0-10 at the `api`/`cli` boundary).

## Slice DAG

An arrow means "must be merged first". Rows are build waves. At most two slices build at once.

```
Wave 1   S-M0-01
            |
Wave 2   S-M0-02
            |
         +--+------------------+
         |                     |
Wave 3   S-M0-03  ||  S-M0-04            (03 = taskspec, shapes; 04 = storage)
         | \ \_______           |
         |  \        \          |
Wave 4   S-M0-05  ||  S-M0-09            (05 needs 03; 09 needs 03)
         |    \        |   \
         |     \       |    \
Wave 5   S-M0-06  ||  S-M0-08            (06 needs 03,04,05; 08 needs 03,04,09)
            \          |
             \         |
Wave 6   S-M0-07  ||  S-M0-12            (07 needs 03..06,09; 12 needs 02,03)
            \          |
             \_________|
Wave 7   S-M0-10                         (needs 02..09 and 12)
            |
Wave 8   S-M0-11                         (the M0 gate)
```

Edges: 01>02; 02>03, 02>04; 03>05, 03>09, 03>12; 04>06, 04>08; 05>06, 05>07; 06>07;
09>07, 09>08; 02,03,04,05,06,07,08,09,12>10; 10>11.

## Parallel waves and disjoint ownership

| Wave | Slice A and its owned paths | Slice B and its owned paths |
|---|---|---|
| 1 | S-M0-01: `pyproject.toml`, `uv.lock`, `.python-version`, `.github/**`, `src/subledger/__init__.py`, `src/subledger/py.typed`, `src/subledger/testing/__init__.py`, `tools/__init__.py`, `tools/spec_check/**`, `tools/banned_deps.txt`, `tests/conftest.py`, `tests/repo/**`, `tests/tools/**` | none |
| 2 | S-M0-02: `src/subledger/core/**`, `tests/core/**` | none |
| 3 | S-M0-03: `src/subledger/taskspec/**`, `src/subledger/shapes/**`, `tests/taskspec/**`, `tests/shapes/**` | S-M0-04: `src/subledger/storage/**`, `src/subledger/testing/project.py`, `tests/storage/**` |
| 4 | S-M0-05: `src/subledger/checks/**`, `tests/checks/**` | S-M0-09: `src/subledger/backends/**`, `src/subledger/testing/fake_backend.py`, `tests/backends/**` |
| 5 | S-M0-06: `src/subledger/data/**`, `tests/data/**` | S-M0-08: `src/subledger/jobs/**`, `tests/jobs/**` |
| 6 | S-M0-07: `src/subledger/scoring/**`, `tests/scoring/**` | S-M0-12: `src/subledger/registry/**`, `src/subledger/hardware/**`, `tests/registry/**`, `tests/hardware/**` |
| 7 | S-M0-10: `src/subledger/api/**`, `src/subledger/cli/**`, `src/subledger/surfaces/**`, `src/subledger/__main__.py`, `tests/cli/**`, `tests/surfaces/**` | none |
| 8 | S-M0-11: `tasks/examples/classify-expense/**`, `tools/synth_classify/**`, `tests/e2e/**` | none |

No path appears twice. `src/subledger/testing/` is shared by directory only: each file has one owner
(`__init__.py` S-M0-01, `project.py` S-M0-04, `fake_backend.py` S-M0-09). `tools/spec_check` rule SC-09 fails CI
if two slice files claim overlapping paths.

Rules for a parallel pair: neither slice imports the other. A slice that needs a change in a file it
does not own stops and reports. A pair is merged one at a time, the one with fewer dependents first.

## The M0 gate (S-M0-11)

The gate passes when all of these hold on a clean checkout (CI, Linux and macOS, Python 3.12, `uv sync --extra dev --extra train --locked`):

1. `pytest -m e2e` passes. It runs the real CLI as a subprocess through the flow in SPEC-004 section 1.6.
2. The flow ends with `eval run` ok, `gate.passed` true, `evidence` `smoke`, `promotable` false.
3. `model promote` on that run exits 4 with `E_GATE_EVIDENCE_NOT_REAL`.
4. A run against a backend with `data_leaves_machine = true` exits 8 and leaves nothing behind.
5. No holdout row text is found anywhere in the project directory.
6. Every cost value is the string `"0.000000"` or integer 0, the ledger verifies, and no money or metric field is a float.
7. Two runs with the same seeds give the same `dataset_hash`, `metrics_bp` and `report_id`.
8. `pytest -m "not e2e and not slow"`, `ruff`, `pyright` (strict) and `python -m tools.spec_check` all pass.
9. The Opus gate review of the whole M0 diff records no open finding with severity above `low`
   (findings follow the review template under `reviews/`).

## Definition of done for M0

- All 12 slices merged, each with its slice review closed.
- Every M0 REQ has an AC, and every AC test exists and passes. Spec statuses move from `draft` to `built`
  for SPEC-001 to SPEC-010 and for the M0 parts of SPEC-013, in the commit that merges the last slice.
- The gate above passes.
- `docs/risks.md` is updated for every finding closed as accepted risk.
- The hand-back notes of all builders are read, and every spec ambiguity they list is either fixed in the
  spec or recorded as an open question with an owner.
- Nothing from M1 or later exists in `src/`.

## Build and review protocol

1. Before a slice starts: the specs it cites have status `accepted`, its open questions are answered or deferred in writing, and its dependencies are merged.
2. Builder (Sonnet 5.5) gets the slice file and the specs it cites. It writes tests from the ACs first, then the code.
3. Slice review (Sonnet) checks the diff against the slice file only: REQs covered, ACs present, owned paths only, no spec edits.
4. The coordinator merges, runs the full suite and `spec_check`, and starts the next wave.
5. Fixes go back to the same builder by message. A fix that touches a path the slice does not own goes to the owner's slice instead.
6. After S-M0-11: Opus gate review of the full M0 diff against the specs and the brief's hard constraints.

## Risks watched

| Risk | What we watch in M0 | Where it is handled |
|---|---|---|
| [RISK-01](../../docs/risks.md#risk-01) Synthetic-to-real gap | The gate result is labelled smoke and cannot be promoted. Training rows must pass the production `input_schema`. | REQ-006-03, REQ-007-14, REQ-007-16, REQ-004-15 |
| [RISK-02](../../docs/risks.md#risk-02) Holdout leakage | Single read site, protected store outside the project, aggregate-only reports, class suppression, eval quota. Residual: same-OS-user reads. | REQ-001-28, REQ-006-13, REQ-007-01 to REQ-007-05, REQ-013-21 |
| [RISK-03](../../docs/risks.md#risk-03) Budget overrun | Reservation with 30% buffer, three-level cap, worker enforces cap, `quote_error_bp` recorded. | REQ-008-04 to REQ-008-13 |
| [RISK-04](../../docs/risks.md#risk-04) Real data leaks | Privacy check before any estimate, fail closed, backend flag with no default. | REQ-002-22 to REQ-002-24, REQ-008-03, REQ-009-02, REQ-004-16 |
| [RISK-06](../../docs/risks.md#risk-06) Scope sprawl | One backend, one recipe, no daemon, no server. Slices S-M0-03, 08 and 10 are watched for size. | PLAN scope list |
| [RISK-08](../../docs/risks.md#risk-08) Hardware variance | `local-cpu` pins single-thread math. Byte equality claimed only on the same machine. | REQ-009-12 |
| [RISK-13](../../docs/risks.md#risk-13) Weak checks | `uncovered_fields` and `checks_pass_rate` shown in every report. | REQ-005-18, REQ-007-10 |
| [RISK-14](../../docs/risks.md#risk-14) Backend drift | One JobSpec and one conformance suite from day one. | REQ-009-21 |

## Decisions the specs made that the brief left open

These are recorded for the plan review. Each is also in the spec named.

- Classify ladder has an extra `classical` rung (feature-hashed linear model) so M0 runs on CPU without torch. SPEC-004, Q-004-1.
- Money in USD cost is integer micro-USD; the envelope's `cost_usd` is a 6-place decimal string. SPEC-002.
- Metrics and gate thresholds are integer basis points. SPEC-007.
- Splits are by hash bucket in whole percents, with optional group-by. Holdout rows go straight to the protected store at import. SPEC-006.
- The ledger, approvals, champions and holdout evaluations live in a protected SQLite file outside the project. SPEC-001.
- Job runner follows ADR-015 (detached worker per job) with two small departures. SPEC-008, Q-008-3.
- The CLI framework is Typer, per ADR-013. SPEC-001, SPEC-013.
- Exit code 1 for uncaught exceptions. SPEC-002, Q-002-1.
- A core API layer (`subledger.api`) sits between services and surfaces. SPEC-013.
- MCP in M0 is a tool manifest with tests, not a server. SPEC-013.

## Open items that must be settled before the first slice starts

Q-001-1 (ADR-013 accepted), Q-002-1 (exit code 1), Q-004-1 (classical rung), Q-008-2 and Q-008-3
(ADR-015 wording), Q-009-1 (worker model), Q-013-1 (Typer). Each is a one-line decision by the coordinator.
