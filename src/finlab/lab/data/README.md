# Local JSONL dataset registry

`python -m finlab.lab.data --help` exposes register, patch, materialize,
sample, leakage and show. Run with the locked core environment (PyYAML required).
All console results are aggregates. Detailed manifests/receipts stay local.

The default registry is `lab_root()/registry`. `--registry` overrides it, but
real-derived registries must remain under `lab_root()`. `--fictional` explicitly
asserts every input is fictional and permits a temporary registry. Never use it
to move real data outside the private lab. Shared `check_path` guards all input
and artifact paths; holdout rows/splits are refused, with no gate bypass.
This is an operator assertion, not a private-data classifier or OS isolation.

## Worked fictional example

Create `fictional.jsonl` locally (one JSON object per line):

```jsonl
{"id":"a","group":"g1","split":"train","category":"food","description":"FICTIONAL SHOP"}
{"id":"b","group":"g2","split":"eval","category":"fees","description":"FICTIONAL FEE"}
```

Create `patch.yaml`:

```yaml
- op: filter
  where: {category: obsolete}
- op: relabel
  where: {category: food}
  field: category
  value: groceries
- op: augment
  where: {split: train}
  field: description
  function: truncate
  length: 10
  seed: 42
```

Use an empty temporary directory for REGISTRY:

```sh
python -m finlab.lab.data --registry REGISTRY --fictional register demo v1 fictional.jsonl
python -m finlab.lab.data --registry REGISTRY --fictional patch demo v1 v2 patch.yaml
python -m finlab.lab.data --registry REGISTRY --fictional materialize demo v2
python -m finlab.lab.data --registry REGISTRY --fictional sample demo v2 tiny --n tiny --seed 42 --stratify category --split train
python -m finlab.lab.data --registry REGISTRY --fictional sample demo v2 eval --n full --seed 42 --stratify category --split eval
python -m finlab.lab.data --registry REGISTRY --fictional leakage demo tiny demo eval
```

## Contract and bounds

Manifests live at `datasets/<name>/<version>.json`; versions cannot be overwritten
with different content. Canonical JSONL snapshots live at `objects/<sha256>.jsonl`.
Registration records both the raw base file hash and canonical object hash,
row count, ID/group/split fields. Materialization is eager at registration/patch
and reused by content hash. It returns the cached path through the Python API;
the CLI prints counts only. Objects are verified before consumption. Publication
uses flushed staging files and atomic no-overwrite hard links (same local volume).
Failed operations can leave unreferenced immutable objects, never a partial version.

Patches are ordered lists in safe-loaded YAML or JSON. `where` is a conjunction
of top-level exact field/value matches; an empty predicate matches all rows.
Filter removes matches. Relabel uses `field` plus `value`/`where`, or `values`
(an explicit string row-ID to value map). Unknown IDs are ignored. Add uses
`path` to a JSONL file. IDs must be unique; ID/group/split relabeling is refused.
Add cannot move an existing group to another split. Augment uses a closed pure
function registry: `case` (`mode: upper|lower`), `truncate` (`length`), or `prefix`
(`prefix`). An integer seed is required and participates in derived-ID identity;
these three functions themselves use no randomness. Derived rows retain group
and split. Receipts include operation/parameters, parameters hash, input/output
hashes, dropped/changed/added counts, zero split moves and code version.

Sampling accepts integer targets, `tiny=100`, `pilot=1000`, or `full`. A disk-backed
group inventory assigns proportional stratum targets and greedily accepts groups
in seeded SHA256 order if they improve distance to the target (ties accepted).
The actual size can differ from the requested target. Groups spanning strata
are refused; choose a group-level stratum. Only the registered group field is
accepted. The derived version records algorithm, parent hash, seed, population
and selected counts. Output retains source order. Leakage counts distinct shared
row and group IDs and exits 1 if either overlaps; zero overlaps exits 0.

Rows and metadata are limited to 4 MiB each; patches to 100 operations. Identity
fields are nonempty strings, bounded to 4,096 characters. JSONL streams and SQLite
indexes use bounded RAM; scratch disk (inside the registry) and elapsed time scale with input size.
Operators must provision disk space; there is no global disk quota or automatic
object garbage collection. Metadata and patch maps must fit the metadata bound.
No model training, temporal-cut selection, gold certification, content-duplicate
inference, or sample weighting is implemented. Group correctness remains the
operator's responsibility. Registry hashes support provenance, not financial truth.
