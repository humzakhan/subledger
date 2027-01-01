# SPEC-010 Model registry and hardware profile

- ID: SPEC-010
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M1 (deferred from M0 by ADR-016)
- Built by: none until M1 (first downloaded model)

The registry says which models exist, how big they are, under what licence, and
which shapes they serve. The hardware profile says what this machine can run.
The planner (SPEC-011) joins the two. In M0 there is no registry: the 9B cap is checked when a task spec loads (SPEC-003 REQ-003-11) and the three M0 rungs are plain strings (SPEC-004). The registry and the hardware profile are built when the first downloaded model arrives (MLX LoRA, M1).

Decisions behind this spec: [ADR-010](../adr/ADR-010-9b-parameter-cap-qwen35.md),
[ADR-011](../adr/ADR-011-apache-2-no-agpl.md).

## 1 Contract

Code: `src/subledger/registry/` (`models.py`, `loader.py`, `models.yaml`) and
`src/subledger/hardware/` (`profile.py`, `detect.py`, `fit.py`).
`models.yaml` is package data (declared in `pyproject.toml` by S-M0-01 as
`tool.hatch.build` or equivalent include; see Q-010-2).

### 1.1 Registry types

```python
Quant = Literal["fp32", "fp16", "q8", "q4"]

class ModelKind(StrEnum):
    RULES = "rules"; CLASSICAL = "classical"; EMBEDDING = "embedding"; ENCODER = "encoder"
    RERANKER = "reranker"; GENERATIVE = "generative"; OCR = "ocr"

class ModelEntry(BaseModel):                 # frozen, extra="forbid"
    id: str                                  # ^[a-z0-9][a-z0-9.-]{1,62}$ ; unique
    family: str
    kind: ModelKind
    shapes: list[Shape]                      # shapes this model serves (SPEC-004)
    source: str                              # "builtin", "hf:<org>/<repo>", or "unverified"
    revision: str | None                     # commit hash for hf sources, "builtin" for builtin, None while unverified
    file_sha256: dict[str, str] = {}         # M1: file path at `revision` -> SHA-256; empty for builtin and unverified
    params_total: int | None                 # TOTAL parameters; for mixture-of-experts models the total, not the active count
    params_active: int | None                # informational only
    licence: str                             # SPDX id or "LicenseRef-<name>"; "unverified" only when verified is false
    licence_url: str | None
    memory_mb: dict[Quant, int]              # memory needed to run, by quantisation; may be empty for rules and classical kinds
    verified: bool                           # true only after name, size and licence were checked against the source
    verified_on: str | None                  # YYYY-MM-DD
    notes: str = ""

class Registry:
    entries: tuple[ModelEntry, ...]
    def get(self, model_id: str) -> ModelEntry                  # E_MODEL_UNKNOWN
    def resolve_for_job(self, model_id: str) -> ModelEntry      # E_MODEL_UNKNOWN or E_MODEL_UNVERIFIED
    def models_for(self, shape: Shape, *, verified_only: bool = True) -> list[ModelEntry]

def load_registry(path: Path | None = None) -> Registry         # path None: packaged models.yaml
def validate_entry(entry: ModelEntry) -> list[str]              # issue codes, [] when valid
def check_ladders(registry: Registry) -> list[str]              # every ladder model_ref in SPEC-004 exists in the registry
MAX_PARAMS_TOTAL = 9_000_000_000
```

Entry rules (`validate_entry` issue codes in brackets):

- `params_total`, when set, must be `<= MAX_PARAMS_TOTAL` [`too_large`].
- `verified: true` requires `params_total` (an int, or 0 for `kind` `rules` and `classical`), `revision`, `verified_on`, a `licence` other than `unverified`, and a non-empty `memory_mb` unless the kind is `rules` or `classical` [`incomplete_verified`].
- `verified: false` requires `licence: unverified` and `params_total: null` [`unverified_shape`]. A name is not trusted until it is verified.
- `source: "builtin"` requires `revision: "builtin"` [`builtin_revision`].
- `verified: true` with `source: "hf"` requires `revision` to be a 40-character lowercase hex commit and a non-empty `file_sha256` [`incomplete_verified`].

### 1.2 `models.yaml` content in M0

Verified (code in this repository, no download):

| id | kind | shapes | params_total | licence |
|---|---|---|---|---|
| `classical-tfidf-logreg` | classical | classify | 0 (weights are per task, not a pretrained model) | Apache-2.0 |
| `classical-rules` | rules | classify, match, detect | 0 | Apache-2.0 |

