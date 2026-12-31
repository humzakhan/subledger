# SPEC-002 Core API, error envelope, exit codes

- ID: SPEC-002
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-05](../01-outcomes.md#out-05), [OUT-06](../01-outcomes.md#out-06)
- Milestone: M0
- Built by: S-M0-01

Decisions behind this spec: [ADR-002](../adr/ADR-002-pydantic-v2-contracts.md),
[ADR-004](../adr/ADR-004-money-as-integer-minor-units.md),
[ADR-006](../adr/ADR-006-code-decides.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md) (M0 scope),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (approval is one human-only step),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md) (the no-float rule is for money only).

## 1 Contract

All code lives in `src/subledger/core/`. Every other slice imports from here
and never redefines these types.

### 1.1 Modules

| Module | Contents |
|---|---|
| `core/types.py` | `JsonValue` (recursive alias: `None, bool, int, float, str, list[JsonValue], dict[str, JsonValue]`), `UtcTimestamp` (str matching `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$`), `utc_now_iso(clock)` |
| `core/ids.py` | `canonical_json`, `content_id`, `random_id`, `sha256_bytes`, `sha256_file` |
| `core/fsio.py` | `atomic_write_bytes`, `atomic_write_text` |
| `core/money.py` | `Money`, `parse_amount`, `format_amount`, `CURRENCY_EXPONENTS`, `parse_usd_micro`, `format_usd_micro` |
| `core/errors.py` | `ErrorCode`, `SubledgerError`, `OpFailure`, `DEFAULT_HINTS`, `WARNING_CODES` |
| `core/exitcodes.py` | `ExitCode`, `EXIT_FOR_ERROR`, `exit_code_for(errors)` |
| `core/envelope.py` | `Envelope`, `ErrorItem`, `WarningItem` |
| `core/privacy.py` | `PrivacyClass`, `PrivacyPolicy`, `Destination`, `enforce_privacy` |
| `core/operation.py` | `OperationSpec`, `OpResult`, `IdempotencyStore`, `run_operation` |

### 1.2 Envelope

```python
class ErrorItem(BaseModel):                 # extra="forbid", frozen
    code: ErrorCode
    message: str                            # one sentence, no stack trace, no row content
    hint: str                               # what the caller can do next; never empty

class WarningItem(BaseModel):               # extra="forbid", frozen
    code: str                               # member of WARNING_CODES
    message: str

class Envelope(BaseModel):                  # extra="forbid"
    ok: bool                                # True iff errors == []
    data: JsonValue | None                  # may be set when ok is False (for example a failed gate keeps its report summary)
    warnings: list[WarningItem]
    errors: list[ErrorItem]
    run_id: str | None
    job_id: str | None
    cost_usd: str | None                    # decimal string with exactly 6 places, e.g. "0.012300"; None if no cost applies
    def to_json_line(self) -> str: ...      # compact JSON, key order as above, UTF-8, ends with "\n"
```

`cost_usd` is a string because floats are never used for money (REQ-002-20).
It is produced from integer micro-USD by `format_usd_micro`.

### 1.3 Error codes and exit codes

`ExitCode` is an `IntEnum`: `OK=0, INTERNAL=1, USAGE=2, CHECK_FAILED=3, GATE_FAILED=4, BUDGET=5, NEEDS_REVIEW=6, BACKEND=7, PRIVACY=8`.
Code 1 is for uncaught exceptions only (decision D4). Code 6 means a person must
act: a prediction that failed a check, or an approval that needs a human at a terminal.

The table lists every code so that numbers never change. Codes for a subsystem that
waits for its trigger (backend jobs, ledger, registry) are defined here and first
raised in M1.

