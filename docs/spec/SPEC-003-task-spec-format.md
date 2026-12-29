# SPEC-003 Task spec format

- ID: SPEC-003
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0
- Built by: S-M0-03

A task spec is the single file that says what a task is: its inputs and outputs,
its checks, its metric and gate, its limits and its privacy class. A new
accounting task is a new `task.yaml`, with no new core code.

Decisions behind this spec: [ADR-002](../adr/ADR-002-pydantic-v2-contracts.md),
[ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
[ADR-006](../adr/ADR-006-code-decides.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md) (M0 implements Classify only),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (budget, quota and the locked gate live in the protected store),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md) (baseline-relative gates, time or group splits).

M0 loads Classify tasks only. The loader still validates every shape name, so a
spec for another shape fails with `E_SHAPE_NOT_IMPLEMENTED` and not with a parse
error. `plugin`, `checks` and `context` are reserved in M0 (REQ-003-02). A task file nests at most 32 levels, like a pipeline file (SPEC-015 section 1.8).

## 1 Contract

Code: `src/subledger/taskspec/` (`models.py`, `loader.py`, `schemas.py`,
`history.py`, `template.py`). Shapes are in SPEC-004 (`src/subledger/shapes/`).

### 1.1 File location and versions

```
tasks/<name>/task.yaml                 the current spec
tasks/<name>/history/v<version>.yaml   immutable copy of every saved version (mode 0444)
```

### 1.2 Models

```python
class CheckRef(BaseModel):            # extra="forbid"
    name: str                         # ^[a-z][a-z0-9_.]{1,62}$ ; resolved later by SPEC-005
    target: Literal["label", "output"]
    params: dict[str, JsonValue] = {}

class ContextSpec(BaseModel):         # looked up at run time; never trained on
    name: str                         # unique within the task
    kind: Literal["chart_of_accounts", "lookup_table", "tax_table"]
    source: str                       # relative POSIX path inside the project; suffix .csv, .json or .parquet
    key_column: str

class MetricSpec(BaseModel):
    primary: str                      # a metric name allowed by the shape (SPEC-004)
    secondary: list[str] = []
    scored_fields: list[str]          # output_schema properties the scorer compares; Classify in M0: exactly [shape_config.label_field] (REQ-003-20)
    ignore_fields: list[IgnoredField] = []   # IgnoredField{field: str, reason: str (non-empty)}

class GateSpec(BaseModel):            # ADR-019, D16: relative to the best comparator (never the candidate), plus absolute floors
    floors: dict[str, float]          # metric name -> floor on the LOWER BOUND of its 95% interval, 0.0 to 1.0
    baseline_margin: float = 0.0      # the primary metric's lower bound must reach the best COMPARATOR's value plus this; the candidate is never a comparator (SPEC-007 section 1.4)
    coverage: float = 0.5             # minimum ACHIEVED coverage on the holdout at the frozen dev threshold, 0 < coverage <= 1 (SPEC-007 section 1.2)
    max_accepted_error: float         # tolerable error rate on automatically accepted rows, 0.0 to 1.0, required, no default; picks the dev threshold (SPEC-009 REQ-009-31)
    min_holdout_rows: int             # >= 1, required, no default
    min_units: int = 20               # fewest independent sampling units (distinct payees) the holdout must hold, >= 1; below it the gate fails evidence_insufficient (SPEC-007)
    # teacher_margin: float | None    reserved for M1; must be None in M0 (REQ-007-28)

class SplitSpec(BaseModel):
    method: Literal["time", "group", "random"] = "time"
    train: int = 0; dev: int = 0; holdout: int = 0   # whole percents, each >= 1, sum to 100; none of them with the two dates below
    dev_from: str | None = None               # method "time": the first day of dev, a quoted YYYY-MM-DD
    holdout_from: str | None = None           # method "time": the first day of the holdout; both dates or neither (REQ-003-28)
    time_field: str | None = None             # input field holding an ISO date; required for method "time"
    group_by: list[str] = []                  # input field names; rows with equal values land in one partition; required for method "group" and rejected for "time" and "random"
    allow_random: bool = False                # must be true for method "random"; the report says so
    # No seed here: the salt that buckets rows is secret and lives in the protected store (SPEC-006).

class LimitsSpec(BaseModel):
    max_params: int = 9_000_000_000           # total parameters, MoE counts total; <= 9_000_000_000
    max_latency_ms: int | None = None         # recorded in M0, enforced from M2
    max_memory_mb: int | None = None          # recorded in M0, enforced from M2

class TeacherSpec(BaseModel):
    kind: Literal["cloud", "local", "human"]
    name: str                                 # backend or model id, or "human-review"
    # The teacher sees data only where the privacy class allows it (REQ-003-13). Its margin over a student is
    # reported only for such data (ADR-019).
    # M0: `public` is not an exception. `allow` must be empty unless the class is `cloud_allowed` (REQ-002-24),
    # so a cloud teacher on `public` data is refused, fail-closed (R-06 F-06-09; Q-003-3).

class TaskSpec(BaseModel):                    # extra="forbid"
    spec_version: Literal[1]
    name: str                                 # ^[a-z][a-z0-9-]{1,62}$ ; equals the directory name
    version: int                              # >= 1
    shape: Shape                              # SPEC-004
    plugin: str | None = None                 # required when shape == "custom", forbidden otherwise
    description: str
    shape_config: dict[str, JsonValue]        # validated by the shape (SPEC-004)
    input_schema: dict[str, JsonValue]        # JSON Schema subset, section 1.3
    output_schema: dict[str, JsonValue]
    context: list[ContextSpec] = []
    checks: list[CheckRef] = []
    metric: MetricSpec
    gate: GateSpec
    split: SplitSpec
    limits: LimitsSpec = LimitsSpec()
    privacy: PrivacyPolicy = PrivacyPolicy()  # SPEC-002; YAML key "class": local_only | cloud_allowed | public. Frozen at carve: a later edit is refused, not applied (REQ-001-32)
    teacher: TeacherSpec | None = None
```