Unverified candidates (names from the planning brief; each has `verified: false`, `params_total: null`, `licence: unverified`, `revision: null`, `source: unverified`):
`glm-ocr-0.9b`, `paddleocr-vl`, `lightonocr-2-1b`, `qwen3-embedding-0.6b`, `modernbert-base`,
`gte-reranker-modernbert-base`, `qwen3-reranker-0.6b` (verified in M3, REQ-010-18),
`qwen3-reranker-4b` (verified in M3 for the explicit benchmark in SPEC-016 section 1.15),
`qwen3.5-0.8b`, `qwen3.5-2b`, `qwen3.5-4b`, `classical-lightgbm`.
The `shapes` of each follow the ladder table in SPEC-004 section 1.2.

A candidate becomes verified in a pull request that fills every field from the
model's own page, and that review is the only place the size and licence are
accepted. No parameter count or memory number is entered from memory.

### 1.3 Hardware profile

```python
class HardwareProfile(BaseModel):            # frozen, extra="forbid"
    os: Literal["darwin", "linux", "windows"]
    arch: str                                # platform.machine()
    accelerator: Literal["mlx", "cuda", "cpu"]   # what the machine could use
    accelerator_ready: bool                  # the software for it is installed (mlx importable / nvidia-smi answers)
    cpu_cores: int
    ram_mb: int                              # 0 when unknown
    ram_known: bool
    vram_mb: int | None                      # first NVIDIA GPU, when accelerator == "cuda"
    detected_at: str                         # UtcTimestamp

def detect_hardware(*, env: Mapping[str, str] = os.environ, run: Callable[..., CompletedProcess[str]] = subprocess.run) -> HardwareProfile
```

Detection rules (no import of `torch` or `mlx`; `importlib.util.find_spec` only):

- `os` from `platform.system()` lowercased. `arch` from `platform.machine()`.
- Darwin with `arm64`: `accelerator = "mlx"`, `accelerator_ready = find_spec("mlx") is not None`. RAM from `sysctl -n hw.memsize` (bytes) divided by `1024 * 1024`.
- Linux: RAM from `MemTotal` in `/proc/meminfo` (kB) divided by 1024. If `nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits` exits 0: `accelerator = "cuda"`, `accelerator_ready = True`, `vram_mb` = the first line as int.
- Otherwise `accelerator = "cpu"`, `accelerator_ready = True`.
- Windows (M1, ADR-021): the GPU and its memory from `nvidia-smi`; total RAM from the Win32 `GlobalMemoryStatusEx` call. Without `nvidia-smi`, `accelerator = "cpu"`.
- A failing subprocess never raises; it leaves the value unknown and falls back to CPU.
- `env["SUBLEDGER_HARDWARE"]`, when set, is a JSON object with the fields above except `detected_at`. It replaces detection. Invalid JSON or fields fail with `E_VALIDATION`.

```python
class FitResult(BaseModel):  fits: bool; needed_mb: int; available_mb: int; headroom_pct: int
def fits(entry: ModelEntry, quant: Quant, profile: HardwareProfile, *, headroom_pct: int = 20) -> FitResult
    # needed = ceil(memory_mb[quant] * (100 + headroom_pct) / 100) in integers
    # available = vram_mb if profile.accelerator == "cuda" and vram_mb else ram_mb
    # raises E_VALIDATION if quant is not in entry.memory_mb
```

## 2 Requirements

