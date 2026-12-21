# SPEC-006 Data carve, import, datasets, splits

- ID: SPEC-006
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0
- Built by: S-M0-04

This spec turns a labelled file into dataset versions, splits it
deterministically and puts the holdout out of reach of agents. The first file
of a task goes through `data carve`, a step a human runs before any agent sees
the file. Later files go through `data import`, which can add training rows and
can never add holdout rows.

Decisions behind this spec: [ADR-003](../adr/ADR-003-project-dir-storage.md),
[ADR-006](../adr/ADR-006-code-decides.md),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (carve, salt, sealed source, non-queryable membership),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md) (time or group splits, `dev` name).

## 1 Contract

Code: `src/subledger/data/` (`models.py`, `mapping.py`, `importer.py`, `split.py`,
`holdout.py`, `materialize.py`; `profile.py` is M1).

### 1.1 Concepts

- **Import batch = dataset version.** One import of one file gives one immutable dataset version `ds_<16 hex>`. Re-importing the same content gives the same ID and does nothing.
- **Visible rows.** Rows in the train and dev partitions. They live in the project directory.
- **Holdout rows.** Rows in the holdout partition. They go to the protected store (SPEC-001) and never touch the project directory.
- **Group key.** `input_hash` when `split.group_by` is empty; otherwise `content_id("gr", [input[f] for f in group_by])`. With method `group`, rows with the same group key always land in the same partition, so vendor near-duplicates stay on one side.
- **Carve.** The one-time, human-run step that splits the first file, writes the holdout rows to the protected store, writes the other rows to a dataset, moves the source file into the protected store's `sealed/` directory, and locks the holdout (freezing gate, metric and split, REQ-001-32). It is the only way holdout rows are written.
- **Salt.** 16 random bytes (hex) made at `project init` and kept in the protected store (`meta.salt`). The split buckets use it. It is never in `task.yaml`, in a manifest or in any output, so a person who holds the source file cannot recompute the holdout for the `group` and `random` methods.
- **Excluded.** A row of a later import that must not be trained on because the frozen split would send it to the holdout, or because its group key matches a holdout row. Only a total count leaves the importer (REQ-006-15).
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
    strict: bool = False                       # M1: any quarantined row -> E_CHECK_FAILED (exit 3)

class CarveRequest(ImportRequest):             # the first file of a task; refused when the task already has a locked holdout
    pass

class ImportResult(BaseModel):                 # also the result of a carve
    ds_id: str
    already_imported: bool
    n_source_rows: int; n_accepted: int
    n_train: int; n_dev: int
    n_holdout: int | None                      # carve only; a total, never per class
    n_excluded: int                            # import only: rows the frozen split or a holdout match removed, for any reason
    n_quarantined: int; quarantine_by_reason: dict[str, int]   # reasons are validity reasons only (schema_invalid, amount_unparsable)
    holdout_locked: bool
    tier: Literal["T0", "T1"]                  # T1 after a carve that moved the source file
    missing_labels: list[str]                  # carve only; Classify labels with zero holdout rows (names only)
