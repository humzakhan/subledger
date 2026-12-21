# SPEC-012 Local runtime (serve, adapters)

- ID: SPEC-012
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-07](../01-outcomes.md#out-07)
- Milestone: M2
- Built by: none in M0. This spec is an outline.

The runtime serves champions on the user's machine as a simple **batch predict**:
one model per process, loaded on demand, trained and served in the same framework
(decision D14, ADR-016). Month-end work is batch, so load time matters little.
Adapter hot-swap over one shared base is a **measured experiment**, not a commitment:
it is built only after a measured workflow shows that load time matters (REQ-012-10,
REQ-012-04). Mac first.

Decisions behind this spec: [ADR-010](../adr/ADR-010-9b-parameter-cap-qwen35.md),
and the serving-runtime choice (MLX or llama.cpp per platform), which is still open and
becomes an ADR before M2 starts.

## 1 Contract (outline)

```python
class AdapterRef(BaseModel):
    task: str; run_id: str; report_id: str; manifest_sha256: str; base_model: str; adapter_format: Literal["safetensors", "mlx", "gguf"]

class RuntimeConfig(BaseModel):
    base_model: str                      # registry id, verified, <= 9B total
    quant: Quant                         # SPEC-010
    max_resident_adapters: int
    host: Literal["127.0.0.1"] = "127.0.0.1"

class SwapSample(BaseModel):  from_task: str | None; to_task: str; elapsed_ms: int
class SwapReport(BaseModel):  n: int; p50_ms: int; p95_ms: int; machine: HardwareProfile; base_model: str; quant: Quant

class Runtime(Protocol):
    def load(self, cfg: RuntimeConfig) -> None: ...
    def predict(self, task: str, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]: ...
    def swap_to(self, task: str) -> SwapSample: ...
    def unload(self) -> None: ...
```

CLI (M2): `subledger runtime serve`, `subledger runtime bench --json` (returns `SwapReport`).
Predictions use the champion adapter of the task (SPEC-007) and run the task's output checks (SPEC-005).

## 2 Requirements

- **REQ-012-01** `[M2]` `runtime predict` MUST load exactly one model in the process, on demand, serve a batch of inputs and release it, and the model MUST be served with the framework that trained it.
- **REQ-012-02** `[M2]` `predict` for a task MUST use that task's champion and MUST fail with `E_MODEL_UNKNOWN` when the task has no champion.
- **REQ-012-03** `[M2]` The runtime MUST run `verify_manifest` on an adapter directory before loading it and MUST refuse a mismatch.
- **REQ-012-04** `[M3]` `runtime bench` MUST report p50 and p95 swap latency in milliseconds over a stated number of swaps with the machine profile, and this spec sets no latency threshold until a first measurement exists. Trigger: a measured month-end workflow with more than one adapter on one base shows that model load time matters (decision D14).
- **REQ-012-05** `[M2]` The runtime MUST refuse to load a base model that `fits` reports as not fitting, and a model above 9,000,000,000 total parameters, before allocating memory.
- **REQ-012-06** `[M2]` The runtime MUST bind to `127.0.0.1` only and MUST make no network call during inference.
- **REQ-012-07** `[M2]` Decoding MUST be deterministic by default (greedy decoding), and the same input MUST give the same output on the same machine.
- **REQ-012-08** `[M2]` `predict` MUST run the task's output checks and return `E_NEEDS_REVIEW` with the items when a check fails.
- **REQ-012-09** `[M2]` Converting an adapter to MLX or GGUF MUST record the output file hash and the source `manifest_sha256` in the adapter's lineage.
- **REQ-012-10** `[M3]` The runtime MUST hold one copy of the base model in memory and serve several tasks by swapping adapters, not by loading a second base model. Trigger: the measured workflow of REQ-012-04 shows that load time matters; until then this is an experiment and no milestone depends on it.

## 3 Acceptance

- **AC-012-01** `[REQ-012-01]` `tests/runtime/test_runtime.py::test_req_012_01_one_model_per_process_batch`
- **AC-012-02** `[REQ-012-02]` `tests/runtime/test_runtime.py::test_req_012_02_champion_adapter_required`
- **AC-012-03** `[REQ-012-03]` `tests/runtime/test_runtime.py::test_req_012_03_adapter_hash_verified`
- **AC-012-04** `[REQ-012-04]` `tests/runtime/test_bench.py::test_req_012_04_swap_report_shape`
- **AC-012-05** `[REQ-012-05]` `tests/runtime/test_runtime.py::test_req_012_05_fit_and_size_refusal`
- **AC-012-06** `[REQ-012-06]` `tests/runtime/test_runtime.py::test_req_012_06_localhost_only_no_egress`
- **AC-012-07** `[REQ-012-07]` `tests/runtime/test_runtime.py::test_req_012_07_deterministic_decoding`
- **AC-012-08** `[REQ-012-08]` `tests/runtime/test_runtime.py::test_req_012_08_checks_applied`
- **AC-012-09** `[REQ-012-09]` `tests/runtime/test_convert.py::test_req_012_09_conversion_lineage`
- **AC-012-10** `[REQ-012-10]` `tests/runtime/test_runtime.py::test_req_012_10_single_base_model_resident`

## 4 Failure modes

- [RISK-10](../risks.md#risk-10) Adapter hot-swap latency or memory. REQ-012-04 measures instead of assuming; REQ-012-05 refuses a model that does not fit.
- [RISK-08](../risks.md#risk-08) Hardware variance. The runtime reads the hardware profile (SPEC-010).
- [RISK-04](../risks.md#risk-04) Data leaves the machine. REQ-012-06.
- [RISK-11](../risks.md#risk-11) Model churn. The base model is a registry id.
- Adapter trained against a different base-model revision. `AdapterRef.base_model` plus the registry `revision` must match, or the load is refused (to be specified with the ADR).

## 5 Out of scope

- Training (SPEC-009), planning (SPEC-011).
- Windows and NVIDIA runtimes (M5).
- Batching, streaming and multi-user serving.

## 6 Open questions

- **Q-012-1** MLX or llama.cpp per platform? Needs an ADR before M2. Owner: coordinator. Due: M2 planning.
- **Q-012-2** What swap latency is acceptable for the desktop? Decide after the first `runtime bench` result. Owner: coordinator. Due: M2.
