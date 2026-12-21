# SPEC-003 Task spec format

- ID: SPEC-003
- Status: draft
- Serves: [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0
- Built by: S-M0-03

A task spec is the single file that says what a task is: its inputs and outputs,
its checks, its metric and gate, its limits and its privacy class. A new
accounting task is a new `task.yaml`, with no new core code.

Decisions behind this spec: [ADR-002](../adr/ADR-002-pydantic-v2-contracts.md),
[ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
[ADR-006](../adr/ADR-006-code-decides.md).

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
    scored_fields: list[str]          # output_schema properties the scorer compares
    ignore_fields: list[IgnoredField] = []   # IgnoredField{field: str, reason: str (non-empty)}

class GateSpec(BaseModel):
    thresholds: dict[str, int]        # metric name -> minimum, in basis points 0..10000
    min_holdout_rows: int             # >= 1, required, no default
    # teacher_margin_bp: int | None   reserved for M1; present in the model, must be None in M0

class SplitSpec(BaseModel):
    train: int; val: int; holdout: int        # whole percents, each >= 1, sum to 100
    seed: int
    group_by: list[str] = []                  # input field names; rows with equal values land in one partition

class LimitsSpec(BaseModel):
    max_params: int = 9_000_000_000           # total parameters, MoE counts total; <= 9_000_000_000
    max_latency_ms: int | None = None         # recorded in M0, enforced from M2
    max_memory_mb: int | None = None          # recorded in M0, enforced from M2

class TeacherSpec(BaseModel):
    kind: Literal["cloud", "local", "human"]
    name: str                                 # backend or model id, or "human-review"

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
    privacy: PrivacyPolicy = PrivacyPolicy()  # SPEC-002; YAML key "class"
    teacher: TeacherSpec | None = None
    budget_micro_usd: int                     # YAML key "budget_usd": int (whole USD) or quoted decimal string; never a float
```

`budget_usd` in YAML is parsed with `parse_usd_micro` and written back as a
6-place string (`"5.000000"`) when the spec is serialised.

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
- A property whose name matches `amount|price|cost|fee|balance|total` MUST use `{"$ref": "#/$defs/money"}`, unless it carries `"x-kind": "count"`.
- Schemas are checked with `jsonschema.Draft202012Validator.check_schema`.

### 1.4 Loader API

```python
class TaskSpecIssue(BaseModel):
    path: str            # JSON pointer, e.g. "/gate/thresholds/macro_f1"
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
`path_escape`, `secret_key`, `shape_config_invalid`, `version_not_incremented`.

### 1.5 Which error code the loader raises

| Issues present | ErrorCode |
|---|---|
| any `cloud_teacher_on_local_only` | `E_PRIVACY_REFUSED` |
| else any `float_money` | `E_MONEY_FLOAT` |
| else any `model_too_large` | `E_MODEL_TOO_LARGE` |
| else any issue | `E_TASK_SPEC_INVALID` |

The error message says how many issues there are and shows the first. All
issues are returned together in the operation's `data` (REQ-003-21).

### 1.6 Full example (also the M0 gate task; S-M0-11 copies it to `tasks/examples/classify-expense/task.yaml`)

The gate numbers are example values for a smoke test. They are not targets or
benchmarks.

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
input_schema:
  type: object
  additionalProperties: false
  required: [description, amount]
  properties:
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
checks:
  - {name: schema_valid, target: label}
  - {name: label_in_set, target: label}
  - {name: money_wellformed, target: label}
  - {name: schema_valid, target: output}
  - {name: label_in_set, target: output}
metric:
  primary: macro_f1
  secondary: [accuracy]
  scored_fields: [category]
  ignore_fields: []
gate:
  thresholds: {macro_f1: 8000, accuracy: 8000, checks_pass_rate: 10000}
  min_holdout_rows: 100
split: {train: 70, val: 15, holdout: 15, seed: 1337, group_by: []}
limits: {max_params: 9000000000, max_latency_ms: 500, max_memory_mb: 2048}
privacy: {class: local_only}
teacher: null
budget_usd: "0"
```

## 2 Requirements

- **REQ-003-01** `[M0 · S-M0-03]` The loader MUST read YAML with a safe loader and MUST reject a mapping with a duplicate key (issue `duplicate_key`, with the key path).
- **REQ-003-02** `[M0 · S-M0-03]` The loader MUST reject an unknown key at any level of `TaskSpec` and its sub-models, with the JSON pointer of the key in the issue.
- **REQ-003-03** `[M0 · S-M0-03]` The loader MUST require `name` to match `^[a-z][a-z0-9-]{1,62}$` and to equal the name of the directory that holds `task.yaml`.
- **REQ-003-04** `[M0 · S-M0-03]` The loader MUST reject `spec_version` other than 1, and `version` that is not an int of at least 1 (a bool is not an int).
- **REQ-003-05** `[M0 · S-M0-03]` The loader MUST require `plugin` when `shape` is `custom` and MUST reject `plugin` for every other shape.
- **REQ-003-06** `[M0 · S-M0-03]` The loader MUST reject `input_schema` or `output_schema` that is not a valid JSON Schema 2020-12 object schema or that uses a keyword outside the allowed list in section 1.3.
- **REQ-003-07** `[M0 · S-M0-03]` The loader MUST reject a schema property of `"type": "number"` that has no `"x-kind": "ratio"`.
- **REQ-003-08** `[M0 · S-M0-03]` The loader MUST reject a schema property whose name matches `amount|price|cost|fee|balance|total` unless it is `{"$ref": "#/$defs/money"}` or has `"x-kind": "count"`.
- **REQ-003-09** `[M0 · S-M0-03]` `$defs/money` MUST be injected into both schemas, and a document with a float or a string `amount_minor` MUST fail validation against them.
- **REQ-003-10** `[M0 · S-M0-03]` The loader MUST accept `budget_usd` as an int or a quoted decimal string with up to 6 fractional digits and MUST fail with `E_MONEY_FLOAT` when YAML parses it as a float.
- **REQ-003-11** `[M0 · S-M0-03]` The loader MUST reject `limits.max_params` above 9,000,000,000 with `E_MODEL_TOO_LARGE` and MUST default it to 9,000,000,000.
- **REQ-003-12** `[M0 · S-M0-03]` A task spec with no `privacy` key MUST load with class `local_only`, and `cloud_ok` with an empty `allow` MUST be rejected.
- **REQ-003-13** `[M0 · S-M0-03]` The loader MUST fail with `E_PRIVACY_REFUSED` when `teacher.kind` is `cloud` and the privacy class is `local_only`, or the teacher name is not in `privacy.allow`.
- **REQ-003-14** `[M0 · S-M0-03]` The loader MUST require every `gate.thresholds` value to be an int from 0 to 10000, every key to be a metric allowed by the shape or `checks_pass_rate`, and a threshold to exist for `metric.primary`.
- **REQ-003-15** `[M0 · S-M0-03]` The loader MUST require `gate.min_holdout_rows` as an int of at least 1 with no default.
- **REQ-003-16** `[M0 · S-M0-03]` The loader MUST require `split.train`, `split.val` and `split.holdout` to be ints of at least 1 that sum to 100, and every `split.group_by` name to be a property of `input_schema`.
- **REQ-003-17** `[M0 · S-M0-03]` The loader MUST reject a check reference that has keys other than `name`, `target` and `params`, or a repeated `(name, target)` pair.
- **REQ-003-18** `[M0 · S-M0-03]` The loader MUST reject a context `source` that is absolute, contains `..`, or has a suffix other than `.csv`, `.json`, `.parquet`, and MUST reject duplicate context names.
- **REQ-003-19** `[M0 · S-M0-03]` The loader MUST reject a key matching `api_key|secret|token|password|credential` (case-insensitive) anywhere outside the property names inside `input_schema` and `output_schema`.
- **REQ-003-20** `[M0 · S-M0-03]` The loader MUST require every `output_schema` property to appear in exactly one of `metric.scored_fields` and `metric.ignore_fields`, and every ignored field to carry a non-empty reason.
- **REQ-003-21** `[M0 · S-M0-03]` `validate_task_file` MUST return all issues of a file in one call, not only the first.
- **REQ-003-22** `[M0 · S-M0-03]` `spec_hash` MUST be unchanged by key order, comments and whitespace in the YAML, and MUST change when any field value changes.
- **REQ-003-23** `[M0 · S-M0-03]` `save_task` MUST write `tasks/<name>/task.yaml` and a read-only `history/v<version>.yaml`, MUST be a no-op for an unchanged spec, and MUST reject a changed spec whose `version` is not higher than the latest history version with `version_not_incremented`.
- **REQ-003-24** `[M0 · S-M0-03]` `render_template("classify", name)` MUST produce YAML that `load_task_file` accepts, and for any other shape MUST raise `E_SHAPE_NOT_IMPLEMENTED`.
- **REQ-003-25** `[M0 · S-M0-03]` `json_schema()` MUST equal the snapshot `tests/taskspec/snapshots/task_spec.schema.json`.
- **REQ-003-26** `[M0 · S-M0-03]` The loader MUST accept the full example in section 1.6 unchanged (the test embeds that YAML as a fixture).
- **REQ-003-27** `[M0 · S-M0-03]` The loader MUST validate `shape_config` through the shape descriptor (SPEC-004) and report failures with issue `shape_config_invalid`.

## 3 Acceptance

- **AC-003-01** `[REQ-003-01]` `tests/taskspec/test_loader.py::test_req_003_01_safe_load_and_duplicate_keys`
- **AC-003-02** `[REQ-003-02]` `tests/taskspec/test_loader.py::test_req_003_02_unknown_keys_rejected_with_pointer`
- **AC-003-03** `[REQ-003-03]` `tests/taskspec/test_loader.py::test_req_003_03_name_rules_and_dir_match`
- **AC-003-04** `[REQ-003-04]` `tests/taskspec/test_loader.py::test_req_003_04_spec_version_and_version`
- **AC-003-05** `[REQ-003-05]` `tests/taskspec/test_loader.py::test_req_003_05_plugin_only_for_custom`
- **AC-003-06** `[REQ-003-06]` `tests/taskspec/test_schemas.py::test_req_003_06_schema_subset_enforced`
- **AC-003-07** `[REQ-003-07]` `tests/taskspec/test_schemas.py::test_req_003_07_number_needs_ratio_kind`
- **AC-003-08** `[REQ-003-08]` `tests/taskspec/test_schemas.py::test_req_003_08_money_named_fields_must_be_money`
- **AC-003-09** `[REQ-003-09]` `tests/taskspec/test_schemas.py::test_req_003_09_money_def_injected_and_strict`
- **AC-003-10** `[REQ-003-10]` `tests/taskspec/test_loader.py::test_req_003_10_budget_forms_and_float_refused`
- **AC-003-11** `[REQ-003-11]` `tests/taskspec/test_loader.py::test_req_003_11_max_params_cap`
- **AC-003-12** `[REQ-003-12]` `tests/taskspec/test_loader.py::test_req_003_12_privacy_default_and_cloud_allow`
- **AC-003-13** `[REQ-003-13]` `tests/taskspec/test_loader.py::test_req_003_13_cloud_teacher_on_local_only_refused`
- **AC-003-14** `[REQ-003-14]` `tests/taskspec/test_loader.py::test_req_003_14_gate_thresholds`
- **AC-003-15** `[REQ-003-15]` `tests/taskspec/test_loader.py::test_req_003_15_min_holdout_rows_required`
- **AC-003-16** `[REQ-003-16]` `tests/taskspec/test_loader.py::test_req_003_16_split_percents_and_group_by`
- **AC-003-17** `[REQ-003-17]` `tests/taskspec/test_loader.py::test_req_003_17_check_refs_shape`
- **AC-003-18** `[REQ-003-18]` `tests/taskspec/test_loader.py::test_req_003_18_context_paths_safe`
- **AC-003-19** `[REQ-003-19]` `tests/taskspec/test_loader.py::test_req_003_19_secret_keys_rejected`
- **AC-003-20** `[REQ-003-20]` `tests/taskspec/test_loader.py::test_req_003_20_every_output_field_scored_or_ignored`
- **AC-003-21** `[REQ-003-21]` `tests/taskspec/test_loader.py::test_req_003_21_all_issues_returned`
- **AC-003-22** `[REQ-003-22]` `tests/taskspec/test_history.py::test_req_003_22_spec_hash_stability`
- **AC-003-23** `[REQ-003-23]` `tests/taskspec/test_history.py::test_req_003_23_save_and_version_rule`
- **AC-003-24** `[REQ-003-24]` `tests/taskspec/test_template.py::test_req_003_24_classify_template_loads`
- **AC-003-25** `[REQ-003-25]` `tests/taskspec/test_schema_snapshot.py::test_req_003_25_json_schema_matches_snapshot`
- **AC-003-26** `[REQ-003-26]` `tests/taskspec/test_loader.py::test_req_003_26_full_example_loads`
- **AC-003-27** `[REQ-003-27]` `tests/taskspec/test_loader.py::test_req_003_27_shape_config_validated_by_shape`

## 4 Failure modes

- [RISK-07](../risks.md#risk-07) Six shapes do not fit a real task. `custom` plus `plugin` is the escape hatch (REQ-003-05). A shape-specific field goes in `shape_config`, so the core model does not change.
- [RISK-13](../risks.md#risk-13) Weak checks give false confidence. A task with no `checks` is valid, and the check report lists each output field that no check covers as `uncovered_fields` (SPEC-005). REQ-003-20 stops a field from being silently unscored.
- [RISK-04](../risks.md#risk-04) Real data leaks. A cloud teacher on a `local_only` task is refused when the file is loaded, before any data is read (REQ-003-13). Secrets in task files are rejected (REQ-003-19).
- [RISK-02](../risks.md#risk-02) The engineer agent edits `task.yaml` to loosen the gate. `task.yaml` is agent-writable by design. Every evaluation records `spec_hash`, and promotion requires the hash that the report was scored under (SPEC-007). A loosened gate shows in the history files.
- Float parsed from YAML (`budget_usd: 5.00`). Refused with `E_MONEY_FLOAT`; the hint says to quote the value.
- Spec edited after data was imported. Datasets do not depend on the spec version. A schema change that makes old rows invalid is caught at the next import and at `run start`.

## 5 Out of scope

- What each shape means and its recipe (SPEC-004).
- Whether check names exist (SPEC-005 and the CLI `task validate`, which calls both).
- Authoring specs from plain English (M6).
- Multi-label output and structured array outputs beyond what JSON Schema allows. A task may declare them, but only Classify with one label field has a recipe in M0.

## 6 Open questions

- **Q-003-1** Should `gate.thresholds` allow a per-class floor (for example, recall on a rare class)? Owner: coordinator. Due: M1 planning.
- **Q-003-2** Is `description` required to be non-empty? Proposal: yes. Owner: S-M0-03 builder. Due: at build.
