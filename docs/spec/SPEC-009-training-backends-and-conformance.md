# SPEC-009 Training backends and conformance

- ID: SPEC-009
- Status: built (M0 parts; later requirements stay tagged by milestone)
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-06](../01-outcomes.md#out-06), [OUT-08](../01-outcomes.md#out-08)
- Milestone: M0 (in-process training and baselines; M1 items are marked)
- Built by: S-M0-09

A backend runs one training job. This spec fixes the interface, the neutral
`JobSpec`, the artifact format and the one M0 backend, `local-cpu`. In M0 the
backend runs **in process**: `submit` trains and returns a handle that is already
terminal ([ADR-015](../adr/ADR-015-job-runner-model.md) as amended: the detached
worker comes in M1 with the first long job). The Backend method signatures are the
same as for a detached backend, so the interface survives. The conformance suite
and the fake backend wait for the second backend (M1).

`local-cpu` provides four rungs of the Classify ladder (SPEC-004): the majority-class
baseline, the keyword-rules baseline, a train-only recurring-payee lookup and TF-IDF with logistic regression
(the candidate). Every report compares the candidate with the other three (SPEC-007).

Decisions behind this spec: [ADR-007](../adr/ADR-007-backends-entry-points-jobspec.md),
[ADR-015](../adr/ADR-015-job-runner-model.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md) (baselines, confidence).

## 1 Contract

Code: `src/subledger/backends/` (`base.py`, `registry.py`,
`local_cpu/{__init__,featurizer,train,baselines,predictor}.py`). M1 adds `conformance.py`,
`local_cpu/worker.py` and `src/subledger/testing/fake_backend.py`.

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
    supports_vendor_cap: bool = False        # a paid backend MUST set this and pass the cap to the vendor (REQ-009-29)
    ready: bool                              # the backend can accept a job now (extras installed, service reachable)
    not_ready_reason: str | None             # a hint such as 'pip install "subledger[train]"'; required when ready is false

class JobSpec(BaseModel):                    # frozen, extra="forbid"
    schema_version: Literal[1]
    run_id: str
    task: str; task_version: int; task_spec_hash: str
    privacy_class: PrivacyClass              # SPEC-002
    backend: str                             # entry-point name
    base_model: str                          # registry id (SPEC-010); M0 rule rungs (majority, keyword_rules, payee_lookup) use the method name (R-10)
    method: str                              # one of Capabilities.methods
    params: dict[str, int | str | bool]      # no floats; fractional hyperparameters use integer milli-units
    dataset_hash: str                        # MaterializedSets.dataset_hash (SPEC-006)
    train_path: str; dev_path: str           # relative to the project root: IDs never hold an absolute path (D11)
    train_sha256: str; dev_sha256: str
    output_dir: str                          # relative to the project root
    seed: int
    budget_cap_micro_usd: int                # >= 0

class CostEstimate(BaseModel):  quote_micro_usd: int; confidence: Literal["exact", "vendor_quote", "heuristic"]; basis: str
class JobHandle(BaseModel):     backend: str; handle_id: str     # in M0 the job is terminal when submit returns
class JobStatus(BaseModel):
    state: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    progress: tuple[int, int | None] | None; cost_micro_usd: int | None; message: str | None
class LogChunk(BaseModel):      lines: list[str]; next_offset: int
class ArtifactFile(BaseModel):  path: str; sha256: str; bytes: int
class ArtifactManifest(BaseModel):
    format_version: Literal[1]
    files: list[ArtifactFile]                # every file except manifest.json itself
    base_model: str; method: str
    adapter_format: Literal["safetensors", "json"]   # json for the two baselines
    predictor: str                           # entry-point name in group "subledger.predictors"
    label_field: str; labels: list[str]
    trained_on: dict[str, int | str]         # {"dataset_hash": ..., "n_train": N, "n_dev": M, "dev_correct": K}
    library_versions: dict[str, str] = {}    # M1 (REQ-007-46), written at training time by every real backend
    gpu_name: str | None = None; driver_version: str | None = None
    seeds: dict[str, int] = {}               # every seed the training used, by name; empty only for the fake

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
def wait_for_job(backend: BackendProtocol, handle: JobHandle, *, timeout_s: float, poll_s: float = 0.5) -> JobStatus
    # interim blocking wait in backends/base.py for `run start`, until the S-M1-02 job runner replaces it.
    # Unlike `job wait` (SPEC-002, where the job keeps running), its caller owns the job, so on timeout it
    # tries cancel and then raises E_JOB_TIMEOUT; an error raised by that cancel never replaces the first error
```

`cancel` on the backend means "stop the work". The core `cancelling` state
(SPEC-008) is set by the job service, not by the backend.

### 1.2 Registry (`backends/registry.py`)

```python
def register_backend(name: str, factory: Callable[[Path], BackendProtocol]) -> None   # plain dict; tests register test backends here
def list_backends() -> list[str]
def load_backend(name: str, *, project_root: Path) -> BackendProtocol    # E_BACKEND_UNAVAILABLE if unknown
def load_predictor(artifact_dir: Path) -> Predictor                      # verify_manifest, then the predictor named in the manifest
```

M0 has no entry points: `local-cpu` is registered in code. The `subledger.backends` and
`subledger.predictors` entry-point groups arrive with the second backend (REQ-009-03, M1).
An entry point in `subledger.backends` names a factory `(project_root: Path) -> BackendProtocol`, never a
backend class whose constructor takes other arguments. The fake backend's factory is
`subledger.testing.fake_backend:make_fake_backend`, which returns `FakeBackend()` with its defaults.
The planner never selects `fake`.

### 1.3 Artifact format

Backends return artifacts as safetensors plus a manifest. For `local-cpu`:

```
<dest>/manifest.json          ArtifactManifest
<dest>/weights.safetensors    (tfidf_logreg) tensors "coef" (float32, [n_classes, n_features]), "intercept" (float32, [n_classes]) and "idf" (float32, [n_features])
<dest>/featurizer.json        (tfidf_logreg) {"n_features_log2": int, "ngram_max": int, "text_fields": [str], "classes": [str]}   # classes: the fitted class order
<dest>/majority.json          (majority) {"label": str, "share_num": int, "share_den": int}
<dest>/rules.json             (keyword_rules) {"rules": [{"token": str, "label": str, "num": int, "den": int}], "fallback": str}
<dest>/payee.json             (payee_lookup) {"entries": {payee_key: {"label": str, "num": int, "den": int}}, "fallback": str, "fallback_share_num": int, "fallback_share_den": int}
<dest>/decision.json          (every rung) {"threshold": float | null, "max_accepted_error": "0.1", "n_dev": int, "dev_accepted": int, "dev_errors": int}   # listed in manifest `files`, so verify_manifest protects it
<dest>/members.json           (lookup_first, M1) {"lookup": {"rung", "manifest_sha256"}, "model": {"rung", "manifest_sha256"}}; both are sibling directories
<dest>/dev_predictions.parquet  columns: row_id (str), predicted_json (str), confidence (double, 0 to 1); dev rows only
```

A run holds one directory per rung: `runs/<run_id>/artifacts/{majority,keyword_rules,payee_lookup,tfidf_logreg}/`.

No pickle, joblib or `.npy` with pickled objects are allowed anywhere in an artifact directory.

### 1.4 `local-cpu` backend

Methods `majority`, `keyword_rules`, `payee_lookup` and `tfidf_logreg`. Common `params` keys (`text_fields`, `label_field`, `labels_json`, `payee_field`, `max_accepted_error`); the rest are for `tfidf_logreg`. Required keys:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `text_fields` | str | none | comma-separated input property names |
| `label_field` | str | none | output property holding the label |
| `labels_json` | str | none | canonical JSON list of label strings |
| `payee_field` | str | none | input property the lookup keys on (`shape_config.payee_field`) |
| `max_accepted_error` | str | none | decimal string, e.g. `"0.1"`, from `gate.max_accepted_error`; used only by `select_threshold` |
| `n_features_log2` | int | 16 | feature-hash size, `2**n` columns |
| `ngram_max` | int | 2 | word n-grams from 1 to `ngram_max` |
| `c_milli` | int | 1000 | logistic regression regularisation `alpha = 1000 / c_milli` (the inverse of `C = c_milli / 1000`) |
| `max_iter` | int | 200 | solver iterations |

Featurizer (`featurizer.py`, no sklearn): lowercase the text (fields joined with a
space), take tokens matching `[a-z0-9]+`, build n-grams joined by one space, map each
n-gram to `int.from_bytes(hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest(), "big") % 2**n_features_log2`,
count occurrences (raw counts, no log scaling), then L2-normalise the vector. This is the hashed count vector.
Vectors (`n_features_log2 = 16`): `"coffee" -> 38947`, `"coffee shop" -> 56178`, `"uber" -> 24835`.

The candidate is TF-IDF, so training also fits inverse document frequency (R-03 F-03-17, planning brief D16, simpler option):
fit a smooth IDF on the **train split only**, over the hashed features, with `n_docs` the train row count and `df` the number of
train rows in which the feature is non-zero: `idf = ln((1 + n_docs) / (1 + df)) + 1`. The model input is the normalised hashed
count vector multiplied element-wise by `idf` and then L2-normalised again. Training and the predictor apply this one function.
`idf` is stored as the float32 tensor `"idf"` of shape `[n_features]`. Dev and holdout rows never enter `df`. An empty text gives
the zero vector at every stage, so its prediction comes from the intercept alone.

Training (`train.py`, imports `sklearn` lazily): `LogisticRegression(solver="lbfgs", alpha=1000/c_milli, max_iter=max_iter, random_state=seed)`
on the IDF-weighted train vectors. The classes are those present in the train file, sorted, in the order sklearn fits them, and
`featurizer.json` `classes` records that order. A configured label that is absent from training is never predicted: the predictor
scores only the fitted classes, and `manifest.labels` still lists every configured label. For two fitted classes sklearn fits one
weight vector `w` and one bias `b`; export `coef = [0-row, w]` and `intercept = [0, b]` (a zero row, then `w`), so the predictor's softmax
over two rows equals `sigmoid(z)` for `z = w.x + b` and is not `sigmoid(2z)`. For more than two classes export sklearn's
`coef_` and `intercept_` unchanged. Inference is `argmax` of `coef @ x + intercept` over the fitted classes. Set
`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1` and `MKL_NUM_THREADS=1` before the fit. Write the artifacts and `dev_predictions.parquet`.
`dev_correct` is an integer count. `confidence` is the largest class probability of the softmax over `coef @ x + intercept`.

Baselines (`baselines.py`, no sklearn, integer counting):

- `majority`: the label with the most train rows (ties: the first in `labels` order). `confidence` = its share of train rows.
- `keyword_rules`: tokenise as the featurizer does. Keep tokens that occur in at least 3 train rows. For each token take `label* = argmax count(token, label)` (ties: `labels` order) and the ratio `count(token, label*) / count(token)`. Per label, keep the 3 tokens with the highest ratio (ties: larger `count`, then token ascending). Order all rules by ratio descending, then count descending, then token ascending. Predict the label of the first rule whose token is in the row; with no match predict the majority label. `confidence` = the matched rule's ratio, or the majority share for the fallback. Rules are built by counting; user-written rules are M1.

- `payee_lookup` (R-03 F-03-05, D16): the recurring-payee rule a bookkeeper already uses. Key each train row by `payee_key(row[payee_field])` (SPEC-004 section 1.4); rows with an empty key are skipped. For each key take the modal label (ties: `labels` order) and its count `num` over the key's total `den`. Predict the modal label of the row's key; an unseen or empty key predicts the majority label with `confidence` `0.0`, so an unseen payee is always below any threshold above zero and goes to review. `confidence` for a seen key = `num/den`. The lookup uses only columns available at prediction time (the input) and never reads the label of the row it predicts. The mapping rule of REQ-006-02 stops a target column being mapped as an input.

**Decision threshold** (`backends/threshold.py`, no sklearn). `select_threshold(dev, max_accepted_error)` takes the dev rows as `(confidence, correct)` pairs and returns `float | None`: sort the distinct confidences ascending; for each `c`, accepted = rows with `confidence >= c`; return the first (lowest) `c` for which `accepted > 0` and `errors/accepted <= max_accepted_error` (compared as `Fraction`); return `None` when there is no such `c` or no dev row. `decide(confidence, threshold)` returns `threshold is not None and confidence >= threshold`. Both are written to `decision.json` at `fetch_artifacts` and are the only decision code that `predict run` and `eval run` use.

**Error bound on dev (M3).** `Decision` gains three optional fields, `None` in a file written before M3: `error_upper` (float), `error_confidence`
(`"0.90"`) and `error_status` (`"estimated"`). `error_upper` is the exact binomial (Clopper-Pearson) one-sided 90% upper bound on the error
among filed rows: the `p` for which `P(Bin(dev_accepted, p) <= dev_errors) = 0.10`. It is 1.0 when every filed row is wrong, and `None` when
no row is filed. The bound does not change the threshold. It is an estimate, not a guarantee, for two reasons: the same dev rows chose the
threshold, and rows of one payee are related (`2110.01052`, `2606.15153`, `1705.08500`).

| Filed | Errors | `error_upper` |
|---|---|---|
| 70 | 0 | 0.032359 |
| 10 | 0 | 0.205672 |
| 300 | 5 | 0.030696 |
| 300 | 6 | 0.034842 |
| 1,000 | 25 | 0.032585 |

Dev metrics for each rung are computed by `scoring.metrics` (SPEC-007) from `dev_predictions.parquet` and never read the holdout. The run operation in `subledger.api` (S-M0-10) calls `scoring.metrics`; `subledger.backends` writes `dev_predictions.parquet` and never imports `subledger.scoring` (SPEC-001 section 1.2 layers).

In M0 `LocalCpuBackend.submit` trained in the calling process. From M1 it starts the detached worker
(ADR-015), passes the `JobSpec` on the worker's stdin, and returns while the job runs. It returns `JobHandle(handle_id="lc_" + job_spec_id(spec)[3:])`; `status` then reports `succeeded` or
`failed` with the exception class as `message`; `cancel` is a no-op on a terminal job. `estimate` returns
`quote_micro_usd = 0`, `exact`, basis `"local cpu, no vendor cost"`. When `sklearn` is missing,
`submit` for `tfidf_logreg` raises `E_BACKEND_UNAVAILABLE` with the hint `pip install "subledger[train]"`.

`LocalCpuBackend.__init__(self, project_root: Path)`; all paths in a `JobSpec` resolve against it.

### 1.5 Conformance suite (`backends/conformance.py`, M1)

Trigger: the second backend. Built then; not part of M0.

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
| C-14 | a backend with `requires_network` true is refused for a `local_only` task unless it is on the core allowlist |

Suite rules:

- An unknown or unregistered backend name (not in `list_backends()`) fails the suite. A case is
  skipped only when the backend reports `ready = False` or its extra is not installed.
- `conformance.py` exports the case list (`CONFORMANCE_CASES`), so each backend's test module runs
  every case as its own test; one case skipping never hides the others.
- `params` overrides may add, replace or remove keys of the default job spec.
- C-09 relies on this rule: `submit` compares the quote from its own `self.estimate(job)` with
  `budget_cap_micro_usd`, so the suite may patch `estimate` to produce an over-cap quote.
- Cases that start worker processes share one `xdist_group`, so host load cannot time them out.

Fake backend (M1; `subledger.testing.fake_backend.FakeBackend`): in-process; constructor
arguments `data_leaves_machine: bool = False`, `quote_micro_usd: int = 0`, `cost_steps: list[int]`
(cost reported at each `status` call), `fail_at: int | None`, `transient_error_on_submit: bool = False`,
`finish_after_polls: int = 3`. It passes C-01 to C-13. It writes a valid artifact set (a stub
`weights.safetensors`, a `dev_predictions.parquet` with no rows, and a manifest) so artifact handling can be tested without training.

M1 items: HTTP fixture harness (`recorded_http` pytest fixture, fixtures under `tests/fixtures/http/`,
replay only, no network); first paid backends; `local-mlx`.

### 1.6 The `pair_reranker` method (M3)

A reranker reads two texts and returns the probability that they belong together. The method is on `local-cuda`, for a
registry entry of kind `reranker` from the Qwen3-Reranker family. It uses the job contract of section 1.1 unchanged:

- A row's input is `{"query": str, "document": str}` and its label is `{"match": "yes"}` or `{"match": "no"}`.
- `text_fields` is `query,document`, `label_field` is `match` and `labels_json` is `["yes", "no"]`. Any other value is `E_VALIDATION`.
- The new param `instruction` is a fixed sentence that says what "match" means. It comes from the pipeline author, never from a row.
- The predictor returns `label` and `confidence`. The score of a pair is `confidence` for `yes` and `1 - confidence` for `no`.
  `pair_score(output)` in `subledger.backends.pairs` is the only code that makes this conversion.

The prompt is the one on the model page, token for token. The query and the document are data: a special token written in
them stays plain text, and each is cut to `max_length` tokens on its own. The fixed parts are never cut. The score is the softmax of the
`yes` and `no` logits at the last position. Training is LoRA with binary cross-entropy on the `yes` logit minus the `no`
logit. Training runs in bfloat16 and scoring in float32, because the page's own method changes by more than the tolerance
between batch shapes in bfloat16. A model that needs 4-bit has no parity guarantee. A job has no `payee_field`. Loading, adapters, VRAM limits, lineage and offline rules are those of the `lora` method (REQ-009-34 to REQ-009-36).

## 2 Requirements

- **REQ-009-01** `[M0 · S-M0-09]` `BackendProtocol` MUST be a runtime-checkable Protocol with exactly the seven methods and signatures in section 1.1, and `LocalCpuBackend` MUST satisfy `isinstance`; `Capabilities` MUST require `data_leaves_machine` with no default, and `load_backend` MUST raise `E_BACKEND_UNAVAILABLE` for an unknown name with the known names in the hint.
- **REQ-009-02** `[withdrawn]` Withdrawn, merged into REQ-009-01. The ID stays so links and tests keep resolving.
- **REQ-009-03** `[M1 · S-M1-01]` `load_backend` MUST load `local-cpu` through the `subledger.backends` entry-point group and MUST raise `E_BACKEND_UNAVAILABLE` for an unknown name, with the known names in the hint. Trigger: the second backend (entry points).
- **REQ-009-04** `[M1 · S-M1-11]` `JobSpec` MUST reject extra fields, a float anywhere in `params`, a float or negative `budget_cap_micro_usd`, and a missing `privacy_class`. Trigger: the first detached or paid backend (JobSpec).
- **REQ-009-05** `[M1 · S-M1-11]` `job_spec_id` MUST be unchanged by `params` key order and MUST change when any field changes. Trigger: the first detached or paid backend (JobSpec).
- **REQ-009-06** `[withdrawn]` Withdrawn, merged into REQ-009-15. The ID stays so links and tests keep resolving.
- **REQ-009-07** `[M0 · S-M0-09]` `LocalCpuBackend.capabilities()` MUST report `data_leaves_machine = False`, `requires_network = False`, `methods = ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"]`, `hardware = ["cpu"]` and `max_params` at or below 9,000,000,000, and `submit` for `tfidf_logreg` without `sklearn` MUST raise `E_BACKEND_UNAVAILABLE` with the install hint.
- **REQ-009-08** `[M1 · S-M1-11]` When `sklearn` is not installed, `LocalCpuBackend.capabilities()` MUST report `ready = False` with a `not_ready_reason` naming `subledger[train]`, `submit` MUST raise `E_BACKEND_UNAVAILABLE`, and `sklearn` MUST NOT be imported by `capabilities`, `estimate`, `status`, `logs`, `cancel` or `fetch_artifacts`. Trigger: the first backend that needs more than CPU (readiness reporting).
- **REQ-009-09** `[M1 · S-M1-11]` `LocalCpuBackend.estimate` MUST return `quote_micro_usd = 0` with confidence `exact` and MUST NOT create a file. Trigger: the first detached or paid backend (JobSpec).
- **REQ-009-10** `[M0 · S-M0-09]` Each of the four methods MUST end `succeeded` on a small labelled fixture, `fetch_artifacts` MUST produce exactly the files listed in section 1.3 for that method plus `decision.json` and `manifest.json`, and `dev_predictions.parquet` MUST hold one row per dev row with a `confidence` in [0, 1]. The TF-IDF fit is the first test marked `slow` (SPEC-001 section 1.4).
- **REQ-009-11** `[M1 · S-M1-11]` The `local-cpu` worker MUST verify `train_sha256` and `dev_sha256` against the files before training and MUST end `failed` with message `dataset_hash_mismatch` and no artifacts when either differs. Trigger: the first detached or paid backend (JobSpec).
- **REQ-009-12** `[M0 · S-M0-09]` Two jobs with identical `JobSpec` values and identical data MUST give identical `dev_predictions.parquet` content (row by row, confidence equal to 12 decimal places) and an identical `manifest.json` hash, on the same machine and library versions.
- **REQ-009-13** `[M0 · S-M0-09]` An artifact directory MUST contain no pickle: no `.pkl`, `.pickle`, `.joblib` or `.npy` file, and `featurizer.json` MUST parse as plain JSON.
- **REQ-009-14** `[M0 · S-M0-09]` The featurizer MUST return the token-to-index vectors in section 1.4, MUST NOT use Python's `hash()`, and MUST give an L2-normalised vector (norm 1 within 1e-9) for a non-empty text and the zero vector for an empty one (the hashed count vector, before IDF).
- **REQ-009-15** `[M0 · S-M0-09]` `load_predictor` MUST run `verify_manifest` first (a changed file raises `E_VALIDATION` with message `artifact_hash_mismatch`), and the predictor MUST load and predict with `sklearn` made unimportable; its labels and confidences for the dev inputs MUST equal those in `dev_predictions.parquet`, and each output MUST hold `label` (a member of `labels`) and `confidence` in [0, 1]. For `tfidf_logreg` the predictor MUST also: apply the stored `idf` after the normalised hashed counts and normalise again, with `idf` fitted on the train split only; give the same probabilities as the fitted sklearn model before and after reload (within the tolerance fixed in Q-009-3), including for two classes (`coef = [0-row, w]`, `intercept = [0, b]`, so the softmax equals `sigmoid(z)`); never return a configured label that is absent from the train file (`featurizer.json` `classes` records the fitted order); and give the intercept-only prediction for an empty text.
- **REQ-009-16** `[withdrawn]` Withdrawn, merged into REQ-009-15. The ID stays so links and tests keep resolving.
- **REQ-009-17** `[M1 · S-M1-11]` `LocalCpuBackend.cancel` MUST end the worker process group, leave the job `cancelled`, and be safe to call twice. Trigger: the first detached worker (cancel and worker death).
- **REQ-009-18** `[M1 · S-M1-11]` When the worker process dies without writing a terminal state, `status` MUST report `failed` with message `worker_died`. Trigger: the first detached worker (cancel and worker death).
- **REQ-009-19** `[M0 · S-M0-09]` A `local-cpu` job MUST succeed with `socket.socket` replaced by a function that raises.
- **REQ-009-20** `[M1 · S-M1-11]` `LocalCpuBackend.submit` MUST raise `E_VALIDATION` for an `output_dir` that resolves outside `allowed_root` and MUST write nothing in that case. Trigger: the first detached or paid backend (JobSpec).
- **REQ-009-21** `[M1 · S-M1-11]` `BackendConformance` MUST define tests C-01 to C-13 as in section 1.5, and both `FakeBackend` and `LocalCpuBackend` MUST pass all of them. Trigger: the second backend (conformance suite and fake backend).
- **REQ-009-22** `[M1 · S-M1-11]` `FakeBackend` MUST support configurable `data_leaves_machine`, integer quote and cost steps, failure injection and a transient submit error, and MUST behave identically on repeat runs. Trigger: the second backend (conformance suite and fake backend).
- **REQ-009-23** `[M1 · S-M1-01]` Importing `subledger.backends` and `subledger.backends.registry` MUST NOT import `sklearn`, `scipy` or `pyarrow`. Trigger: the second backend (import isolation of the registry).
- **REQ-009-24** `[M1]` The `recorded_http` fixture MUST replay recorded vendor responses and MUST fail any test that attempts a live network call.
- **REQ-009-25** `[M1 · S-M1-08]` The `local-mlx` backend MUST pass the conformance suite and MUST declare `data_leaves_machine = False`.
- **REQ-009-26** `[M0 · S-M0-09]` The `majority` method MUST predict the label with the most train rows (ties: `labels` order) for every input, with `confidence` equal to its share of train rows, and MUST write `majority.json`.
- **REQ-009-27** `[M0 · S-M0-09]` The `keyword_rules` method MUST build its rules by the counting procedure in section 1.4 and MUST give the same rules for the same train file in any row order, and a row matching no rule MUST get the majority label.
- **REQ-009-28** `[M0 · S-M0-09]` Every predictor MUST return `confidence` as a float in [0, 1] for every input, and a prediction that is not a member of `labels` MUST NOT be returned.
- **REQ-009-29** `[M1]` A paid backend MUST declare `supports_vendor_cap` and pass the job's cap to the vendor, or `submit_job` MUST refuse it. Trigger: the first paid backend. The poll overshoot of an uncapped vendor is accepted for M0 (RISK-03).
- **REQ-009-30** `[M0 · S-M0-09]` The `payee_lookup` method MUST build its entries by the counting procedure in section 1.4 from the train file only, MUST give the same `payee.json` for the same train file in any row order, MUST predict `confidence` `num/den` for a seen key and `0.0` with the majority label for an unseen or empty key, and a test MUST show it never reads the predicted row's label.
- **REQ-009-31** `[M0 · S-M0-09]` `select_threshold` MUST return the lowest distinct dev confidence whose accepted rows meet `max_accepted_error` and `None` for an empty dev set or no qualifying confidence, `decide` MUST accept a row only when `confidence >= threshold` and never when the threshold is `None`, every rung's `decision.json` MUST be listed in its manifest, and tests MUST cover all-equal confidences, shifted confidences and ties.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-009-32** `[M1 · S-M1-07]` The `local-cuda` backend MUST pass the conformance suite on Linux and Windows, MUST declare `data_leaves_machine = False`, MUST refuse nothing a `local_only` task needs, and MUST be `ready = False` with a reason when CUDA or the extra is absent.
- **REQ-009-33** `[M1 · S-M1-07]` The `embedding_head` method MUST train a classifier on frozen `qwen3-embedding-0.6b` embeddings, write safetensors only, and give dev predictions and a `decision.json` as REQ-009-31 requires.
- **REQ-009-53** `[M3 · S-M3-30]` The frozen encoder benchmark of SPEC-016 section 1.15 MUST size the CUDA job at its explicit encoder precision and load the encoder at that precision for both fitting and prediction, keeping float32 output vectors and recording the dtype in `model.json`.
- **REQ-009-34** `[M1 · S-M1-07]` The `lora` method on `local-cuda` MUST train adapters for qwen3.5-0.8b and qwen3.5-2b, and for qwen3.5-4b as 4-bit QLoRA, within 12 GB of video memory, predicting only configured labels. A job's memory cap MUST be the lesser of 12 GB and the device's free memory less a margin; a job that cannot fit MUST end `failed` with reason `insufficient_vram` before it loads weights, and a job for a device another job holds MUST wait as `queued`. On a GPU without native bf16, `local-cuda` MUST leave `lora` out of its capability `methods` and MUST refuse a `lora` job with `E_BACKEND_UNAVAILABLE`.
- **REQ-009-35** `[M1 · S-M1-07]` Training and prediction MUST load weights only from the fetched, hash-checked local copy (REQ-010-14), MUST run with hub access offline, MUST succeed with sockets blocked, and MUST raise `E_BACKEND_UNAVAILABLE` naming `subledger model fetch` when weights are missing.
- **REQ-009-36** `[M1 · S-M1-07]` Each GPU job MUST record library versions, GPU name, driver version and every seed in its artifact manifest (REQ-007-46), from which `eval run` copies them into lineage, and a repeat with the same spec, data and machine MUST give a primary dev metric within the recipe's tolerance.
- **REQ-009-37** `[M1 · S-M1-08]` The `local-mlx` backend MUST train LoRA adapters for qwen3.5-0.8b and qwen3.5-2b with `mlx-lm`, MUST record lineage as REQ-009-36 requires, and MUST load weights as REQ-009-35 requires. An out-of-memory error from Metal or MPS MUST end the job `failed` with reason `insufficient_vram` and remove its partial files; its readiness check MUST NOT import `torch` or `mlx` in the calling process. The worker MUST cap the MLX buffer cache (`mx.set_cache_limit`, default 1 GiB) before it loads weights and MUST record the cap in the artifact manifest, so freed Metal buffers do not grow the process footprint past the job's memory budget.
- **REQ-009-38** `[M1 · S-M1-08]` On macOS the `embedding_head` method MUST run with `torch` on MPS, and `mlx_embeddings` MUST NOT be imported or locked.
- **REQ-009-39** `[M1 · S-M1-11]` The `local-cpu` backend MUST record `library_versions` (at least `python`, `scikit-learn`, `numpy`) and every seed it uses in its artifact manifest (REQ-007-46), so `eval run` can copy them into lineage. Trigger: the first real backend whose artifacts reach a scored report.
- **REQ-009-40** `[M1 · S-M1-11]` `run start --lookup-first` MUST join the run's `payee_lookup` and the model of the chosen rung into one artifact `artifacts/lookup_first` without training: where the lookup's own threshold accepts, its label with confidence 1.0, else the model's label and confidence, with one threshold that `select_threshold` picks on dev for the pair. `members.json` MUST record each member's rung and the SHA-256 of its manifest, and loading MUST refuse with `artifact_hash_mismatch` when either changed. The joined artifact is the serving rung, so `eval run`, the receipt and `predict run` bind it. A baseline rung as the model MUST be refused before a run exists. Trigger: the first measured run where the lookup and a model are right on different rows.
- **REQ-009-50** `[M3 · S-M3-16]` `decision.json` MUST hold the error bound of section 1.4, equal to the table there within 1e-6, and `select_threshold` MUST return the same threshold as before.
- **REQ-009-51** `[M3 · S-M3-16]` A `decision.json` without the new fields MUST load, and its artifact MUST pass `verify_manifest` and predict as before.
- **REQ-009-52** `[M3 · S-M3-16]` `run start` and `pipeline run` MUST return the bound of each rung with the word `estimated`, and no output MUST call it a guarantee.

- **REQ-009-41** `[M3 · S-M3-08]` `pair_reranker` MUST train an adapter that fits a tiny synthetic pair set, MUST write safetensors only, and MUST give the same scores after the artifact is loaded again.
- **REQ-009-42** `[M3 · S-M3-08]` Text in a query or document MUST NOT change the fixed part of the prompt, whatever it contains or however long it is.
- **REQ-009-43** `[M3 · S-M3-08]` `pair_reranker` MUST refuse with `E_VALIDATION` a base model that is not a reranker, and params other than those of section 1.6.
- **REQ-009-44** `[M3 · S-M3-08]` The stock model's score MUST equal the score of the model page's own method on fixed pairs, within an absolute difference of 0.001 in float32 on the same device.

## 3 Acceptance

- **AC-009-01** `[REQ-009-01]` `tests/backends/test_base.py::test_req_009_01_protocol_shape`
- **AC-009-03** `[REQ-009-03]` `tests/backends/test_registry.py::test_req_009_03_entry_point_discovery`
- **AC-009-04** `[REQ-009-04]` `tests/backends/test_base.py::test_req_009_04_jobspec_strictness`
- **AC-009-05** `[REQ-009-05]` `tests/backends/test_base.py::test_req_009_05_job_spec_id_stability`
- **AC-009-07** `[REQ-009-07]` `tests/backends/test_local_cpu.py::test_req_009_07_capabilities`
- **AC-009-08** `[REQ-009-08]` `tests/backends/test_local_cpu.py::test_req_009_08_missing_extra_and_lazy_import`
- **AC-009-09** `[REQ-009-09]` `tests/backends/test_local_cpu.py::test_req_009_09_estimate_is_free_and_pure`
- **AC-009-10** `[REQ-009-10]` `tests/backends/test_local_cpu.py::test_req_009_10_trains_and_produces_artifacts`
- **AC-009-11** `[REQ-009-11]` `tests/backends/test_local_cpu.py::test_req_009_11_dataset_hash_mismatch_fails`
- **AC-009-12** `[REQ-009-12]` `tests/backends/test_local_cpu.py::test_req_009_12_deterministic_training`
- **AC-009-13** `[REQ-009-13]` `tests/backends/test_local_cpu.py::test_req_009_13_no_pickle_in_artifacts`
- **AC-009-14** `[REQ-009-14]` `tests/backends/test_featurizer.py::test_req_009_14_vectors_and_normalisation`
- **AC-009-15** `[REQ-009-15]` `tests/backends/test_predictor.py::test_req_009_15_predictor_needs_no_sklearn`, `tests/backends/test_predictor.py::test_req_009_15_probabilities_match_after_reload`, `tests/backends/test_predictor.py::test_req_009_15_idf_train_only_and_missing_class` and `tests/backends/test_blend.py::test_req_009_15_a_joined_artifact_checks_its_siblings`
- **AC-009-17** `[REQ-009-17]` `tests/backends/test_local_cpu.py::test_req_009_17_cancel_ends_process_group`, `tests/backends/test_local_cpu.py::test_req_009_17_cancel_before_start_stops_the_job`, `tests/backends/test_base.py::test_req_009_17_wait_for_job_cancels_on_timeout`
- **AC-009-18** `[REQ-009-18]` `tests/backends/test_local_cpu.py::test_req_009_18_worker_death_reported`, `tests/backends/test_local_cpu.py::test_req_009_18_unreadable_job_spec_fails_the_job`
- **AC-009-19** `[REQ-009-19]` `tests/backends/test_local_cpu.py::test_req_009_19_works_offline`
- **AC-009-20** `[REQ-009-20]` `tests/backends/test_local_cpu.py::test_req_009_20_output_dir_confined`
- **AC-009-21** `[REQ-009-21]` `tests/backends/test_conformance.py::test_req_009_21_fake_and_local_cpu_pass_suite`, `tests/backends/test_conformance.py::test_req_009_21_unknown_backend_fails_the_suite`, `tests/backends/test_conformance.py::test_req_009_21_params_override_removes_keys`
- **AC-009-22** `[REQ-009-22]` `tests/backends/test_fake_backend.py::test_req_009_22_fake_backend_controls`
- **AC-009-23** `[REQ-009-23]` `tests/backends/test_registry.py::test_req_009_23_import_is_light`
- **AC-009-24** `[REQ-009-24]` `tests/backends/test_http_fixtures.py::test_req_009_24_replay_only`
- **AC-009-25** `[REQ-009-25]` `tests/backends/test_local_mlx.py::test_req_009_25_mlx_passes_conformance`
- **AC-009-26** `[REQ-009-26]` `tests/backends/test_baselines.py::test_req_009_26_majority_baseline`
- **AC-009-27** `[REQ-009-27]` `tests/backends/test_baselines.py::test_req_009_27_keyword_rules_counting_and_fallback`
- **AC-009-28** `[REQ-009-28]` `tests/backends/test_predictor.py::test_req_009_28_confidence_in_unit_interval_and_labels_in_set`
- **AC-009-29** `[REQ-009-29]` `tests/backends/test_capabilities.py::test_req_009_29_paid_backend_declares_vendor_cap`
- **AC-009-30** `[REQ-009-30]` `tests/backends/test_payee_lookup.py::test_req_009_30_payee_lookup_counting_and_unseen_review`
- **AC-009-31** `[REQ-009-31]` `tests/backends/test_threshold.py::test_req_009_31_select_threshold_and_decide`
- **AC-009-32** `[REQ-009-32]` `tests/backends/test_local_cuda.py::test_req_009_32_conformance_privacy_readiness`
- **AC-009-33** `[REQ-009-33]` `tests/backends/test_torch_common.py::test_req_009_33_embedding_head_artifacts`
- **AC-009-53** `[REQ-009-53]` `tests/backends/test_embedding_precision.py::test_req_009_53_loads_and_sizes_saved_half_precision`
- **AC-009-34** `[REQ-009-34]` `tests/backends/test_local_cuda.py::test_req_009_34_lora_smoke`, `tests/backends/test_torch_common.py::test_req_009_34_insufficient_vram`, `tests/backends/test_torch_common.py::test_req_009_34_jobs_queue_for_the_device`, `tests/backends/test_torch_common.py::test_req_009_34_lora_needs_bf16`
- **AC-009-35** `[REQ-009-35]` `tests/backends/test_torch_common.py::test_req_009_35_offline_weights`
- **AC-009-36** `[REQ-009-36]` `tests/backends/test_local_cuda.py::test_req_009_36_lineage_and_tolerance`
- **AC-009-37** `[REQ-009-37]` `tests/backends/test_local_mlx.py::test_req_009_37_lora_offline_lineage`, `tests/backends/test_local_mlx.py::test_req_009_37_metal_oom_is_insufficient_vram`, `tests/backends/test_local_mlx.py::test_req_009_37_cache_limit_set_before_load`
- **AC-009-38** `[REQ-009-38]` `tests/backends/test_local_mlx.py::test_req_009_38_mps_embeddings`
- **AC-009-39** `[REQ-009-39]` `tests/backends/test_local_cpu.py::test_req_009_39_manifest_records_versions_and_seeds`
- **AC-009-40** `[REQ-009-40]` `tests/cli/test_real_data_loop.py::test_req_009_40_lookup_first_artifact`
- **AC-009-50** `[REQ-009-50]` `tests/backends/test_error_bound.py::test_req_009_50_bound_matches_table`
- **AC-009-51** `[REQ-009-51]` `tests/backends/test_error_bound.py::test_req_009_51_old_decision_loads`
- **AC-009-52** `[REQ-009-52]` `tests/cli/test_error_bound_output.py::test_req_009_52_bound_is_labelled_estimated`

- **AC-009-41** `[REQ-009-41]` `tests/backends/test_reranker_gpu.py::test_req_009_41_overfits_and_reloads`
- **AC-009-42** `[REQ-009-42]` `tests/backends/test_reranker.py::test_req_009_42_text_stays_data`
- **AC-009-43** `[REQ-009-43]` `tests/backends/test_reranker.py::test_req_009_43_refusals`
- **AC-009-44** `[REQ-009-44]` `tests/backends/test_reranker_gpu.py::test_req_009_44_stock_score_parity`

## 4 Failure modes

- [RISK-04](../risks.md#risk-04) Data leaves the machine. Each backend must declare `data_leaves_machine` with no default (REQ-009-01). `run start` enforces privacy against that flag, and a `requires_network` backend counts as leaving the machine, before it creates a run (REQ-002-22, REQ-013-14). `local-cpu` is tested offline (REQ-009-19).
- [RISK-14](../risks.md#risk-14) Backend API drift and vendor lock-in. One neutral `JobSpec` and one protocol. A new backend is a package that passes conformance (REQ-009-21, M1), with no core change. Vendor payloads stay inside the backend package.
- [RISK-03](../risks.md#risk-03) Quote undercount. The protocol returns a quote only; the 30% buffer is applied by the core (SPEC-008). Backends must refuse a job whose quote is above the cap (C-09) and must never report cost above the cap (C-10).
- [RISK-08](../risks.md#risk-08) Hardware variance. `Capabilities.hardware` lets the planner filter. `local-cpu` pins single-thread math for repeatability (REQ-009-12). Exact byte equality is claimed only on the same machine and library versions; across platforms the guarantee is equal predictions, which a CI test may check separately.
- [RISK-11](../risks.md#risk-11) Model and licence churn. Backends take a registry id; the registry holds names and licences (SPEC-010).
- Unsafe deserialisation of a downloaded model. No pickle in artifacts (REQ-009-13). Weights are safetensors, everything else is JSON or Parquet.
- Worker killed or machine sleeps. M0 trains in process, so a killed process leaves no run record to repair. The detached case (REQ-009-18) is M1.
- Path escape through `output_dir`. Confinement to the project root is REQ-009-20 (M1, with the first detached backend); M0 paths are relative and built by the core.

## 5 Out of scope

- Paid backends, `together`, `tinker`, `runpod` (M1 and later), and the HTTP fixture harness (REQ-009-24, M1).
- GPU backends other than `local-cuda` and `local-mlx` (REQ-009-25, REQ-009-32).
- Conversion of safetensors adapters to MLX or GGUF (M2).
- LoRA training of generative models for shapes other than Classify.
- Distributed or multi-GPU training.

## 6 Open questions

- **Q-009-3** Is `1e-6` the right tolerance for the unit-norm test (float32 weights are not used in the featurizer, so float64 is fine) and for the probability parity test after reload (REQ-009-15, exported weights are float32)? Owner: S-M0-09 builder. Due: at build.
