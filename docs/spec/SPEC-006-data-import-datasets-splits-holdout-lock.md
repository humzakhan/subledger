# SPEC-006 Data import, datasets, splits, holdout lock

- ID: SPEC-006
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0
- Built by: S-M0-06

This spec turns a labelled file into dataset versions, splits it
deterministically and puts the holdout out of reach of agents.

Decisions behind this spec: [ADR-003](../adr/ADR-003-project-dir-storage.md),
[ADR-006](../adr/ADR-006-code-decides.md).

## 1 Contract

Code: `src/subledger/data/` (`models.py`, `mapping.py`, `importer.py`, `split.py`,
`holdout.py`, `materialize.py`, `profile.py`).

### 1.1 Concepts

- **Import batch = dataset version.** One import of one file gives one immutable dataset version `ds_<16 hex>`. Re-importing the same content gives the same ID and does nothing.
- **Visible rows.** Rows in the train and val partitions. They live in the project directory.
- **Holdout rows.** Rows in the holdout partition. They go to the protected store (SPEC-001) and never touch the project directory.
- **Group key.** `input_hash` when `split.group_by` is empty; otherwise `content_id("gr", [input[f] for f in group_by])`. Rows with the same group key always land in the same partition.
- **Training set.** Formed at `run start` by `materialize` from a list of dataset IDs.

### 1.2 Mapping

```python
class MoneySource(BaseModel):                  # extra="forbid"
    amount_column: str
    currency_column: str | None = None         # exactly one of currency_column / currency_const
    currency_const: str | None = None
    decimal: Literal[".", ","] = "."

class ImportMapping(BaseModel):                # extra="forbid"
    inputs: dict[str, str | MoneySource]       # input_schema property -> column name, or MoneySource for a Money property
    labels: dict[str, str]                     # output_schema property -> column name
```

Default mapping when none is given: each input and label property reads the
column of the same name; a Money property reads column `<name>` for the amount
and column `currency` for the currency.

### 1.3 Import

```python
class ImportRequest(BaseModel):
    task: str
    file: Path                                 # .csv (UTF-8, header row, BOM allowed) or .parquet
    provenance: Literal["real", "synthetic"]   # required, no default
    mapping: ImportMapping | None = None
    strict: bool = False                       # any quarantined row -> E_CHECK_FAILED (exit 3)

class ImportResult(BaseModel):
    ds_id: str
    already_imported: bool
    n_source_rows: int; n_accepted: int; n_duplicates_dropped: int
    n_train: int; n_val: int
    n_holdout_routed: int                      # rows sent to the protected store
    n_holdout_overflow: int                    # holdout-bucket rows after lock, routed to train
    n_quarantined: int; quarantine_by_reason: dict[str, int]
    holdout_locked: bool
```

Per-row pipeline, in order:

1. Read the source row. Apply the mapping. Missing column: the whole import fails with `E_VALIDATION` naming the columns. Extra columns are ignored and listed in an `unmapped_columns` warning (names only).
2. Parse Money with `parse_amount` (never float). Failure: quarantine `amount_unparsable`. A Parquet money column of a float type: the whole import fails with `E_MONEY_FLOAT`.
3. Validate the input object against `input_schema`. Failure: quarantine `schema_invalid`. This keeps training rows in the same form as production rows.
4. Run the task's `label` checks (SPEC-005). First failing check code becomes the reason: quarantine `<check code>`, for example `label_not_in_set`.
5. Compute `input_hash = content_id("in", input)`, `label_hash = content_id("lb", label)`, `row_id = content_id("row", {"i": input_hash, "l": label_hash})`.
6. Drop exact duplicates (same `row_id`) within the file. Two rows with the same `input_hash` and different `label_hash`: quarantine both as `label_conflict`.
7. Compute the group key. If it is in `holdout_group_keys(task)`: quarantine `holdout_duplicate`.
8. Assign a partition (section 1.4). Holdout partition and holdout not locked: append to the protected store. Holdout partition and locked: route to train and count `n_holdout_overflow`, with a `holdout_locked_overflow` warning. Otherwise write to `rows.parquet`.

`ds_id = content_id("ds", {"task": task, "provenance": provenance, "rows": sorted([row_id for every accepted row])})`.
Accepted rows include holdout-routed rows, so the ID changes when any row
changes, while the holdout content stays out of the project directory.

### 1.4 Split

```python
def bucket(seed: int, group_key: str) -> int:    # int(sha256(f"{seed}:{group_key}").hexdigest()[:8], 16) % 100
def partition(b: int, split: SplitSpec) -> Literal["train", "val", "holdout"]:
    # b < train -> train ; b < train + val -> val ; else holdout
```

