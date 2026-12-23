# SPEC-005 Checks library

- ID: SPEC-005
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M1 (deferred from M0 by ADR-016; M0 tasks have no checks, SPEC-003 REQ-003-02)
- Built by: none until M1 (first non-Classify task: Extract)

**Status in M0.** Classify needs no check beyond the schema and label-set validation that the importer and the loader already do. The checks library waits for its trigger (the first Extract task or the first output check). Each requirement below carries the trigger. The metrics in this spec that are in basis points (`pass_rate_bp`) are exact-count helpers: ratios here stay integer, and the report may show them as floats (ADR-019).

A check is deterministic code that accepts or rejects a label or a model output.
Checks are how code decides. They run at data import (reject bad labels), at
scoring (reject bad outputs) and at prediction time (flag outputs for review).

Decisions behind this spec: [ADR-006](../adr/ADR-006-code-decides.md).

## 1 Contract

Code: `src/subledger/checks/` (`base.py`, `registry.py`, `runner.py`,
`context.py`, `builtin/*.py`).

### 1.1 Types

```python
class Target(StrEnum): LABEL = "label"; OUTPUT = "output"
class CheckStatus(StrEnum): PASS = "pass"; FAIL = "fail"

class CheckResult(BaseModel):                 # frozen, extra="forbid"
    check: str
    target: Target
    status: CheckStatus
    code: str | None                          # required when status == fail; None on pass
    field: str | None                         # JSON pointer into the checked value, e.g. "/amount"
    detail: dict[str, JsonValue] | None       # may contain raw values; never leaves core (REQ-005-19)
    def public(self) -> "CheckResult": ...    # copy with detail=None; every surface uses this

class ContextTable(BaseModel):                # frozen
    name: str; key_column: str; keys: frozenset[str]

class CheckContext(BaseModel):                # frozen
    target: Target
    input: dict[str, JsonValue]               # the row input (for outputs: the model input)
    value: dict[str, JsonValue]               # the label or the model output being checked
    task: TaskSpec
    tables: Mapping[str, ContextTable]
    params: BaseModel                         # an instance of the check's ParamsModel

class Check(Protocol):
    name: ClassVar[str]                       # builtin: ^[a-z][a-z0-9_]*$ ; plugin: "<pkg>.<name>"
    targets: ClassVar[frozenset[Target]]
    ParamsModel: ClassVar[type[BaseModel]]    # extra="forbid"
    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]: ...   # top-level output fields this check inspects
    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]: ...
    def run(self, ctx: CheckContext) -> CheckResult: ...
```

### 1.2 Built-in checks

| Name | Targets | Params | Passes when | Fail codes |
|---|---|---|---|---|
| `schema_valid` | label, output | none | `value` validates against `task.output_schema` (with `$defs/money`) | `schema_invalid` (field = JSON pointer of the first error) |
| `label_in_set` | label, output | `field` (default: Classify `label_field`), `values` (optional list overriding `shape_config.labels`) | the string at `field` is one of the labels, exact match, case-sensitive | `label_not_in_set`, `label_missing` |
| `money_wellformed` | label, output | `fields` (optional list of pointers; default: every dict in `value` that has an `amount_minor` key) | each Money has `amount_minor` of type int (not bool, not float) and a `currency` in `CURRENCY_EXPONENTS` | `money_malformed` |
| `amount_in_source` | label, output | `amount_field` (pointer to a Money in `value`), `source_field` (pointer to a string in `input`) | the absolute amount appears in the source text in an accepted format (section 1.3) | `amount_not_in_source` |
| `balance_reconciles` | label, output | `mode`: `statement` or `journal`, plus pointers (section 1.4) | the arithmetic holds exactly, per currency | `balance_mismatch`, `journal_unbalanced`, `balance_missing` |
| `account_exists` | label, output | `field` (pointer to a string), `table` (context table name) | the string is a key in the named context table, exact match | `account_unknown`, `account_missing` |

Tax-code validity per jurisdiction is a later check (M3).

### 1.3 `amount_in_source` formats

Let `e = CURRENCY_EXPONENTS[currency]` and `n = abs(amount_minor)`. The check
builds the integer part `I = n // 10**e` and the fraction `F = n % 10**e`
zero-padded to `e` digits. It looks for these renderings in the source text:

