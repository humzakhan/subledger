"""`local-cuda`: conformance, privacy and readiness, and the GPU runs on real weights.

The conformance cases train on tiny random models. The two other GPU tests need the fetched
models (`subledger model fetch`; `SUBLEDGER_MODEL_CACHE` names another cache). All rows are
synthetic, at most 200 per job.
"""

import importlib
import importlib.util
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar, override

import pytest
from test_torch_common import (
    EMBEDDING,
    GENERATIVE,
    LABELS,
    job_spec,
    require_extra,
    run_job,
    tiny_models,
    use_offline_worker,
)

from subledger.backends import load_backend, read_dev_predictions
from subledger.backends.base import BackendProtocol
from subledger.backends.conformance import CONFORMANCE_CASES, BackendConformance
from subledger.backends.local_cuda import LocalCudaBackend, probe_cuda
from subledger.backends.torch_common.lora import needs_four_bit
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import (
    Destination,
    DestinationKind,
    PrivacyClass,
    PrivacyPolicy,
    SubledgerError,
    canonical_json,
    enforce_privacy,
)
from subledger.registry.fetch import default_cache_dir
from subledger.registry.loader import load_registry

_REAL_CACHE = default_cache_dir()  # read at import: the test fixtures move the home directory
# The conformance cases that need no ready backend, so they run without a GPU.
_CPU_CASES = {
    "test_conf_01_capabilities",
    "test_conf_02_estimate",
    "test_conf_11_unknown_handle",
    "test_conf_14_privacy",
}
_CASES = [
    pytest.param(case, id=case, marks=() if case in _CPU_CASES else pytest.mark.gpu)
    for case in CONFORMANCE_CASES
]
# Invented merchants, two per label.
_MERCHANTS = (
    ("CAFE ORCHID", "meals"),
    ("PAPERTRAIL SUPPLY", "office_supplies"),
    ("NIMBUS SOFTWARE SUB", "software"),
    ("METRO RAIL TICKET", "travel"),
    ("HARBOR UTILITIES", "utilities"),
    ("LANTERN NOODLE BAR", "meals"),
    ("QUILL AND STAPLE CO", "office_supplies"),
    ("CLOUDFERN HOSTING", "software"),
    ("BLUEBIRD AIRPORT SHUTTLE", "travel"),
    ("NORTHWIND POWER AND WATER", "utilities"),
)


class _CudaConformance(BackendConformance):
    backend_name: ClassVar[str] = "local-cuda"
    method: ClassVar[str] = "embedding_head"
    base_model: ClassVar[str] = EMBEDDING
    params: ClassVar[dict[str, int]] = {"max_length": 64}
    slow_rows: ClassVar[int] = 20_000
    timeout_seconds: ClassVar[float] = 300.0

    @override
    def make_backend(self, tmp_path: Path) -> BackendProtocol:
        models = tmp_path / "models"
        registry, cache = models / "models.yaml", models / "cache"
        if importlib.util.find_spec("transformers") is not None:
            registry, cache = tiny_models(models)
        return LocalCudaBackend(self.allowed_root, registry_path=registry, cache_dir=cache)


def _privacy_readiness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    backend = load_backend("local-cuda", project_root=tmp_path)
    capabilities = backend.capabilities()
    assert (capabilities.data_leaves_machine, capabilities.requires_network) == (False, False)
    assert set(capabilities.methods) == {"embedding_head", "lora"}
    enforce_privacy(
        PrivacyPolicy.model_validate({"class": PrivacyClass.LOCAL_ONLY}),
        Destination(
            kind=DestinationKind.BACKEND,
            name=capabilities.name,
            data_leaves_machine=capabilities.data_leaves_machine,
            requires_network=capabilities.requires_network,
        ),
    )
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, "torch", None)  # as if the extra were not installed
        missing = backend.capabilities()
    assert not missing.ready
    assert 'pip install "subledger[cuda]"' in str(missing.not_ready_reason)
    if importlib.util.find_spec("torch") is None:
        return
    with monkeypatch.context() as patch:
        patch.setenv("CUDA_VISIBLE_DEVICES", "-1")  # the probe subprocess sees no device
        probe_cuda.cache_clear()
        no_device = backend.capabilities()
    probe_cuda.cache_clear()
    assert not no_device.ready
    assert "CUDA" in str(no_device.not_ready_reason)