Vector: `bucket(1337, "row1") == 47`, so with 70/15/15 it is `train`.
All integer arithmetic. No shuffling, no random module, no floats.

### 1.5 Files written by import

```
data/<task>/<ds_id>/manifest.json
data/<task>/<ds_id>/rows.parquet        columns: row_id, split ("train"|"val"), input_json, label_json, input_hash, label_hash, group_key, source_row
data/<task>/<ds_id>/quarantine.parquet  columns: source_row (int), reason_code (str), field (str|null)  -- no row values
```

```json
{"ds_id": "ds_...", "task": "classify-expense", "task_version": 1, "task_spec_hash": "ts_...",
 "provenance": "synthetic", "source_file_name": "stmt.csv", "source_file_sha256": "<64 hex>",
 "mapping": {}, "split": {"train": 70, "val": 15, "holdout": 15, "seed": 1337, "group_by": []},
 "counts": {"source_rows": 0, "accepted": 0, "train": 0, "val": 0, "holdout_routed": 0, "holdout_overflow": 0, "quarantined": 0, "duplicates_dropped": 0},
 "quarantine_by_reason": {}, "created_at": "2026-12-21T06:00:00Z"}
```

### 1.6 Holdout lock

```python
class LockRequest(BaseModel): task: str
class LockResult(BaseModel):
    task: str; n_rows: int; holdout_hash: str; evidence: Literal["real", "smoke"]
    missing_labels: list[str]                  # Classify: labels with zero holdout rows (names only)
```

Lock rules: needs `n_rows >= gate.min_holdout_rows` (else `E_HOLDOUT_TOO_SMALL`);
records the task's `split` block in the holdout state; emits a
`holdout_class_missing` warning when `missing_labels` is not empty; locking an
already locked holdout returns the same result with no change. After the lock,
an import whose task `split` differs from the recorded one fails with `E_VALIDATION`.

### 1.7 Materialize and profile

```python
class MaterializedSets(BaseModel):
    train_path: Path; val_path: Path           # runs/<run_id>/inputs/{train,val}.parquet
    n_train: int; n_val: int
    dataset_ids: list[str]
    dataset_hash: str                          # content_id("dh", {"train": sorted row_ids, "val": sorted row_ids})
    train_sha256: str; val_sha256: str         # sha256_file of the two files
    n_conflicts_dropped: int

def materialize(project: Project, task: str, dataset_ids: Sequence[str], out_dir: Path) -> MaterializedSets
def profile_dataset(project: Project, task: str, dataset_id: str) -> DatasetProfile
```

`materialize` unions the visible rows of the datasets, removes duplicate
`row_id`s, drops every row of an `input_hash` that has two different labels
across datasets (counted in `n_conflicts_dropped`), drops rows whose group key is
in `holdout_group_keys`, sorts by `row_id` and writes Parquet. Output columns:
`row_id, input_json, label_json`.

`DatasetProfile` holds: `n_rows_visible`, `n_train`, `n_val`, `n_holdout_routed`
(a total only), `label_counts` (train and val rows only), `quarantine_by_reason`,
`provenance`. It never holds holdout label counts.

### 1.8 Operations

| Operation | Request | Response | Mutating | Costly |
|---|---|---|---|---|
| `data.import` | `ImportRequest` | `ImportResult` | yes | no |
| `data.lock-holdout` | `LockRequest` | `LockResult` | yes | no |
| `data.profile` | `{task, dataset}` | `DatasetProfile` | no | no |
| `data.list` | `{task}` | list of `{ds_id, provenance, n_rows, n_quarantined, created_at}` | no | no |

## 2 Requirements

