"""The checks on a chain before the charge (SPEC-007 section 1.2b, ADR-028).

SYNTHETIC: every task, row, date and artifact is made up. Rows marked `real` only exercise the
built-in predictor rule. The chains are fixtures: members written beside a test artifact.
"""

import json
import re
import shutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from importlib.metadata import EntryPoint
from pathlib import Path
from typing import Final

import pytest
from pydantic import JsonValue

from subledger.api import predict as predict_module
from subledger.api.models import PredictSummary
from subledger.backends import builtin_predictors
from subledger.backends.base import MANIFEST_FILE, MEMBERS_DIR, verify_manifest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_file
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.scoring.receipt import record_receipt
from subledger.scoring.report import report_id_for, write_report
from subledger.storage.project import Project
from subledger.storage.protected import ProtectedStore
from tests.scoring.conftest import CUTOFF, TASK, Bench, FakeTty, Setup, Stub, build_bench
from tests.scoring.match_bench import SERVING as MATCH_SERVING
from tests.scoring.match_bench import build_match_bench

UP: Final = "categorise"
SERVING: Final = "tfidf_logreg"


def _edit_manifest(directory: Path, **changes: object) -> None:
    path = directory / MANIFEST_FILE
    document: dict[str, object] = json.loads(path.read_bytes()) | changes
    path.write_text(json.dumps(document), "utf-8")


def _add_member(directory: Path, source: Path, upstream: dict[str, str] | None) -> Path:
    """Copy `source` into `directory` as its member and list it. Return the member folder."""
    target = directory / MEMBERS_DIR / "model"
    shutil.copytree(source, target)
    member: dict[str, object] = {
        "name": "model",
        "manifest_sha256": sha256_file(target / MANIFEST_FILE),
    }
    if upstream is not None:
        member["upstream"] = upstream
    _edit_manifest(directory, members=[member])
    verify_manifest(directory)
    return target


def _served(bench: Bench, rung: str = SERVING) -> Path:
    return bench.run_dir / "artifacts" / rung


def _upstream(root: Path, project: Project, **changes: object) -> Bench:
    """A run of the task `categorise` in `project`."""
    setup = replace(Setup(task=UP, provenance="real", carved=True), **changes)  # pyright: ignore[reportArgumentType] - the tests pass Setup fields
    return build_bench(root, setup, project)


def _chain(down: Bench, up: Bench) -> Path:
    """Make the serving artifact of `down` hold a copy of the served model of `up`."""
    run = {"task": UP, "run_id": up.run_id}
    return _add_member(_served(down), _served(up), run)


def _refusal(evaluate: Callable[[], object], charged: Callable[[], object]) -> str:
    """The message of a refused evaluation, after checking that the quota did not move."""
    before = charged()
    with pytest.raises(SubledgerError) as refused:
        evaluate()
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert charged() == before
    assert refused.value.__suppress_context__ or refused.value.__context__ is None
    return str(refused.value.message)


def _promotion_refusal(bench: Bench, run_id: str | None = None) -> str:
    """The message of a promotion refused before the person is asked to confirm it."""
    run = run_id or bench.run_id
    asked: list[str] = []
    tty = FakeTty(f"promote {run}\n", on_read=lambda: asked.append(run))
    with pytest.raises(ScoringFailure) as refused:
        promote(bench.project, bench.task, run, tty=tty)
    assert asked == []
    [error] = refused.value.errors
    assert error.code is ErrorCode.E_VALIDATION
    return error.message


def _promote(bench: Bench) -> None:
    promote(bench.project, bench.task, bench.run_id, tty=FakeTty(f"promote {bench.run_id}\n"))


def _count_reads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    reads: list[str] = []
    real = ProtectedStore.holdout_read

    def counted(store: ProtectedStore, task: str) -> object:
        reads.append(task)
        return real(store, task)

    monkeypatch.setattr(ProtectedStore, "holdout_read", counted)
    return reads


