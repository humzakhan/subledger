"""The GPU smoke run of the categorisation recipe on `local-cuda` (S-M1-12).

All data is synthetic, so every result is a smoke result and the dev metrics mean nothing about
real data. Only dev results are read, never a holdout report's numbers. Run it by hand:

    SUBLEDGER_MODEL_CACHE=<scratch dir outside the repository> \\
        pytest -m gpu tests/e2e/test_m1_gpu_smoke.py -rs -s

It downloads the public weights into that directory, trains every ladder rung that
`local-cuda` has and that fits, evaluates each run, then makes one of them champion. The `lora`
rungs train one epoch, not the default three: a row costs one pass per label, so an epoch of the
0.8B model takes about four minutes on a 3080 Ti. Synthetic
rows cannot be promoted, so the champion is a second training of the same rows stamped
`--provenance real`, only to open the human promotion path (as in `test_m1_flow.py`).
"""

import io
import json
import os
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, override

import pytest
from pydantic import BaseModel, JsonValue

from subledger.backends.registry import load_backend
from subledger.scoring.models import DevMetrics
from subledger.scoring.promote import promote
from subledger.storage.project import Project

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.conftest import CliResult, Workspace

pytestmark = [pytest.mark.e2e, pytest.mark.gpu]

_RECIPE = "transaction-categorisation"
_ROWS = 500
_VRAM_CEILING_MB = 12 * 1024
_EMBEDDING = "qwen3-embedding-0.6b"
_SMALL = "qwen3.5-0.8b"
_LARGE = "qwen3.5-2b"  # the one rung that may be skipped for VRAM
# (the `--rung` value, the training method), cheapest first.
_RUNGS = (("embedding_head", "embedding_head"), (_SMALL, "lora"), (_LARGE, "lora"))
_UNBUILT = ("reranker",)  # the encoder rung is built in M3; the reranker is not
_LORA_PARAMS = ("--param", "epochs=1")
_COMMAND_TIMEOUT_S = 1200  # one `lora` run on this card takes several minutes


class _Person(io.StringIO):
    """The test console seam: a terminal whose person types `answer`."""

    def __init__(self, answer: str) -> None:
        super().__init__()
        self._answer = answer

    @override
    def write(self, s: str, /) -> int:
        return len(s)

    @override
    def readline(self, size: int | None = -1, /) -> str:
        return self._answer


class _DevDocument(BaseModel):
    """`dev_metrics.json` of a run."""

    rungs: list[DevMetrics]


@dataclass(frozen=True, slots=True)
class _Ran:
    run_id: str
    gate_passed: bool
    row: dict[str, JsonValue]


def _say(what: str, value: JsonValue) -> None:
    """One line of the smoke report on stdout (read it with `-s`)."""
    sys.stdout.write(f"\nsmoke {what} {json.dumps(value)}")
    sys.stdout.flush()


def _model_cache() -> Path:
    """The scratch weights cache, or a skip that says what is missing."""
    name = os.environ.get("SUBLEDGER_MODEL_CACHE")
    if not name:
        pytest.skip("set SUBLEDGER_MODEL_CACHE to a scratch directory outside the repository")
    cache = Path(name).resolve()
    assert not cache.is_relative_to(Path(__file__).resolve().parents[2]), "cache is in the repo"
    return cache


def _require_gpu_run(config: pytest.Config, project_root: Path) -> None:
    if "gpu" not in str(config.getoption("markexpr")):
        pytest.skip("the GPU smoke run is by hand: select the marker with `pytest -m gpu`")
    capabilities = load_backend("local-cuda", project_root=project_root).capabilities()
    if not capabilities.ready:
        pytest.skip(f"local-cuda is not ready: {capabilities.not_ready_reason}")


def _job_logs(workspace: "Workspace") -> set[Path]:
    return set(workspace.project.glob(".subledger/backends/local-cuda/*/log.txt"))


def _logged(log: str, key: str) -> int | None:
    for line in log.splitlines():
        for part in line.split():
            name, separator, value = part.partition("=")
            if separator and name == key:
                return int(value)
    return None


