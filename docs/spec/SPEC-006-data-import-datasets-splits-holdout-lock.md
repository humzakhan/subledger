# SPEC-006 Data carve, import, datasets, splits

- ID: SPEC-006
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0
- Built by: S-M0-04

This spec turns a labelled file into dataset versions, splits it
deterministically and puts the holdout out of reach of agents. The first file
of a task goes through `data carve`, a step a human runs before any agent sees
the file. Later files go through `data import` (M1, human-only), which can add training rows and
can never add holdout rows. M0 has the carve only.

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
- **Carve.** The one-time, human-run step that splits the first file, stages the holdout rows in the protected store, writes the other rows to a dataset, seals the source file in the protected store's `sealed/` directory, and only then finalizes: locks the holdout and freezes gate, metric, split, privacy class and bindings (REQ-001-32). It is staged and resumable (REQ-006-23, REQ-006-25). It is the only way holdout rows are written. A real carve is a human step; an agent rehearses with synthetic data only.
- **Salt.** 16 random bytes (hex) made at `project init` and kept in the protected store (`meta.salt`). The split buckets use it. It is never in `task.yaml`, in a manifest or in any output, so a person who holds the source file cannot recompute the holdout for the `group` and `random` methods.
- **Later imports (M1).** M0 has no import after the carve. A second file, with the exclusion rule that keeps holdout rows and their group keys out of training, is M1 (REQ-006-14, REQ-006-15). Trigger: the first second file for a locked task. Until then no command can answer whether an input is in the holdout.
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
    labels: dict[str, str]                     # output_schema property -> column name; no column may appear in both `inputs` and `labels` (REQ-006-02)
```

Default mapping when none is given: each input and label property reads the
column of the same name; a Money property reads column `<name>` for the amount
and column `currency` for the currency.

### 1.3 Import

```python
class ImportRequest(BaseModel):
    task: str
    file: Path                                 # .csv (UTF-8, header row, BOM allowed), .jsonl (M1, REQ-006-33) or .parquet
                                               # CSV is read as RFC 4180, every field a string: the header is the first line,
                                               # spaces are data, and a row with a different field count fails the file (M1, REQ-006-28)
    provenance: Literal["real", "synthetic"]   # required, no default
    mapping: ImportMapping | None = None
    strict: bool = False                       # M1: any quarantined row -> E_CHECK_FAILED (exit 3)

class CarveRequest(ImportRequest):             # the first file of a task; refused when the task already has a locked holdout
    resume: bool = False                       # continue a pending carve from its recorded state; `file` is then ignored (REQ-006-25)

class ImportResult(BaseModel):                 # also the result of a carve
    ds_id: str
    already_imported: bool
    n_source_rows: int; n_accepted: int
    n_train: int; n_dev: int
    n_holdout: int | None                      # carve only; a total, never per class
    n_excluded: int = 0                        # M1 import only (REQ-006-15); always 0 in M0
    n_duplicates_dropped: int = 0              # M1: exact duplicate rows dropped within the file (REQ-006-06)
    n_quarantined: int; quarantine_by_reason: dict[str, int]   # reasons are validity reasons only (schema_invalid, amount_unparsable)
    holdout_locked: bool
    tier: Literal["T0", "T1"]                  # T1 after a carve that moved the source file
    n_missing_labels: int                      # carve only; a count of Classify labels with zero holdout rows, never their names (F-03-02)
