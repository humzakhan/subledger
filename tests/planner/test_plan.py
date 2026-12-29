"""The auto planner over the Classify ladder (SPEC-011 section 1.1).

SYNTHETIC: the data profile, hardware profiles, backends and run summaries are made up.
"""

import builtins
import io
import os
import socket
from typing import Literal

import pytest

from subledger.backends.base import Capabilities
from subledger.core.privacy import PrivacyClass, PrivacyPolicy
from subledger.hardware.profile import HardwareProfile
from subledger.planner import DataProfile, Plan, PlanRung, RunSummary, plan
from subledger.presets.loader import load_presets
from subledger.registry.loader import Registry, load_registry
from subledger.taskspec.models import TaskSpec

_DATA = DataProfile(
    n_train=600, n_val=200, label_counts={"a": 400, "b": 400}, provenance="synthetic"
)
_CPU = ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"]


def _task(privacy: PrivacyClass = PrivacyClass.LOCAL_ONLY) -> TaskSpec:
    task = load_presets()[0].task
    gate = task.gate.model_copy(update={"floors": {"macro_f1": 0.9}, "baseline_margin": 0.05})
    return task.model_copy(
        update={"gate": gate, "privacy": PrivacyPolicy.model_validate({"class": privacy})}
    )


def _hardware(
    accelerator: Literal["mlx", "cuda", "cpu"] = "cpu", memory_mb: int = 64_000
) -> HardwareProfile:
    return HardwareProfile(
        os="linux",
        arch="x86_64",
        accelerator=accelerator,
        accelerator_ready=True,
        cpu_cores=8,
        ram_mb=memory_mb,
        ram_known=True,
        vram_mb=memory_mb if accelerator == "cuda" else None,
        detected_at="2026-12-23T00:00:00Z",
    )


def _backend(
    name: str,
    methods: list[str],
    hardware: Literal["mlx", "cuda", "cpu"] = "cpu",
    *,
    leaves: bool = False,
) -> Capabilities:
    return Capabilities(
        name=name,
        version="0.0-synthetic",
        data_leaves_machine=leaves,
        requires_network=leaves,
        methods=methods,
        hardware=[hardware],
        max_params=9_000_000_000,
        supports_cancel=True,
        supports_logs=True,
        ready=True,
        not_ready_reason=None,
    )


_LOCAL = {
    "local-cpu": _backend("local-cpu", _CPU),
    "local-cuda": _backend("local-cuda", ["embedding_head", "encoder_finetune", "lora"], "cuda"),
}


def _run(order: int, primary: float, run_id: str = "run_synthetic") -> RunSummary:
    return RunSummary(
        run_id=run_id,
        rung_order=order,
        primary_metric="macro_f1",
        dev_primary=primary,
        cost_micro_usd=0,
        dev_metrics={"coverage": 0.9},
    )


def _plan(  # noqa: PLR0913 - one keyword for each input a test varies
    history: list[RunSummary] | None = None,
    *,
    hardware: HardwareProfile | None = None,
    backends: dict[str, Capabilities] | None = None,
    registry: Registry | None = None,
    family: str = "auto",
    privacy: PrivacyClass = PrivacyClass.LOCAL_ONLY,
) -> Plan:
    return plan(
        _task(privacy),
        _DATA,
        hardware or _hardware("cuda"),
        registry or load_registry(),
        history or [],
        _LOCAL if backends is None else backends,
        family=family,
    )


def _at(result: Plan, order: int) -> PlanRung:
    return result.rungs[order]