- **REQ-010-01** `[M1 · S-M1-03]` `load_registry()` MUST load the packaged `models.yaml` into `ModelEntry` objects, reject unknown keys and duplicate `id`s, and the file MUST be present in an installed wheel. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-02** `[M1 · S-M1-03]` `validate_entry` MUST return `incomplete_verified` for a verified entry that lacks `params_total`, `revision`, `verified_on`, a real `licence`, or (for kinds other than `rules` and `classical`) `memory_mb`, or, for `source: hf`, that lacks a 40-character hex `revision` or a non-empty `file_sha256`. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-03** `[M1 · S-M1-03]` `load_registry` MUST fail with `E_MODEL_TOO_LARGE` for any entry whose `params_total` is above 9,000,000,000, and a test entry with 26,000,000,000 total and 3,000,000,000 active parameters MUST be refused. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-04** `[M1 · S-M1-03]` `validate_entry` MUST return `unverified_shape` for an unverified entry that has a `params_total` or a licence other than `unverified`. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-05** `[M1 · S-M1-03]` `Registry.resolve_for_job` MUST raise `E_MODEL_UNVERIFIED` for an unverified entry and `E_MODEL_UNKNOWN` for an unknown id, each with a hint that says what to do. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-06** `[M1 · S-M1-03]` `Registry.models_for(shape)` MUST return only verified entries that list the shape, and with `verified_only=False` MUST also return unverified candidates. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-07** `[M1 · S-M1-03]` `check_ladders` MUST return an empty list, meaning every non-null `model_ref` in the ladders of SPEC-004 exists in the registry. Trigger: the first downloaded model (MLX LoRA in M1).
- **REQ-010-08** `[withdrawn]` Withdrawn, replaced by REQ-010-15. The ID stays so links keep resolving.
- **REQ-010-09** `[M1 · S-M1-03]` `detect_hardware` MUST return a valid `HardwareProfile` on the current machine without importing `torch` or `mlx`, and MUST call subprocesses only through the injected `run`. Trigger: the first backend that needs more than CPU.
- **REQ-010-10** `[M1 · S-M1-03]` `detect_hardware` MUST apply the rules in section 1.3 for Darwin arm64, Linux with and without `nvidia-smi`, and Windows, as checked with stubbed `platform` values and a stubbed `run`. Trigger: the first backend that needs more than CPU.
- **REQ-010-11** `[M1 · S-M1-03]` `detect_hardware` MUST NOT raise when `run` raises or exits non-zero, and MUST fall back to `accelerator = "cpu"`. Trigger: the first backend that needs more than CPU.
- **REQ-010-12** `[M1 · S-M1-03]` `detect_hardware` MUST use `SUBLEDGER_HARDWARE` when set and MUST raise `E_VALIDATION` naming the bad field when it is invalid. Trigger: the first backend that needs more than CPU.
- **REQ-010-13** `[M1 · S-M1-03]` `fits` MUST compute `needed_mb` as `ceil(memory_mb * (100 + headroom_pct) / 100)` with integers, compare it with `available_mb`, and raise `E_VALIDATION` for a quantisation the entry does not list. Trigger: the first backend that needs more than CPU.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-010-14** `[M1 · S-M1-03]` `subledger model fetch <id>` MUST download a verified entry at its pinned revision into a local cache, check each file against its SHA-256 in `file_sha256` (REQ-010-17) and refuse a file that differs or is not listed, send no project data, and be the only operation that downloads weights. The cache is `$SUBLEDGER_MODEL_CACHE` when set, otherwise `user_cache_dir("subledger")/models` from `storage`. A hash mismatch or an unlisted file MUST raise `E_CHECK_FAILED`; an HTTP 4xx other than 429 MUST raise `E_VALIDATION` (not retryable); a network failure, HTTP 429 or HTTP 5xx MUST raise `E_BACKEND_TRANSIENT`; a local write error MUST surface as itself. A failed fetch MUST leave no partial file in the cache.
- **REQ-010-15** `[M1 · S-M1-03]` The packaged registry MUST mark each of `classical-tfidf-logreg`, `classical-rules`, `qwen3-embedding-0.6b`, `qwen3.5-0.8b`, `qwen3.5-2b` and `qwen3.5-4b` as verified when its licence and size pass a check at the source on the day, and as unverified and reported when they do not, MUST hold every other candidate of section 1.2 as unverified, and MUST NOT hold `qwen3.5-9b`.
- **REQ-010-16** `[M1 · S-M1-03]` On Windows, `detect_hardware` MUST report an NVIDIA GPU and its memory from `nvidia-smi` and total RAM from the Win32 memory call, and `accelerator = "cpu"` when `nvidia-smi` is absent (this replaces the M5 rule of section 1.3).
- **REQ-010-17** `[M1 · S-M1-01]` `ModelEntry` MUST have the field `file_sha256`, a map from a file path at the pinned revision to its SHA-256 (64 lowercase hex characters), empty by default, against which `model fetch` checks each file (REQ-010-14).

- **REQ-010-18** `[M3 · S-M3-08]` `qwen3-reranker-0.6b` MUST be verified in the packaged registry from its model page and its licence statement (the page has no separate licence file), with its pinned revision, file hashes and total parameter count.
- **REQ-010-19** `[M3 · S-M3-30]` The packaged registry MUST verify the replay candidate `qwen3-embedding-4b` using its published licence, pinned revision, file hashes and total parameter count, and record its weight memory at each listed precision.

