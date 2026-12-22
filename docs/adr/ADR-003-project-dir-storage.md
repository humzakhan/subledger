# ADR-003 Project-directory storage: Parquet, SQLite index, content hashes

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, sections 6 and 7)
- Serves: OUT-03, OUT-04, OUT-06
- Related: ADR-001, ADR-006, ADR-015

## Context

Subledger needs reproducible runs, immutable datasets, local-only storage and no
server to run. Lineage (OUT-04) needs exact identities for data. Holdout labels,
scorer state and the budget ledger need to be out of reach of the engineer agent
(ADR-006). Users work on laptops and may back up or move a project directory.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Project directory: Parquet datasets named by content hash, per-run files, one SQLite index, DuckDB reading Parquet. Separate protected store | Files are inspectable, diffable and portable. Immutable versions make lineage cheap. Parquet is compact and typed. DuckDB profiles large data without loading it. SQLite is robust and needs no server | Two stores to keep consistent. Single-writer limit on SQLite (acceptable with WAL and one core process). The protected store needs path rules |
| B. SQLite only | Simple | Large datasets and analytical queries are awkward. Immutable versioning is manual |
| C. DuckDB only | Fast analytics | Weaker as a transactional state store. A single-file database is not content-addressable per dataset |
| D. Postgres or another server | Concurrent writers, rich queries | A server to install and run. Against "no platform before proof" and local-first simplicity |
| E. JSON or CSV files | Very simple | No types, large, slow, ambiguous money and dates |
| F. Table formats (Delta, Iceberg) | Versioning built in | Heavy for a single-user, single-machine tool |

## Decision

Use a **project directory**:

```
project.toml
tasks/<name>/task.yaml
data/<dataset>/<content-hash>.parquet          immutable versions
runs/<run-id>/{config.json, predictions.parquet, metrics.json, events.jsonl, cost.json}
.subledger/index.sqlite                        one SQLite index
```

- Dataset versions and task spec versions are identified by content hash.
  Re-importing the same content is a no-op.
- DuckDB reads Parquet in place. It is not the system of record.
- Holdout labels, scorer state, the budget ledger and approval records live in a
  **separate protected store** outside the project directory (the rule for its
  location is in SPEC-001).
- Money columns are integer minor units plus a currency column (ADR-004).

## Consequences

- Reproducibility follows from immutability plus hashes (OUT-04).
- A project can be copied, backed up and diffed. Copying it does not copy the
  holdout. Restoring a holdout from backup is a separate, deliberate step.
- Concurrency: one core process writes the SQLite index at a time (WAL mode).
  Job workers report through `events.jsonl` and the core reconciles
  (ADR-015). SPEC-001 and SPEC-008 define the exact protocol.
- A migration mechanism is needed for the index schema and the file layout
  version (a `layout_version` in `project.toml`).
- Storage grows with every dataset version. A retention and prune command is
  needed, and must never prune a version a champion's lineage references.