- Dot-decimal: `I` with no grouping or with `,` every three digits, then `.` and `F` (omit `.F` when `e == 0`).
- Comma-decimal: `I` with no grouping or with `.` every three digits, then `,` and `F` (omit `,F` when `e == 0`).
- Either of the above inside parentheses, or with a leading `-` or `+`.

A rendering counts only if the character before it is not a digit and not a
`.` or `,` that follows a digit, and the character after it is not a digit and
not a `.` or `,` followed by a digit. This stops `1,234.56` from matching inside
`11,234.56` and `234.56` from matching inside `1,234.56`. The fraction must have
exactly `e` digits.

Vectors:

| amount_minor, currency | source text | passes |
|---|---|---|
| 123456 USD | `PAYMENT 1,234.56 THANK YOU` | yes |
| 123456 USD | `PAYMENT 1234.56` | yes |
| 123456 USD | `(1,234.56)` | yes |
| -123456 USD | `1,234.56` | yes (sign is ignored) |
| 123456 EUR | `1.234,56` | yes |
| 1200 JPY | `1,200` | yes |
| 123456 USD | `11,234.56` | no |
| 123456 USD | `1,234.567` | no |
| 123456 USD | `1,234.5` | no |
| 23456 USD | `1,234.56` | no |
| 5 USD | `10.05` | no |
| 5 USD | `fee 0.05` | yes |
| 11200 JPY | `1,200` | no |

### 1.4 `balance_reconciles`

All amounts are `Money`. Arithmetic is integer addition per currency. A balance
or an item in a currency that appears nowhere else is its own group.

- `mode: statement`. Params: `opening_field`, `closing_field`, `items_field`, `item_amount_field` (pointers; `item_amount_field` is relative to each item). Passes when, for every currency, `opening + sum(item amounts) == closing`. Items are signed: credits positive, debits negative. A missing opening or closing balance fails with `balance_missing`.
- `mode: journal`. Params: `items_field`, `debit_field`, `credit_field` (relative to each item; either may be absent or null on an item). Passes when, for every currency, `sum(debits) == sum(credits)`.
- The fail `detail` holds `{"currency": ..., "difference_minor": <int>}`.

### 1.5 Runner

```python
class CheckItem(BaseModel):       row_ref: str; input: dict[str, JsonValue]; value: dict[str, JsonValue]
class RowCheckResult(BaseModel):  row_ref: str; results: list[CheckResult]; ok: bool
class CheckCount(BaseModel):      n_pass: int; n_fail: int; codes: dict[str, int]
class CheckReport(BaseModel):
    target: Target; n_items: int; n_rows_all_pass: int
    pass_rate_bp: int                          # rows with every check passing / rows, basis points, half-up; 10000 when n_items == 0
    per_check: dict[str, CheckCount]           # key "<name>"
    uncovered_fields: list[str]                # output_schema properties no check of this target covers

def ratio_bp(numerator: int, denominator: int) -> int      # (num*10000 + den//2) // den ; denominator 0 -> 10000
def validate_check_refs(task: TaskSpec) -> list[TaskSpecIssue]      # section 2, REQ-005-05
def load_context_tables(project_root: Path, task: TaskSpec) -> dict[str, ContextTable]
def run_checks(task: TaskSpec, target: Target, items: Iterable[CheckItem],
               tables: Mapping[str, ContextTable]) -> tuple[list[RowCheckResult], CheckReport]
```

Registry API: `get_check(name) -> type[Check]`, `list_checks() -> list[str]`,
`load_check_plugins()` (entry-point group `subledger.checks`).

## 2 Requirements

