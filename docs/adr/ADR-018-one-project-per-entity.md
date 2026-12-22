# ADR-018 One project per entity

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D13)
- Serves: OUT-01, OUT-03
- Related: ADR-003, ADR-017, RISK-04, R-01 (F-01-15)

## Context

A practice has many clients. Each client has its own chart of accounts, vendors
and history, so a categorisation label set means something only for one set of
books. The v0.1 design had tasks, datasets and a holdout with no entity key. It
did not say whether a task, a holdout or a champion is per client or shared
(F-01-15).

## Options considered

| Option | For | Against |
|---|---|---|
| A. One project is one bookkeeping entity (a client's books). Several clients means several projects | Simple. Privacy, holdout, budget and champion boundaries match the real boundary. No cross-client leakage by construction | A practice with many clients runs many projects. Sharing across clients is explicit, not automatic |
| B. One project with an `entity` key on every row, task and model | One place for a practice | Every split, holdout, check and privacy decision needs entity logic. Leakage between clients is easy |
| C. Ignore entities | Least work | Wrong for the target user |

## Decision

Take option A. A **project is one bookkeeping entity**: the books of one client
or business. Its project directory, protected store, tasks, datasets, holdouts,
budget and champions belong to that entity alone.

- A practice with several clients has several projects. The CLI and desktop app
  list and switch between them.
- Data is not pooled across projects. Pooling would be an explicit, human-approved
  operation that creates a new dataset with the most restrictive privacy class and
  group-aware splits by entity. It is not planned before M3.
- A preset is entity-independent. Its task spec, checks and recipe are copied into
  each project. Its trained models are per project, because chart of accounts and
  vendors differ.
- A model pack exported from a project carries the entity's lineage but no data
  (M7). Importing it re-scores on the importing project's holdout.

## Consequences

- SPEC-001 records the rule before M1. `project.toml` carries a `project_id` and an
  optional entity label, used for display only.
- Privacy class and budget are per project, so there is no cross-client cost or
  data leak through shared state.
- A starter or shared model across clients is a baseline to be re-scored, never a
  result for a new entity.
- The planner and the scorer do not need an entity key.
