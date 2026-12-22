---
name: subledger-efficiency
description: Use when writing Subledger code that reads or aggregates data, runs queries, writes to SQLite or Parquet, builds lookups or indexes, uses randomness, or must give the same output on every run. Covers DuckDB and Arrow instead of Python row loops and pandas, all-VARCHAR CSV reads, streaming Parquet, one-time index builds, batched SQLite writes, total ORDER BY, sorted iteration, seeded RNG, single-thread math, lazy imports and measuring with perf_counter before optimising. Load for any slice that touches rows, files or reports.
---

# Fast and deterministic

Two goals, one habit. Fast: do set work in the engine, not in a Python loop.
Deterministic: the same input gives the same bytes, so a report hash or a
`dataset_hash` means something (REQ-009-12, REQ-007-15). Most speed bugs and
most order bugs come from the same place: code that walks rows one at a time in
whatever order they arrived.

## Data work

- **Push aggregates and joins into DuckDB SQL or Arrow compute.** Do not loop
  over rows in Python to count, group, join or filter a dataset. Why: the engine
  is orders of magnitude faster and its result does not depend on dict order.
- **No pandas.** It is not a dependency (enforced by ruff `banned-api`).
- **Read CSV as all-VARCHAR** (`all_varchar=true` in DuckDB). Parse money with
  `parse_amount` afterwards. Why: type guessing turns `"007"` into 7 and money
  into floats (ADR-004).
- **Stream Parquet** with column projection and filter pushdown
  (`pyarrow.dataset`, or DuckDB `read_parquet` with `WHERE`). Read only the
  columns you use. Do not `.to_pylist()` a whole table to filter it.
- **Build lookups and indexes once, outside loops.** A `dict` from key to rows,
  or a DuckDB table, built before the loop. The predecessor rebuilt an index
  inside a nested loop (lessons, item 5) and a run took minutes instead of
  seconds.
- **SQLite: one transaction, `executemany`.** Open the transaction, write all
  rows in one `executemany`, commit once. Why: a commit per row costs a disk
  sync each time.

## Determinism

- **Every query that feeds a report, a hash or a file has a total `ORDER BY`.**
  Total means ties are broken by a unique key (for example `ORDER BY ts, row_id`).
  Why: SQL order without `ORDER BY` is not defined and changes between runs.
- **Sort `dict` and `set` iteration before output** (`sorted(d.items())`). Sets
  have no stable order across processes for strings.
- **Seeded randomness is passed in.** Take a `random.Random(seed)` or numpy
  `default_rng(seed)` as an argument. Never use the global state (enforced by ruff
  `banned-api`). Record the seed in the config that is hashed.
- **Single-thread math** for anything that must repeat bit for bit: set
  `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1` and `MKL_NUM_THREADS=1` before the
  numeric library loads (REQ-009-12). Byte equality is claimed on the same
  machine and library versions only.
- **Order must not matter, and a test proves it.** Shuffle the input rows with a
  seeded RNG and check the output is identical (lessons, item 6).
- Floats: compare metrics with a stated tolerance in tests, and store the exact
  integer counts next to every ratio (ADR-019).

## Start-up cost

- **Lazy-import heavy modules in the CLI path.** `duckdb`, `pyarrow`, `numpy`
  and above all `sklearn` are imported inside the function that needs them.
  Why: `subledger commands --json` and `--help` must start fast, and the core
  must import without ML packages (REQ-001-01). `sklearn` outside `backends` is
  enforced by `lint-imports`; the laziness inside `backends` is checked by the
  import test.

## Measure before you optimise

1. Write the simple correct version first.
2. If a slice states a time budget, or something feels slow, write a test that
   times it with `time.perf_counter()` and asserts a budget the spec or the
   slice gives. Do not invent a number. If none is given, record the measurement
   in the hand-back and ask the coordinator.
3. Optimise only when that test fails. Re-run it to show the change helped.
4. Keep the fast version only if the correctness tests still pass unchanged.

An optimisation without a failing budget is added code, added risk and no
proven gain. Do not do it.