| ErrorCode | Exit | Retryable | Meaning |
|---|---|---|---|
| `E_INTERNAL` | 1 | no | unexpected exception; the envelope carries a fixed message only, never the exception text or a traceback (REQ-002-09). For a `local_only` task stderr gets the exception class name only (REQ-013-35); the traceback is written, best effort, to a mode 0600 file under the protected `logs/` directory when the operation has an open project (it may hold row text, which the protected store allows); with no open project, or outside the handler, none is written |
| `E_USAGE` | 2 | no | bad flags or arguments |
| `E_VALIDATION` | 2 | no | request or file failed validation |
| `E_TASK_SPEC_INVALID` | 2 | no | `task.yaml` failed validation (SPEC-003) |
| `E_TASK_NOT_FOUND` | 2 | no | no such task |
| `E_PROJECT_NOT_FOUND` | 2 | no | SPEC-001 |
| `E_PROJECT_EXISTS` | 2 | no | SPEC-001 |
| `E_PROJECT_VERSION_UNSUPPORTED` | 2 | no | SPEC-001 |
| `E_HOLDOUT_LOCKED` | 2 | no | SPEC-001, SPEC-006 |
| `E_HOLDOUT_NOT_LOCKED` | 2 | no | SPEC-006, SPEC-007 |
| `E_HOLDOUT_TOO_SMALL` | 2 | no | SPEC-006 |
| `E_CHECK_UNKNOWN` | 2 | no | SPEC-005 |
| `E_MONEY_FLOAT` | 2 | no | a float was given where money is required |
| `E_IDEMPOTENCY_CONFLICT` | 2 | no | same key, different request |
| `E_SCHEMA_UNKNOWN` | 2 | no | `subledger schema <type>` with an unknown type |
| `E_DATASET_NOT_FOUND` | 2 | no | |
| `E_RUN_NOT_FOUND` | 2 | no | |
| `E_JOB_NOT_FOUND` | 2 | no | |
| `E_CHAMPION_NOT_FOUND` | 2 | no | `predict run` without `--run` and the task has no champion (M1) |
| `E_MODEL_UNKNOWN` | 2 | no | registry id not found |
| `E_MODEL_UNVERIFIED` | 2 | no | registry entry has `verified: false` |
| `E_MODEL_TOO_LARGE` | 2 | no | total parameters above 9,000,000,000 |
| `E_SHAPE_NOT_IMPLEMENTED` | 2 | no | shape exists in the spec but has no M0 recipe |
| `E_BLOCK_UNKNOWN` | 2 | no | `block show` with a name or version that is not registered (SPEC-015) |
| `E_JOB_NOT_FINISHED` | 2 | no | artifacts requested before success |
| `E_CHECK_FAILED` | 3 | no | a deterministic check failed, or `doctor` found a failing check |
| `E_GATE_FAILED` | 4 | no | one or more gate thresholds not met |
| `E_PIPELINE_INVALID` | 4 | no | the pipeline file breaks a rule of SPEC-015 section 1.3 |
| `E_PLAN_STALE` | 4 | no | the plan hash given is not the hash of the plan now (SPEC-015 section 1.6) |
| `E_GATE_EVIDENCE_NOT_REAL` | 4 | no | gate met on smoke (synthetic) evidence; promotion refused |
| `E_HOLDOUT_QUOTA` | 4 | no | holdout evaluation quota used up |
| `E_BUDGET_EXCEEDED` | 5 | no | spend reached the cap |
| `E_BUDGET_WOULD_EXCEED` | 5 | no | reservation does not fit in the remaining cap |
| `E_NEEDS_REVIEW` | 6 | no | output failed a check at prediction time; a person must look |
| `E_APPROVAL_REQUIRED` | 6 | no | promotion or a budget increase was asked for without a human at a terminal (`/dev/tty` unavailable or not confirmed). No token exists (ADR-017) |
| `E_BACKEND_UNAVAILABLE` | 7 | yes | backend missing, extra not installed, or unreachable |
| `E_BACKEND_TRANSIENT` | 7 | yes | backend said try again |
| `E_JOB_FAILED` | 7 | no | job ended in `failed` |
| `E_JOB_CANCELLED` | 7 | no | job ended in `cancelled` |
| `E_JOB_TIMEOUT` | 7 | yes | `job wait --timeout` elapsed; the job keeps running |
| `E_PROJECT_LOCKED` | 7 | yes | SPEC-001 |
| `E_PRIVACY_REFUSED` | 8 | no | privacy policy forbids this destination |

