"""The M1 flow of the four Classify recipes, from intake to champion predict (REQ-013-44).

All data is synthetic, so every result is a smoke result. Each recipe runs twice:

1. As synthetic data: intake, carve, plan, train, eval. The report says smoke and `model promote`
   refuses it, so synthetic rows can never make a champion through the CLI.
2. The same rows stamped `--provenance real`, only to open the human promotion path (the scorer
   tests do the same). It is promoted through the test console seam and predicts as champion. The
   stamp changes no fact about the rows: the result is still a smoke result.

CPU rungs only: no GPU is visible to the commands. The recipes train in parallel, and the
promotions run one at a time because the console seam reads this process's environment.
"""

import importlib.util
import io
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

import pytest

from subledger.scoring.promote import promote
from subledger.storage.project import Project
from tools.synth_classify import PROFILES

if TYPE_CHECKING:
    from tests.e2e.conftest import CliResult, Workspace

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(
        importlib.util.find_spec("sklearn") is None,
        reason="run start trains tfidf_logreg: install subledger[train]",
    ),
]

_ROWS = 500  # a 15% holdout of 75 rows, above the recipes' `min_holdout_rows` of 50
_CPU_RUNGS = {"majority", "keyword_rules", "payee_lookup", "tfidf_logreg"}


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


@dataclass(frozen=True, slots=True)
class _Trained:
    run_id: str
    report: "CliResult"


def _intake(workspace: "Workspace", recipe: str) -> None:
    """`preset list`, the recipe draft and the profile of the source file."""
    workspace.cli("project", "init", str(workspace.project)).expect(0)
    listed = workspace.cli("preset", "list").expect(0)
    assert listed.envelope.ok
    assert recipe in json.dumps(listed.data)
    # `data profile` loads the task file, so the draft comes first.
    drafted = workspace.cli("task", "new", "--recipe", recipe).expect(0)
    assert drafted.data["task"] == recipe
    profile = workspace.cli(
        "data", "profile", "--task", recipe, "--file", str(workspace.source_csv)
    ).expect(0)
    assert profile.data["n_rows"] == _ROWS
    assert profile.data["n_classes"] == len(PROFILES[recipe].labels)


def _train(workspace: "Workspace", recipe: str, provenance: str) -> _Trained:
    """The owner carves and locks the holdout, then plan, train on the auto rung and evaluate."""
    carved = workspace.cli(
        "data",
        "carve",
        "--task",
        recipe,
        str(workspace.source_csv),
        "--provenance",
        provenance,
    ).expect(0)
    dataset = str(carved.data["ds_id"])
    # The provenance the import recorded, which decides whether the evidence is smoke.
    recorded = workspace.cli("data", "profile", "--task", recipe, "--dataset", dataset).expect(0)
    assert recorded.data["provenance"] == provenance
    plan = workspace.cli("task", "plan", "--task", recipe).expect(0)
    assert plan.envelope.ok
    run = workspace.cli(
        "run",
        "start",
        "--task",
        recipe,
        "--dataset",
        dataset,
        "--rung",
        "auto",
    ).expect(0)
    run_id = str(run.data["run_id"])
    assert run.data["backend"] == "local-cpu"
    rungs = run.data["rungs"]
    assert isinstance(rungs, list)
    assert {str(rung["rung"]) for rung in rungs if isinstance(rung, dict)} == _CPU_RUNGS
    workspace.cli("eval", "run", "--task", recipe, "--run", run_id).expect(0)
    report = workspace.cli("eval", "report", "--run", run_id).expect(0)
    assert report.data["run_id"] == run_id
    assert report.data["gate_passed"] is True
    return _Trained(run_id, report)


def _smoke_run(workspace: "Workspace", recipe: str) -> None:
    _intake(workspace, recipe)
    trained = _train(workspace, recipe, "synthetic")
    assert trained.report.data["evidence"] == "smoke"
    refused = workspace.cli("model", "promote", "--task", recipe, "--run", trained.run_id)
    assert refused.expect(4).error_codes == ["E_GATE_EVIDENCE_NOT_REAL"]


def _champion_train(workspace: "Workspace", recipe: str) -> _Trained:
    workspace.cli("project", "init", str(workspace.project)).expect(0)
    workspace.cli("task", "new", "--recipe", recipe).expect(0)
    return _train(workspace, recipe, "real")


def _promote_and_predict(
    workspace: "Workspace", recipe: str, trained: _Trained, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as environment:
        for name, value in workspace.environment().items():
            environment.setenv(name, value)
        environment.delenv("SUBLEDGER_AGENT", raising=False)  # a person promotes, at a console
        promoted = promote(
            Project.open(workspace.project),
            recipe,
            trained.run_id,
            tty=_Person(f"promote {trained.run_id}\n"),
        )
    assert promoted.run_id == trained.run_id
    champion = workspace.cli("model", "champion", "--task", recipe).expect(0)
    assert champion.data["run_id"] == trained.run_id

    lines = workspace.root.parent.joinpath("inputs", f"{recipe}.csv").read_text(encoding="utf-8")
    inputs = workspace.root / "predict_inputs.json"
    rows = [_model_input(line) for line in lines.splitlines()[1:4]]
    inputs.write_text(json.dumps(rows), encoding="utf-8")
    predicted = workspace.cli("predict", "run", "--task", recipe, "--file", str(inputs))
    # 6: an item needs review, and the summary is still returned. Today every item does: `predict
    # run` checks `{label}` against `output_schema`, which names `category` (not this slice's code).
    predicted.expect(0, 6)
    assert predicted.data["run_id"] == trained.run_id
    assert predicted.data["rung"] == "tfidf_logreg"
    assert predicted.data["n_items"] == len(rows)


def _model_input(line: str) -> dict[str, object]:
    """One generator line as an input of a recipe (money in integer minor units)."""
    day, description, amount, currency, _label = line.split(",")
    units, cents = amount.split(".")
    money = {"amount_minor": int(units) * 100 + int(cents), "currency": currency}
    return {"date": day, "description": description, "amount": money}


def test_req_013_44_four_recipes(
    make_workspace: "Callable[[str], Workspace]", monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-013-44: an end-to-end test MUST run intake, carve, plan, train, eval, promote (test
    console seam) and champion predict on synthetic data for each of the four recipes, labelled
    smoke, using only CPU rungs.
    """
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "-1")  # the commands inherit it
    smoke: dict[str, Workspace] = {}
    champion: dict[str, Workspace] = {}
    for recipe, profile in PROFILES.items():
        assert profile.provenance == "synthetic", recipe
        smoke[recipe] = make_workspace(f"{recipe}-smoke")
        champion[recipe] = make_workspace(f"{recipe}-champion")
        source = smoke[recipe].generate("--profile", recipe, "--rows", str(_ROWS))
        # The carve moves the source file away, so keep a copy for the champion's inputs.
        kept = smoke[recipe].root.parent / "inputs" / f"{recipe}.csv"
        for copy in (kept, champion[recipe].source_csv):
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(source.read_bytes())
    assert len(smoke) == 4

    def train(recipe: str) -> _Trained:
        _smoke_run(smoke[recipe], recipe)
        return _champion_train(champion[recipe], recipe)

    with ThreadPoolExecutor(max_workers=len(smoke)) as pool:
        trained = dict(zip(smoke, pool.map(train, smoke), strict=True))
    for recipe, result in trained.items():
        _promote_and_predict(champion[recipe], recipe, result, monkeypatch)