```

Per-row pipeline, in order:

1. Read the source row. Apply the mapping. Missing column: the whole import fails with `E_VALIDATION` naming the columns. Extra columns are ignored and listed in an `unmapped_columns` warning (names only).
2. Parse Money with `parse_amount` (never float). Failure: quarantine `amount_unparsable`. A Parquet money column of a float type: the whole import fails with `E_MONEY_FLOAT`.
3. Validate the input object against `input_schema`. Failure: quarantine `schema_invalid`. This keeps training rows in the same form as production rows.
4. Check the label: the label must satisfy `output_schema` (for Classify, be in the label `enum`); failure: quarantine `schema_invalid`. Label checks from SPEC-005 are `[M1]` (REQ-006-05).
5. Compute `input_hash = content_id("in", input)`, `label_hash = content_id("lb", label)`, `row_id = content_id("row", {"i": input_hash, "l": label_hash})`.
6. Exact duplicates and label conflicts are `[M1]` (REQ-006-06). In M0 a repeated `row_id` is kept once.
7. Compute the group key.
8. Assign a partition (section 1.4). **Carve:** holdout rows go to the protected store, the others to `rows.parquet`, then the holdout is locked. **Import after a carve:** a row that the frozen split would send to the holdout, or whose group key matches a holdout row, is dropped and counted in `n_excluded` (REQ-006-14, REQ-006-15); every other row goes to `rows.parquet` as `train` or `dev`.

`ds_id = content_id("ds", {"task": task, "provenance": provenance, "rows": sorted([row_id for every accepted row])})`.
For a carve, accepted rows include the holdout rows, so the ID changes when any
row changes while the holdout content stays out of the project directory. The ID
holds no path and no salt.

### 1.4 Split

The split method comes from the task's `split` block (SPEC-003). The default is `time`.
Splits are `train`, `dev` and `holdout`.

```python
def bucket(salt: str, key: str) -> int:    # int(sha256(f"{salt}:{key}").hexdigest()[:8], 16) % 100
def partition(b: int, split: SplitSpec) -> Literal["train", "dev", "holdout"]:
    # b < train -> train ; b < train + dev -> dev ; else holdout
def time_cutoffs(rows_sorted_by_time: Sequence[str], split: SplitSpec) -> tuple[str, str]:
    # rows_sorted_by_time: the ISO dates, sorted ascending; n = len(rows)
    # holdout_cut = dates[n - n*holdout//100]; dev_cut = dates[n - n*holdout//100 - n*dev//100]   (clamped to 0)
    # holdout: date >= holdout_cut ; dev: dev_cut <= date < holdout_cut ; train: date < dev_cut
```

- **`time` (default).** The holdout is the latest period. Rows with the same date stay on one side. No salt is involved, so two checkouts agree.
- **`group`.** `bucket(salt, group_key)`: vendor near-duplicates stay on one side.
- **`random`.** `bucket(salt, row_id)`. Allowed only with `allow_random: true`; the report says "random split" (warning `random_split`).

Vector: `bucket("1337", "row1") == 47`, so with 70/15/15 it is `train`.
All integer arithmetic. No shuffling, no random module, no floats. The frozen split
records the two cutoff dates for `time`.

### 1.5 Files written by import

```
data/<task>/<ds_id>/manifest.json
data/<task>/<ds_id>/rows.parquet        columns: row_id, split ("train"|"dev"), input_json, label_json, input_hash, label_hash, group_key, source_row
data/<task>/<ds_id>/quarantine.parquet  columns: source_row (int), reason_code (str), field (str|null)  -- no row values
```

```json
{"ds_id": "ds_...", "task": "classify-expense", "task_version": 1, "task_spec_hash": "ts_...",
 "provenance": "synthetic", "source_file_name": "stmt.csv", "source_file_sha256": "<64 hex>",
 "mapping": {}, "split": {"method": "time", "train": 70, "dev": 15, "holdout": 15, "time_field": "date", "group_by": []},
 "counts": {"source_rows": 0, "accepted": 0, "train": 0, "dev": 0, "holdout": 0, "excluded": 0, "quarantined": 0},
 "quarantine_by_reason": {}, "created_at": "2026-12-21T06:00:00Z"}
