# SPEC-009 Training backends and conformance

- ID: SPEC-009
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-06](../01-outcomes.md#out-06), [OUT-08](../01-outcomes.md#out-08)
- Milestone: M0 (M1 items are marked)
- Built by: S-M0-09

A backend runs one training job. This spec fixes the interface, the neutral
`JobSpec`, the artifact format, the conformance suite that every backend must
pass, and the one M0 backend, `local-cpu`.

Decisions behind this spec: [ADR-007](../adr/ADR-007-backends-entry-points-jobspec.md),
[ADR-015](../adr/ADR-015-job-runner-model.md).

## 1 Contract

Code: `src/subledger/backends/` (`base.py`, `registry.py`, `conformance.py`,
`local_cpu/{__init__,featurizer,train,worker,predictor}.py`) and
`src/subledger/testing/fake_backend.py`.

### 1.1 Types (`backends/base.py`)

```python
class Capabilities(BaseModel):               # frozen, extra="forbid"
    name: str                                # equals the entry-point name
    version: str
    data_leaves_machine: bool                # REQUIRED, no default
    requires_network: bool
    methods: list[str]                       # for example ["tfidf_logreg"]
    hardware: list[Literal["cpu", "mlx", "cuda"]]
    max_params: int                          # largest model this backend will train; <= 9_000_000_000
    supports_cancel: bool
    supports_logs: bool
    ready: bool                              # the backend can accept a job now (extras installed, service reachable)
    not_ready_reason: str | None             # a hint such as 'pip install "subledger[train]"'; required when ready is false

class JobSpec(BaseModel):                    # frozen, extra="forbid"
    schema_version: Literal[1]
    run_id: str
    task: str; task_version: int; task_spec_hash: str
    privacy_class: PrivacyClass              # SPEC-002
    backend: str                             # entry-point name
    base_model: str                          # registry id (SPEC-010)
    method: str                              # one of Capabilities.methods
    params: dict[str, int | str | bool]      # no floats; fractional hyperparameters use integer milli-units
    dataset_hash: str                        # MaterializedSets.dataset_hash (SPEC-006)
    train_path: str; val_path: str           # absolute paths
    train_sha256: str; val_sha256: str
    output_dir: str                          # absolute; inside the backend's allowed root
    seed: int
    budget_cap_micro_usd: int                # >= 0

class CostEstimate(BaseModel):  quote_micro_usd: int; confidence: Literal["exact", "vendor_quote", "heuristic"]; basis: str
class JobHandle(BaseModel):     backend: str; handle_id: str
class JobStatus(BaseModel):
    state: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    progress: tuple[int, int | None] | None; cost_micro_usd: int | None; message: str | None
class LogChunk(BaseModel):      lines: list[str]; next_offset: int
class ArtifactFile(BaseModel):  path: str; sha256: str; bytes: int
class ArtifactManifest(BaseModel):
    format_version: Literal[1]
    files: list[ArtifactFile]                # every file except manifest.json itself
    base_model: str; method: str
    adapter_format: Literal["safetensors"]
    predictor: str                           # entry-point name in group "subledger.predictors"
    label_field: str; labels: list[str]
    trained_on: dict[str, int | str]         # {"dataset_hash": ..., "n_train": N, "n_val": M, "val_accuracy_bp": B}

class BackendProtocol(Protocol):             # @runtime_checkable
    def capabilities(self) -> Capabilities: ...
    def estimate(self, job: JobSpec) -> CostEstimate: ...
    def submit(self, job: JobSpec) -> JobHandle: ...
    def status(self, handle: JobHandle) -> JobStatus: ...
    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk: ...
    def cancel(self, handle: JobHandle) -> None: ...
    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest: ...

class Predictor(Protocol):
    manifest: ArtifactManifest
    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]: ...

def job_spec_id(spec: JobSpec) -> str                 # content_id("js", spec dump)
def verify_manifest(artifact_dir: Path) -> ArtifactManifest   # recomputes every sha256, raises E_VALIDATION("artifact_hash_mismatch")
```

`cancel` on the backend means "stop the work". The core `cancelling` state
(SPEC-008) is set by the job service, not by the backend.

### 1.2 Discovery (`backends/registry.py`)

```python
def list_backends() -> list[str]                                         # entry-point group "subledger.backends"
def load_backend(name: str, *, allowed_root: Path) -> BackendProtocol    # E_BACKEND_UNAVAILABLE if unknown
def load_predictor(artifact_dir: Path) -> Predictor                      # verify_manifest, then group "subledger.predictors"
```

Entry points (declared in S-M0-01's `pyproject.toml`):

```toml
[project.entry-points."subledger.backends"]
local-cpu = "subledger.backends.local_cpu:LocalCpuBackend"
[project.entry-points."subledger.predictors"]
tfidf_logreg = "subledger.backends.local_cpu.predictor:TfidfLogregPredictor"
```

### 1.3 Artifact format

Backends return artifacts as safetensors plus a manifest. For `local-cpu`:

```
<dest>/manifest.json          ArtifactManifest
<dest>/weights.safetensors    tensors "coef" (float32, [n_classes, n_features]) and "intercept" (float32, [n_classes])
<dest>/featurizer.json        {"n_features_log2": int, "ngram_max": int, "text_fields": [str], "classes": [str]}
<dest>/val_predictions.parquet  columns: row_id (str), predicted_json (str); validation rows only
```

No pickle, joblib or `.npy` with pickled objects are allowed anywhere in an artifact directory.

### 1.4 `local-cpu` backend

Method `tfidf_logreg`. Required `params` keys:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `text_fields` | str | none | comma-separated input property names |
| `label_field` | str | none | output property holding the label |
| `labels_json` | str | none | canonical JSON list of label strings |
| `n_features_log2` | int | 16 | feature-hash size, `2**n` columns |
| `ngram_max` | int | 2 | word n-grams from 1 to `ngram_max` |
| `c_milli` | int | 1000 | logistic regression `C = c_milli / 1000` |
| `max_iter` | int | 200 | solver iterations |

Featurizer (`featurizer.py`, no sklearn): lowercase the text (fields joined with a
space), take tokens matching `[a-z0-9]+`, build n-grams joined by one space, map each
n-gram to `int.from_bytes(hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest(), "big") % 2**n_features_log2`,
count occurrences (raw counts, no log scaling), then L2-normalise the vector.
Vectors (`n_features_log2 = 16`): `"coffee" -> 38947`, `"coffee shop" -> 56178`, `"uber" -> 24835`.

Training (`train.py`, imports `sklearn` lazily): `LogisticRegression(solver="lbfgs", C=c_milli/1000, max_iter=max_iter, random_state=seed)`
on the train file; for two classes store `coef = [-w, +w]` and `intercept = [-b, +b]` so inference is always `argmax`. Set
`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1` and `MKL_NUM_THREADS=1` in the worker. Write the artifacts and `val_predictions.parquet`.
`val_accuracy_bp` is computed with integer arithmetic.

Training process (see Q-009-1): `submit` writes `<output_dir>/.backend/<handle_id>/spec.json`
and starts `python -m subledger.backends.local_cpu.worker <that dir>` with `subprocess.Popen(start_new_session=True)`,
output to `worker.log`. The worker writes `status.json` atomically (`state`, `progress`, `message`,
`pid`, `started_at`, `finished_at`) and appends to `log.txt`. `status` reads `status.json`; if
`state` is `running` and `pid` is gone, it reports `failed` with message `worker_died`. `cancel`
sends SIGTERM to the process group and writes `cancelled`; it is safe to call twice.
`handle_id = "lc_" + job_spec_id(spec)[3:]`. `estimate` returns `quote_micro_usd = 0`, `exact`, basis `"local cpu, no vendor cost"`.

`LocalCpuBackend.__init__(self, allowed_root: Path)`. `output_dir` must resolve inside `allowed_root`.

### 1.5 Conformance suite (`backends/conformance.py`)

A backend package passes conformance when a subclass of `BackendConformance` passes under pytest.

```python
class BackendConformance:
    def make_backend(self, tmp_path: Path) -> BackendProtocol: ...           # subclass provides
    def make_job_spec(self, tmp_path: Path, *, slow: bool = False) -> JobSpec: ...   # a tiny valid job; slow=True lasts several seconds
    def make_bad_hash_spec(self, tmp_path: Path) -> JobSpec: ...             # train_sha256 does not match the file
    allowed_root: Path
```

Tests the suite defines (method names `test_conf_NN_*`):

| ID | Checks |
|---|---|
| C-01 | `capabilities()` validates, `data_leaves_machine` is a bool, `name` matches the entry-point name, and `not_ready_reason` is set when `ready` is false |
| C-02 | `estimate()` is repeatable, returns an int `quote_micro_usd >= 0`, and creates no files |
| C-03 | `submit()` returns a handle and the first `status()` is `queued` or `running` |
| C-04 | status never goes backward (`queued`, then `running`, then one terminal state) |
| C-05 | the tiny job reaches `succeeded` within the suite timeout |
| C-06 | `logs(offset)` resumes from `next_offset` without repeating lines |
| C-07 | `cancel()` on a running job ends in `cancelled`, a second `cancel()` and a cancel on a terminal job do not raise |
| C-08 | `fetch_artifacts()` before success raises `E_JOB_NOT_FINISHED`; after success the manifest verifies |
| C-09 | `submit()` raises `E_BUDGET_WOULD_EXCEED` when the quote is above `budget_cap_micro_usd` |
| C-10 | reported `cost_micro_usd` never exceeds `budget_cap_micro_usd` |
| C-11 | `status`, `logs`, `cancel`, `fetch_artifacts` on an unknown handle raise `E_JOB_NOT_FOUND` |
| C-12 | `submit()` with an `output_dir` outside `allowed_root` raises `E_VALIDATION` and writes nothing |
| C-13 | a spec with a wrong dataset hash ends `failed` with message `dataset_hash_mismatch` and no artifacts |

Fake backend (`subledger.testing.fake_backend.FakeBackend`): in-process; constructor
arguments `data_leaves_machine: bool = False`, `quote_micro_usd: int = 0`, `cost_steps: list[int]`
(cost reported at each `status` call), `fail_at: int | None`, `transient_error_on_submit: bool = False`,
`finish_after_polls: int = 3`. It passes C-01 to C-13. It writes a valid artifact set (a stub
`weights.safetensors` and a manifest) so artifact handling can be tested without training.

M1 items: HTTP fixture harness (`recorded_http` pytest fixture, fixtures under `tests/fixtures/http/`,
replay only, no network); first paid backends; `local-mlx`.

## 2 Requirements

- **REQ-009-01** `[M0 · S-M0-09]` `BackendProtocol` MUST be a runtime-checkable Protocol with exactly the seven methods and signatures in section 1.1, and `FakeBackend` and `LocalCpuBackend` MUST satisfy `isinstance`.
- **REQ-009-02** `[M0 · S-M0-09]` `Capabilities` MUST require `data_leaves_machine` with no default, and constructing it without that field MUST fail validation.
- **REQ-009-03** `[M0 · S-M0-09]` `load_backend` MUST load `local-cpu` through the `subledger.backends` entry-point group and MUST raise `E_BACKEND_UNAVAILABLE` for an unknown name, with the known names in the hint.
- **REQ-009-04** `[M0 · S-M0-09]` `JobSpec` MUST reject extra fields, a float anywhere in `params`, a float or negative `budget_cap_micro_usd`, and a missing `privacy_class`.
- **REQ-009-05** `[M0 · S-M0-09]` `job_spec_id` MUST be unchanged by `params` key order and MUST change when any field changes.
- **REQ-009-06** `[M0 · S-M0-09]` `verify_manifest` MUST recompute every file hash and MUST raise `E_VALIDATION` with message `artifact_hash_mismatch` when any file differs or is missing.
- **REQ-009-07** `[M0 · S-M0-09]` `LocalCpuBackend.capabilities()` MUST report `data_leaves_machine = False`, `requires_network = False`, `methods = ["tfidf_logreg"]` and `hardware = ["cpu"]`.
- **REQ-009-08** `[M0 · S-M0-09]` When `sklearn` is not installed, `LocalCpuBackend.capabilities()` MUST report `ready = False` with a `not_ready_reason` naming `subledger[train]`, `submit` MUST raise `E_BACKEND_UNAVAILABLE`, and `sklearn` MUST NOT be imported by `capabilities`, `estimate`, `status`, `logs`, `cancel` or `fetch_artifacts`.
- **REQ-009-09** `[M0 · S-M0-09]` `LocalCpuBackend.estimate` MUST return `quote_micro_usd = 0` with confidence `exact` and MUST NOT create a file.
- **REQ-009-10** `[M0 · S-M0-09]` A `tfidf_logreg` job on a small labelled fixture MUST end `succeeded` and `fetch_artifacts` MUST produce exactly `manifest.json`, `weights.safetensors`, `featurizer.json` and `val_predictions.parquet`.
- **REQ-009-11** `[M0 · S-M0-09]` The `local-cpu` worker MUST verify `train_sha256` and `val_sha256` against the files before training and MUST end `failed` with message `dataset_hash_mismatch` and no artifacts when either differs.
- **REQ-009-12** `[M0 · S-M0-09]` Two jobs with identical `JobSpec` values and identical data MUST give identical `val_predictions.parquet` content and identical `weights.safetensors` bytes on the same machine.
- **REQ-009-13** `[M0 · S-M0-09]` An artifact directory MUST contain no pickle: no `.pkl`, `.pickle`, `.joblib` or `.npy` file, and `featurizer.json` MUST parse as plain JSON.
- **REQ-009-14** `[M0 · S-M0-09]` The featurizer MUST return the token-to-index vectors in section 1.4, MUST NOT use Python's `hash()`, and MUST give L2-normalised vectors with unit norm within `1e-6`.
- **REQ-009-15** `[M0 · S-M0-09]` `load_predictor` MUST run `verify_manifest` first, and the predictor MUST load and predict with `sklearn` made unimportable.
- **REQ-009-16** `[M0 · S-M0-09]` The predictor's labels for the validation inputs MUST equal the labels in `val_predictions.parquet`, and each output MUST be `{label_field: <one of labels>}` and nothing else.
- **REQ-009-17** `[M0 · S-M0-09]` `LocalCpuBackend.cancel` MUST end the worker process group, leave the job `cancelled`, and be safe to call twice.
- **REQ-009-18** `[M0 · S-M0-09]` When the worker process dies without writing a terminal state, `status` MUST report `failed` with message `worker_died`.
- **REQ-009-19** `[M0 · S-M0-09]` A `local-cpu` job MUST succeed with `socket.socket` replaced by a function that raises.
- **REQ-009-20** `[M0 · S-M0-09]` `LocalCpuBackend.submit` MUST raise `E_VALIDATION` for an `output_dir` that resolves outside `allowed_root` and MUST write nothing in that case.
- **REQ-009-21** `[M0 · S-M0-09]` `BackendConformance` MUST define tests C-01 to C-13 as in section 1.5, and both `FakeBackend` and `LocalCpuBackend` MUST pass all of them.
- **REQ-009-22** `[M0 · S-M0-09]` `FakeBackend` MUST support configurable `data_leaves_machine`, integer quote and cost steps, failure injection and a transient submit error, and MUST behave identically on repeat runs.
- **REQ-009-23** `[M0 · S-M0-09]` Importing `subledger.backends` and `subledger.backends.registry` MUST NOT import `sklearn`, `scipy` or `pyarrow`.
- **REQ-009-24** `[M1]` The `recorded_http` fixture MUST replay recorded vendor responses and MUST fail any test that attempts a live network call.
- **REQ-009-25** `[M1]` The `local-mlx` backend MUST pass the conformance suite and MUST declare `data_leaves_machine = False`.

## 3 Acceptance

- **AC-009-01** `[REQ-009-01]` `tests/backends/test_base.py::test_req_009_01_protocol_shape`
- **AC-009-02** `[REQ-009-02]` `tests/backends/test_base.py::test_req_009_02_data_leaves_machine_required`
- **AC-009-03** `[REQ-009-03]` `tests/backends/test_registry.py::test_req_009_03_entry_point_discovery`
- **AC-009-04** `[REQ-009-04]` `tests/backends/test_base.py::test_req_009_04_jobspec_strictness`
- **AC-009-05** `[REQ-009-05]` `tests/backends/test_base.py::test_req_009_05_job_spec_id_stability`
- **AC-009-06** `[REQ-009-06]` `tests/backends/test_base.py::test_req_009_06_verify_manifest`
- **AC-009-07** `[REQ-009-07]` `tests/backends/test_local_cpu.py::test_req_009_07_capabilities`
- **AC-009-08** `[REQ-009-08]` `tests/backends/test_local_cpu.py::test_req_009_08_missing_extra_and_lazy_import`
- **AC-009-09** `[REQ-009-09]` `tests/backends/test_local_cpu.py::test_req_009_09_estimate_is_free_and_pure`
- **AC-009-10** `[REQ-009-10]` `tests/backends/test_local_cpu.py::test_req_009_10_trains_and_produces_artifacts`
- **AC-009-11** `[REQ-009-11]` `tests/backends/test_local_cpu.py::test_req_009_11_dataset_hash_mismatch_fails`
- **AC-009-12** `[REQ-009-12]` `tests/backends/test_local_cpu.py::test_req_009_12_deterministic_training`
- **AC-009-13** `[REQ-009-13]` `tests/backends/test_local_cpu.py::test_req_009_13_no_pickle_in_artifacts`
- **AC-009-14** `[REQ-009-14]` `tests/backends/test_featurizer.py::test_req_009_14_vectors_and_normalisation`
- **AC-009-15** `[REQ-009-15]` `tests/backends/test_predictor.py::test_req_009_15_predictor_needs_no_sklearn`
- **AC-009-16** `[REQ-009-16]` `tests/backends/test_predictor.py::test_req_009_16_predictions_match_val_and_shape`
- **AC-009-17** `[REQ-009-17]` `tests/backends/test_local_cpu.py::test_req_009_17_cancel_ends_process_group`
- **AC-009-18** `[REQ-009-18]` `tests/backends/test_local_cpu.py::test_req_009_18_worker_death_reported`
- **AC-009-19** `[REQ-009-19]` `tests/backends/test_local_cpu.py::test_req_009_19_works_offline`
- **AC-009-20** `[REQ-009-20]` `tests/backends/test_local_cpu.py::test_req_009_20_output_dir_confined`
- **AC-009-21** `[REQ-009-21]` `tests/backends/test_conformance.py::test_req_009_21_fake_and_local_cpu_pass_suite`
- **AC-009-22** `[REQ-009-22]` `tests/backends/test_fake_backend.py::test_req_009_22_fake_backend_controls`
- **AC-009-23** `[REQ-009-23]` `tests/backends/test_registry.py::test_req_009_23_import_is_light`
- **AC-009-24** `[REQ-009-24]` `tests/backends/test_http_fixtures.py::test_req_009_24_replay_only`
- **AC-009-25** `[REQ-009-25]` `tests/backends/test_local_mlx.py::test_req_009_25_mlx_passes_conformance`

## 4 Failure modes

- [RISK-04](../risks.md#risk-04) Data leaves the machine. Each backend must declare `data_leaves_machine` with no default (REQ-009-02). The job service enforces privacy against that flag before it estimates (SPEC-008 REQ-008-03). `local-cpu` is tested offline (REQ-009-19).
- [RISK-14](../risks.md#risk-14) Backend API drift and vendor lock-in. One neutral `JobSpec` and one protocol. A new backend is a package that passes conformance (REQ-009-21), with no core change. Vendor payloads stay inside the backend package.
- [RISK-03](../risks.md#risk-03) Quote undercount. The protocol returns a quote only; the 30% buffer is applied by the core (SPEC-008). Backends must refuse a job whose quote is above the cap (C-09) and must never report cost above the cap (C-10).
- [RISK-08](../risks.md#risk-08) Hardware variance. `Capabilities.hardware` lets the planner filter. `local-cpu` pins single-thread math for repeatability (REQ-009-12). Exact byte equality is claimed only on the same machine and library versions; across platforms the guarantee is equal predictions, which a CI test may check separately.
- [RISK-11](../risks.md#risk-11) Model and licence churn. Backends take a registry id; the registry holds names and licences (SPEC-010).
- Unsafe deserialisation of a downloaded model. No pickle in artifacts (REQ-009-13). Weights are safetensors, everything else is JSON or Parquet.
- Worker killed or machine sleeps. `status` reports `worker_died` (REQ-009-18); the job service fails the job and settles at zero cost.
- Path escape through `output_dir`. Confined to `allowed_root` (REQ-009-20, C-12).
- Orphaned training process after the core worker exits. It runs in its own session and keeps going; a later `status` finds its `status.json`. A reboot kills it and `worker_died` follows.

## 5 Out of scope

- Paid backends, `together`, `tinker`, `runpod` (M1 and later), and the HTTP fixture harness (REQ-009-24, M1).
- GPU backends and `local-mlx` (REQ-009-25, M1).
- Conversion of safetensors adapters to MLX or GGUF (M2).
- LoRA training of generative models (M1).
- Distributed or multi-GPU training.

## 6 Open questions

- **Q-009-1** The core worker (SPEC-008, per ADR-015) calls the backend. `local-cpu` still starts its own training subprocess, because the protocol requires `submit` to return at once and conformance tests call the backend directly. The cost is one extra process. If ADR-015 is changed, only `worker.py` and the `status` and `cancel` methods of `local-cpu` change. Owner: coordinator. Due: before S-M0-09 starts.
- **Q-009-2** The registry and hardware profile (SPEC-010) were split into their own slice, S-M0-12, to keep S-M0-09 at size M. S-M0-09 does not import them. Owner: coordinator. Due: before S-M0-09 starts.
- **Q-009-3** Is `1e-6` the right tolerance for the unit-norm test (float32 weights are not used in the featurizer, so float64 is fine)? Owner: S-M0-09 builder. Due: at build.
