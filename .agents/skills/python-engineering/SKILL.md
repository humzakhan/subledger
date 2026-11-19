---
name: python-engineering
description: Design, implement, or review Python package, CLI, dependency, typing, SQLite, and resource-management changes in Finance Models Lab. Use for engineering work in src/finlab or its toolchain; use domain skills for financial rules and dataset decisions.
---

# Python engineering

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md) and the affected module's boundary in
[architecture](../../../docs/architecture.md). The bootstrap is placeholders;
implementation needs a later task. This skill does not authorize execution.

## Procedure

1. Inspect the concrete request, source, dependencies, and existing edits. Identify
   the boundary to change and its explicit inputs/results. Preserve unrelated work.
2. Keep one package with narrow typed interfaces and explicit error states. Avoid
   import-time side effects, global mutable clients, and heavyweight PDF/OCR/model
   imports in the CLI. Validate untrusted boundary input before transformation.
3. Use Python 3.12 APIs and the locked toolchain. Changes to dependencies require
   an intentional `pyproject.toml` and `uv.lock` update. OCR dependencies remain
   optional with explicit CPU sources; don't add services for speculative scale.
4. Close files, clients, pages, cursors, and executors deterministically. Stream
   large inputs; bound bytes/pages/pixels/pending tasks and native thread counts.
   A wait timeout is not worker termination. Python 3.12 has no executor map
   `buffersize` argument. Design cleanup before parallel processing.
5. Optimize only from a measured bottleneck. Distinguish Python allocations from
   native process RSS, cold start from steady state, and total memory from a single
   worker. Report the input size, tool/backend versions, and method with results.
6. Use parameterized SQLite SQL, short explicit transactions, coordinator-owned
   writes, verified immutable artifacts, and consistent snapshot backups. Do not
   invent these facilities in a placeholder module.
7. Check [development permissions](../../../docs/development.md) before validation.
   When execution is authorized, select meaningful behavior checks plus configured
   lint/types; otherwise report authoring checks and unexecuted checks separately.

## Deliverable

A small reviewable change or design with paths, boundary behavior, resource/error
handling, intentional dependency changes, and exact verification status. Reject
invented test passes, memory claims, or pipeline functionality. Route monetary
semantics to `financial-normalization` and data/split decisions to `dataset-curation`.

## References

Checked 2026-10-08. Read [technology guidance](../../../docs/technology.md) for
the framework/language map; verify APIs against installed versions.

- [Python 3.12 executors](https://docs.python.org/3.12/library/concurrent.futures.html)
- [Python allocation tracing](https://docs.python.org/3.12/library/tracemalloc.html)
- [uv lock and sync](https://docs.astral.sh/uv/concepts/projects/sync/)
- [SQLite backup API](https://www.sqlite.org/backup.html)
