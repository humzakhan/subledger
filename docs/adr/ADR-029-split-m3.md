# ADR-029 Build pipelines and Match before the rest of M3

- Status: proposed (the owner asked for the build on 2026-12-28; acceptance is pending)
- Date: 2026-12-29
- Deciders: project owner
- Serves: OUT-02, OUT-03
- Related: ADR-005, ADR-021, ADR-026, ADR-027
- Extends: ADR-021

## Context

Milestone M3 holds five presets, the Match and Detect shapes, pipelines and the first cloud backend. The owner asked for
pipelines and matching first. They need no cloud backend and no money. ADR-021 decision 5 limits a custom recipe to Classify until
another shape is built, and asks for an ADR for each new shape.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Build all of M3 at once | One review of the milestone | Pipelines wait for presets and a paid backend |
| B. Two parts: pipelines and Match first, the rest later | A usable engine now, with no spending | M3 stays open for longer |

## Decision

Take option B.

1. Part one holds the slices S-M3-00 to S-M3-13: pipelines, blocks from plugins, the Match shape, the reranker trainer and chains
   over two tasks.
2. Part two holds the five presets, the Detect shape, the first cloud backend and the full budget ledger.
3. A custom recipe may use the Match shape as well as Classify. ADR-027 is the ADR for that shape.
4. M3 closes only when both parts meet the exit criteria of the roadmap. Part one alone meets none that needs a real holdout.

## Consequences

- The shape set stays open until part two.
- No result of part one is evidence for a real matching task. S-M3-12 needs labels from the owner.
- A pipeline carries the privacy class of all its tasks now. It carries a budget only when a paid backend exists.