There is no budget in the task spec. A budget in an agent-writable file protects
nothing, so budgets live in the protected store (REQ-001-32). A `budget_usd` key
is an unknown key. The M1 per-task budget cap (REQ-003-10) is read from the
protected store too.

### 1.3 JSON Schema subset for `input_schema` and `output_schema`

Allowed keywords: `type`, `properties`, `required`, `additionalProperties`,
`enum`, `items`, `minLength`, `maxLength`, `pattern`, `minimum`, `maximum`
(integers only), `format` (`date` or `date-time`), `description`, `$ref`
(only `"#/$defs/money"`), `$defs` (only the injected `money`), `x-kind`.
Anything else is an issue `schema_keyword_unsupported`.

The loader makes this definition available at `#/$defs/money` in both schemas:

```json
{"type":"object","additionalProperties":false,"required":["amount_minor","currency"],
 "properties":{"amount_minor":{"type":"integer"},"currency":{"type":"string","pattern":"^[A-Z]{3}$"}}}
```

Rules:

- `"type": "number"` is allowed only with `"x-kind": "ratio"`.
- A property whose name matches `re.search(r"(^|_)(amount|price|cost|fee|balance|total)(_|$)", name)` MUST use `{"$ref": "#/$defs/money"}`, unless it carries `"x-kind": "count"`. The injected `$defs/money` and its own properties (`amount_minor`) are exempt. `total_count` matches and so needs `x-kind: count`; `subtotal` does not match.
- Schemas are checked with `jsonschema.Draft202012Validator.check_schema`.

### 1.4 Loader API

```python
class TaskSpecIssue(BaseModel):
    path: str            # JSON pointer, e.g. "/gate/floors/macro_f1"
    code: str            # one of the issue codes below
    message: str

def load_task_file(path: Path) -> TaskSpec                 # raises SubledgerError (code per section 1.5), issues in OpFailure.data when called via the op
def validate_task_file(path: Path) -> list[TaskSpecIssue]  # never raises for content problems; [] means valid
def spec_hash(spec: TaskSpec) -> str                       # content_id("ts", spec.model_dump(mode="json", by_alias=True))
def save_task(project_root: Path, spec: TaskSpec) -> "SavedTask"   # SavedTask{path, history_path, spec_hash, created: bool}
def render_template(shape: Shape, name: str) -> str        # YAML text; Classify only in M0
def json_schema() -> dict[str, JsonValue]                  # TaskSpec.model_json_schema()
```