def test_req_007_52_foreign_predictor_is_refused_uncharged(
    tmp_path: Path, make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-52: `eval.run` MUST refuse, before the quota charge, a real holdout when the
    predictor of the artifact, a comparator or any member does not ship with Subledger."""
    loaded: list[str] = []

    def refused(bench: Bench) -> str:
        def load(directory: Path) -> Stub:
            loaded.append(directory.name)
            return bench.predictors[directory.name]

        return _refusal(
            lambda: eval_run(bench.project, bench.task, bench.run_id, load=load),
            bench.evaluations,
        )

    served = make_bench(provenance="real")
    _edit_manifest(_served(served), predictor="fake")
    comparator = make_bench(provenance="real")
    _edit_manifest(_served(comparator, "majority"), predictor="fake")
    member = make_bench(provenance="real")
    nested = tmp_path / "nested"
    shutil.copytree(_served(member, "majority"), nested)
    inner = tmp_path / "inner"
    shutil.copytree(_served(member, "majority"), inner)
    _edit_manifest(inner, predictor="fake")
    _add_member(nested, inner, None)
    _add_member(_served(member), nested, None)  # a member of a member
    mixed = make_bench(n_real=1)  # one real row among synthetic ones
    _edit_manifest(_served(mixed), predictor="fake")
    messages = {refused(bench) for bench in (served, comparator, member, mixed)}
    assert len(messages) == 1
    assert loaded == []  # no loader ran
    assert not (served.run_dir / "report.json").exists()

    # A holdout that is fully synthetic may use any installed predictor.
    synthetic = make_bench()
    _edit_manifest(_served(synthetic), predictor="fake")
    reads = _count_reads(monkeypatch)
    synthetic.evaluate()
    assert len(synthetic.evaluations()) == 1
    assert reads == [TASK, TASK]  # the flag before the charge, then the scoring read

    # Another installed package puts its loader behind a built-in name.
    shadowed = make_bench(provenance="real")
    real_entry_points = builtin_predictors.entry_points

    def two_loaders(**select: str) -> Sequence[EntryPoint]:
        found = list(real_entry_points(**select))
        if select.get("name") == "local-cpu":
            found.append(EntryPoint("local-cpu", "foreign.module:load", select["group"]))
        return found

    with monkeypatch.context() as patch:
        patch.setattr(builtin_predictors, "entry_points", two_loaders)
        assert refused(shadowed) in messages

    # Promotion repeats the check: a comparator is not bound by the receipt.
    promoted = make_bench(provenance="real", carved=True)
    promoted.evaluate()
    _edit_manifest(_served(promoted, "majority"), predictor="fake")
    assert _promotion_refusal(promoted) in messages
    assert promoted.project.protected().champion(TASK) is None


def _check_match_bound(tmp_path: Path, message: str) -> None:
    """A Match holdout is bounded by its earliest record, not by the date of that case."""
    for name, day, allowed in (("late", "2025-12-25", False), ("early", "2025-12-19", True)):
        match = build_match_bench(tmp_path / name, early="2025-12-20")
        upstream = _upstream(tmp_path / f"up_{name}", match.project, train_dates=[day])
        _add_member(
            match.run_dir / "artifacts" / MATCH_SERVING,
            _served(upstream),
            {"task": UP, "run_id": upstream.run_id},
        )
        if allowed:
            match.evaluate()
            assert len(match.evaluations()) == 1
        else:
            assert _refusal(match.evaluate, match.evaluations) == message


def test_req_007_53_upstream_dates_are_checked(
    tmp_path: Path,
    make_bench: Callable[..., Bench],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-007-53: `eval.run` MUST refuse, before the quota charge, a chain with an upstream member
    that fails a check of section 1.2b, and the message MUST be the same for every date fault."""
    count = iter(range(100))

    def pair(down: Mapping[str, object] | None = None, **up: object) -> tuple[Bench, Bench, Path]:
        bench = make_bench(cutoff=CUTOFF, **(down or {}))
        upstream = _upstream(tmp_path / f"up{next(count)}", bench.project, **up)
        return bench, upstream, _chain(bench, upstream)

    reads = _count_reads(monkeypatch)
    # The holdout starts on 2026-01-01: the day before passes, and only the scoring reads rows.
    passing, _, _ = pair(train_dates=["2025-12-31"] * 3)
    passing.evaluate()
    assert len(passing.evaluations()) == 1
    assert reads == [TASK]
    reads.clear()

    faults: list[Bench] = [
        pair(train_dates=["2025-11-01", "2026-01-01"])[0],  # the same day is not before
        pair(dev_dates=["2026-03-01"])[0],
        pair(train_dates=["2025-11-01", None])[0],
        pair(dev_dates=["01/12/2025"])[0],
        pair(split_method="random")[0],  # the upstream task
        pair(down={"split_method": "random"})[0],  # this task
    ]
    unknown, upstream, _ = pair()
    shutil.rmtree(_served(unknown) / MEMBERS_DIR)
    _add_member(_served(unknown), _served(upstream), {"task": UP, "run_id": "run_" + "0" * 16})
    other, upstream, _ = pair()
    _edit_manifest(_served(upstream), method="another")  # not the artifact that was copied
    short, upstream, _ = pair()
    shutil.copyfile(
        upstream.run_dir / "inputs" / "dev.parquet", upstream.run_dir / "inputs" / "train.parquet"
    )  # the files no longer list the rows of the run
    # The named task is not the run's own: only that comparison can see it, because this run's
    # config carries the named task's spec hash.
    own = passing.project.protected().holdout_state(TASK).frozen
    assert own is not None
    wrong_task, upstream, _ = pair(trained_spec_hash=own.spec_hash)
    shutil.rmtree(_served(wrong_task) / MEMBERS_DIR)
    _add_member(_served(wrong_task), _served(upstream), {"task": TASK, "run_id": upstream.run_id})
    edited, upstream, _ = pair()
    upstream_task = edited.project.paths().task_dir(UP) / "task.yaml"
    upstream_task.write_text(
        upstream_task.read_text("utf-8").replace("max_latency_ms: 500", "max_latency_ms: 501"),
        "utf-8",
    )
    other_spec = pair(trained_spec_hash="another")[0]
    # The upstream member of an upstream member is checked too.
    deep = make_bench(cutoff=CUTOFF)
    first = _upstream(tmp_path / "first", deep.project, train_dates=["2026-02-01"])
    second = _upstream(tmp_path / "second", deep.project, lock=False)
    _chain(second, first)
    _chain(deep, second)

    messages = {
        _refusal(bench.evaluate, bench.evaluations)
        for bench in [*faults, unknown, other, short, wrong_task, edited, other_spec, deep]
    }
    assert len(messages) == 1
    [message] = messages
    assert re.search(r"\d|row_|run_", message) is None
    assert reads == []  # a Classify holdout needs no row before the charge
    assert caplog.text == ""
    assert not (faults[0].project.protected().root / "logs").exists()

    # Promotion repeats the check.
    changed, upstream, _ = pair({"provenance": "real", "carved": True})
    changed.evaluate()
    (upstream.run_dir / "inputs" / "dev.parquet").unlink()
    assert _promotion_refusal(changed) == message

    _check_match_bound(tmp_path, message)


def test_req_007_54_upstream_must_be_champion(
    tmp_path: Path, make_bench: Callable[..., Bench]
) -> None:
    """REQ-007-54: promotion MUST refuse a chain unless each upstream member is the current
    champion of its task."""
    down = make_bench(provenance="real", carved=True, cutoff=CUTOFF)
    first = _upstream(tmp_path / "first", down.project)
    _chain(down, first)
    down.evaluate()
    first.evaluate()

    message = _promotion_refusal(down)  # the upstream task has no champion
    assert down.project.protected().champion(TASK) is None
    _promote(first)
    _promote(down)
    champion = down.project.protected().champion(TASK)
    assert champion is not None
    assert champion.run_id == down.run_id

    second = _upstream(tmp_path / "second", down.project, lock=False)
    second.evaluate()
    # The champion changes while the person reads the confirmation: checked again.
    tty = FakeTty(f"promote {down.run_id}\n", on_read=lambda: _promote(second))
    with pytest.raises(ScoringFailure) as late:
        promote(down.project, TASK, down.run_id, tty=tty)
    assert [error.message for error in late.value.errors] == [message]
    assert _promotion_refusal(down) == message  # another run is the champion now


def test_req_007_55_version_3_champion_predicts(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-55: a champion promoted from a version 3 report MUST still predict."""
    bench = make_bench(provenance="real", carved=True)
    # A version 3 artifact has neither key in its manifest.
    path = _served(bench) / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    del manifest["members"], manifest["output_kind"]
    path.write_bytes(canonical_json(manifest))
    report = bench.evaluate().data
    assert report is not None

    old = report.model_copy(
        update={"scorer_version": "3", "n_prior_evaluations": None, "scorer_hash": "version-3"}
    )
    old = old.model_copy(update={"report_id": report_id_for(old)})
    write_report(bench.run_dir, old)
    stored: dict[str, JsonValue] = json.loads((bench.run_dir / "report.json").read_bytes())
    for name in ("n_cases", "n_distinct_unit_values", "n_prior_evaluations"):
        del stored[name]
    (bench.run_dir / "report.json").write_text(json.dumps(stored), "utf-8")
    record_receipt(bench.project, old, sha256_file(bench.run_dir / "report.json"))
    bench.project.protected().insert_champion_with_audit(
        task=TASK,
        run_id=bench.run_id,
        report_id=old.report_id,
        spec_hash=old.lineage.task_spec_hash,
    )

    monkeypatch.setattr(
        predict_module, "load_predictor", lambda directory: bench.predictors[directory.name]
    )
    monkeypatch.setattr(
        predict_module, "run_default_checks", lambda _spec, items: [True] * len(items)
    )
    request = predict_module.PredictRequest(
        task=TASK, project=bench.project.root, input=json.dumps([bench.rows[0].input])
    )
    data = predict_module.run_predict(request).data
    assert isinstance(data, PredictSummary)
    assert (data.run_id, data.n_items, data.n_needs_review) == (bench.run_id, 1, 0)
