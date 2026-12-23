from pathlib import Path

import pytest

from subledger.backends import JobSpec, load_predictor, read_dev_predictions, verify_manifest
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.core import ErrorCode, SubledgerError, canonical_json
from subledger.testing.fake_backend import FakeBackend, make_fake_backend

LABELS = ["meals", "office_supplies", "software", "travel", "utilities"]


def _spec() -> JobSpec:
    return JobSpec(
        schema_version=1,
        run_id="run_synthetic",
        task="classify-expense",
        task_version=1,
        task_spec_hash="ts_synthetic",
        privacy_class="local_only",
        backend="fake",
        base_model="none",
        method="fake",
        params={"label_field": "category", "labels_json": canonical_json(LABELS).decode()},
        dataset_hash="dh_synthetic",
        train_path="inputs/train.parquet",
        dev_path="inputs/dev.parquet",
        train_sha256="a" * 64,
        dev_sha256="b" * 64,
        output_dir="out",
        seed=1,
        budget_cap_micro_usd=100,
    )


def _trace(backend: FakeBackend, spec: JobSpec) -> list[tuple[str, int | None, str | None]]:
    """Submit, then poll to the end. Returns (state, cost, message) per poll."""
    handle = backend.submit(spec)
    seen: list[tuple[str, int | None, str | None]] = []
    for _ in range(20):
        status = backend.status(handle)
        seen.append((status.state, status.cost_micro_usd, status.message))
        if status.state not in ("queued", "running"):
            break
    return seen


def test_req_009_22_fake_backend_controls(tmp_path: Path) -> None:
    """REQ-009-22: `FakeBackend` MUST support configurable `data_leaves_machine`, integer quote and
    cost steps, failure injection and a transient submit error, and MUST behave identically on
    repeat runs."""
    spec = _spec()

    assert make_fake_backend(tmp_path).capabilities().data_leaves_machine is False
    leaving = FakeBackend(data_leaves_machine=True).capabilities()
    assert (leaving.data_leaves_machine, leaving.requires_network) == (True, True)

    assert FakeBackend(quote_micro_usd=40).estimate(spec).quote_micro_usd == 40
    with pytest.raises(SubledgerError) as caught:
        FakeBackend(quote_micro_usd=101).submit(spec)
    assert caught.value.code is ErrorCode.E_BUDGET_WOULD_EXCEED

    steps = FakeBackend(cost_steps=[10, 30, 500], finish_after_polls=4)
    assert _trace(steps, spec) == [
        ("queued", 10, None),
        ("running", 30, None),
        ("running", 100, None),  # never above the cap
        ("succeeded", 100, None),
    ]
    failing = FakeBackend(fail_at=2, finish_after_polls=5)
    assert _trace(failing, spec) == [("queued", 0, None), ("failed", 0, "injected_failure")]

    flaky = FakeBackend(transient_error_on_submit=True)
    with pytest.raises(SubledgerError) as caught:
        flaky.submit(spec)
    assert caught.value.code is ErrorCode.E_BACKEND_TRANSIENT
    assert _trace(flaky, spec)[-1][0] == "succeeded"  # the next submit works

    traces = [_trace(FakeBackend(cost_steps=[1, 2]), spec) for _ in range(2)]
    assert traces[0] == traces[1]
    manifests = []
    for name in ("first", "second"):
        backend = FakeBackend()
        handle = backend.submit(spec)
        while backend.status(handle).state != "succeeded":
            pass
        dest = tmp_path / name
        manifest = backend.fetch_artifacts(handle, dest)
        assert verify_manifest(dest) == manifest
        manifests.append((handle, (dest / "manifest.json").read_bytes()))
    assert manifests[0] == manifests[1]
    assert (tmp_path / "first" / "weights.safetensors").is_file()
    # A successful job hands over dev predictions (REQ-008-27). No row is read, so it holds none.
    assert DEV_PREDICTIONS_FILE in [entry.path for entry in manifest.files]
    assert read_dev_predictions(tmp_path / "first" / DEV_PREDICTIONS_FILE) == []
    predictor = load_predictor(tmp_path / "first")  # through the registered entry point
    assert predictor.predict([{"description": "x"}]) == [{"label": "meals", "confidence": 1.0}]