Issue codes: `yaml_syntax`, `duplicate_key`, `unknown_key`, `missing_key`,
`bad_type`, `bad_name`, `name_dir_mismatch`, `bad_version`, `float_money`,
`model_too_large`, `cloud_teacher_on_local_only`, `bad_split`, `bad_threshold`,
`unknown_metric`, `schema_invalid`, `schema_keyword_unsupported`,
`number_without_kind`, `money_field_not_money`, `field_not_scored`,
`path_escape`, `secret_key`, `shape_config_invalid`, `version_not_incremented`,
`reserved_key`, `bad_gate`, `time_field_missing`, `group_by_missing`, `random_split_not_allowed`.

### 1.5 Which error code the loader raises

| Issues present | ErrorCode |
|---|---|
| any `cloud_teacher_on_local_only` | `E_PRIVACY_REFUSED` |
| else any `float_money` | `E_MONEY_FLOAT` |
| else any `model_too_large` | `E_MODEL_TOO_LARGE` |
| else any issue | `E_TASK_SPEC_INVALID` |

The error message says how many issues there are and shows the first. All
issues are returned together in the operation's `data` (the loader collects every issue; REQ-003-21 tests this in M1).

### 1.6 Full example (also the M0 gate task; S-M0-13 copies it to `tasks/examples/classify-expense/task.yaml`)

The gate numbers are example values for a smoke test on synthetic data. They are
not targets or benchmarks.

```yaml
spec_version: 1
name: classify-expense
version: 1
shape: classify
description: Assign an expense category to a bank transaction.
shape_config:
  label_field: category
  text_fields: [description]
  labels: [meals, office_supplies, software, travel, utilities, rent, payroll, bank_fees]
  payee_field: description       # input property the payee_lookup comparator keys on; must be in text_fields (SPEC-004)
input_schema:
  type: object
  additionalProperties: false
  required: [date, description, amount]
  properties:
    date: {type: string, format: date}
    description: {type: string, minLength: 1}
    amount: {$ref: "#/$defs/money"}
output_schema:
  type: object
  additionalProperties: false
  required: [category]
  properties:
    category:
      type: string
      enum: [meals, office_supplies, software, travel, utilities, rent, payroll, bank_fees]
context: []
checks: []
metric:
  primary: macro_f1
  secondary: [accuracy]
  scored_fields: [category]
  ignore_fields: []
gate:
  floors: {macro_f1: 0.5, accuracy_at_coverage: 0.5}
  baseline_margin: 0.0
  coverage: 0.5
  max_accepted_error: 0.1
  min_holdout_rows: 100
  min_units: 20
split: {method: time, train: 70, dev: 15, holdout: 15, time_field: date}
limits: {max_params: 9000000000, max_latency_ms: 500, max_memory_mb: 2048}
privacy: {class: local_only}
teacher: null
```

## 2 Requirements