```

### 1.6 Carve and lock

`data carve` runs the per-row pipeline, splits (section 1.4), writes the holdout rows
to the protected store, writes the dataset, freezes `FrozenControls` (gate, metric,
split with its cutoffs, `spec_hash`, scorer hash; REQ-001-32), locks the holdout, and
last of all moves the source file into `<protected>/sealed/<task>/` (copy, verify the
SHA-256, delete the original). It prints the tier (`T1`) and a reminder that a human
must run it before any agent has seen the file.

Rules: needs `n_holdout >= gate.min_holdout_rows` (else `E_HOLDOUT_TOO_SMALL`, and nothing is
written, moved or locked); emits a `holdout_class_missing` warning when `missing_labels` is
not empty; refuses a task whose holdout is already locked with `E_HOLDOUT_LOCKED`. After the
lock, an import whose task `split` differs from the frozen one fails with `E_VALIDATION`.
A project with no carve is tier `T0` (`doctor` says so, REQ-013-11).

### 1.7 Materialize

```python
class MaterializedSets(BaseModel):
    train_path: Path; dev_path: Path           # runs/<run_id>/inputs/{train,dev}.parquet
    n_train: int; n_dev: int
    dataset_ids: list[str]
    dataset_hash: str                          # content_id("dh", {"train": sorted row_ids, "dev": sorted row_ids})
    train_sha256: str; dev_sha256: str         # sha256_file of the two files
    n_conflicts_dropped: int