```

Per-row pipeline, in order:

1. Read the source row. Apply the mapping. Missing column: the whole import fails with `E_VALIDATION` naming the columns. Extra columns are ignored and listed in an `unmapped_columns` warning (names only).
2. Parse Money with `parse_amount` (never float). Failure: quarantine `amount_unparsable`. A Parquet money column of a float type: the whole import fails with `E_MONEY_FLOAT`.
3. Validate the input object against `input_schema`. Failure: quarantine `schema_invalid`. This keeps training rows in the same form as production rows.
4. Check the label: the label must satisfy `output_schema` (for Classify, be in the label `enum`); failure: quarantine `schema_invalid`. Label checks from SPEC-005 are `[M1]` (REQ-006-05).
5. Compute `input_hash = content_id("in", input)`, `label_hash = content_id("lb", label)`, `row_id = content_id("row", {"i": input_hash, "l": label_hash})`.
6. Exact duplicates and label conflicts are `[M1]` (REQ-006-06). In M0 a repeated `row_id` is kept once.
7. Compute the group key.
8. Assign a partition (section 1.4). **Carve:** holdout rows go to the protected store, the others to `rows.parquet`, then the holdout is locked. **Import after a carve (M1, REQ-006-15):** not built in M0.

`ds_id = content_id("ds", {"task": task, "provenance": provenance, "rows": sorted([row_id for every accepted row])})`.
For a carve, accepted rows include the holdout rows, so the ID changes when any
row changes while the holdout content stays out of the project directory. The ID
holds no path and no salt.

### 1.3a Match import (ADR-027)

A Match source file has one line per record. It has the columns `case_id`, `record_id` and `link_id`, and the
properties of `input_schema`, which describes one record. The mapping covers the record properties only.

- Two records of a case with the same `link_id` are linked. `none` means reviewed with no match. An empty value means not reviewed.
- One case becomes one dataset row. `input` is `{"case_id": str, "records": [{"record_id": str, ...properties}]}` with
  records sorted by `record_id`. `label` is `{"links": [[record_id, record_id], ...]}`, with each link and the list sorted.
  Row order in the source therefore does not change any hash.
- A fault rejects the whole case. The quarantine holds one line for the case, with the source row of the first fault. Reasons:
  the reasons of section 1.3, `unreviewed`, `record_id_repeated` and `link_invalid` (a link that does not join exactly
  two records of one case). A `link_id` or a `record_id` used in two cases rejects every case that uses it, so one record
  cannot be in two splits. `none` is lower case; another spelling of it, such as `None`, is `link_invalid`.
- An ID is never trimmed. A line whose `case_id` is empty, blank or has a space at either end refuses the whole file with
  `E_VALIDATION`, because the case it belongs to is incomplete. A `record_id` like that is `schema_invalid`, a blank `link_id` or a
  Parquet NaN is `unreviewed`, and a `link_id` with a space at either end is `link_invalid`.
- A mapping that uses `case_id`, `record_id` or `link_id` as the source of a record property is refused (`mapping_target_leak`).
- With a time split the date of a case is its latest `time_field` value, also against `split.dev_from` and
  `split.holdout_from` (REQ-006-34).
- A `.jsonl` file is read as REQ-006-33 says. An array or object is never read as text: in `record_id`, `link_id` or a
  mapped column it is `schema_invalid`, and in `case_id` it refuses the whole file.
- A Match task takes one import, the carve. A later import is refused with `E_VALIDATION`: a new case could hold early
  records of a sealed holdout case, and the protected store has no record keys. New labels need a new task and carve.
- `data correct` and `data profile` refuse a Match task with `E_SHAPE_NOT_IMPLEMENTED`.
- Usable partitions: all three parts hold cases; the holdout records reach `gate.min_holdout_rows`; the holdout units that
  hold a true link reach `gate.min_units`. Codes: `partition_empty`, `holdout_too_small`, `units_too_few`. The class rules do not apply, and
  `n_missing_labels` is 0.
- Counts named `n_source_rows` count source lines. All other counts are cases.
- `split.group_by` is refused for Match in this version.

### 1.4 Split

The split method comes from the task's `split` block (SPEC-003). The default is `time`.
Splits are `train`, `dev` and `holdout`.

```python
def bucket(salt: str, key: str) -> int:    # int(sha256(f"{salt}:{key}").hexdigest()[:8], 16) % 100
def partition(b: int, split: SplitSpec) -> Literal["train", "dev", "holdout"]:
    # b < train -> train ; b < train + dev -> dev ; else holdout