- **REQ-003-01** `[withdrawn]` Withdrawn, merged into REQ-003-02. The ID stays so links and tests keep resolving.
- **REQ-003-02** `[M0 · S-M0-03]` The loader MUST read YAML with a safe loader, MUST reject a mapping with a duplicate key (issue `duplicate_key`) and an unknown key at any level of `TaskSpec` and its sub-models (issue `unknown_key`, with the JSON pointer of the key), and MUST reject `plugin`, a non-empty `checks` and a non-empty `context` in M0 with issue `reserved_key`.
- **REQ-003-03** `[M0 · S-M0-03]` The loader MUST require `name` to match `^[a-z][a-z0-9-]{1,62}$` and to equal the name of the directory that holds `task.yaml`.
- **REQ-003-04** `[M1]` The loader MUST reject `spec_version` other than 1, and `version` that is not an int of at least 1 (a bool is not an int). Trigger: a spec format change that old files must survive, or the first task spec edit after a run.
- **REQ-003-05** `[M1]` The loader MUST require `plugin` when `shape` is `custom` and MUST reject `plugin` for every other shape. Trigger: the first plugin shape (first task that does not fit a built-in shape).
- **REQ-003-06** `[M1]` The loader MUST reject `input_schema` or `output_schema` that uses a keyword outside the allowed list in section 1.3 (the valid-schema check is in REQ-003-08). Trigger: the first output check, or the first non-Classify task (SPEC-005).
- **REQ-003-07** `[M1]` The loader MUST reject a schema property of `"type": "number"` that has no `"x-kind": "ratio"`. Trigger: the first output check, or the first non-Classify task (SPEC-005).
- **REQ-003-08** `[M0 · S-M0-03]` The loader MUST reject a schema property whose name matches `re.search(r"(^|_)(amount|price|cost|fee|balance|total)(_|$)", name)` unless it is `{"$ref": "#/$defs/money"}` or has `"x-kind": "count"` (the injected `$defs/money` is exempt), MUST inject `$defs/money` into both schemas so that a document with a float or a string `amount_minor` fails validation, and MUST reject an `input_schema` or `output_schema` that fails `Draft202012Validator.check_schema`.
- **REQ-003-09** `[withdrawn]` Withdrawn, merged into REQ-003-08. The ID stays so links and tests keep resolving.
- **REQ-003-10** `[M1]` A per-task budget cap MUST be set through the protected `controls` table and never read from `task.yaml`, and an amount MUST parse with `parse_usd_micro` (a float fails with `E_MONEY_FLOAT`). Trigger: the first paid backend (a budget on the task).
- **REQ-003-11** `[M0 · S-M0-03]` The loader MUST reject `limits.max_params` above 9,000,000,000 with `E_MODEL_TOO_LARGE` and MUST default it to 9,000,000,000.
- **REQ-003-12** `[withdrawn]` Withdrawn, merged into REQ-002-24. The ID stays so links and tests keep resolving.
- **REQ-003-13** `[M0 · S-M0-03]` The loader MUST fail with `E_PRIVACY_REFUSED` when `teacher.kind` is `cloud` and either the privacy class is `local_only` or `teacher.name` is not in `privacy.allow`.
- **REQ-003-14** `[M0 · S-M0-03]` The loader MUST require `gate.floors` to hold only metrics the shape allows (SPEC-004), each a number from 0.0 to 1.0 with a floor for `metric.primary`, MUST require `gate.coverage` in (0, 1], `gate.max_accepted_error` from 0.0 to 1.0 with no default, `gate.baseline_margin` from 0.0 to 1.0, `gate.min_holdout_rows` as an int of at least 1 with no default, and `gate.min_units` as an int of at least 1.
- **REQ-003-15** `[withdrawn]` Withdrawn, merged into REQ-003-14. The ID stays so links and tests keep resolving.
- **REQ-003-16** `[M0 · S-M0-03]` The loader MUST require `split.train`, `split.dev` and `split.holdout` to be ints of at least 1 that sum to 100, MUST default `split.method` to `time` and require `split.time_field` to be a date property of `input_schema` for it, MUST require a non-empty `split.group_by` of `input_schema` property names for method `group` and MUST reject a non-empty `group_by` with method `time` or `random` (issue `bad_split`; mixed time-and-group splits are not defined in M0, F-03-13), and MUST reject method `random` unless `allow_random` is true (issue `random_split_not_allowed`).
- **REQ-003-17** `[M1]` The loader MUST reject a check reference that has keys other than `name`, `target` and `params`, or a repeated `(name, target)` pair. Trigger: the first output check, or the first non-Classify task (SPEC-005).
- **REQ-003-18** `[M1]` The loader MUST reject a context `source` that is absolute, contains `..`, or has a suffix other than `.csv`, `.json`, `.parquet`, and MUST reject duplicate context names. Trigger: the first task with a context table, such as a chart of accounts (categorisation preset).
- **REQ-003-19** `[M1]` The loader MUST reject a key matching `api_key|secret|token|password|credential` (case-insensitive) anywhere outside the property names inside `input_schema` and `output_schema`. Trigger: the first cloud teacher or the first API key in a task file.
- **REQ-003-20** `[M0 · S-M0-03]` For a Classify task the loader MUST require `metric.scored_fields` to equal exactly `[shape_config.label_field]`, MUST require `metric.ignore_fields` to be empty, and MUST report `field_not_scored` for any other combination, so the scorer always has the label to compare (F-03-14).
- **REQ-003-21** `[M1 · S-M1-06]` `validate_task_file` MUST return all issues of a file in one call, not only the first. Trigger: the first task authored by an agent or from a preset.
- **REQ-003-22** `[M1]` `spec_hash` MUST be unchanged by key order, comments and whitespace in the YAML, and MUST change when any field value changes. Trigger: a spec format change that old files must survive, or the first task spec edit after a run.
- **REQ-003-23** `[M1 · S-M1-06]` `save_task` MUST write `tasks/<name>/task.yaml` and a read-only `history/v<version>.yaml`, MUST write nothing new for an unchanged spec beyond creating a missing history file from `task.yaml` or restoring a missing `task.yaml`, or one older than the latest history version, from history, and MUST reject a changed spec whose `version` is not higher than the latest history version with `version_not_incremented`. A `task.yaml` with no history file counts as saved at its own version. A `task.yaml` that differs in more than comments and layout from the history file of its own version is a hand edit: every save MUST then fail with `E_VALIDATION`, name that history file, and write nothing. A hand edit that raises `version` is kept as that version's history file before the new save. An unreadable `task.yaml` or history file MUST fail with `E_TASK_SPEC_INVALID`, name the file without its content, and write nothing. Saves of one task are not locked against each other in M1: two concurrent saves can leave `task.yaml` at a lower version than the latest history file, and the next save restores it, so no version is lost. Trigger: a spec format change that old files must survive, or the first task spec edit after a run.
- **REQ-003-24** `[M1 · S-M1-06]` `render_template("classify", name)` MUST produce YAML that `load_task_file` accepts, and for any other shape MUST raise `E_SHAPE_NOT_IMPLEMENTED`. Trigger: the first task authored by an agent or from a preset.
- **REQ-003-25** `[M1]` `json_schema()` MUST equal the snapshot `tests/taskspec/snapshots/task_spec.schema.json`. Trigger: a spec format change that old files must survive, or the first task spec edit after a run.
- **REQ-003-26** `[M0 · S-M0-03]` The loader MUST accept the full example in section 1.6 unchanged (the test embeds that YAML as a fixture).
- **REQ-003-27** `[withdrawn]` Withdrawn, merged into REQ-004-05. The ID stays so links and tests keep resolving.
- **REQ-003-28** `[M1 · S-M1-04]` For method `time` the loader MUST accept `split.dev_from` and `split.holdout_from` in place of the three percents: two `YYYY-MM-DD` texts with `dev_from` before `holdout_from`. It MUST report `bad_split` when only one is given, when they are out of order or not such dates, when a percent is given as well, or when the method is not `time`. `spec_hash` of a task without the dates MUST NOT change. Trigger: the first comparison with an earlier model that was tested from a known date.