def plan_dataset_hash(project: Project, task: str, dataset_ids: Sequence[str]) -> str   # pure: reads the dataset manifests, writes nothing, needs no run_id
def materialize(project: Project, task: str, dataset_ids: Sequence[str], out_dir: Path) -> MaterializedSets   # its dataset_hash MUST equal plan_dataset_hash
def profile_dataset(project: Project, task: str, dataset_id: str) -> DatasetProfile   # M1
```

`materialize` unions the visible rows of the datasets, removes duplicate
`row_id`s, drops every row of an `input_hash` that has two different labels
across datasets (counted in `n_conflicts_dropped`), drops rows that
`ProtectedStore.filter_excluded` removes, sorts by `row_id` and writes Parquet. Output columns:
`row_id, input_json, label_json`.

`DatasetProfile` (M1) holds: `n_rows_visible`, `n_train`, `n_dev`, `n_holdout`
(a total only), `label_counts` (train and dev rows only), `quarantine_by_reason`,
`provenance`. It never holds holdout label counts.

### 1.8 Operations

| Operation | Request | Response | Mutating | Costly |
|---|---|---|---|---|
| `data.carve` | `CarveRequest` | `ImportResult` | yes | no |
| `data.import` | `ImportRequest` | `ImportResult` | yes | no |
| `data.profile` (M1) | `{task, dataset}` | `DatasetProfile` | no | no |
| `data.list` (M1) | `{task}` | list of `{ds_id, provenance, n_rows, n_quarantined, created_at}` | no | no |

## 2 Requirements

- **REQ-006-01** `[M0 · S-M0-04]` `data.carve` and `data.import` MUST accept a UTF-8 CSV with a header row (BOM allowed) and a Parquet file, and MUST fail with `E_VALIDATION` for any other format or a CSV with no header.
- **REQ-006-02** `[M0 · S-M0-04]` With no mapping, `data.import` MUST use same-name columns, and when a mapped or default column is missing it MUST fail with `E_VALIDATION` naming every missing column and import nothing.
- **REQ-006-03** `[M0 · S-M0-04]` `data.carve` and `data.import` MUST validate each row's input and label against `input_schema` and `output_schema` and quarantine a failing row with reason `schema_invalid`, and a quarantine file and every message MUST hold only counts, column names and reason codes.
- **REQ-006-04** `[M0 · S-M0-04]` `data.import` MUST parse Money text with `parse_amount`, MUST quarantine an unparsable amount as `amount_unparsable`, and MUST fail with `E_MONEY_FLOAT` when a Parquet money column has a float type.
- **REQ-006-05** `[M1]` `data.import` MUST run the task's `label` checks and quarantine a failing row under the code of the first failing check, and with `strict` set it MUST return `E_CHECK_FAILED` when any row is quarantined, and in every case it MUST emit a `quarantined_rows` warning with the count when any row is quarantined. Trigger: the first output check on a task (Extract in M1), or the first dirty export that needs label checks at import.
- **REQ-006-06** `[M1]` `data.import` MUST drop exact duplicate rows within a file, counting them in `n_duplicates_dropped`, and MUST quarantine every row of an input that has two different labels as `label_conflict`. Trigger: the first real export with exact duplicates that distort a split.
- **REQ-006-07** `[M0 · S-M0-04]` `ds_id` MUST be computed as in section 1.3, and importing the same file twice MUST return the same `ds_id` with `already_imported` true, an `already_imported` warning, and no file under `data/` rewritten.
- **REQ-006-08** `[M0 · S-M0-04]` `data.carve` and `data.import` MUST require `provenance` and MUST record it in the manifest and, per row, on every holdout row a carve appends.
- **REQ-006-09** `[M1]` The manifest MUST contain exactly the keys shown in section 1.5, and the quarantine file MUST contain only the columns `source_row`, `reason_code`, `field`. Trigger: the first manifest consumer other than the importer.
- **REQ-006-10** `[M0 · S-M0-04]` `bucket` and `partition` MUST return the vector in section 1.4 and MUST assign every bucket 0 to 99 to exactly one partition for a 70/15/15 split and for a 1/1/98 split, and the salt MUST come from the protected store and appear in no file under the project directory.
- **REQ-006-11** `[withdrawn]` Withdrawn, merged into REQ-006-24. The ID stays so links and tests keep resolving.
- **REQ-006-12** `[M1]` Importing a second file MUST NOT change the partition of any row that was in the first file. Trigger: the second import into a locked task (more history arrives).
- **REQ-006-13** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-006-14** `[M0 · S-M0-04]` After a carve, `data.import` MUST drop every row that the frozen split would send to the holdout (for `time`, a date at or after the holdout cutoff) and count it in `n_excluded`, MUST NOT append to the protected holdout, and MUST leave the holdout row count unchanged.
- **REQ-006-15** `[M0 · S-M0-04]` `data.import` MUST drop a row whose group key matches a holdout row through `ProtectedStore.filter_excluded` and MUST report only the total `n_excluded` (with the `excluded_rows` warning). A test MUST show that an import with one row removed because it is in the holdout and an import with one row removed by the date cutoff return equal outputs, so no output tells whether an input is in the holdout. There is no `holdout_duplicate` reason.
- **REQ-006-16** `[M0 · S-M0-04]` `data.carve` MUST fail with `E_HOLDOUT_TOO_SMALL` when the holdout has fewer than `gate.min_holdout_rows` rows (leaving nothing written, moved or locked), MUST return totals and `missing_labels` only, MUST refuse a task whose holdout is locked with `E_HOLDOUT_LOCKED`, and MUST lock the holdout and freeze the controls (REQ-001-32) on success.
- **REQ-006-17** `[withdrawn]` Withdrawn, merged into REQ-001-32. The ID stays so links and tests keep resolving.
- **REQ-006-18** `[M1]` `data.import` with `dry_run` MUST return the counts it would produce and MUST leave the project directory and the protected store byte-identical. Trigger: the first agent session that wants a plan of an import before it runs.
- **REQ-006-19** `[M0 · S-M0-04]` `materialize` MUST return only train and dev rows, MUST drop rows that `filter_excluded` removes, and MUST produce byte-identical files and the same `dataset_hash` for the same dataset IDs in any order; `plan_dataset_hash` MUST return that same hash without writing any file.
- **REQ-006-20** `[M1]` `profile_dataset` MUST return `label_counts` over train and dev rows only and MUST NOT include any per-label count of holdout rows. Trigger: the planner (SPEC-011) or the first profile shown to an agent.
- **REQ-006-21** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-006-22** `[M1]` `data.import` MUST take the project lock for its whole run, so two concurrent imports of the same file produce one dataset and no corrupt files. Trigger: the first concurrent writers on one project.
- **REQ-006-23** `[M0 · S-M0-04]` `data.carve` MUST write the holdout rows only to the protected store, MUST write the dataset to the project, and as its last step MUST move the source file into `<protected>/sealed/<task>/` after the SHA-256 of the copy equals the original, leaving no copy at the original path; if any earlier step fails the source file MUST stay where it was. The command output and manifest MUST NOT hold the salt.
- **REQ-006-24** `[M0 · S-M0-04]` The split method MUST default to `time` (the holdout is the latest period, rows with equal dates on one side), `group` MUST keep rows with equal group keys in one partition, and `random` MUST be refused unless `allow_random` is true and MUST add the `random_split` warning and a report line when used.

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
- **AC-006-12** `[REQ-006-12]` `tests/data/test_split.py::test_req_006_12_stable_across_imports`
- **AC-006-14** `[REQ-006-14]` `tests/data/test_holdout.py::test_req_006_14_rows_excluded_after_carve`
- **AC-006-15** `[REQ-006-15]` `tests/data/test_holdout.py::test_req_006_15_exclusion_reasons_indistinguishable`
- **AC-006-16** `[REQ-006-16]` `tests/data/test_holdout.py::test_req_006_16_carve_rules_and_result_shape`
- **AC-006-18** `[REQ-006-18]` `tests/data/test_import.py::test_req_006_18_dry_run_changes_nothing`
- **AC-006-19** `[REQ-006-19]` `tests/data/test_materialize.py::test_req_006_19_materialize_rules`
- **AC-006-20** `[REQ-006-20]` `tests/data/test_profile.py::test_req_006_20_profile_has_no_holdout_label_counts`
- **AC-006-22** `[REQ-006-22]` `tests/data/test_import.py::test_req_006_22_concurrent_imports_one_dataset`
- **AC-006-23** `[REQ-006-23]` `tests/data/test_carve.py::test_req_006_23_carve_seals_source_and_keeps_holdout_protected`
- **AC-006-24** `[REQ-006-24]` `tests/data/test_split.py::test_req_006_24_time_default_group_and_random_flag`

## 4 Failure modes

- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Rows must pass `input_schema` at import (REQ-006-03), so training inputs have the production form. Provenance is mandatory and flows to the holdout evidence class (REQ-006-08, SPEC-001 REQ-001-27).
- [RISK-02](../risks.md#risk-02) Holdout leakage. Holdout rows never enter the project directory (REQ-001-33 scans for it). The salt is secret and the source file is sealed (REQ-006-23). Excluded rows are one total with no reason (REQ-006-15, REQ-006-19). The split cannot change after the carve (REQ-001-32). Against a process with the same OS user these are tier T1 measures; T2 (M1) is the guard against it.
- [RISK-12](../risks.md#risk-12) Labelling bottleneck. Quarantine keeps bad labels out and keeps a count by reason, so a user can see how much of a file was unusable.
- [RISK-04](../risks.md#risk-04) Real data leaks. Quarantine files hold no values (REQ-006-03). Messages hold no cell values (REQ-001-33).
- Class missing from holdout. Lock still succeeds and returns `missing_labels`, so the human decides. A gate on a class that has no holdout rows would be meaningless, so the scorer reports it as unscored (SPEC-007).
- Near-duplicate rows (for example the same vendor with different amounts). The default `time` split keeps them realistic: the holdout is the future. The `group` method keeps a vendor on one side when the owner wants that (ADR-019).
- Split percentages too small to give `min_holdout_rows`. `data.carve` fails before anything is written (REQ-006-16).
- Parquet written by another tool with a different Money layout. The mapping says which columns carry the amount and currency. Float money columns are refused (REQ-006-04).

## 5 Out of scope

- Importing PDFs, scans or statements (M1 parsers).
- Stratified splits.
- Active learning and human labelling UI (M4 and later).
- Incremental label corrections (`data correct`, M1).
- Teacher labelling (SPEC-011).
- `designated` evidence (SPEC-007 Q-007-1).

## 6 Open questions

- **Q-006-2** Should `data.import` accept a directory of CSVs? Owner: coordinator. Due: M1.
