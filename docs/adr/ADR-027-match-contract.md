# ADR-027 Match: cases, links and units

- Status: proposed (the owner asked for the build on 2026-12-29; acceptance is pending)
- Date: 2026-12-29
- Deciders: project owner
- Serves: OUT-02, OUT-03
- Related: ADR-004, ADR-005, ADR-019, SPEC-003, SPEC-004, SPEC-006, `plans/match-and-pipelines/PLAN.md`
- Amends: ADR-019 (its payee unit, comparators and increment apply to Classify only)

## Context

Match decides which records belong together. Most candidate pairs are not matches, so the accuracy
of pairs misleads. It also hides missed candidates and one-to-one conflicts.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Cases with links | Measures missed and wrong links. Keeps a case in one split | Needs its own scorer |
| B. Pairs labelled `match` or `no_match` in Classify | No new shape | The faults named in the context |

## Decision

Take option A.

1. One example is a **case**: a closed set of records. Its label is its set of links.
2. A person must have reviewed every record in a case. A record with no match says `none`.
3. A whole case is in one split. With a time split, a case is dated by its latest record.
4. The first cardinality is `one_to_one`: a link joins exactly two records, and a record has at most one link.
5. A **unit** is a set of records in one case that are joined by a true link or by equal values of
   `unit_fields`. Money compares by absolute minor units and currency. The model never affects a unit.
6. `min_holdout_rows` counts records. `min_units` counts units that hold a true link.
7. Metrics are `unit_precision` and `unit_recall`. The primary metric is `unit_recall`. The scorer slice
   defines the other gate inputs with worked examples before it is built.

Worked example of units. One case has A −100 USD, B +100 USD, C −100 USD and D +40 USD. A and B are
linked. A, B and C share an absolute amount, so they are one unit. D is a second unit. The case has
two units, and one of them holds a true link.

## Consequences

- The import groups source rows into cases. The carve, seal and split code keeps its form.
- Labelling is slower, because every record in a case is read.
