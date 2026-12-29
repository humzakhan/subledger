# ADR-026 Typed blocks and static pipelines, built in house

- Status: proposed (the owner asked for the build on 2026-12-28; acceptance is pending)
- Date: 2026-12-28
- Deciders: project owner
- Serves: OUT-01, OUT-02
- Related: ADR-005, ADR-006, ADR-015, ADR-021, SPEC-015, `plans/match-and-pipelines/PLAN.md`
- Amends: ADR-015 (one run may own several jobs in an order that a pipeline file gives)

## Context

`run start` trains in one fixed order. The owner wants an outside coding agent to choose tools and
run them in any valid order, for classifiers, matchers and rerankers.

## Options considered

| Option | For | Against |
|---|---|---|
| A. A small typed core on `graphlib`, Pydantic and Parquet | Holdout, privacy and receipt rules sit in the core | We maintain it |
| B. Adopt Kedro or Hamilton | Mature graph execution | No holdout, privacy, quota or receipt rules. They would be hooks around another executor |
| C. Tool calls that edit a graph step by step | Easy for a chat agent | Half-built state on the server. Hard to compare, hash or repeat |

## Decision

Take option A.

1. A pipeline is a YAML file. It is checked as a whole before anything trains.
2. A block has typed inputs and outputs, a config model and a version. Its order is the caller's choice.
3. A pipeline is a static graph with no cycles. Loops, conditions and schedules are out.
4. A pipeline file never sets a gate, metric, privacy class, limit, split or check. The task owns those.
5. Scoring and promotion are not blocks.
6. `run start` stays as it is.

## Consequences

- A new package `subledger.pipelines` sits below `scoring` and above `jobs`.
- A test proves that a composed Classify run predicts the same as `run start`.