## 3 Acceptance

- **AC-003-02** `[REQ-003-02]` `tests/taskspec/test_loader.py::test_req_003_02_unknown_keys_rejected_with_pointer`
- **AC-003-03** `[REQ-003-03]` `tests/taskspec/test_loader.py::test_req_003_03_name_rules_and_dir_match`
- **AC-003-04** `[REQ-003-04]` `tests/taskspec/test_loader.py::test_req_003_04_spec_version_and_version`
- **AC-003-05** `[REQ-003-05]` `tests/taskspec/test_loader.py::test_req_003_05_plugin_only_for_custom`
- **AC-003-06** `[REQ-003-06]` `tests/taskspec/test_schemas.py::test_req_003_06_schema_subset_enforced`
- **AC-003-07** `[REQ-003-07]` `tests/taskspec/test_schemas.py::test_req_003_07_number_needs_ratio_kind`
- **AC-003-08** `[REQ-003-08]` `tests/taskspec/test_schemas.py::test_req_003_08_money_named_fields_must_be_money`
- **AC-003-10** `[REQ-003-10]` `tests/taskspec/test_loader.py::test_req_003_10_budget_from_protected_store_only`
- **AC-003-11** `[REQ-003-11]` `tests/taskspec/test_loader.py::test_req_003_11_max_params_cap`
- **AC-003-13** `[REQ-003-13]` `tests/taskspec/test_loader.py::test_req_003_13_cloud_teacher_on_local_only_refused`
- **AC-003-14** `[REQ-003-14]` `tests/taskspec/test_loader.py::test_req_003_14_gate_floors_coverage_margin`
- **AC-003-16** `[REQ-003-16]` `tests/taskspec/test_loader.py::test_req_003_16_split_percents_and_group_by`
- **AC-003-17** `[REQ-003-17]` `tests/taskspec/test_loader.py::test_req_003_17_check_refs_shape`
- **AC-003-18** `[REQ-003-18]` `tests/taskspec/test_loader.py::test_req_003_18_context_paths_safe`
- **AC-003-19** `[REQ-003-19]` `tests/taskspec/test_loader.py::test_req_003_19_secret_keys_rejected`
- **AC-003-20** `[REQ-003-20]` `tests/taskspec/test_loader.py::test_req_003_20_label_field_required_and_scored`
- **AC-003-21** `[REQ-003-21]` `tests/taskspec/test_loader.py::test_req_003_21_all_issues_returned`
- **AC-003-22** `[REQ-003-22]` `tests/taskspec/test_history.py::test_req_003_22_spec_hash_stability`
- **AC-003-23** `[REQ-003-23]` `tests/taskspec/test_history.py::test_req_003_23_save_and_version_rule`, `tests/taskspec/test_history.py::test_req_003_23_history_is_never_lost`, `tests/taskspec/test_history.py::test_req_003_23_hand_edit_is_not_saved_over`, `tests/taskspec/test_history.py::test_req_003_23_hand_edit_blocks_a_new_version`, `tests/taskspec/test_history.py::test_req_003_23_unreadable_file_is_named`
- **AC-003-24** `[REQ-003-24]` `tests/taskspec/test_template.py::test_req_003_24_classify_template_loads`
- **AC-003-25** `[REQ-003-25]` `tests/taskspec/test_schema_snapshot.py::test_req_003_25_json_schema_matches_snapshot`
- **AC-003-26** `[REQ-003-26]` `tests/taskspec/test_loader.py::test_req_003_26_full_example_loads`
- **AC-003-28** `[REQ-003-28]` `tests/taskspec/test_loader.py::test_req_003_28_split_by_date`