def time_cutoffs(dates_sorted: Sequence[str], split: SplitSpec) -> tuple[str, str]:
    # dates_sorted: ISO YYYY-MM-DD strings, ascending, n = len(dates). A row whose date does not parse is
    # quarantined `schema_invalid` before this point, so every date here is valid.
    # k_h = max(1, n*holdout//100); k_d = max(1, n*dev//100)
    # With split.dev_from and split.holdout_from (M1, REQ-006-34) those two dates are the cuts and no count is used.
    # holdout_cut = dates[n - k_h]; dev_cut = dates[n - k_h - k_d]  (an index below 0 is E_HOLDOUT_TOO_SMALL, partition_empty)
    # holdout: date >= holdout_cut ; dev: dev_cut <= date < holdout_cut ; train: date < dev_cut
```

- **`time` (default).** The holdout is the latest period, so the score measures **future transactions**, repeat payees included. Rows with the same date stay on one side, so a file with one date puts every row in the holdout and fails the usable-partition rule below. No salt is involved, so two checkouts agree.
- **`group`.** `bucket(salt, group_key)`: vendor near-duplicates stay on one side, so the score measures **unseen groups**. `group` and `time` are never combined in M0 (REQ-003-16).
- **`random`.** `bucket(salt, row_id)`. Allowed only with `allow_random: true`; the report says "random split" (warning `random_split`).

**Usable partitions (F-03-13).** After the split and before anything is written, the carve MUST find `train`, `dev` and `holdout` all non-empty, `n_holdout >= gate.min_holdout_rows`, at least 2 distinct labels in `train` and in `holdout`, and at least `gate.min_units` distinct `payee_key` values in the holdout. Otherwise it fails with `E_HOLDOUT_TOO_SMALL` and the message code `partition_empty`, `holdout_too_small`, `class_support_train`, `class_support_holdout` or `units_too_few`. The split dict in the report records `evaluation_kind`: `future_transactions` (time), `unseen_groups` (group) or `random_rows`.

Vector: `bucket("1337", "row1") == 47`, so with 70/15/15 it is `train`.
All integer arithmetic. No shuffling, no random module, no floats. The frozen split
records the two cutoff dates for `time`. For a Match task it also records `first_record`, the date of the earliest record in
any holdout case. It is one date, and the scorer needs it (SPEC-007 section 1.2b). No operation returns it.

### 1.5 Files written by import

```
data/<task>/<ds_id>/manifest.json
data/<task>/<ds_id>/rows.parquet        columns: row_id, split ("train"|"dev"), input_json, label_json, input_hash, label_hash, group_key, source_row
data/<task>/<ds_id>/quarantine.parquet  columns: source_row (int), reason_code (str), field (str|null)  -- no row values
```

```json
// partition_hashes[p] = content_id("ph", sorted row_ids of that partition); rows_sha256 = sha256_file(rows.parquet). Both feed plan_dataset_hash (section 1.7).
{"ds_id": "ds_...", "task": "classify-expense", "task_version": 1, "task_spec_hash": "ts_...",
 "provenance": "synthetic", "source_file_name": "stmt.csv", "source_file_sha256": "<64 hex>",
 "rows_sha256": "<64 hex>", "partition_hashes": {"train": "ph_...", "dev": "ph_..."}, "mapping": {}, "split": {"method": "time", "train": 70, "dev": 15, "holdout": 15, "time_field": "date", "group_by": []},
 "counts": {"source_rows": 0, "accepted": 0, "train": 0, "dev": 0, "holdout": 0, "excluded": 0, "quarantined": 0},
 "quarantine_by_reason": {}, "created_at": "2026-12-21T06:00:00Z"}