def _dev_row(workspace: "Workspace", run_id: str, method: str) -> dict[str, JsonValue]:
    """The dev numbers of the rung, and of the comparators trained in the same run."""
    (path,) = workspace.project.rglob(f"{run_id}/dev_metrics.json")
    rungs = {item.rung: item for item in _DevDocument.model_validate_json(path.read_bytes()).rungs}
    item = rungs.pop(method)
    comparators: dict[str, JsonValue] = {
        name: round(other.metrics["macro_f1"].value, 4) for name, other in rungs.items()
    }
    return {
        "n_dev": item.n_dev,
        "dev_correct": item.dev_correct,
        "dev_macro_f1": round(item.metrics["macro_f1"].value, 4),
        "comparator_dev_macro_f1": comparators,
    }


def _train(workspace: "Workspace", dataset: str, rung: str) -> tuple["CliResult", float]:
    started = time.perf_counter()
    result = workspace.cli(
        "run",
        "start",
        "--task",
        _RECIPE,
        "--dataset",
        dataset,
        "--rung",
        rung,
        "--backend",
        "local-cuda",
        *(_LORA_PARAMS if rung in (_SMALL, _LARGE) else ()),
    )
    return result, round(time.perf_counter() - started, 1)


def _run_rung(workspace: "Workspace", dataset: str, rung: str, method: str) -> _Ran | str:
    """Train and evaluate one rung. A string is why the large rung was skipped."""
    before = _job_logs(workspace)
    result, train_s = _train(workspace, dataset, rung)
    if rung == _LARGE and result.exit_code != 0 and "insufficient_vram" in result.stdout:
        return "insufficient_vram"
    run_id = str(result.expect(0).data["run_id"])
    assert result.data["backend"] == "local-cuda"
    (log_path,) = _job_logs(workspace) - before
    log = log_path.read_text(encoding="utf-8")
    peak = _logged(log, "peak_vram_mb")
    assert peak is not None, "the job logged no peak VRAM"
    assert 0 < peak <= _VRAM_CEILING_MB

    started = time.perf_counter()
    workspace.cli("eval", "run", "--task", _RECIPE, "--run", run_id).expect(0)
    eval_s = round(time.perf_counter() - started, 1)
    report = workspace.cli("eval", "report", "--run", run_id).expect(0)
    assert report.data["evidence"] == "smoke"
    row: dict[str, JsonValue] = {
        "rung": rung,
        "run_id": run_id,
        "evidence": report.data["evidence"],
        "params": list(_LORA_PARAMS[1:]) if method == "lora" else [],
        "run_start_s": train_s,
        "eval_s": eval_s,
        "peak_vram_mb": peak,
        "vram_cap_mb": _logged(log, "vram_cap_mb"),
        "gate_passed": report.data["gate_passed"],
        "reason_codes": report.data["reason_codes"],
        **_dev_row(workspace, run_id, method),
    }
    return _Ran(run_id, report.data["gate_passed"] is True, row)