@pytest.mark.parametrize("case", [*_CASES, "privacy_readiness"])
def test_req_009_32_conformance_privacy_readiness(
    case: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-009-32: `local-cuda` MUST pass the conformance suite on Linux and Windows, MUST
    declare `data_leaves_machine = False`, MUST refuse nothing a `local_only` task needs, and
    MUST be `ready = False` with a reason when CUDA or the extra is absent."""
    if case == "privacy_readiness":
        _privacy_readiness(tmp_path, monkeypatch)
    else:
        getattr(_CudaConformance(), case)(tmp_path)


def _require_real_models(*model_ids: str) -> None:
    require_extra()
    pytest.importorskip("bitsandbytes")
    if not importlib.import_module("torch").cuda.is_available():
        pytest.skip("no CUDA device")
    source = ModelSource(cache_dir=_REAL_CACHE)
    for model_id in model_ids:
        try:
            source.present(source.entry(model_id))
        except SubledgerError as err:
            pytest.skip(f"{err.message} {err.hint}")


def _write_rows(root: Path, *, n_train: int, n_dev: int) -> None:
    pa = importlib.import_module("pyarrow")
    parquet = importlib.import_module("pyarrow.parquet")
    (root / "inputs").mkdir(parents=True)
    for name, start, count in (("train", 0, n_train), ("dev", n_train, n_dev)):
        rows = [(i, *_MERCHANTS[i % len(_MERCHANTS)]) for i in range(start, start + count)]
        table = pa.table(
            {
                "row_id": [f"row_{i:04d}" for i, _, _ in rows],
                "input_json": [
                    canonical_json({"description": f"{merchant} #{100 + i * 7}"}).decode()
                    for i, merchant, _ in rows
                ],
                "label_json": [
                    canonical_json({"category": label}).decode() for _, _, label in rows
                ],
            }
        )
        parquet.write_table(table, root / "inputs" / f"{name}.parquet")


def _peak_vram_mb(log: list[str]) -> int:
    return next(int(line.split("=")[1]) for line in log if line.startswith("peak_vram_mb="))


@pytest.mark.gpu
def test_req_009_34_lora_smoke(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    record_property: Callable[[str, object], None],
) -> None:
    """REQ-009-34: `lora` MUST train adapters for qwen3.5-0.8b and 2b, and 4b as 4-bit QLoRA,
    within 12 GB VRAM, predicting only configured labels."""
    _require_real_models(GENERATIVE)
    registry = load_registry()
    sizes = ("qwen3.5-0.8b", "qwen3.5-2b", "qwen3.5-4b")
    assert [needs_four_bit(registry.get(size).params_total) for size in sizes] == [
        False,
        False,
        True,
    ]
    # The 0.8B model stands for all three: the usual path, then the 4-bit path forced on it.
    forced = "from subledger.backends.torch_common import lora\nlora.needs_four_bit = bool"
    for name, n_train, n_dev, epochs, prelude, four_bit in (
        ("lora", 160, 40, 2, "", False),
        ("qlora", 40, 10, 1, forced, True),
    ):
        root = tmp_path / name
        _write_rows(root, n_train=n_train, n_dev=n_dev)
        use_offline_worker(monkeypatch, device="cuda", prelude=prelude)
        backend = LocalCudaBackend(root, cache_dir=_REAL_CACHE)
        params = {"max_length": 64, "epochs": epochs}
        spec = job_spec(root, method="lora", base_model=GENERATIVE, params=params)
        dest = root / "artifacts"

        manifest, log = run_job(backend, spec, dest, timeout_s=900)

        assert {entry.path for entry in manifest.files} == {
            "adapter_config.json",
            "adapter_model.safetensors",
            "model.json",
            "dev_predictions.parquet",
            "decision.json",
        }
        assert json.loads((dest / "model.json").read_bytes())["four_bit"] is four_bit
        predictions = read_dev_predictions(dest / "dev_predictions.parquet")
        assert len(predictions) == n_dev
        assert {prediction.label for prediction in predictions} <= set(LABELS)
        if not four_bit:  # it learned: chance is one in five
            assert int(manifest.trained_on["dev_correct"]) >= n_dev * 9 // 10
        peak = _peak_vram_mb(log)
        assert 0 < peak <= 12 * 1024
        record_property(f"{name}_peak_vram_mb", peak)
        record_property(f"{name}_dev_correct", manifest.trained_on["dev_correct"])


@pytest.mark.gpu
def test_req_009_36_lineage_and_tolerance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-009-36: Each GPU job MUST record library versions, GPU name, driver version and every
    seed in its artifact manifest (REQ-007-46), and a repeat with same spec/data/machine MUST
    give a primary dev metric within the recipe's tolerance."""
    _require_real_models(EMBEDDING, GENERATIVE)
    root = tmp_path / "project"
    _write_rows(root, n_train=60, n_dev=40)
    use_offline_worker(monkeypatch, device="cuda")
    backend = LocalCudaBackend(root, cache_dir=_REAL_CACHE)
    tolerance_bp = 100  # the recipe default (REQ-014-18)
    for method, base_model, seeds in (
        ("embedding_head", EMBEDDING, {"seed", "torch"}),
        ("lora", GENERATIVE, {"seed", "torch", "shuffle"}),
    ):
        accuracy_bp: list[int] = []
        for attempt in ("first", "second"):
            spec = job_spec(
                root,
                method=method,
                base_model=base_model,
                params={"max_length": 64, "epochs": 1},
                output=f"{method}_{attempt}",
            )
            manifest, _ = run_job(backend, spec, root / "artifacts" / f"{method}_{attempt}")

            versions = {"python", "torch", "transformers", "tokenizers", "safetensors", "cuda"}
            assert versions <= set(manifest.library_versions)
            assert manifest.gpu_name
            assert str(manifest.driver_version).split(".")[0].isdigit()
            assert manifest.seeds == dict.fromkeys(seeds, spec.seed)
            correct = int(manifest.trained_on["dev_correct"])
            accuracy_bp.append(correct * 10_000 // int(manifest.trained_on["n_dev"]))
        assert abs(accuracy_bp[0] - accuracy_bp[1]) <= tolerance_bp