```

### 1.6 Carve and lock (staged, resumable)

`data carve` is staged so a failure never leaves a locked task without a sealed source (F-03-08). The lock is the
`frozen` row; it is written last.

1. Preconditions: the task loads; the task's privacy class is read; `carves` has no row (a `complete` row gives
   `E_HOLDOUT_LOCKED`; a `pending` row gives `E_HOLDOUT_NOT_LOCKED` with the message `carve pending, resume with --resume`).
   With `SUBLEDGER_AGENT` set and `--provenance real` the command refuses with `E_APPROVAL_REQUIRED` (exit 6); this is a convention
   check, not a barrier (ADR-017).
2. Run the per-row pipeline in memory, split (section 1.4) and check usable partitions. A failure here writes, moves and locks nothing.
3. Insert the `carves` row `pending` with `source_name`, `source_sha256` and `ds_id`.
4. Stage: holdout rows to `<protected>/staging/<task>/rows.jsonl`; the dataset to `data/<task>/<ds_id>.partial/`.
5. Copy the source to `<protected>/sealed/<task>/<name>.partial`, verify its SHA-256 equals `source_sha256`, rename it to its final name.
6. Delete the original and confirm it is gone.
7. Finalize: rename staging to `holdout/<task>/rows.jsonl` and the dataset directory to `data/<task>/<ds_id>/`, then in one transaction write the `frozen` row (gate, metric, split with cutoffs, `spec_hash`, scorer hash, privacy class, `project_id`, `ds_id`; REQ-001-32) and set the `carves` row `complete`.

While a carve is `pending`, `run start`, `eval run` and `predict run` refuse with `E_HOLDOUT_NOT_LOCKED`. **Resume** (`--resume`)
reads the `carves` row and repeats only what is missing: if the sealed copy is absent and the original still matches the digest, it
redoes steps 5 to 7; if the original is gone and the sealed copy matches the digest, it does steps 6 and 7; if the sealed copy or the
original differs from the digest it stops with `E_VALIDATION` (`source_digest_mismatch`) and changes nothing, so a person decides.
Every step is safe to repeat. The command prints the tier (`T1`) and a reminder that a human must run it before any agent has seen
the file. It refuses a task whose `split` or privacy class differs from the frozen one (REQ-001-32). A project with no completed carve is tier
`T0` (`doctor` says so, REQ-013-11).

Resume details (S-M0-04, R-08):

- A fresh carve refuses with `E_VALIDATION` when the store already holds holdout rows for the task.
- Step 3 saves a summary in the carve context: `spec_hash`, cutoff, `holdout_hash` and the counts the result reports.
  When the original is gone, resume finishes from the staged files and this summary, and never opens the sealed copy.
  If `task.yaml` changed since the carve began (`spec_hash` differs), it stops with `E_VALIDATION` and asks for it to be restored.
- The holdout row IDs are compared with `holdout_hash` before the original is deleted and again before the lock.
- An unknown stored provenance gives `E_VALIDATION`.

```python
# data/holdout.py
def carve(project: Project, request: CarveRequest, *, scorer_hash: str,
          environ: Mapping[str, str] | None = None,              # defaults to os.environ; read for SUBLEDGER_AGENT
          checkpoint: Callable[[CarveStep], None] | None = None   # test seam: called after each step
          ) -> OpResult[ImportResult]: ...
```

### 1.7 Materialize

```python
@dataclass(frozen=True)
class Selection:                               # immutable; produced by the one read-only selection routine
    dataset_ids: tuple[str, ...]; train_ids: tuple[str, ...]; dev_ids: tuple[str, ...]   # sorted row_ids
    n_conflicts_dropped: int
    rows_sha256: tuple[tuple[str, str], ...]   # (ds_id, sha256 of its rows.parquet) as read
    dataset_hash: str                          # content_id("dh", {"train": train_ids, "dev": dev_ids})

class MaterializedSets(BaseModel):
    train_path: Path; dev_path: Path           # runs/<run_id>/inputs/{train,dev}.parquet
    n_train: int; n_dev: int
    dataset_ids: list[str]
    dataset_hash: str
    train_sha256: str; dev_sha256: str         # sha256_file of the two files
    n_conflicts_dropped: int