## 4 Failure modes

- [RISK-07](../risks.md#risk-07) Six shapes do not fit a real task. `custom` plus `plugin` is the escape hatch (REQ-003-05, built when the first task does not fit). A shape-specific field goes in `shape_config`, so the core model does not change.
- [RISK-13](../risks.md#risk-13) Weak checks give false confidence. M0 tasks have no `checks` (REQ-003-02); the checks library (SPEC-005) arrives with the first non-Classify task, with `uncovered_fields` in its report. REQ-003-20 stops a field from being silently unscored.
- [RISK-04](../risks.md#risk-04) Real data leaks. A cloud teacher on a `local_only` task is refused when the file is loaded, before any data is read (REQ-003-13). Secrets in task files are rejected from the first cloud teacher on (REQ-003-19, M1).
- [RISK-02](../risks.md#risk-02) The engineer agent edits `task.yaml` to loosen the gate. `task.yaml` is agent-writable by design, so the scorer does not trust it after the lock: the gate, metric and split are frozen into the protected store at `data carve` and `eval run` refuses with `E_GATE_FAILED` ("gate changed since lock") when `task.yaml` differs (REQ-001-32, REQ-007-32).
- Float given where money is required (an `amount_minor` that is a float). Refused with `E_MONEY_FLOAT` when the value is parsed by `Money`, and by schema validation in the importer (REQ-003-08).
- Spec edited after data was imported. Datasets do not depend on the spec version. A schema change that makes old rows invalid is caught at the next import and at `run start`.

## 5 Out of scope

- What each shape means and its recipe (SPEC-004).
- Whether check names exist (SPEC-005; M1).
- Authoring specs from plain English (M6).
- Per-class floors on the gate (Q-003-1) and budgets in the task file (budgets live in the protected store).
- Multi-label output and structured array outputs beyond what JSON Schema allows. A task may declare them, but only Classify with one label field has a recipe in M0.

## 6 Open questions

- **Q-003-1** Should `gate.floors` allow a per-class floor (for example, recall on a rare class)? Owner: coordinator. Due: M1 planning.
- **Q-003-2** Closed: `description` must be non-empty (`min_length=1`, S-M0-03).
- **Q-003-3** Should a `public` task accept a cloud teacher without an `allow` entry? M0 answer: no, it is refused (fail-closed). Owner: coordinator. Due: M1, with the first cloud teacher.