- **REQ-006-01** `[M0 · S-M0-06]` `data.import` MUST accept a UTF-8 CSV with a header row (BOM allowed) and a Parquet file, and MUST fail with `E_VALIDATION` for any other format or a CSV with no header.
- **REQ-006-02** `[M0 · S-M0-06]` With no mapping, `data.import` MUST use same-name columns, and when a mapped or default column is missing it MUST fail with `E_VALIDATION` naming every missing column and import nothing.
- **REQ-006-03** `[M0 · S-M0-06]` `data.import` MUST validate each row's input against `input_schema` and quarantine a failing row with reason `schema_invalid`.
- **REQ-006-04** `[M0 · S-M0-06]` `data.import` MUST parse Money text with `parse_amount`, MUST quarantine an unparsable amount as `amount_unparsable`, and MUST fail with `E_MONEY_FLOAT` when a Parquet money column has a float type.
- **REQ-006-05** `[M0 · S-M0-06]` `data.import` MUST run the task's `label` checks and quarantine a failing row under the code of the first failing check, and with `strict` set it MUST return `E_CHECK_FAILED` when any row is quarantined, and in every case it MUST emit a `quarantined_rows` warning with the count when any row is quarantined.
- **REQ-006-06** `[M0 · S-M0-06]` `data.import` MUST drop exact duplicate rows within a file, counting them in `n_duplicates_dropped`, and MUST quarantine every row of an input that has two different labels as `label_conflict`.
- **REQ-006-07** `[M0 · S-M0-06]` `ds_id` MUST be computed as in section 1.3, and importing the same file twice MUST return the same `ds_id` with `already_imported` true, a `already_imported` warning, and no file under `data/` rewritten.
- **REQ-006-08** `[M0 · S-M0-06]` `data.import` MUST require `provenance` and MUST record it in the manifest and, per row, on every holdout row it appends.
- **REQ-006-09** `[M0 · S-M0-06]` The manifest MUST contain exactly the keys shown in section 1.5, and the quarantine file MUST contain only the columns `source_row`, `reason_code`, `field`.
- **REQ-006-10** `[M0 · S-M0-06]` `bucket` and `partition` MUST return the vector in section 1.4 and MUST assign every bucket 0 to 99 to exactly one partition for a 70/15/15 split and for a 1/1/98 split.
- **REQ-006-11** `[M0 · S-M0-06]` With `split.group_by` set, rows with equal values in those fields MUST receive the same partition.
- **REQ-006-12** `[M0 · S-M0-06]` Importing a second file MUST NOT change the partition of any row that was in the first file.
- **REQ-006-13** `[M0 · S-M0-06]` After an import, no file under the project directory MUST contain any holdout row's input text or label text, and the protected store MUST contain them.
- **REQ-006-14** `[M0 · S-M0-06]` After `data.lock-holdout`, a holdout-bucket row MUST be routed to train with the `holdout_locked_overflow` warning, MUST NOT be appended to the protected holdout, and the holdout row count MUST NOT change.
- **REQ-006-15** `[M0 · S-M0-06]` `data.import` MUST quarantine a row of any bucket whose group key is already in the protected holdout, with reason `holdout_duplicate`.
- **REQ-006-16** `[M0 · S-M0-06]` `data.lock-holdout` MUST fail with `E_HOLDOUT_TOO_SMALL` when `n_rows` is below `gate.min_holdout_rows`, MUST return `n_rows`, `holdout_hash`, `evidence` and `missing_labels` only, and MUST be idempotent.
- **REQ-006-17** `[M0 · S-M0-06]` After the lock, `data.import` MUST fail with `E_VALIDATION` when the task's `split` block differs from the one recorded at lock.
- **REQ-006-18** `[M0 · S-M0-06]` `data.import` with `dry_run` MUST return the counts it would produce and MUST leave the project directory and the protected store byte-identical.
- **REQ-006-19** `[M0 · S-M0-06]` `materialize` MUST return only train and val rows, MUST drop rows with a group key in the protected holdout, MUST drop all rows of an input with conflicting labels across datasets, and MUST produce byte-identical files and the same `dataset_hash` for the same dataset IDs in any order.
- **REQ-006-20** `[M0 · S-M0-06]` `profile_dataset` MUST return `label_counts` over train and val rows only and MUST NOT include any per-label count of holdout rows.
- **REQ-006-21** `[M0 · S-M0-06]` Warnings, errors and log lines from the data operations MUST contain counts, IDs, column names and reason codes only, and MUST NOT contain any cell value from the source file.
- **REQ-006-22** `[M0 · S-M0-06]` `data.import` MUST take the project lock for its whole run, so two concurrent imports of the same file produce one dataset and no corrupt files.

## 3 Acceptance

