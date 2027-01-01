# SPEC-004 Shapes and recipes

- ID: SPEC-004
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02)
- Milestone: M0 (Classify only; the other shapes are names that fail with `E_SHAPE_NOT_IMPLEMENTED`)
- Built by: S-M0-03 (Classify descriptor and registry), S-M0-13 (example task, generator and synthetic flow, section 1.6), S-M0-14 (gate files: runbook, agent-session harness, paper exercise)

A shape is defined by its **scoring contract**: the unit of evaluation (a record,
a document of records, a candidate set), the alignment rule that pairs predictions
with labels, and the per-field comparator ([ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
amended by [ADR-016](../adr/ADR-016-proof-first-m0.md) and [ADR-019](../adr/ADR-019-metrics-gates-splits.md)).
This spec defines the shape registry that `task.yaml` points at, and the one recipe
that has code in M0: Classify. Extract is next (M1). The other shapes stay names
until a preset needs them, and the set closes at the M3 review (decision D8).

Classify's scoring contract: the unit is one row; alignment is by `row_id`; the
comparator is exact string equality on `label_field`; the model also emits a
confidence in [0, 1] that the scorer uses for accuracy at coverage.

Decisions behind this spec: [ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
[ADR-010](../adr/ADR-010-9b-parameter-cap-qwen35.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md).

## 1 Contract

Code: `src/subledger/shapes/` (`enums.py`, `descriptors.py`, `registry.py`, `classify.py`, `plugins.py`).
This package MUST NOT import `subledger.taskspec`, `numpy` or `sklearn`.

### 1.1 Types

```python
class Shape(StrEnum):
    EXTRACT = "extract"; CLASSIFY = "classify"; MATCH = "match"
    DETECT = "detect"; TRANSFORM = "transform"; EXPLAIN = "explain"; CUSTOM = "custom"

class RungKind(StrEnum):
    BASELINE = "baseline"; RULES = "rules"; CODE_PARSER = "code_parser"; OCR = "ocr"; TEMPLATE = "template"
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
    scoring_contract: str             # one sentence: unit, alignment rule, comparator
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
| Extract | `code_parser`: None, M1 → `ocr`: glm-ocr-0.9b, M1 → `ocr`: paddleocr-vl, M1 → `ocr`: lightonocr-2-1b, M1 → `lora`: qwen3.5-0.8b, M1 → `lora`: qwen3.5-2b, M1 → `lora`: qwen3.5-4b, M1 |
| Classify | `baseline` (majority class): None, **M0** → `rules` (keyword rules): None, **M0** → `rules` (recurring-payee rule, method `payee_lookup`): None, **M0** → `classical`: classical-tfidf-logreg, **M0** → `embedding_head`: qwen3-embedding-0.6b, M1 → `encoder_finetune`: modernbert-base, M3 → `reranker`: qwen3-reranker-0.6b, M3 → `lora`: qwen3.5-0.8b, M1 → `lora`: qwen3.5-2b, M1 → `lora`: qwen3.5-4b, M1 |
| Match | `rules`: None, M3 → `embedding_head`: qwen3-embedding-0.6b, M3 → `reranker`: gte-reranker-modernbert-base, M3 → `reranker`: qwen3-reranker-0.6b, M3 → `reranker`: qwen3-reranker-4b, M3 |
| Detect | `rules`: None, M3 → `gradient_boosting`: classical-lightgbm, M3 → `embedding_head`: qwen3-embedding-0.6b, M3 → `lora`: qwen3.5-2b, M3 |
| Transform | `template`: None, later → `lora`: qwen3.5-2b, later → `lora`: qwen3.5-4b, later |
| Explain | `template`: None, later → `lora`: qwen3.5-4b, later |

Classify also uses `qwen3-reranker-4b` in the explicit monthly replay benchmark
of SPEC-016 section 1.15. The benchmark is outside the Classify ladder.

The four M0 Classify rungs are majority class, keyword rules, a train-only recurring-payee lookup and TF-IDF with logistic
regression (ADR-019, D16). The **candidate** is the serving rung `tfidf_logreg`, chosen before any scoring and
recorded in the run config. The other three are the **comparators** a report judges it against; the candidate is
never its own comparator (R-03 F-03-01). They run on CPU with only the `train` extra. In M0 there is no
registry (SPEC-010 waits for the first downloaded model), so `classical-tfidf-logreg`
is a plain string. The keyword-rules rung is built by counting from the training
rows (SPEC-009, REQ-009-27). User-written rules are M1.

### 1.3 Allowed metrics

Metric values are floats in [0, 1] with exact counts kept beside them (ADR-019,
SPEC-007). `checks_pass_rate` is allowed once a task has checks (M1).

| Shape | `allowed_metrics` | `default_primary` | `evidence_kind` | Scorer in M0 |
|---|---|---|---|---|
| Classify | `accuracy`, `macro_f1`, `accuracy_at_coverage` | `macro_f1` | deterministic | yes |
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
  payee_field: description       # one of text_fields; the recurring-payee comparator keys on its normalised value (REQ-009-30)
```

Classify recipe (`classify/v1`):

- `payee_key(text) -> str` (in `subledger.shapes.classify`, shared by the carve, the lookup baseline and the scorer): lowercase; replace every character outside `[a-z0-9]` with a space; split on spaces; drop every token that contains a digit; join the rest with one space. Vectors: `"STARBUCKS #4821"` gives `"starbucks"`, `"Uber *Trip 8F3K"` gives `"uber trip"`, `"  "` gives `""` (an empty key never matches a lookup entry). The independent sampling unit of a Classify score is the `payee_key` of the `payee_field`.
- `data_build`: "one training example per accepted row: text from `text_fields`, target is the label".
- `training_methods`: `["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"]`. `backends`: `["local-cpu"]`.
- `production_form_rule`: "training rows MUST have the same input form as production rows; they are validated against `input_schema` at import".

`output_schema.properties` MUST contain exactly `label_field` in M0, and `metric.scored_fields` MUST be exactly `[label_field]` (REQ-003-20). Every predictor returns `label` and `confidence`; the scorer projects `label` onto the `label_field` key and compares that field with the truth. `confidence` is never compared (REQ-007-06).

### 1.4a Match `shape_config` (ADR-027)

```yaml
shape_config:
  cardinality: one_to_one        # the only value in this version
  amount_field: amount           # property of input_schema that is Money
  date_field: date               # property with format date
  text_fields: [description]     # string properties, at least one
  unit_fields: [amount]          # properties that define an independent unit
output_schema:
  type: object
  additionalProperties: false
  required: [links]
  properties:
    links: {type: array, items: {type: array, items: {type: string}}}
```

`output_schema` is exactly the block above and `metric.scored_fields` is `[links]`. The allowed metrics are
`unit_precision` and `unit_recall`, with `unit_recall` as the default primary. They replace the Match line of section 1.3.
`input_schema` must not hold `case_id`, `record_id` or `link_id`.
`match_units(records, links, unit_fields)` in `subledger.shapes.match` returns the units of a case. The carve and the scorer share it.
The descriptor has `implemented_in: "M3"` and no recipe, so `run start` still raises `E_SHAPE_NOT_IMPLEMENTED`.

### 1.5 Plugins (M1)

Trigger: the first task that does not fit a built-in shape. Not built in M0.

Entry-point group `subledger.shapes`. Each entry is a callable returning a
`ShapeDescriptor` with `shape = Shape.CUSTOM`. The entry-point name is the value
used in `task.yaml` `plugin:`. A plugin cannot replace a built-in shape, the
checks library or the scorer. Its metrics are computed by built-in metric code
or by a metric function the plugin registers in the scorer's metric registry,
and the scorer (not the plugin) writes the report. Plugin metric code stays out of
the scorer process's trusted path (R-01, F-01-07).

### 1.6 The M0 gate task (built by S-M0-13 and S-M0-14)

The M0 gate has four parts ([ADR-016](../adr/ADR-016-proof-first-m0.md)):

1. **Synthetic flow in the check run, labelled smoke.** The Classify recipe runs end to end on
   synthetic data, on CPU, from a clean checkout: spec, carve, train, score, report.
   Synthetic data makes it a smoke test. It proves the pipeline, not a model
   (REQ-004-14).
2. **Owner-run real export.** The owner runs a real categorisation export from their own
   books with a time-based holdout, following `docs/exercises/real-export-runbook.md`. The report shows
   the candidate against the three comparators and, as the number that decides whether more model work
   is worth it, the **incremental automation over the recurring-payee lookup**: accepted errors and
   reviews saved per 100 transactions (REQ-007-38). A negative result still completes M0. The owner
   records a decision from the fixed list in the runbook (REQ-004-22). This is not in CI.
3. **Agent-driven CLI test.** A fresh coding agent completes the synthetic flow from
   `subledger commands --json` alone (REQ-004-23).
4. **Paper exercise.** The statement-to-transactions task, written against the M0
   contracts, with every gap listed (REQ-004-24).

Files built by S-M0-13: `tasks/examples/classify-expense/task.yaml` (the exact YAML in SPEC-003 section 1.6),
`tools/synth_classify/` (generator) and the e2e tests of the synthetic flow under `tests/e2e/`.
Files built by S-M0-14: `docs/exercises/` (the runbook and the paper exercise), `tools/agent_session/harness.py`
and the tests of gate parts 2 to 4 under `tests/e2e/`.

Generator: `python -m tools.synth_classify --out PATH --rows N --seed S [--ambiguous-pct P]`
(defaults `N = 1000`, `S = 20261221`, `P = 3`). It writes one CSV with the header
`date,description,amount,currency,category`.

- Labels: the eight labels of the example task.
- For each label, a fixed list of six fictional merchant words. A description is one to three words from the row's label list, then, for about half of the rows, a store number such as `#4821`.
- `P` percent of rows get an ambiguous description (`payment`, `transfer`, `misc`) and a random label.
- `date` is `2025-01-01` plus a day offset from `random.Random(S)` in 0 to 364, printed as `YYYY-MM-DD`.
- `amount` is built from an integer number of cents drawn with `random.Random(S)` and printed as `f"{c // 100}.{c % 100:02d}"`. No float is created. `currency` is `USD`.
- Rows are unique on `(date, description, amount)`: the generator redraws a row that repeats.
- Output is deterministic: the same arguments give the same bytes.

Flow the e2e tests run (via the CLI as a subprocess, in-process training): `project init`,
copy of the example task, `data carve --provenance synthetic` (a human step in real use; the
test runs it as the human), `run start`, `eval run`, `predict run`, `model promote` (refused).
Expected end state: `eval run` writes a report with `evidence` `smoke`, `promotable` false,
the tier (`T1` when carved, with the scorer hash), the candidate and comparator rows, the
incremental-automation block, accuracy at the frozen threshold and a gate verdict, plus a warning
`smoke_evidence` that is also present when the gate fails. `model promote` on that run returns
`E_GATE_EVIDENCE_NOT_REAL` (exit 4) in every case: the smoke check comes first (SPEC-007 section 1.6), so
there is exactly one expected outcome and no champion row (REQ-007-33). The test does not pin an
observed verdict; it checks that the verdict equals the one the pure `replay_gate` function recomputes
from the report's own gate inputs (REQ-007-36), and the gate rules themselves are tested with
predetermined win, loss, tie and missing-comparator cases.

### 1.7 The recorded agent session (gate part 3)

The harness script is `tools/agent_session/harness.py` (S-M0-14), run as
`python -m tools.agent_session.harness`. It provisions a scratch directory with the example task, starts the
agent with that directory as its working directory, and writes the session log. The log is
`tests/e2e/fixtures/agent_session.jsonl`. The coordinator records it once, after S-M0-14 has merged: it is a
step of the M0 plan, not part of any slice. The agent works on synthetic data only.

The subject is a fresh agent with the host's user and project customizations turned off (for Claude Code,
`--safe-mode`). Ruling (coordinator, 2026-12-22, first recording): the harness does not sandbox file reads, so the
subject can read the installed Subledger source. M0 accepts this. The log proves which commands ran and in what
order; the spec gap that made the first subject read the source (the money shape) is fixed by REQ-013-39.

The log is JSON Lines, one object per line, in the order the commands ran:

| Field | Type | Meaning |
|---|---|---|
| `seq` | int | 1 for the first line, then +1 per line |
| `actor` | `"harness"` or `"agent"` | who ran the command; the harness lines are its set-up actions |
| `argv` | list of str | the command line as run, relative paths only |
| `exit_code` | int | the process exit code |
| `ids_out` | object of str to str | IDs the command printed, by name (for example `run_id`, `report_id`) |
| `ids_in` | object of str to str | IDs passed in `argv`, by name |

The validator is a function in the harness module and the REQ-004-23 test calls it. A log is valid when:

- `seq` runs 1, 2, 3 and so on, and every field above is present with its type;
- every `agent` line that starts with `subledger` (or `python -m subledger`, the same program) names a command path
  in the `commands` table, and the only other `agent` command allowed is the generator command;
- the `agent` lines complete the flow's commands in order, and a line whose `argv` holds `--help` never counts as a
  completed step (R-GATE-fable F-GF-01);
- every value in `ids_in` equals the value of the same key in `ids_out` of an earlier line;
- every `exit_code` is the flow's expected one: 0; 0 or 4 (`E_GATE_FAILED`, envelope `data` holds the report) for
  `eval run`, because section 1.6 does not fix the verdict on synthetic data (SPEC-007 section 1.5); 6 for
  `predict run` when an item needs review (REQ-013-19); and 4 for the refused `model promote`
  (`E_GATE_EVIDENCE_NOT_REAL`);
- no string in `argv`, `ids_out` or `ids_in` is an absolute path or contains a `..` path segment, so no path under
  the protected home appears.

The test is skipped, with the reason "agent_session.jsonl not recorded yet", when the fixture is absent. A skipped
test is not a pass: the plan's closing steps record the fixture and the test then runs.

## 2 Requirements

- **REQ-004-01** `[M0 · S-M0-03]` `Shape` MUST have exactly the values `extract, classify, match, detect, transform, explain, custom`.
- **REQ-004-02** `[M1]` `all_descriptors()` MUST return one descriptor for each of the six built-in shapes, in the enum order, and `get_descriptor(Shape.CUSTOM)` without a plugin MUST raise `E_VALIDATION`. Trigger: the second built-in shape (Extract) is built.
- **REQ-004-03** `[M1]` Each descriptor's ladder MUST have unique `order` values starting at 0 and its `(kind, model_ref, min_milestone)` sequence MUST equal the table in section 1.2. Trigger: the second built-in shape (Extract) is built.
- **REQ-004-04** `[M0 · S-M0-03]` `require_implemented` MUST return the descriptor for `classify` and raise `E_SHAPE_NOT_IMPLEMENTED` for the other five built-in shapes (and for `custom`), with `implemented_in` set to `M0` for Classify and `later` for the others. The loader (SPEC-003) and `eval run` both MUST call it, so a task of an unbuilt shape never reaches a backend.
- **REQ-004-05** `[M0 · S-M0-03]` Classify `validate_config` MUST report `shape_config_invalid` when `labels` has fewer than 2 entries, has duplicates or empty strings, differs as a set from the `enum` of `label_field`, when `label_field` is not a string property of `output_schema`, when `text_fields` is empty or names a property that is not a string property of `input_schema`, or when `payee_field` is missing or is not one of `text_fields`; the loader MUST call it for `shape_config` and report each failure with that issue code. The Classify descriptor MUST have `allowed_metrics == ["accuracy", "macro_f1", "accuracy_at_coverage"]` and `default_primary == "macro_f1"`.
- **REQ-004-06** `[withdrawn]` Withdrawn, merged into REQ-004-05. The ID stays so links and tests keep resolving.
- **REQ-004-07** `[withdrawn]` Withdrawn, merged into REQ-004-05. The ID stays so links and tests keep resolving.
- **REQ-004-08** `[M3]` The Explain descriptor MUST have `evidence_kind == "judged"` and every other built-in descriptor MUST have `"deterministic"`. Trigger: the first Explain task (the shape set closes at the M3 review).
- **REQ-004-09** `[M1]` `load_shape_plugins` MUST load descriptors from the `subledger.shapes` entry-point group, MUST reject a plugin descriptor whose `shape` is not `custom`, and MUST NOT let a plugin name shadow a built-in shape name. Trigger: the first task that does not fit a built-in shape (plugin hook).
- **REQ-004-10** `[M0 · S-M0-03]` The Classify recipe MUST be `classify/v1` with `training_methods == ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"]` and `backends == ["local-cpu"]`, its ladder in M0 MUST be the four rungs of section 1.2 in that order, and `payee_key` MUST equal the vectors in section 1.4.
- **REQ-004-11** `[M1]` Importing `subledger.shapes` MUST NOT import `numpy`, `sklearn`, `pyarrow`, `duckdb` or `subledger.taskspec`. Trigger: the second built-in shape (Extract) is built.

- **REQ-004-12** `[M0 · S-M0-13]` The generator MUST be deterministic (same arguments, same bytes), MUST write the header and columns in section 1.6, MUST create no float, and MUST NOT repeat a `(date, description, amount)` triple.
- **REQ-004-13** `[M0 · S-M0-13]` The file `tasks/examples/classify-expense/task.yaml` MUST load with `load_task_file` and MUST parse to the same `TaskSpec` as the YAML in SPEC-003 section 1.6.
- **REQ-004-14** `[M0 · S-M0-13]` Starting from an empty directory, the flow in section 1.6 MUST run through the real CLI as a subprocess and MUST end with a report whose `evidence` is `smoke`, `promotable` is false, `tier` is `T1`, and which lists the candidate row, the three comparator rows and the incremental-automation block; `predict run` on three example inputs MUST exit 0, or exit 6 with `E_NEEDS_REVIEW` when an item needs review (REQ-013-19), and in both cases the envelope `data` MUST hold a `PredictSummary` with `n_items` 3 and a `result_ref`; it MUST print no label, and the raw predictions read from the protected output file MUST hold one item per input, each with a label from the label set and a confidence in [0, 1]. `model promote` on the run MUST exit 4 with `E_GATE_EVIDENCE_NOT_REAL` and write no champion.
- **REQ-004-15** `[withdrawn]` Withdrawn, merged into REQ-007-33. The ID stays so links and tests keep resolving.
- **REQ-004-16** `[M0 · S-M0-13]` Running `run start` for the `local_only` example task with a test backend (registered through `backends.register_backend`) whose `data_leaves_machine` is true, and again with one whose `requires_network` is true, MUST exit 8, and no file under `runs/` MUST exist afterwards.
- **REQ-004-17** `[M0 · S-M0-13]` After the flow with sentinel strings planted in the holdout rows' text and labels, `subledger.testing.leakscan.scan` (REQ-001-33) over the project directory, the captured stdout and stderr of every command, and `report.json` and `report.md` MUST find no sentinel.
- **REQ-004-18** `[M1]` After the flow, every cost field MUST be `"0.000000"` or integer 0, `ledger verify` MUST be ok, and no JSON file under `runs/` MUST contain a float token in a money or metric field. Trigger: the first paid backend (cost fields in the flow).
- **REQ-004-19** `[M0 · S-M0-13]` Running the flow twice in two empty directories (time-based split, so no salt is involved) MUST give the same `dataset_hash`, the same metric counts, the same `holdout_hash` and the same artifact manifest hash. `report_id` is computed over a body that holds no `run_id`, `job_id` or absolute path (SPEC-007), so it MUST also be equal. The test passes no idempotency key.
- **REQ-004-20** `[M0 · S-M0-13]` After the flow, `subledger doctor --json` MUST return `ok`, and the message of its check with id `tier` (SPEC-013 section 1.8) MUST name `T1`. (`spec_check` runs in the `spec` job of `python -m tools.check`, REQ-001-06, not in this test.)
- **REQ-004-21** `[withdrawn]` Withdrawn, merged into REQ-004-14. The ID stays so links and tests keep resolving.
- **REQ-004-22** `[M0 · S-M0-14]` The repository MUST contain `docs/exercises/real-export-runbook.md` (the owner's numbered steps: export, a column checklist that confirms every mapped input is known before the transaction is posted and no input column is the label, carve with a time-based holdout, run, eval, and a decision record) and a test that validates the files named by `SUBLEDGER_REAL_REPORT` and `SUBLEDGER_REAL_DECISION` (skipped when unset, so not in CI): the report has `evidence` `real`, `split.method` `time`, the tier and scorer hash, the candidate and comparator rows each with an interval, and the incremental-automation block; the decision record names one of `ship_lookup_rules`, `investigate_missing_context`, `test_higher_rung` or `stop`, with the report ID. A report with a negative increment over the lookup is valid and completes M0.
- **REQ-004-23** `[M0 · S-M0-14]` A fresh coding agent, given only the output of `subledger commands --json` and the generator command, MUST complete project init, carve (synthetic data only: real carve is a human step, REQ-006-25), run, eval, predict and the refused promote in a scratch directory that the harness `tools/agent_session/harness.py` provisions with the example task. The session is recorded in `tests/e2e/fixtures/agent_session.jsonl` in the format of section 1.7, harness actions are recorded as `harness` lines, and a test MUST validate the log by the rules of section 1.7 (every agent command is in the `commands` table, the ordered commands and the IDs passed between them are consistent, exit codes are those the flow expects including exit 4 `E_GATE_EVIDENCE_NOT_REAL` for promote, and no absolute path appears). Before it reads the fixture, the test MUST also check that the validator rejects one inline invalid log (an absolute path in `argv`). The test is skipped with a stated reason when the fixture is absent.
- **REQ-004-24** `[M0 · S-M0-14]` The repository MUST contain `docs/exercises/statement-extraction-paper.md` with a draft `task.yaml` for the statement-to-transactions task against the M0 contracts, its metric definitions, and a `## Gaps` section in which every gap cites a SPEC or REQ ID; a test MUST check those parts.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-004-25** `[M1 · S-M1-06]` The Classify ladder in this M1 MUST be, in order: the four M0 rungs, `embedding_head` qwen3-embedding-0.6b, then `lora` qwen3.5-0.8b, qwen3.5-2b and qwen3.5-4b; `encoder_finetune` and `reranker` rungs MUST stay tagged M3, and no descriptor MUST name `qwen3.5-9b` (ADR-021).

Match (ADR-027):

- **REQ-004-26** `[M3 · S-M3-05]` The task loader MUST accept a Match task with the config of section 1.4a and MUST return one issue for each fault in it.
- **REQ-004-27** `[M3 · S-M3-05]` `match_units` MUST return the units of ADR-027 decision 5, with the same result for any order of records and links.

## 3 Acceptance

- **AC-004-01** `[REQ-004-01]` `tests/shapes/test_registry.py::test_req_004_01_shape_values`
- **AC-004-02** `[REQ-004-02]` `tests/shapes/test_registry.py::test_req_004_02_six_descriptors_custom_needs_plugin`
- **AC-004-03** `[REQ-004-03]` `tests/shapes/test_registry.py::test_req_004_03_ladders_match_table`
- **AC-004-04** `[REQ-004-04]` `tests/shapes/test_registry.py::test_req_004_04_only_classify_implemented`
- **AC-004-05** `[REQ-004-05]` `tests/shapes/test_classify.py::test_req_004_05_labels_validation`
- **AC-004-08** `[REQ-004-08]` `tests/shapes/test_registry.py::test_req_004_08_explain_is_judged`
- **AC-004-09** `[REQ-004-09]` `tests/shapes/test_plugins.py::test_req_004_09_plugin_rules`
- **AC-004-10** `[REQ-004-10]` `tests/shapes/test_classify.py::test_req_004_10_recipe_descriptor`
- **AC-004-11** `[REQ-004-11]` `tests/shapes/test_registry.py::test_req_004_11_import_is_light`

- **AC-004-12** `[REQ-004-12]` `tests/e2e/test_generator.py::test_req_004_12_generator_deterministic_and_floatless`
- **AC-004-13** `[REQ-004-13]` `tests/e2e/test_example_task.py::test_req_004_13_example_task_loads_and_parses_equal`
- **AC-004-14** `[REQ-004-14]` `tests/e2e/test_gate_flow.py::test_req_004_14_full_flow_via_cli_subprocess`
- **AC-004-16** `[REQ-004-16]` `tests/e2e/test_gate_flow.py::test_req_004_16_privacy_refusal_exit_8_and_no_side_effects`
- **AC-004-17** `[REQ-004-17]` `tests/e2e/test_gate_flow.py::test_req_004_17_holdout_rows_absent_from_project_dir`
- **AC-004-18** `[REQ-004-18]` `tests/e2e/test_gate_flow.py::test_req_004_18_zero_cost_integers_and_ledger_ok`
- **AC-004-19** `[REQ-004-19]` `tests/e2e/test_gate_flow.py::test_req_004_19_two_runs_same_numbers`
- **AC-004-20** `[REQ-004-20]` `tests/e2e/test_gate_flow.py::test_req_004_20_doctor_ok_and_tier_t1`
- **AC-004-22** `[REQ-004-22]` `tests/e2e/test_real_report.py::test_req_004_22_real_report_shape_when_provided`
- **AC-004-23** `[REQ-004-23]` `tests/e2e/test_agent_session.py::test_req_004_23_agent_session_log_valid`
- **AC-004-24** `[REQ-004-24]` `tests/e2e/test_paper_exercise.py::test_req_004_24_paper_exercise_has_gaps_with_ids`
- **AC-004-25** `[REQ-004-25]` `tests/shapes/test_classify.py::test_req_004_25_m1_ladder`

- **AC-004-26** `[REQ-004-26]` `tests/shapes/test_match.py::test_req_004_26_config`
- **AC-004-27** `[REQ-004-27]` `tests/shapes/test_match.py::test_req_004_27_units`

## 4 Failure modes

- [RISK-07](../risks.md#risk-07) Six shapes do not fit. The plugin path (REQ-004-09, M1) is the escape; a shape that keeps needing plugins is a signal to revisit ADR-005.
- [RISK-08](../risks.md#risk-08) Hardware variance breaks recipes. Each rung names the backends that implement it, so the planner (SPEC-011) can filter by hardware instead of failing at submit time.
- [RISK-11](../risks.md#risk-11) Model churn. Ladder entries are registry ids, not file paths or repos. A model is replaced in the registry, not in the shape.
- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. `production_form_rule` is enforced at import (REQ-006-03). The M0 gate also needs one real export (REQ-004-22), because synthetic data cannot show the gap.
- Plugin shadows a built-in. Refused (REQ-004-09, M1).
- Task asks for an unimplemented shape. `E_SHAPE_NOT_IMPLEMENTED` at `run start`, not a crash inside a backend.

## 5 Out of scope

- Recipes for Extract, Match, Detect, Transform and Explain (M1 and later milestones).
- Choosing a rung (SPEC-011).
- Registry content and licences (SPEC-010).
- Metric computation (SPEC-007).

## 6 Open questions

- **Q-004-R1** (owner) Should the section 1.7 validator accept an `agent` line that exits 2 when the next
  `agent` line runs the same command and exits as the flow expects (a recovery from the error's hint)? Proposed
  in M0 and reverted because it widened a MUST without sign-off (R-GATE-opus F-GO-01). If accepted, it must
  name the error codes allowed, not exit 2 alone, since many codes share exit 2 (R-GATE-fable F-GF-03), and a
  `--help` line never counts as the recovery (F-GF-01).