- **REQ-005-01** `[M1 · S-M1-04]` `CheckResult` MUST have `code` set when `status` is `fail` and `None` when it is `pass`, and its `status` MUST be only `pass` or `fail`. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-02** `[M1]` The registry MUST contain exactly the six built-in checks in section 1.2, with the listed names and targets. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-03** `[M1 · S-M1-04]` `get_check` MUST raise `E_CHECK_UNKNOWN` for an unknown name, and the hint MUST list the known names. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-04** `[M1]` `load_check_plugins` MUST accept a plugin check only if its name contains a dot and MUST NOT let a plugin replace a built-in name. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-05** `[M1 · S-M1-04]` `validate_check_refs` MUST report an issue for each of: an unknown check name, params that fail the check's `ParamsModel` (including unknown keys), a target the check does not support, and a required context table that the task does not declare. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-06** `[M1 · S-M1-04]` Modules under `src/subledger/checks/builtin/` MUST NOT import `socket`, `http`, `urllib`, `requests`, `random`, `secrets`, `subprocess`, `sqlite3` or `time`, and MUST NOT call `datetime.now`, `datetime.utcnow` or `date.today`. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-07** `[M1 · S-M1-04]` Running any built-in check twice on the same context MUST give equal results, and MUST give the same result when `time.time`, `random.random` and `os.environ` are replaced by functions that raise. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-08** `[M1 · S-M1-04]` `schema_valid` MUST fail with `schema_invalid` and the JSON pointer of the offending field for a value that violates `output_schema`, including a Money with a float `amount_minor`. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-09** `[M1 · S-M1-04]` `label_in_set` MUST pass only for an exact, case-sensitive member of the label set, and MUST fail with `label_missing` when the field is absent. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-10** `[M1 · S-M1-04]` `money_wellformed` MUST fail for `amount_minor` that is a float, a bool or a string, and for an unknown currency, and MUST pass for a valid Money. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-11** `[M1]` `amount_in_source` MUST return the pass/fail result in every row of the vector table in section 1.3. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-12** `[M1]` `amount_in_source` MUST NOT use `float()` or any float arithmetic, and MUST accept amounts of 15 or more digits without loss. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-13** `[M1]` `balance_reconciles` in `statement` mode MUST pass when `opening + sum(items) == closing` per currency and otherwise fail with `balance_mismatch` and `detail.difference_minor` equal to the exact integer difference. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-14** `[M1]` `balance_reconciles` in `journal` mode MUST fail with `journal_unbalanced` when debits and credits differ in any one currency, even if the totals across currencies are equal. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-15** `[M1]` `account_exists` MUST pass only when the value is a key in the named context table, and MUST fail with `account_missing` when the field is absent. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-16** `[M1 · S-M1-04]` `run_checks` MUST turn an exception inside a check into a `fail` result with code `check_error` and MUST NOT pass the row. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-17** `[M1 · S-M1-04]` `run_checks` MUST apply the checks for the target in the order they appear in `task.yaml`, and `pass_rate_bp` MUST equal `ratio_bp(n_rows_all_pass, n_items)` with half-up integer rounding. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-18** `[M1 · S-M1-04]` `CheckReport.uncovered_fields` MUST list every `output_schema` property that no configured check of the target covers. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-19** `[M1 · S-M1-04]` `CheckReport` MUST contain no `detail` and no row values, and `CheckResult.detail` MUST be dropped by `CheckResult.public()` which every surface uses. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).
- **REQ-005-20** `[M1]` `load_context_tables` MUST read `.csv`, `.json` and `.parquet` sources, MUST raise `E_VALIDATION` when the file or the `key_column` is missing, and MUST resolve the path inside the project root only. Trigger: the first task that needs an output check or a shape other than Classify (Extract in M1).

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-005-21** `[M1 · S-M1-04]` This M1 registers the built-ins `schema_valid`, `label_in_set` and `money_wellformed` only (the others of REQ-005-02 follow with Extract). For a Classify task all three MUST run on every imported label and every `predict run` output without being listed in `task.yaml`, and a failing output MUST be `needs_review`.
- **REQ-005-22** `[M1 · S-M1-04]` Each new data input path that takes money (`data import`, `data correct`, `data profile`) MUST reject a float `amount_minor` with `E_MONEY_FLOAT` or a quarantine reason, and MUST NOT round it.
- **REQ-005-23** `[M1 · S-M1-06]` Each recipe generator MUST reject a float `amount_minor` with `E_MONEY_FLOAT`, and MUST NOT round it.

## 3 Acceptance

