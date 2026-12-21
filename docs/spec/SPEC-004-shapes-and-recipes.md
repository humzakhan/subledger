# SPEC-004 Shapes and recipes

- ID: SPEC-004
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02)
- Milestone: M0 (Classify only; the other shapes are descriptors)
- Built by: S-M0-03 (shape registry), S-M0-11 (the M0 gate task, section 1.6)

A shape is one of six recipe families. This spec defines the shape registry that
`task.yaml` points at, and the one recipe that has code in M0: Classify.

Decisions behind this spec: [ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
[ADR-010](../adr/ADR-010-9b-parameter-cap-qwen35.md).

## 1 Contract

Code: `src/subledger/shapes/` (`enums.py`, `descriptors.py`, `registry.py`, `classify.py`, `plugins.py`).
This package MUST NOT import `subledger.taskspec`, `numpy` or `sklearn`.

### 1.1 Types

```python
class Shape(StrEnum):
    EXTRACT = "extract"; CLASSIFY = "classify"; MATCH = "match"
    DETECT = "detect"; TRANSFORM = "transform"; EXPLAIN = "explain"; CUSTOM = "custom"

class RungKind(StrEnum):
    RULES = "rules"; CODE_PARSER = "code_parser"; OCR = "ocr"; TEMPLATE = "template"
    CLASSICAL = "classical"; EMBEDDING_HEAD = "embedding_head"; ENCODER_FINETUNE = "encoder_finetune"
    RERANKER = "reranker"; GRADIENT_BOOSTING = "gradient_boosting"; LORA = "lora"

class RungDescriptor(BaseModel):      # frozen
    order: int                        # 0-based, strictly increasing within a shape
    kind: RungKind
    model_ref: str | None             # registry id (SPEC-010); None for rules and templates
    min_milestone: str                # earliest milestone that can run it: "M0".."M7" or "later"; a planning estimate

class RecipeDescriptor(BaseModel):    # frozen
    recipe_id: str                    # "classify/v1"
    data_build: str                   # one sentence: how rows become training examples
    training_methods: list[str]       # method names a backend must support (SPEC-009 `Capabilities.methods`)
    backends: list[str]               # backend names that implement it today
    production_form_rule: str         # one sentence: training inputs must have the production input form

class ConfigIssue(BaseModel):         # frozen
    path: str; code: str; message: str

class ShapeDescriptor(BaseModel):
    shape: Shape
    title: str
    allowed_metrics: list[str]
    default_primary: str
    evidence_kind: Literal["deterministic", "judged"]
    implemented_in: str               # "M0" for Classify; "later" otherwise in M0
    ladder: list[RungDescriptor]
    recipe: RecipeDescriptor | None
    # callable, not serialised:
    # validate_config(shape_config, input_schema, output_schema) -> list[ConfigIssue]
```

```python
# registry.py
def get_descriptor(shape: Shape, plugin: str | None = None) -> ShapeDescriptor
def require_implemented(shape: Shape) -> ShapeDescriptor     # raises SubledgerError(E_SHAPE_NOT_IMPLEMENTED)
def all_descriptors() -> list[ShapeDescriptor]               # the six built-ins, in enum order
def load_shape_plugins() -> dict[str, ShapeDescriptor]        # entry-point group "subledger.shapes"
```

### 1.2 Ladders (from the planning brief; rung order is climb order)

`model_ref` values are registry ids (SPEC-010). Candidates are unverified until
a model is added to the registry with a check of its name, size and licence.

| Shape | Rungs (kind: model_ref, min_milestone) |
|---|---|
| Extract | `code_parser`: None, M1 → `ocr`: glm-ocr-0.9b, M1 → `ocr`: paddleocr-vl, M1 → `ocr`: lightonocr-2-1b, M1 → `lora`: qwen3.5-0.8b, M1 → `lora`: qwen3.5-2b, M1 → `lora`: qwen3.5-4b, M1 → `lora`: qwen3.5-9b, M1 |
| Classify | `rules`: None, M1 → `classical`: classical-tfidf-logreg, **M0** → `embedding_head`: qwen3-embedding-0.6b, M1 → `encoder_finetune`: modernbert-base, M3 → `reranker`: qwen3-reranker-0.6b, M3 → `lora`: qwen3.5-2b, M3 → `lora`: qwen3.5-4b, M3 |
| Match | `rules`: None, M3 → `embedding_head`: qwen3-embedding-0.6b, M3 → `reranker`: gte-reranker-modernbert-base, M3 → `reranker`: qwen3-reranker-0.6b, M3 → `reranker`: qwen3-reranker-4b, M3 |
| Detect | `rules`: None, M3 → `gradient_boosting`: classical-lightgbm, M3 → `embedding_head`: qwen3-embedding-0.6b, M3 → `lora`: qwen3.5-2b, M3 |
| Transform | `template`: None, later → `lora`: qwen3.5-2b, later → `lora`: qwen3.5-4b, later → `lora`: qwen3.5-9b, later |
| Explain | `template`: None, later → `lora`: qwen3.5-4b, later → `lora`: qwen3.5-9b, later |

The `classical-tfidf-logreg` rung is an addition to the brief's Classify ladder.
It is the rung the M0 gate task trains, because it runs on CPU with only the
`train` extra (see Q-004-1).

### 1.3 Allowed metrics

Metric values are integers in basis points (SPEC-007). `checks_pass_rate` is
allowed for every shape.

| Shape | `allowed_metrics` | `default_primary` | `evidence_kind` | Scorer in M0 |
|---|---|---|---|---|
| Classify | `accuracy`, `macro_f1` | `macro_f1` | deterministic | yes |
| Extract | `field_exact_match`, `record_exact_match`, `reconciliation_rate` | `field_exact_match` | deterministic | no |
| Match | `recall_at_1`, `mrr` | `mrr` | deterministic | no |
| Detect | `flag_precision`, `flag_recall`, `flag_f1` | `flag_f1` | deterministic | no |
| Transform | `entry_exact_match`, `balance_rate` | `entry_exact_match` | deterministic | no |
| Explain | `grounding_rate`, `judge_score` | `grounding_rate` | judged | no |

An Explain result has no deterministic proof. Its report MUST say "judged, not
proven" (REQ-004-08).

### 1.4 Classify `shape_config`

```yaml
shape_config:
  label_field: category          # property of output_schema, type string, with enum
  text_fields: [description]     # properties of input_schema used as model text (at least one)
  labels: [a, b, c]              # at least 2, unique, non-empty strings; equals the enum of label_field
```

Classify recipe (`classify/v1`):

- `data_build`: "one training example per accepted row: text from `text_fields`, target is the label".
- `training_methods`: `["tfidf_logreg"]`. `backends`: `["local-cpu"]`.
- `production_form_rule`: "training rows MUST have the same input form as production rows; they are validated against `input_schema` at import".

`output_schema.properties` MUST contain exactly `label_field` in M0.

### 1.5 Plugins

Entry-point group `subledger.shapes`. Each entry is a callable returning a
`ShapeDescriptor` with `shape = Shape.CUSTOM`. The entry-point name is the value
used in `task.yaml` `plugin:`. A plugin cannot replace a built-in shape, the
checks library or the scorer. Its metrics are computed by built-in metric code
or by a metric function the plugin registers in the scorer's metric registry,
and the scorer (not the plugin) writes the report.

### 1.6 The M0 gate task (built by S-M0-11)

The M0 gate runs the Classify recipe end to end on synthetic data, on CPU, from a clean checkout:
spec, data, train, score, report. Synthetic data makes it a smoke test. It proves the pipeline, not a model.

Files: `tasks/examples/classify-expense/task.yaml` (the exact YAML in SPEC-003 section 1.6),
`tools/synth_classify/` (generator), `tests/e2e/`.

Generator: `python -m tools.synth_classify --out PATH --rows N --seed S [--ambiguous-pct P]`
(defaults `N = 1000`, `S = 20261221`, `P = 3`). It writes one CSV with the header
`description,amount,currency,category`.

- Labels: the eight labels of the example task.
- For each label, a fixed list of six fictional merchant words. A description is one to three words from the row's label list, then, for about half of the rows, a store number such as `#4821`.
- `P` percent of rows get an ambiguous description (`payment`, `transfer`, `misc`) and a random label.
- `amount` is built from an integer number of cents drawn with `random.Random(S)` and printed as `f"{c // 100}.{c % 100:02d}"`. No float is created. `currency` is `USD`.
- Rows are unique on `(description, amount)`: the generator redraws a row that repeats.
- Output is deterministic: the same arguments give the same bytes.

Flow the e2e tests run (via the CLI): `project init`, `task new` or copy of the example, `data import --provenance synthetic`,
`data lock-holdout`, `run start`, `job wait`, `eval run`, `eval report`, then `model promote` (refused).
Expected end state: `eval run` returns `ok` with `gate.passed` true, `evidence` `smoke`, `promotable` false, and
a warning `smoke_evidence`; `model promote` returns `E_GATE_EVIDENCE_NOT_REAL` (exit 4).

## 2 Requirements

- **REQ-004-01** `[M0 · S-M0-03]` `Shape` MUST have exactly the values `extract, classify, match, detect, transform, explain, custom`.
- **REQ-004-02** `[M0 · S-M0-03]` `all_descriptors()` MUST return one descriptor for each of the six built-in shapes, in the enum order, and `get_descriptor(Shape.CUSTOM)` without a plugin MUST raise `E_VALIDATION`.
- **REQ-004-03** `[M0 · S-M0-03]` Each descriptor's ladder MUST have unique `order` values starting at 0 and its `(kind, model_ref, min_milestone)` sequence MUST equal the table in section 1.2.
- **REQ-004-04** `[M0 · S-M0-03]` `require_implemented` MUST return the descriptor for `classify` and raise `E_SHAPE_NOT_IMPLEMENTED` for the other five built-in shapes, with `implemented_in` set to `M0` for Classify and `later` for the others.
- **REQ-004-05** `[M0 · S-M0-03]` Classify `validate_config` MUST report `shape_config_invalid` when `labels` has fewer than 2 entries, has duplicates or empty strings, differs as a set from the `enum` of `label_field`, or when `label_field` is not a string property of `output_schema`.
- **REQ-004-06** `[M0 · S-M0-03]` Classify `validate_config` MUST report `shape_config_invalid` when `text_fields` is empty or names a property that is not in `input_schema`, and when `output_schema.properties` has any property other than `label_field`.
- **REQ-004-07** `[M0 · S-M0-03]` The Classify descriptor MUST have `allowed_metrics == ["accuracy", "macro_f1"]` and `default_primary == "macro_f1"`, and the table in section 1.3 MUST hold for all shapes.
- **REQ-004-08** `[M0 · S-M0-03]` The Explain descriptor MUST have `evidence_kind == "judged"` and every other built-in descriptor MUST have `"deterministic"`.
- **REQ-004-09** `[M0 · S-M0-03]` `load_shape_plugins` MUST load descriptors from the `subledger.shapes` entry-point group, MUST reject a plugin descriptor whose `shape` is not `custom`, and MUST NOT let a plugin name shadow a built-in shape name.
- **REQ-004-10** `[M0 · S-M0-03]` The Classify recipe MUST be `classify/v1` with `training_methods == ["tfidf_logreg"]` and `backends == ["local-cpu"]`.
- **REQ-004-11** `[M0 · S-M0-03]` Importing `subledger.shapes` MUST NOT import `numpy`, `sklearn`, `pyarrow`, `duckdb` or `subledger.taskspec`.

- **REQ-004-12** `[M0 · S-M0-11]` The generator MUST be deterministic (same arguments, same bytes), MUST write the header and columns in section 1.6, MUST create no float, and MUST NOT repeat a `(description, amount)` pair.
- **REQ-004-13** `[M0 · S-M0-11]` The file `tasks/examples/classify-expense/task.yaml` MUST load with `load_task_file`, MUST pass `validate_check_refs`, and MUST have the same `spec_hash` as the YAML in SPEC-003 section 1.6.
- **REQ-004-14** `[M0 · S-M0-11]` Starting from an empty directory, the flow in section 1.6 MUST run through the real CLI as a subprocess and MUST end with `eval run` ok, `gate.passed` true, `evidence` `smoke` and `promotable` false.
- **REQ-004-15** `[M0 · S-M0-11]` After that flow, `model promote` with a validly issued token MUST fail with `E_GATE_EVIDENCE_NOT_REAL` (exit 4) and the token MUST remain unused.
- **REQ-004-16** `[M0 · S-M0-11]` Running `run start` for the `local_only` example task with a backend whose `data_leaves_machine` is true MUST exit 8, and no file under `runs/` and no ledger row MUST exist afterwards.
- **REQ-004-17** `[M0 · S-M0-11]` After the flow, no file under the project directory MUST contain the canonical input JSON of any holdout row, and `report.json` MUST contain no row text.
- **REQ-004-18** `[M0 · S-M0-11]` After the flow, every cost field MUST be `"0.000000"` or integer 0, `ledger verify` MUST be ok, and no JSON file under `runs/` MUST contain a float token in a money or metric field.
- **REQ-004-19** `[M0 · S-M0-11]` Running the flow twice in two empty directories with the same seeds MUST give the same `dataset_hash`, the same `metrics_bp` and the same `report_id`.
- **REQ-004-20** `[M0 · S-M0-11]` After the flow, `subledger doctor --json` MUST return `ok` and `python -m tools.spec_check` MUST pass.
- **REQ-004-21** `[M0 · S-M0-11]` `predict run` on the trained run with three example inputs MUST return one item per input, each with a label from the label set, and `checks_ok` true.

## 3 Acceptance

- **AC-004-01** `[REQ-004-01]` `tests/shapes/test_registry.py::test_req_004_01_shape_values`
- **AC-004-02** `[REQ-004-02]` `tests/shapes/test_registry.py::test_req_004_02_six_descriptors_custom_needs_plugin`
- **AC-004-03** `[REQ-004-03]` `tests/shapes/test_registry.py::test_req_004_03_ladders_match_table`
- **AC-004-04** `[REQ-004-04]` `tests/shapes/test_registry.py::test_req_004_04_only_classify_implemented`
- **AC-004-05** `[REQ-004-05]` `tests/shapes/test_classify.py::test_req_004_05_labels_validation`
- **AC-004-06** `[REQ-004-06]` `tests/shapes/test_classify.py::test_req_004_06_text_fields_and_single_output_field`
- **AC-004-07** `[REQ-004-07]` `tests/shapes/test_registry.py::test_req_004_07_metric_tables`
- **AC-004-08** `[REQ-004-08]` `tests/shapes/test_registry.py::test_req_004_08_explain_is_judged`
- **AC-004-09** `[REQ-004-09]` `tests/shapes/test_plugins.py::test_req_004_09_plugin_rules`
- **AC-004-10** `[REQ-004-10]` `tests/shapes/test_classify.py::test_req_004_10_recipe_descriptor`
- **AC-004-11** `[REQ-004-11]` `tests/shapes/test_registry.py::test_req_004_11_import_is_light`

- **AC-004-12** `[REQ-004-12]` `tests/e2e/test_generator.py::test_req_004_12_generator_deterministic_and_floatless`
- **AC-004-13** `[REQ-004-13]` `tests/e2e/test_example_task.py::test_req_004_13_example_task_loads_and_hash_matches`
- **AC-004-14** `[REQ-004-14]` `tests/e2e/test_gate_flow.py::test_req_004_14_full_flow_via_cli_subprocess`
- **AC-004-15** `[REQ-004-15]` `tests/e2e/test_gate_flow.py::test_req_004_15_smoke_run_cannot_be_promoted`
- **AC-004-16** `[REQ-004-16]` `tests/e2e/test_gate_flow.py::test_req_004_16_privacy_refusal_exit_8_and_no_side_effects`
- **AC-004-17** `[REQ-004-17]` `tests/e2e/test_gate_flow.py::test_req_004_17_holdout_rows_absent_from_project_dir`
- **AC-004-18** `[REQ-004-18]` `tests/e2e/test_gate_flow.py::test_req_004_18_zero_cost_integers_and_ledger_ok`
- **AC-004-19** `[REQ-004-19]` `tests/e2e/test_gate_flow.py::test_req_004_19_two_runs_same_numbers`
- **AC-004-20** `[REQ-004-20]` `tests/e2e/test_gate_flow.py::test_req_004_20_doctor_and_spec_check_pass`
- **AC-004-21** `[REQ-004-21]` `tests/e2e/test_gate_flow.py::test_req_004_21_predict_run_three_inputs`

## 4 Failure modes

- [RISK-07](../risks.md#risk-07) Six shapes do not fit. The plugin path (REQ-004-09) is the escape; a shape that keeps needing plugins is a signal to revisit ADR-005.
- [RISK-08](../risks.md#risk-08) Hardware variance breaks recipes. Each rung names the backends that implement it, so the planner (SPEC-011) can filter by hardware instead of failing at submit time.
- [RISK-11](../risks.md#risk-11) Model churn. Ladder entries are registry ids, not file paths or repos. A model is replaced in the registry, not in the shape.
- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. `production_form_rule` is enforced at import (REQ-006-03).
- Plugin shadows a built-in. Refused (REQ-004-09).
- Task asks for an unimplemented shape. `E_SHAPE_NOT_IMPLEMENTED` at `run start`, not a crash inside a backend.

## 5 Out of scope

- Recipes for Extract, Match, Detect, Transform and Explain (M1 and later milestones).
- Choosing a rung (SPEC-011).
- Registry content and licences (SPEC-010).
- Metric computation (SPEC-007).

## 6 Open questions

- **Q-004-1** Add `classical` as a rung kind between rules and embeddings in the Classify ladder, so M0 has a CPU rung without torch? Owner: coordinator. Due: before S-M0-03 starts. Recorded as a deviation from brief section 9.
- **Q-004-2** Should the `rules` rung for Classify be a keyword rule set from task context, or user-written rules? Owner: M1 planning. Due: M1.