Exit code of a multi-error envelope: the highest-precedence code among its
errors, with precedence `8 > 5 > 4 > 3 > 6 > 7 > 2 > 1`.

`WARNING_CODES` (lowercase snake case): `idempotent_replay`, `already_imported`,
`unmapped_columns`, `quarantined_rows`, `holdout_locked_overflow`,
`excluded_rows`, `holdout_class_missing`, `unchecked_field`, `unreconciled_cost`, `already_terminal`,
`suppressed_classes`, `dry_run`, `smoke_evidence`, `tier_convention`, `random_split`, `budget_overrun`, `rule_is_candidate`,
`plugin_blocks`, `plugin_skipped`, `upstream_not_champion`, `head_not_kept`.

### 1.4 Operations

```python
class OperationSpec(BaseModel):
    name: str                              # "data.import"; "<noun>.<verb>" with "-" allowed in verb
    mutating: bool
    costly: bool
    supports_dry_run: bool                 # M1: required True if mutating or costly; M0: free (REQ-013-02)
    supports_idempotency: bool             # M1: required True if mutating; M0: free (REQ-013-02)
    request_model: type[BaseModel]
    response_model: type[BaseModel]

class OpResult(BaseModel, Generic[R]):
    data: R | None = None
    warnings: list[WarningItem] = []
    run_id: str | None = None
    job_id: str | None = None
    cost_micro_usd: int | None = None

class OpFailure(Exception):                # raised by handlers to return errors AND data
    errors: list[ErrorItem]; data: BaseModel | None; run_id: str | None; job_id: str | None
    warnings: list[WarningItem]            # default []; copied to the failed envelope (SPEC-007 section 1.5 smoke_evidence)

class SubledgerError(Exception):           # one error
    code: ErrorCode; message: str; hint: str   # hint defaults from DEFAULT_HINTS[code]

class IdempotencyStore(Protocol):
    def get(self, key: str, command: str) -> tuple[str, str] | None: ...   # (request_hash, envelope_json)
    def put(self, key: str, command: str, request_hash: str, envelope_json: str) -> None: ...

def run_operation(
    spec: OperationSpec,
    handler: Callable[[BaseModel, bool], OpResult[BaseModel]],   # (request, dry_run)
    raw_request: Mapping[str, JsonValue] | BaseModel,
    # M1 only: *, dry_run: bool = False, idempotency_key: str | None = None,
    #          store: IdempotencyStore | None = None,
) -> Envelope: ...
```

`run_operation` order: validate request, check dry-run support, check
idempotency, call handler, wrap result in an `Envelope`, store the envelope when
an idempotency key was given and the call succeeded.

### 1.5 IDs, hashing, files

```python
def canonical_json(value: JsonValue) -> bytes
    # json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
def content_id(prefix: str, value: JsonValue) -> str      # f"{prefix}_{sha256(canonical_json(value)).hexdigest()[:16]}"
def random_id(prefix: str) -> str                         # f"{prefix}_{secrets.token_hex(8)}"
def sha256_bytes(b: bytes) -> str                         # full 64-char hex
def sha256_file(path: Path) -> str                        # streams in 1 MiB chunks
def atomic_write_bytes(path: Path, data: bytes, *, mode: int = 0o644) -> None
    # write to a temp file in the same directory, fsync file, os.replace, fsync directory

**IDs never hold an absolute path** (D11). `JobSpec`, run configs and every value passed
to `content_id` hold paths relative to the project root. Two checkouts of one project
in different directories give the same IDs.
```

Test vectors (SHA-256, first 16 hex characters):

| Call | Result |
|---|---|
| `content_id("x", {"b": [1, 2], "a": 1})` | `x_8baa73198470c7bb` |
| `content_id("t", {"name": "x"})` | `t_0229d37e33daae14` |
| `sha256_bytes(b"")[:16]` | `e3b0c44298fc1c14` |