- **AC-006-01** `[REQ-006-01]` `tests/data/test_import.py::test_req_006_01_formats`
- **AC-006-02** `[REQ-006-02]` `tests/data/test_import.py::test_req_006_02_default_mapping_and_missing_columns`
- **AC-006-03** `[REQ-006-03]` `tests/data/test_import.py::test_req_006_03_schema_invalid_quarantined`
- **AC-006-04** `[REQ-006-04]` `tests/data/test_import.py::test_req_006_04_money_parse_and_float_parquet`
- **AC-006-05** `[REQ-006-05]` `tests/data/test_import.py::test_req_006_05_label_checks_and_strict`
- **AC-006-06** `[REQ-006-06]` `tests/data/test_import.py::test_req_006_06_duplicates_and_conflicts`
- **AC-006-07** `[REQ-006-07]` `tests/data/test_import.py::test_req_006_07_reimport_is_noop`
- **AC-006-08** `[REQ-006-08]` `tests/data/test_import.py::test_req_006_08_provenance_required_and_recorded`
- **AC-006-09** `[REQ-006-09]` `tests/data/test_import.py::test_req_006_09_manifest_and_quarantine_columns`
- **AC-006-10** `[REQ-006-10]` `tests/data/test_split.py::test_req_006_10_bucket_vector_and_total_partition`
- **AC-006-11** `[REQ-006-11]` `tests/data/test_split.py::test_req_006_11_group_by_same_partition`
- **AC-006-12** `[REQ-006-12]` `tests/data/test_split.py::test_req_006_12_stable_across_imports`
- **AC-006-13** `[REQ-006-13]` `tests/data/test_holdout.py::test_req_006_13_no_holdout_text_in_project_dir`
- **AC-006-14** `[REQ-006-14]` `tests/data/test_holdout.py::test_req_006_14_overflow_after_lock`
- **AC-006-15** `[REQ-006-15]` `tests/data/test_holdout.py::test_req_006_15_holdout_duplicate_quarantined`
- **AC-006-16** `[REQ-006-16]` `tests/data/test_holdout.py::test_req_006_16_lock_rules_and_result_shape`
- **AC-006-17** `[REQ-006-17]` `tests/data/test_holdout.py::test_req_006_17_split_change_after_lock_refused`
- **AC-006-18** `[REQ-006-18]` `tests/data/test_import.py::test_req_006_18_dry_run_changes_nothing`
- **AC-006-19** `[REQ-006-19]` `tests/data/test_materialize.py::test_req_006_19_materialize_rules`
- **AC-006-20** `[REQ-006-20]` `tests/data/test_profile.py::test_req_006_20_profile_has_no_holdout_label_counts`
- **AC-006-21** `[REQ-006-21]` `tests/data/test_import.py::test_req_006_21_messages_carry_no_cell_values`
- **AC-006-22** `[REQ-006-22]` `tests/data/test_import.py::test_req_006_22_concurrent_imports_one_dataset`

## 4 Failure modes

- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Rows must pass `input_schema` at import (REQ-006-03), so training inputs have the production form. Provenance is mandatory and flows to the holdout evidence class (REQ-006-08, SPEC-001 REQ-001-27).
- [RISK-02](../risks.md#risk-02) Holdout leakage. Holdout rows never enter the project directory (REQ-006-13). Duplicates and group members are dropped (REQ-006-15, REQ-006-19). The split cannot change after lock (REQ-006-17). Holdout rows exist before the lock only so that data can arrive in several files; the lock freezes the set.
- [RISK-12](../risks.md#risk-12) Labelling bottleneck. Quarantine keeps bad labels out and keeps a count by reason, so a user can see how much of a file was unusable.
- [RISK-04](../risks.md#risk-04) Real data leaks. Quarantine files hold no values (REQ-006-09). Messages hold no cell values (REQ-006-21).
- Class missing from holdout. Lock still succeeds and returns `missing_labels`, so the human decides. A gate on a class that has no holdout rows would be meaningless, so the scorer reports it as unscored (SPEC-007).
- Near-duplicate rows (for example the same vendor with different amounts) can sit in train and holdout. That is realistic for a vendor-heavy ledger, and `split.group_by` lets a task group by vendor when it does not want it.
- Split percentages too small to give `min_holdout_rows`. `data.lock-holdout` fails before any training starts (REQ-006-16).
- Parquet written by another tool with a different Money layout. The mapping says which columns carry the amount and currency. Float money columns are refused (REQ-006-04).

## 5 Out of scope

- Importing PDFs, scans or statements (M1 parsers).
- Stratified splits and time-based splits.
- Active learning and human labelling UI (M4 and later).
- Incremental label corrections (`data correct`, M1).
- Teacher labelling (SPEC-011).
- `designated` evidence (SPEC-007 Q-007-1).

## 6 Open questions

- **Q-006-1** Should the holdout be locked automatically at the first `run start`? M0 requires an explicit `data lock-holdout` (REQ-013-16). Owner: coordinator. Due: M1 planning.
- **Q-006-2** Should `data.import` accept a directory of CSVs? Owner: coordinator. Due: M1.