- **AC-005-01** `[REQ-005-01]` `tests/checks/test_base.py::test_req_005_01_result_code_rules`
- **AC-005-02** `[REQ-005-02]` `tests/checks/test_registry.py::test_req_005_02_builtin_set`
- **AC-005-03** `[REQ-005-03]` `tests/checks/test_registry.py::test_req_005_03_unknown_check_lists_names`
- **AC-005-04** `[REQ-005-04]` `tests/checks/test_registry.py::test_req_005_04_plugin_namespacing`
- **AC-005-05** `[REQ-005-05]` `tests/checks/test_registry.py::test_req_005_05_validate_check_refs`
- **AC-005-06** `[REQ-005-06]` `tests/checks/test_purity.py::test_req_005_06_no_forbidden_imports_or_clock_calls`
- **AC-005-07** `[REQ-005-07]` `tests/checks/test_purity.py::test_req_005_07_deterministic_results`
- **AC-005-08** `[REQ-005-08]` `tests/checks/test_builtin_schema.py::test_req_005_08_schema_valid`
- **AC-005-09** `[REQ-005-09]` `tests/checks/test_builtin_schema.py::test_req_005_09_label_in_set`
- **AC-005-10** `[REQ-005-10]` `tests/checks/test_builtin_schema.py::test_req_005_10_money_wellformed`
- **AC-005-11** `[REQ-005-11]` `tests/checks/test_amount_in_source.py::test_req_005_11_vector_table`
- **AC-005-12** `[REQ-005-12]` `tests/checks/test_amount_in_source.py::test_req_005_12_no_float_and_big_numbers`
- **AC-005-13** `[REQ-005-13]` `tests/checks/test_balance.py::test_req_005_13_statement_mode`
- **AC-005-14** `[REQ-005-14]` `tests/checks/test_balance.py::test_req_005_14_journal_mode_per_currency`
- **AC-005-15** `[REQ-005-15]` `tests/checks/test_account.py::test_req_005_15_account_exists`
- **AC-005-16** `[REQ-005-16]` `tests/checks/test_runner.py::test_req_005_16_exception_fails_closed`
- **AC-005-17** `[REQ-005-17]` `tests/checks/test_runner.py::test_req_005_17_order_and_pass_rate`
- **AC-005-18** `[REQ-005-18]` `tests/checks/test_runner.py::test_req_005_18_uncovered_fields`
- **AC-005-19** `[REQ-005-19]` `tests/checks/test_runner.py::test_req_005_19_report_has_no_row_values`
- **AC-005-20** `[REQ-005-20]` `tests/checks/test_context.py::test_req_005_20_context_tables`
- **AC-005-21** `[REQ-005-21]` `tests/checks/test_classify_defaults.py::test_req_005_21_three_checks_run_without_listing`, `tests/cli/test_predict.py::test_req_005_21_predict_checks_the_task_field`
- **AC-005-22** `[REQ-005-22]` `tests/checks/test_money_paths.py::test_req_005_22_float_rejected_on_new_paths`
- **AC-005-23** `[REQ-005-23]` `tests/presets/test_generators.py::test_req_005_23_float_rejected`

## 4 Failure modes

- [RISK-13](../risks.md#risk-13) Wrong or weak checks give false confidence. Mitigations here: `uncovered_fields` makes missing coverage visible (REQ-005-18); each check has a vector table; a check error fails closed (REQ-005-16). A passing check is evidence that a rule holds, not that a label is right. Reports say so (SPEC-007).
- [RISK-05](../risks.md#risk-05) Prompt injection through documents. Checks never execute document text and never use it as an instruction. `amount_in_source` only searches it for digits.
- [RISK-02](../risks.md#risk-02) Agent edits check code. Check code lives in the installed package. `task.yaml` can only name a check and give params (REQ-003-17). Plugins come from installed entry points only.
- [RISK-04](../risks.md#risk-04) Row values leak through check output. `detail` stays in core (REQ-005-19).
- Ambiguous separators (`1.234` can mean 1,234 or 1.234). The check never parses a value out of the text. It only asks whether the known amount appears in one of the renderings in section 1.3, so it cannot guess a wrong value.
- Mixed-currency statements. Balances reconcile per currency. No conversion is attempted.

## 5 Out of scope

- Tax-code validity per jurisdiction (M3).
- Checks that call a model or the network.
- Fuzzy matching of amounts or descriptions.
- Custom check code in `task.yaml`.

## 6 Open questions

- **Q-005-1** Should `amount_in_source` also accept space as a grouping mark (`1 234,56`)? Owner: M1 builder with coordinator. Due: M1 (when statement parsers arrive).
- **Q-005-2** Do `statement` mode items carry sign in `Money` or in a separate `direction` field? M0 assumes sign in `amount_minor`. Owner: coordinator. Due: M1.