ID prefixes used across the project: `prj` project, `ds` dataset, `run` run,
`job` job, `rq` request hash, `rep` report, `dh` dataset-hash for a JobSpec,
`apr` approval audit row (no token exists). Prefixes are lowercase and 2 to 4 letters.

### 1.6 Money

```python
class Money(BaseModel):                    # frozen, extra="forbid"
    amount_minor: StrictInt                # bool is rejected; float, str, Decimal are rejected
    currency: str                          # key of CURRENCY_EXPONENTS, three uppercase letters

CURRENCY_EXPONENTS: dict[str, int]         # ISO 4217 active codes -> minor-unit exponent (USD 2, JPY 0, KWD 3, CLF 4, ...)

def parse_amount(text: str, currency: str, *, decimal: Literal[".", ","] = ".") -> int
def format_amount(amount_minor: int, currency: str) -> str      # "-1234.56", no grouping, exponent digits exactly
def parse_usd_micro(value: int | str) -> int       # "5.00" -> 5_000_000; 5 -> 5_000_000 (whole USD); float -> E_MONEY_FLOAT
def format_usd_micro(micro: int) -> str            # 12300 -> "0.012300"
```

`parse_amount` rules (integer arithmetic only; `decimal.Decimal` is allowed, `float` is not):

- Accept an optional sign (`-` or `+`), parentheses for negatives `(12.30)`, grouping marks (`,` when `decimal="."`, `.` when `decimal=","`), surrounding whitespace.
- Reject: currency symbols, exponent notation (`1e3`), `nan`, `inf`, empty strings, and any value with more fractional digits than the currency exponent. It never rounds.
- Fewer fractional digits than the exponent are padded: `"5.1"` with USD is `510`.

Vectors: `("1,234.56","USD") -> 123456`; `("(12.30)","USD") -> -1230`;
`("1234","JPY") -> 1234`; `("1.234","KWD") -> 1234`; `("-0.01","USD") -> -1`;
`("12.345","USD")` -> `E_VALIDATION`; `("1e3","USD")` -> `E_VALIDATION`.

### 1.7 Privacy

```python
class PrivacyClass(StrEnum): LOCAL_ONLY = "local_only"; CLOUD_ALLOWED = "cloud_allowed"; PUBLIC = "public"

class PrivacyPolicy(BaseModel):            # extra="forbid"; YAML key is "class" (alias)
    privacy_class: PrivacyClass = PrivacyClass.LOCAL_ONLY    # alias "class"
    allow: list[str] = []                  # names of backends/teachers/sinks that may receive data

class DestinationKind(StrEnum): BACKEND = "backend"; TEACHER = "teacher"; LOG_SINK = "log_sink"; MCP_OUTPUT = "mcp_output"

class Destination(BaseModel):
    kind: DestinationKind
    name: str
    data_leaves_machine: bool | None       # None means "unknown"
    requires_network: bool = False         # True is treated as data_leaves_machine=None unless the name is in CORE_NETWORK_ALLOWLIST (empty in M0)

def enforce_privacy(policy: PrivacyPolicy, dest: Destination) -> None
    # raises SubledgerError(E_PRIVACY_REFUSED) or returns None
```

`enforce_privacy` decision table:

| policy.class | `dest.data_leaves_machine` | `dest.name in policy.allow` | result |
|---|---|---|---|
| any | `False` and `requires_network` false | n/a | allow |
| `public` | any | n/a | allow |
| `local_only` | `True`, `None`, or `requires_network` true | n/a | refuse |
| `cloud_allowed` | `True`, `None`, or `requires_network` true | no | refuse |
| `cloud_allowed` | `True`, `None`, or `requires_network` true | yes | allow |

`requires_network` true on a destination that is not in `CORE_NETWORK_ALLOWLIST`
counts as `data_leaves_machine = None`: a backend that needs the network is not
trusted to keep a `local_only` row at home.

### 1.8 JSON Schema snapshots