## 3 Acceptance

- **AC-010-01** `[REQ-010-01]` `tests/registry/test_registry.py::test_req_010_01_loads_packaged_file`
- **AC-010-02** `[REQ-010-02]` `tests/registry/test_registry.py::test_req_010_02_verified_requires_fields`
- **AC-010-03** `[REQ-010-03]` `tests/registry/test_registry.py::test_req_010_03_nine_billion_total_cap`
- **AC-010-04** `[REQ-010-04]` `tests/registry/test_registry.py::test_req_010_04_unverified_shape`
- **AC-010-05** `[REQ-010-05]` `tests/registry/test_registry.py::test_req_010_05_resolve_for_job_guards`
- **AC-010-06** `[REQ-010-06]` `tests/registry/test_registry.py::test_req_010_06_models_for_shape`
- **AC-010-07** `[REQ-010-07]` `tests/registry/test_registry.py::test_req_010_07_ladder_refs_exist`
- **AC-010-09** `[REQ-010-09]` `tests/hardware/test_detect.py::test_req_010_09_current_machine_no_ml_imports`
- **AC-010-10** `[REQ-010-10]` `tests/hardware/test_detect.py::test_req_010_10_platform_rules`
- **AC-010-11** `[REQ-010-11]` `tests/hardware/test_detect.py::test_req_010_11_failures_fall_back_to_cpu`
- **AC-010-12** `[REQ-010-12]` `tests/hardware/test_detect.py::test_req_010_12_env_override`
- **AC-010-13** `[REQ-010-13]` `tests/hardware/test_fit.py::test_req_010_13_fit_arithmetic`
- **AC-010-14** `[REQ-010-14]` `tests/registry/test_fetch.py::test_req_010_14_fetch_pinned_and_hashed`
- **AC-010-15** `[REQ-010-15]` `tests/registry/test_models_yaml.py::test_req_010_15_m1_verified_set`
- **AC-010-16** `[REQ-010-16]` `tests/hardware/test_detect.py::test_req_010_16_windows`
- **AC-010-17** `[REQ-010-17]` `tests/core/test_contracts.py::test_req_010_17_model_entry_file_hashes`

- **AC-010-18** `[REQ-010-18]` `tests/registry/test_models_yaml.py::test_req_010_18_reranker_verified`
- **AC-010-19** `[REQ-010-19]` `tests/registry/test_models_yaml.py::test_req_010_19_embedding_benchmark_verified`

## 4 Failure modes

- [RISK-11](../risks.md#risk-11) Model or licence churn. A name is a string until it is verified (REQ-010-04, REQ-010-05). Licence and revision are recorded for verified entries (REQ-010-02). When a model changes, the registry changes, not the shapes or specs.
- [RISK-08](../risks.md#risk-08) Hardware variance. `HardwareProfile` and `fits` let the planner skip rungs a machine cannot run. The headroom default (20%) is a placeholder (Q-010-1).
- [RISK-04](../risks.md#risk-04) Data leaves the machine. Detection runs local commands only and never touches the network.
- 9B cap bypass through MoE naming. The registry stores total parameters and refuses above the cap (REQ-010-03). `params_active` is informational and never used for the cap.
- A wrong size or licence entered from memory. Verification is a reviewed step with the model's own page as the source (section 1.2). `verified_on` records when.
- `nvidia-smi` missing or hangs. The injected `run` is called with a timeout of 5 seconds; a timeout counts as failure and falls back to CPU.
- RAM unknown on Windows. `ram_known = False` and `fits` reports `fits = False` with `available_mb = 0`, so the planner does not assume room.

## 5 Out of scope

- Choosing a rung or model for a task (SPEC-011).
- Measuring real memory use by quantisation (M2).
- Windows GPUs other than NVIDIA (M5).
- Adapter registry and lineage of trained models (champions are in SPEC-007; adapters in SPEC-012).

## 6 Open questions

- **Q-010-1** The 20% headroom in `fits` is a placeholder. Replace it with a measured value. Owner: coordinator. Due: M2.
- **Q-010-2** Package-data mechanism for `models.yaml` depends on the build backend that S-M0-01 picks (`hatchling` proposed). Owner: S-M0-01 builder. Due: at build.
- **Q-010-3** Which licence names do we treat as blocking for redistribution of model packs (M7)? Owner: coordinator. Due: M7 planning.