def test_req_011_01_plan_is_pure(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-011-01: `plan` MUST be pure: the same inputs give the same plan, with no file or
    network access."""
    history = [_run(3, 0.7), _run(0, 0.3)]
    backends = dict(_LOCAL)
    task, hardware, registry = _task(), _hardware(), load_registry()  # read before the ban

    def forbidden(*_: object, **__: object) -> None:
        raise AssertionError("`plan` reached for a file or the network")

    with monkeypatch.context() as patch:
        for owner, name in (
            (builtins, "open"),
            (io, "open"),
            (os, "open"),
            (os, "stat"),
            (os, "scandir"),
            (os, "listdir"),
            (socket, "socket"),
        ):
            patch.setattr(owner, name, forbidden)
        first = plan(task, _DATA, hardware, registry, history, backends)
        second = plan(task, _DATA, hardware, registry, history, backends)
    assert first == second
    assert history == [_run(3, 0.7), _run(0, 0.3)]
    assert backends == _LOCAL


def test_req_011_02_starts_at_lowest_usable_rung() -> None:
    """REQ-011-02: the plan MUST start at the lowest rung that is implemented, has a verified
    model and fits the hardware, and MUST mark every rung it cannot use `blocked` with a
    reason."""
    result = _plan()
    assert result.next_order == 3
    assert [r.status for r in result.rungs[:5]] == ["later", "later", "later", "next", "later"]
    assert (_at(result, 3).backend, _at(result, 3).est_quote_micro_usd) == ("local-cpu", 0)
    assert all(r.reason for r in result.rungs if r.status == "blocked")
    # The encoder rung (order 5) is built in M3, so it is available; the reranker (6) is not.
    assert (_at(result, 5).status, _at(result, 5).reason) == ("later", "")
    assert _at(result, 6).reason == "not_implemented"

    # A CPU machine cannot run the CUDA backend; a small GPU cannot hold the 4B model.
    cpu = _plan(hardware=_hardware("cpu"))
    assert (_at(cpu, 4).status, _at(cpu, 4).reason) == ("blocked", "backend_missing")
    small = _plan(hardware=_hardware("cuda", 2500))
    assert (_at(small, 9).status, _at(small, 9).reason) == ("blocked", "does_not_fit")
    fit = _at(small, 9).fit
    assert fit is not None
    assert not fit.fits
    # Without the classic rung, the next usable one is the first.
    no_cpu = _plan(backends={"local-cuda": _LOCAL["local-cuda"]})
    assert no_cpu.next_order == 4


def test_req_011_03_climbs_only_when_saturated() -> None:
    """REQ-011-03: the plan MUST climb only when the current rung is saturated (the last
    `window` runs gained less than `min_gain` on the primary DEV metric)."""
    assert _plan([_run(3, 0.6)]).next_order == 3
    assert _plan([_run(3, 0.6), _run(3, 0.65)]).next_order == 3
    assert _plan([_run(3, 0.6), _run(3, 0.605)]).next_order == 4
    # Saturation is judged on the last window against what came before it.
    assert _plan([_run(3, 0.6), _run(3, 0.7), _run(3, 0.702), _run(3, 0.703)]).next_order == 4


def test_req_011_04_privacy_blocks_cloud_rungs() -> None:
    """REQ-011-04: for a `local_only` task the plan MUST block every rung whose only backends
    send data off the machine."""
    cloud = {"cloud": _backend("cloud", [*_CPU, "embedding_head", "lora"], leaves=True)}
    local = _plan(backends=cloud)
    assert local.next_order is None
    assert {_at(local, i).reason for i in (0, 3, 4, 7)} == {"privacy"}
    assert _plan(backends=cloud, privacy=PrivacyClass.PUBLIC).next_order == 3


def test_req_011_05_unverified_and_oversize_blocked() -> None:
    """REQ-011-05: a rung whose model is unverified or has more than 9e9 parameters MUST be
    blocked."""
    real = load_registry()

    def edit(model_id: str, **update: object) -> Registry:
        return Registry(
            tuple(e.model_copy(update=update) if e.id == model_id else e for e in real.entries)
        )

    unverified = _plan(registry=edit("qwen3-embedding-0.6b", verified=False))
    assert (_at(unverified, 4).status, _at(unverified, 4).reason) == ("blocked", "unverified_model")
    big = _plan(registry=edit("qwen3.5-4b", params_total=9_000_000_001))
    assert (_at(big, 9).status, _at(big, 9).reason) == ("blocked", "does_not_fit")


def test_req_011_15_stop_on_dev_only() -> None:
    """REQ-011-15: the plan MUST stop when the current rung's DEV metrics meet every gate floor
    and the comparator margin, or on a plateau."""
    met = _plan([_run(0, 0.3), _run(2, 0.8), _run(3, 0.91)])
    assert (met.next_order, met.plateau_reached) == (None, False)
    # Above the floor but inside the margin over the best comparator.
    assert _plan([_run(2, 0.9), _run(3, 0.91)]).next_order == 3

    flat = _plan([_run(3, 0.6), _run(4, 0.602), _run(7, 0.603)])
    assert (flat.next_order, flat.plateau_reached) == (None, True)
    rising = _plan([_run(3, 0.6), _run(4, 0.65), _run(7, 0.7)])
    assert (rising.next_order, rising.plateau_reached) == (7, False)


def test_req_011_16_pinned_family() -> None:
    """REQ-011-16: the plan MUST accept `auto` or one pinned family; a pinned family with no
    backend on this machine MUST be `blocked` with reason `not_available`, never replaced by
    another family."""
    lora = _plan(family="lora")
    assert lora.next_order == 7
    assert (_at(lora, 3).status, _at(lora, 3).reason) == ("blocked", "not_available")
    assert _at(lora, 0).status == "later"  # comparators are trained by every run

    # The encoder rung is built in M3, so pinning its family trains it next here.
    encoder = _plan(family="encoder_finetune")
    assert encoder.next_order == 5
    assert _at(encoder, 5).status == "next"
    # The reranker rung is not built, so pinning its family leaves nothing to train.
    reranker = _plan(family="reranker")
    assert reranker.next_order is None
    assert (_at(reranker, 6).status, _at(reranker, 6).reason) == ("blocked", "not_available")
    missing = _plan(family="embedding_head", hardware=_hardware("cpu"))
    assert missing.next_order is None
    assert (_at(missing, 4).status, _at(missing, 4).reason) == ("blocked", "not_available")