def select_rows(project: Project, task: str, dataset_ids: Sequence[str]) -> Selection   # read-only; the ONLY place that dedups and drops conflicts
def materialize(project: Project, selection: Selection, out_dir: Path) -> MaterializedSets   # re-reads each rows.parquet, requires its sha256 to equal selection.rows_sha256 (else E_VALIDATION, `dataset_changed`), writes exactly selection.train_ids and selection.dev_ids
def profile_dataset(project: Project, task: str, dataset_id: str) -> DatasetProfile   # M1
```

`select_rows` unions the visible rows (train and dev only) of the datasets, removes duplicate `row_id`s, drops
every row of an `input_hash` that has two different labels across datasets (counted in `n_conflicts_dropped`), and sorts by `row_id`.
An applied correction is not a conflict: it supersedes its source row. `select_rows` first replaces each source row that has
applied corrections with its latest correction (by correction time, then correction ID), and only then applies the conflict rule.
The correction takes the split of its source row, so correcting a dev row never moves it out of dev.
`run start` calls it once, puts `selection.dataset_hash` into the run config, and passes the same `Selection` to
`materialize`. No second computation of the hash exists, so there is nothing to disagree with. In M0 a post-lock import does not
exist (REQ-006-15), so there is no protected filtering step in `select_rows`. Output columns: `row_id, input_json, label_json`.

`data.correct` validates `correct_output` against `output_schema` before it looks at any row. The queue is
`data/<task>/correction_queue.jsonl`. It holds only what the caller sent, no profile or `dataset_hash` counts it, and in this M1
no command reads it: a person handles it by hand.

`DatasetProfile` (M1) holds: `n_rows_visible`, `n_train`, `n_dev`, `n_holdout`
(a total only), `label_counts` (train and dev rows only), `quarantine_by_reason`,
`provenance`. It never holds holdout label counts.

### 1.8 Operations

| Operation | Request | Response | Mutating | Costly |
|---|---|---|---|---|
| `data.carve` | `CarveRequest` | `ImportResult` | yes | no |
| `data.import` (M1) | `ImportRequest` | `ImportResult` | yes | no |
| `data.profile` (M1) | `{task, dataset}` | `DatasetProfile` | no | no |
| `data.correct` (M1) | `{task, row_id, correct_output}` | `CorrectionResult` (`{task, row_id, status: "received"}`) | yes | no |
| `data.list` (M1) | `{task}` | list of `{ds_id, provenance, n_rows, n_quarantined, created_at}` | no | no |

## 2 Requirements

- **REQ-006-01** `[M0 · S-M0-04]` `data.carve` MUST accept a UTF-8 CSV with a header row (BOM allowed) and a Parquet file, and MUST fail with `E_VALIDATION` for any other format or a CSV with no header. JSON Lines is accepted from M1 (REQ-006-33).
- **REQ-006-02** `[M0 · S-M0-04]` With no mapping, `data.carve` MUST use same-name columns; when a mapped or default column is missing it MUST fail with `E_VALIDATION` naming every missing column and write nothing; and it MUST fail with `E_VALIDATION` (`mapping_target_leak`) when any source column is mapped both to an input property and to a label property, so a target cannot double as an input.
- **REQ-006-03** `[M0 · S-M0-04]` `data.carve` MUST validate each row's input and label against `input_schema` and `output_schema` and quarantine a failing row with reason `schema_invalid`, and a quarantine file and every message MUST hold only counts, column names and reason codes.
- **REQ-006-04** `[M0 · S-M0-04]` `data.carve` MUST parse Money text with `parse_amount`, MUST quarantine an unparsable amount as `amount_unparsable`, and MUST fail with `E_MONEY_FLOAT` when a Parquet money column has a float type.
- **REQ-006-05** `[M1 · S-M1-04]` `data.import` MUST run the task's `label` checks and quarantine a failing row under the code of the first failing check, and with `strict` set it MUST return `E_CHECK_FAILED` when any row is quarantined, and in every case it MUST emit a `quarantined_rows` warning with the count when any row is quarantined. Trigger: the first output check on a task (Extract in M1), or the first dirty export that needs label checks at import.
- **REQ-006-06** `[M1 · S-M1-04]` `data.import` MUST drop exact duplicate rows within a file, counting them in `n_duplicates_dropped`, and MUST quarantine every row of an input that has two different labels as `label_conflict`. Trigger: the first real export with exact duplicates that distort a split.
- **REQ-006-07** `[M1 · S-M1-04]` `ds_id` MUST be computed as in section 1.3, and a second `data.import` of the same file MUST return the same `ds_id` with `already_imported` true, an `already_imported` warning, and no file under `data/` rewritten. Trigger: the first second file for a locked task (post-lock import, REQ-006-15).
- **REQ-006-08** `[M0 · S-M0-04]` `data.carve` MUST require `provenance` and MUST record it in the manifest and, per row, on every holdout row a carve appends.
- **REQ-006-09** `[M1 · S-M1-04]` The manifest MUST contain exactly the keys shown in section 1.5, and the quarantine file MUST contain only the columns `source_row`, `reason_code`, `field`. Trigger: the first manifest consumer other than the importer.
- **REQ-006-10** `[M0 · S-M0-04]` `bucket` and `partition` MUST return the vector in section 1.4 and MUST assign every bucket 0 to 99 to exactly one partition for a 70/15/15 split and for a 1/1/98 split, and the salt MUST come from the protected store and appear in no file under the project directory.
- **REQ-006-11** `[withdrawn]` Withdrawn, merged into REQ-006-24. The ID stays so links and tests keep resolving.
- **REQ-006-12** `[M1 · S-M1-04]` Importing a second file MUST NOT change the partition of any row that was in the first file. Trigger: the second import into a locked task (more history arrives).
- **REQ-006-13** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-006-14** `[M1 · S-M1-04]` After a carve, `data.import` MUST drop every row that the frozen split would send to the holdout (for `time`, a date at or after the holdout cutoff) and MUST NOT append to the protected holdout. Trigger: the first second file for a locked task. A post-lock import is a human-only workflow, not an agent operation (R-03 F-03-06).
- **REQ-006-15** `[M1 · S-M1-04]` A post-lock `data.import` MUST decide exclusion by a rule whose observable output (counts, dataset identity, visible rows) is identical for two inputs that are identical except that one has a group key in the holdout, and the test MUST use neighbouring holdouts with the same visible history; `ProtectedStore.filter_excluded` returns booleans only and no per-key answer leaves the importer. Trigger: the first second file for a locked task.
- **REQ-006-16** `[M0 · S-M0-04]` `data.carve` MUST fail with `E_HOLDOUT_TOO_SMALL` and write, move and lock nothing when a usable-partition rule of section 1.4 fails (message code `partition_empty`, `holdout_too_small`, `class_support_train`, `class_support_holdout` or `units_too_few`), MUST return totals and `n_missing_labels` (a count, never names) only, MUST refuse a task whose holdout is locked with `E_HOLDOUT_LOCKED`, and MUST finalize (lock the holdout and freeze the controls, REQ-001-32) only as the last step of section 1.6.
- **REQ-006-17** `[withdrawn]` Withdrawn, merged into REQ-001-32. The ID stays so links and tests keep resolving.
- **REQ-006-18** `[M1]` `data.import` with `dry_run` MUST return the counts it would produce and MUST leave the project directory and the protected store byte-identical. Trigger: the first agent session that wants a plan of an import before it runs.
- **REQ-006-19** `[M0 · S-M0-04]` `select_rows` MUST return only train and dev rows, MUST dedup and drop label conflicts in one place, and MUST give the same `Selection` and `dataset_hash` for the same dataset IDs in any order; `materialize` MUST write exactly the selected rows as byte-identical files and MUST fail with `dataset_changed` (leaving no output) when a `rows.parquet` hash differs from the one in the `Selection`. A test MUST cover overlapping datasets, a label conflict, reversed ID order and a file changed between selection and materialization.
- **REQ-006-20** `[M1 · S-M1-04]` `profile_dataset` MUST return `label_counts` over train and dev rows only and MUST NOT include any per-label count of holdout rows. Trigger: the planner (SPEC-011) or the first profile shown to an agent.
- **REQ-006-21** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-006-22** `[M1 · S-M1-04]` `data.import` MUST take the project lock for its whole run, so two concurrent imports of the same file produce one dataset and no corrupt files. Trigger: the first concurrent writers on one project.
- **REQ-006-23** `[M0 · S-M0-04]` `data.carve` MUST follow the staged order of section 1.6: record the `pending` carve with the source SHA-256 before staging anything; write holdout rows only to the protected store; copy the source into `<protected>/sealed/<task>/`, verify the copy's SHA-256, then delete the original, leaving no copy at the original path; and write the `frozen` row (the lock) only after those steps. If any earlier step fails the source file MUST stay where it was, and the task MUST NOT be locked. The command output and manifest MUST NOT hold the salt.
- **REQ-006-24** `[M0 · S-M0-04]` The split method MUST default to `time` (the holdout is the latest period, equal dates on one side, a one-date file refused as `partition_empty`), `group` MUST keep rows with equal group keys in one partition, `random` MUST be refused unless `allow_random` is true and MUST add the `random_split` warning and a report line when used, mixed `time` and `group_by` MUST be refused (REQ-003-16), and the report MUST name the `evaluation_kind` of section 1.4. Tests MUST cover date ties, a tiny file and a file with one dominant vendor.
- **REQ-006-25** `[M0 · S-M0-04]` A carve interrupted after the copy, after the delete or during finalization MUST leave the task unlocked with a `pending` `carves` row, `run start`, `eval run` and `predict run` MUST refuse it with `E_HOLDOUT_NOT_LOCKED`, and `data.carve` with `resume` MUST complete it as section 1.6 describes (and stop with `source_digest_mismatch` when a digest differs); a carve with `SUBLEDGER_AGENT` set and `--provenance real` MUST refuse with `E_APPROVAL_REQUIRED` (exit 6).

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-006-26** `[M1 · S-M1-04]` `data.correct` (MCP `submit_correction`) MUST take a `row_id`, MUST apply the correction (a row that keeps the split and provenance of its source row; the post-lock exclusion rule of REQ-006-15 is not re-applied to it) only when that ID is a train or dev row already visible to the agent, MUST queue every other ID for a person without applying it, MUST decide which from the visible rows alone without reading the protected store, MUST never write to the protected store, and MUST return the same response in both cases, and MUST make an applied correction supersede its source row in `select_rows` (latest correction wins, never counted as a label conflict); the test MUST submit the same correction over neighbouring holdouts and find all observable agent state identical: `data profile` counts, `dataset_hash`, visible rows and the tool response.
- **REQ-006-27** `[M1 · S-M1-04]` `data.profile` on a source file before carve MUST return only the row count, field names, per-field empty counts, label coverage, the number of classes and a balance band (`balanced`, `skewed`, `very_skewed`), with no class name, per-class count or row value. The band compares the largest class count with the smallest over labelled rows: `very_skewed` when there are fewer than two classes or the largest is at least 10 times the smallest, else `skewed` when it is at least 3 times, else `balanced`. After carve, per-class counts cover train and dev only (REQ-006-20).
- **REQ-006-28** `[M1 · S-M1-04]` `data.import` MUST read a CSV file as RFC 4180 with every field a string: the header MUST be the first non-blank line, so a title line above it fails the file; spaces and quotes outside a quoted field MUST be kept as data (`1, "x"` reads as ` "x"`); a quote that ends a quoted field followed by more text (`"x"y`) MUST be read as one field (`xy`); and a row whose field count differs from the header (a trailing comma on data rows only, for example) MUST fail the file with `E_VALIDATION`, a message that names the data row number (counting data records after the header, so not the file line) and both field counts, and no row text.
- **REQ-006-33** `[M1 · S-M1-04]` `data.carve`, `data.import` and `data.profile` MUST read a `.jsonl` file as UTF-8 JSON Lines (BOM allowed): one object per line, blank lines skipped, the columns are the union of the keys and a key that a line leaves out is an empty cell. A line that is not one object, repeats a key or holds `NaN` or `Infinity`, and a file with no row, MUST fail with `E_VALIDATION` naming the line number and no value. A money column that holds a JSON number with a fraction or exponent MUST fail with `E_MONEY_FLOAT`, and a row with an array or object in a mapped column MUST be quarantined as `schema_invalid`. Trigger: the first real export kept as JSON Lines. (REQ-006-29 to REQ-006-32 are reserved by an unmerged plan.)
- **REQ-006-34** `[M1 · S-M1-04]` A carve of a task with `split.dev_from` and `split.holdout_from` (REQ-003-28) MUST put a row dated on or after `holdout_from` in the holdout, else on or after `dev_from` in dev, else in train, whatever the row counts, MUST still apply the usable-partition rules, and MUST freeze those dates as the cutoffs that a later import uses.

Match (ADR-027):

- **REQ-006-29** `[M3 · S-M3-05]` The import MUST build one row per case as in section 1.3a, and the row IDs MUST NOT depend on the order of the source rows.
- **REQ-006-30** `[M3 · S-M3-05]` A case with an unreviewed record, a repeated `record_id`, an invalid link or an invalid record MUST be quarantined whole, with no row value in the quarantine file or a message.
- **REQ-006-31** `[M3 · S-M3-05]` A case MUST be in exactly one split, and with a time split its latest record MUST decide the split. A `record_id` in two cases MUST reject those cases, and an import after the carve MUST be refused.
- **REQ-006-32** `[M3 · S-M3-05]` The carve of a Match task MUST apply the usable-partition rules of section 1.3a and store `first_record` in the frozen split, and a Classify task MUST keep its hashes and rules.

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
- **AC-006-23** `[REQ-006-23]` `tests/data/test_carve.py::test_req_006_23_carve_seals_source_and_keeps_holdout_protected`, `tests/data/test_carve.py::test_req_006_23_no_copy_of_the_source_stays_under_the_project`
- **AC-006-24** `[REQ-006-24]` `tests/data/test_split.py::test_req_006_24_time_default_group_and_random_flag`
- **AC-006-25** `[REQ-006-25]` `tests/data/test_carve.py::test_req_006_25_carve_resume_and_agent_real_refused`
- **AC-006-26** `[REQ-006-26]` `tests/data/test_correct.py::test_req_006_26_correction_never_reveals_holdout`, `tests/data/test_correct.py::test_req_006_26_torn_append_does_not_block`
- **AC-006-27** `[REQ-006-27]` `tests/data/test_profile.py::test_req_006_27_precarve_profile_is_aggregate_only`
- **AC-006-28** `[REQ-006-28]` `tests/data/test_import.py::test_req_006_28_csv_reading_rule`
- **AC-006-33** `[REQ-006-33]` `tests/data/test_import.py::test_req_006_33_json_lines` and `tests/data/test_match_import.py::test_req_006_33_match_json_lines`
- **AC-006-34** `[REQ-006-34]` `tests/data/test_split.py::test_req_006_34_split_by_date` and `tests/data/test_match_import.py::test_req_006_34_match_cases_split_by_date`

- **AC-006-29** `[REQ-006-29]` `tests/data/test_match_import.py::test_req_006_29_rows_are_cases`
- **AC-006-30** `[REQ-006-30]` `tests/data/test_match_import.py::test_req_006_30_bad_case_is_quarantined_whole`
- **AC-006-31** `[REQ-006-31]` `tests/data/test_match_import.py::test_req_006_31_latest_record_dates_the_case`
- **AC-006-32** `[REQ-006-32]` `tests/data/test_match_import.py::test_req_006_32_usable_partitions`

## 4 Failure modes

- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Rows must pass `input_schema` at import (REQ-006-03), so training inputs have the production form. Provenance is mandatory and flows to the holdout evidence class (REQ-006-08, SPEC-001 REQ-001-27).
- [RISK-02](../risks.md#risk-02) Holdout leakage. Holdout rows never enter the project directory (REQ-001-33 scans for it). The salt is secret and the source file is sealed (REQ-006-23). There is no post-lock import in M0, so there is no membership answer to leak (REQ-006-15 is M1). The split cannot change after the carve (REQ-001-32), and a carve that fails part-way is resumable and never locked without a sealed source (REQ-006-25). Against a process with the same OS user these are tier T1 measures; T2 (M1) is the guard against it.
- [RISK-12](../risks.md#risk-12) Labelling bottleneck. Quarantine keeps bad labels out and keeps a count by reason, so a user can see how much of a file was unusable.
- [RISK-04](../risks.md#risk-04) Real data leaks. Quarantine files hold no values (REQ-006-03). Messages hold no cell values (REQ-001-33).
- Class missing from holdout. Lock still succeeds and returns `n_missing_labels` (a count), so the human decides, provided at least two classes have holdout support (REQ-006-16). The scorer reports the count of unscored classes (SPEC-007).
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