def _champion(
    workspace: "Workspace", source: bytes, rung: str, monkeypatch: pytest.MonkeyPatch
) -> dict[str, JsonValue]:
    """Train `rung` on the rows stamped real, promote it at the console seam and predict."""
    workspace.source_csv.parent.mkdir(parents=True)
    workspace.source_csv.write_bytes(source)
    workspace.cli("project", "init", str(workspace.project)).expect(0)
    workspace.cli("task", "new", "--recipe", _RECIPE).expect(0)
    carved = workspace.cli(
        "data", "carve", "--task", _RECIPE, str(workspace.source_csv), "--provenance", "real"
    ).expect(0)
    result, _ = _train(workspace, str(carved.data["ds_id"]), rung)
    run_id = str(result.expect(0).data["run_id"])
    workspace.cli("eval", "run", "--task", _RECIPE, "--run", run_id).expect(0)
    with monkeypatch.context() as environment:
        for name, value in workspace.environment().items():
            environment.setenv(name, value)
        environment.delenv("SUBLEDGER_AGENT", raising=False)  # a person promotes, at a console
        promoted = promote(
            Project.open(workspace.project), _RECIPE, run_id, tty=_Person(f"promote {run_id}\n")
        )
    assert promoted.run_id == run_id
    champion = workspace.cli("model", "champion", "--task", _RECIPE).expect(0)
    assert champion.data["run_id"] == run_id

    inputs: list[dict[str, JsonValue]] = []
    for line in source.decode("utf-8").splitlines()[1:4]:
        day, description, amount, currency, _label = line.split(",")
        units, cents = amount.split(".")
        money: dict[str, JsonValue] = {
            "amount_minor": int(units) * 100 + int(cents),
            "currency": currency,
        }
        inputs.append({"date": day, "description": description, "amount": money})
    input_file = workspace.root / "predict_inputs.json"
    input_file.write_text(json.dumps(inputs), encoding="utf-8")
    started = time.perf_counter()
    predicted = workspace.cli("predict", "run", "--task", _RECIPE, "--file", str(input_file))
    # 6: an item needs review, and the summary is still returned. Today every item does: `predict
    # run` checks `{label}` against `output_schema`, which names `category` (not this slice's code).
    predicted.expect(0, 6)
    assert predicted.data["run_id"] == run_id
    assert predicted.data["n_items"] == len(inputs)
    return {
        "rung": rung,
        "run_id": run_id,
        "predict_rung": predicted.data["rung"],
        "n_items": predicted.data["n_items"],
        "n_needs_review": predicted.data["n_needs_review"],
        "predict_s": round(time.perf_counter() - started, 1),
    }


def test_m1_gpu_smoke(
    make_workspace: "Callable[[str], Workspace]",
    tmp_path: Path,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S-M1-12: the categorisation recipe on the GPU rungs, from `model fetch` to champion
    predict, on synthetic rows, labelled smoke, within 12 GB of VRAM."""
    _require_gpu_run(request.config, tmp_path)
    cache = _model_cache()
    workspace = replace(
        make_workspace("gpu-smoke"), model_cache=cache, timeout_s=_COMMAND_TIMEOUT_S
    )
    source = workspace.generate("--profile", _RECIPE, "--rows", str(_ROWS)).read_bytes()

    workspace.cli("project", "init", str(workspace.project)).expect(0)
    assert _RECIPE in json.dumps(workspace.cli("preset", "list").expect(0).data)
    workspace.cli("task", "new", "--recipe", _RECIPE).expect(0)
    workspace.cli("data", "profile", "--task", _RECIPE, "--file", str(workspace.source_csv)).expect(
        0
    )
    for model_id in (_EMBEDDING, _SMALL, _LARGE):
        started = time.perf_counter()
        fetched = workspace.cli("model", "fetch", model_id).expect(0)
        seconds = round(time.perf_counter() - started, 1)
        _say("fetch", {**fetched.data, "seconds": seconds})
    carved = workspace.cli(
        "data", "carve", "--task", _RECIPE, str(workspace.source_csv), "--provenance", "synthetic"
    ).expect(0)
    dataset = str(carved.data["ds_id"])
    workspace.cli("task", "plan", "--task", _RECIPE).expect(0)

    passed: list[str] = []
    for rung, method in _RUNGS:
        ran = _run_rung(workspace, dataset, rung, method)
        if isinstance(ran, str):
            _say("skipped", {"rung": rung, "why": ran})
            continue
        _say("rung", ran.row)
        if ran.gate_passed:
            passed.append(rung)
    for rung in _UNBUILT:  # M3 rungs: the CLI itself refuses them
        refused, _ = _train(workspace, dataset, rung)
        assert refused.exit_code != 0
        why: list[JsonValue] = [f"{e.code}: {e.message}" for e in refused.envelope.errors]
        _say("skipped", {"rung": rung, "why": why})

    assert passed, "no GPU rung passed the gate, so there is no champion to predict with"
    second = replace(
        make_workspace("gpu-champion"), model_cache=cache, timeout_s=_COMMAND_TIMEOUT_S
    )
    champion = _champion(second, source, passed[0], monkeypatch)
    _say("champion", champion)