The snapshot files are written from literal field and code lists typed in the tests
from sections 1.2 and 1.3, so a snapshot cannot be regenerated by accident.
`Envelope.model_json_schema()` is saved at
`tests/core/snapshots/envelope.schema.json`. The error-code table is saved at
`tests/core/snapshots/error_codes.json` as `{"E_X": {"exit": 2, "retryable": false}, ...}`.
Changing either file is a contract change and needs a note in the pull request.

## 2 Requirements

- **REQ-002-01** `[M0 · S-M0-01]` `Envelope` MUST have exactly the fields `ok, data, warnings, errors, run_id, job_id, cost_usd`, MUST reject extra fields, MUST fail validation when `ok` is true with a non-empty `errors` or false with an empty `errors` (warnings are allowed with either), and its field list and the error-code table MUST equal literal lists typed in the test from sections 1.2 and 1.3 (the files under `tests/core/snapshots/` are written from them).
- **REQ-002-02** `[withdrawn]` Withdrawn, merged into REQ-002-01. The ID stays so links and tests keep resolving.
- **REQ-002-03** `[M1 · S-M1-01]` `ErrorItem.code` MUST be an `ErrorCode` member and `ErrorItem.hint` MUST be non-empty for every code (`DEFAULT_HINTS` covers all codes). Trigger: the first consumer of `to_json_line` other than the CLI, and the first manifest check.
- **REQ-002-04** `[withdrawn]` Withdrawn, merged into REQ-002-05. The ID stays so links and tests keep resolving.
- **REQ-002-05** `[M0 · S-M0-01]` `ExitCode` values MUST equal 0, 1, 2, 3, 4, 5, 6, 7, 8 for OK, INTERNAL, USAGE, CHECK_FAILED, GATE_FAILED, BUDGET, NEEDS_REVIEW, BACKEND, PRIVACY, and each `ErrorCode` MUST map to exactly one exit code, the one in the table in section 1.3 (`E_APPROVAL_REQUIRED` maps to 6).
- **REQ-002-06** `[M0 · S-M0-01]` `exit_code_for` MUST return 0 for no errors and otherwise the highest-precedence exit code under `8 > 5 > 4 > 3 > 6 > 7 > 2 > 1`.
- **REQ-002-07** `[M1]` `Envelope.to_json_line` MUST emit one line of compact JSON ending in a single newline, with no NaN or Infinity, and re-parsing it MUST give an equal `Envelope`. Trigger: the first consumer of `to_json_line` other than the CLI, and the first manifest check.
- **REQ-002-08** `[M0 · S-M0-01]` `run_operation` MUST turn a `SubledgerError` raised by the handler into an envelope with `ok` false and one `ErrorItem`, an `OpFailure` into an envelope carrying its errors and its data, and a request that does not validate into `E_VALIDATION` whose message names each failing field by JSON pointer and contains no field value.
- **REQ-002-09** `[M0 · S-M0-01]` `run_operation` MUST turn any other exception into `E_INTERNAL` with a fixed message and MUST NOT put the exception text or a traceback into the envelope.
- **REQ-002-10** `[withdrawn]` Withdrawn, merged into REQ-002-08. The ID stays so links and tests keep resolving.
- **REQ-002-11** `[M1]` `run_operation` MUST return `E_USAGE` without calling the handler when `dry_run` is true and `spec.supports_dry_run` is false, and MUST pass `dry_run` to the handler otherwise. Trigger: the first command that spends money or rewrites many files (first paid backend).
- **REQ-002-12** `[M1]` With an idempotency key and a store, a repeated call with the same operation and request MUST return the stored envelope with an added `idempotent_replay` warning and MUST NOT call the handler. Trigger: the first command whose retry spends money or changes many files (first paid backend).
- **REQ-002-13** `[M1]` With an idempotency key, the same operation and a different request MUST return `E_IDEMPOTENCY_CONFLICT` without calling the handler. Trigger: the first command whose retry spends money or changes many files (first paid backend).
- **REQ-002-14** `[withdrawn]` Withdrawn, merged into REQ-002-15. The ID stays so links and tests keep resolving.
- **REQ-002-15** `[M0 · S-M0-01]` `canonical_json` MUST give identical bytes for dicts with different key insertion order and MUST NOT escape non-ASCII, `content_id` MUST return the vectors in section 1.5, and `content_id` MUST raise `E_VALIDATION` for a value that holds a `float` NaN or an absolute path string (starts with `/` or a drive letter and `:\`) under a key named `path` or ending `_path`.
- **REQ-002-16** `[M1]` `sha256_file` MUST equal `hashlib.sha256` of the same bytes for files of 0 bytes, 1 byte and more than 1 MiB. Trigger: the first consumer of `to_json_line` other than the CLI, and the first manifest check.
- **REQ-002-17** `[M0 · S-M0-01]` `Money` MUST reject a float, a bool, a numeric string and a currency code that is not in `CURRENCY_EXPONENTS`, and `parse_amount` MUST return the vectors in section 1.6 without calling `float()`.
- **REQ-002-18** `[withdrawn]` Withdrawn, merged into REQ-002-17. The ID stays so links and tests keep resolving.
- **REQ-002-19** `[M1]` `format_amount(parse_amount(x, c), c)` MUST round-trip for a table of at least 20 valid amounts across USD, JPY, KWD and EUR, including negatives and zero. Trigger: the first atomic write that two writers can contend for.
- **REQ-002-20** `[M0 · S-M0-01]` `parse_usd_micro` MUST accept `"5.00"` and the int `5`, MUST raise `E_MONEY_FLOAT` for a Python float, and `format_usd_micro` MUST always print exactly 6 fractional digits using integer division.
- **REQ-002-21** `[M0 · S-M0-01]` A lint test MUST fail when any Pydantic model in `subledger` has a field typed `float` whose name matches `amount|cost|price|budget|usd|balance|fee|total`, and MUST fail when `float(` appears in `core/money.py` or `jobs/budget.py`. The rule is for money only: metric values (accuracy, F1, coverage, interval bounds) may be floats (ADR-019).
- **REQ-002-22** `[M0 · S-M0-01]` `enforce_privacy` MUST raise `E_PRIVACY_REFUSED` for every row of the decision table in section 1.7 that says refuse, MUST return `None` for the rows that say allow, and MUST treat `data_leaves_machine = None` and `requires_network = True` (name not in `CORE_NETWORK_ALLOWLIST`) as leaving the machine.
- **REQ-002-23** `[withdrawn]` Withdrawn, merged into REQ-002-22. The ID stays so links and tests keep resolving.
- **REQ-002-24** `[M0 · S-M0-01]` `PrivacyPolicy()` MUST default to `local_only` with an empty `allow`, `cloud_allowed` with an empty `allow` MUST fail validation, `local_only` or `public` with a non-empty `allow` MUST fail validation, and a missing `privacy` key in a task spec MUST load as `local_only`.
- **REQ-002-25** `[M1]` `Envelope.cost_usd` MUST be built from integer micro-USD with `format_usd_micro` and MUST be `None` when `OpResult.cost_micro_usd` is `None`. Trigger: the first paid backend (cost reaches the envelope).
- **REQ-002-26** `[M1 · S-M1-01]` `atomic_write_bytes` MUST leave the previous file content intact and no temp file behind when the write is interrupted before `os.replace`. Trigger: the first atomic write that two writers can contend for.
- **REQ-002-27** `[withdrawn]` Withdrawn, merged into REQ-002-01. The ID stays so links and tests keep resolving.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-002-28** `[M1 · S-M1-01]` `ErrorCode` MUST include `E_CHAMPION_NOT_FOUND` (exit 2, not retryable), and the error-code snapshot MUST include it.

## 3 Acceptance

- **AC-002-01** `[REQ-002-01]` `tests/core/test_envelope.py::test_req_002_01_exact_fields_no_extras`
- **AC-002-03** `[REQ-002-03]` `tests/core/test_errors.py::test_req_002_03_every_code_has_hint`
- **AC-002-05** `[REQ-002-05]` `tests/core/test_errors.py::test_req_002_05_exit_values_match_table`
- **AC-002-06** `[REQ-002-06]` `tests/core/test_errors.py::test_req_002_06_precedence`
- **AC-002-07** `[REQ-002-07]` `tests/core/test_envelope.py::test_req_002_07_json_line_roundtrip`
- **AC-002-08** `[REQ-002-08]` `tests/core/test_operation.py::test_req_002_08_handler_errors_become_envelope`
- **AC-002-09** `[REQ-002-09]` `tests/core/test_operation.py::test_req_002_09_unexpected_exception_is_internal`
- **AC-002-11** `[REQ-002-11]` `tests/core/test_operation.py::test_req_002_11_dry_run_support_check`
- **AC-002-12** `[REQ-002-12]` `tests/core/test_operation.py::test_req_002_12_idempotent_replay`
- **AC-002-13** `[REQ-002-13]` `tests/core/test_operation.py::test_req_002_13_idempotency_conflict`
- **AC-002-15** `[REQ-002-15]` `tests/core/test_ids.py::test_req_002_15_content_id_vectors`
- **AC-002-16** `[REQ-002-16]` `tests/core/test_ids.py::test_req_002_16_sha256_file_matches_hashlib`
- **AC-002-17** `[REQ-002-17]` `tests/core/test_money.py::test_req_002_17_money_is_strict`
- **AC-002-19** `[REQ-002-19]` `tests/core/test_money.py::test_req_002_19_format_roundtrip`
- **AC-002-20** `[REQ-002-20]` `tests/core/test_money.py::test_req_002_20_usd_micro_parse_and_format`
- **AC-002-21** `[REQ-002-21]` `tests/core/test_lint.py::test_req_002_21_no_float_money_fields`
- **AC-002-22** `[REQ-002-22]` `tests/core/test_privacy.py::test_req_002_22_decision_table`
- **AC-002-24** `[REQ-002-24]` `tests/core/test_privacy.py::test_req_002_24_policy_defaults_and_validation`
- **AC-002-25** `[REQ-002-25]` `tests/core/test_operation.py::test_req_002_25_cost_usd_string`
- **AC-002-26** `[REQ-002-26]` `tests/core/test_fsio.py::test_req_002_26_atomic_write_keeps_old_content`
- **AC-002-28** `[REQ-002-28]` `tests/core/test_errors.py::test_req_002_28_champion_not_found`

## 4 Failure modes

- [RISK-04](../risks.md#risk-04) Real data leaks. `enforce_privacy` fails closed on unknown destinations. Error messages never carry row content (REQ-002-09, section 1.2).
- [RISK-03](../risks.md#risk-03) Budget overrun. Money is integer micro-USD end to end (REQ-002-20, REQ-002-21). M0 builds the reservation arithmetic only (REQ-008-04); the ledger waits for the first paid backend.
- Handler raises while holding partial state. The handler owns cleanup. `run_operation` only converts the exception.
- Idempotency store unavailable. `run_operation` runs without replay protection only if `store is None`. If the store raises, the result is `E_INTERNAL` and the handler is not called.
- Contract drift. The snapshot tests make error codes and the envelope shape change on purpose only.

## 5 Out of scope

- Surface behaviour such as flags and stdout (SPEC-013).
- Event types (SPEC-008, M1).
- Locale-aware number parsing beyond `.` and `,` decimal marks.
- Currency conversion and exchange rates.

## 6 Open questions

- **Q-002-3** Traceback files under the protected `logs/` are never removed, and their random name appears in no output, so the owner cannot match one to a failure. Owner: coordinator. Due: M1 (retention and a reference in the `E_INTERNAL` message).
- **Q-002-2** Source of the ISO 4217 exponent table (no stdlib source). Proposal: a checked-in JSON file `src/subledger/core/iso4217.json`, copied from the ISO 4217 maintenance agency list, with the retrieval date in a comment key. Owner: S-M0-01 builder. Due: at build.
