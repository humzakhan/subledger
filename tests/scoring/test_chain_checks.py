"""The checks on a chain before the charge (SPEC-007 section 1.2b, ADR-028).

SYNTHETIC: every task, row, date and artifact is made up. Rows marked `real` only exercise the
built-in predictor rule. The chains are fixtures: members written beside a test artifact.
"""

import json
import re
import shutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from functools import partial
from importlib.metadata import EntryPoint
from pathlib import Path
from typing import Final

import duckdb
import pytest
from pydantic import JsonValue

from subledger.api import predict as predict_module
from subledger.api.models import PredictSummary
from subledger.backends import builtin_predictors, installed
from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    verify_manifest,
)
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_file
from subledger.pipelines.chain import load_chain_predictor
from subledger.scoring import evaluator
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.scoring.quota import Charge, charge_quota
from subledger.scoring.receipt import record_receipt
from subledger.scoring.report import report_id_for, write_report
from subledger.storage.project import Project
from subledger.storage.protected import ProtectedStore
from tests.scoring.conftest import (
    CUTOFF,
    LABELS,
    TASK,
    Bench,
    FakeTty,
    Setup,
    Stub,
    build_bench,
    write_artifact,
)
from tests.scoring.match_bench import SERVING as MATCH_SERVING
from tests.scoring.match_bench import TASK as TASK_OF_MATCH
from tests.scoring.match_bench import MatchBench, build_match_bench

UP: Final = "categorise"
SERVING: Final = "tfidf_logreg"
CHANGED: Final = "The artifact changed after it was checked."
EARLIEST: Final = "2025-12-20"  # the earliest record of the Match holdout in these tests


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


def _refusal(
    evaluate: Callable[[], object],
    charged: Callable[[], object],
    code: ErrorCode = ErrorCode.E_VALIDATION,
) -> str:
    """The message of a refused evaluation, after checking that the quota did not move."""
    before = charged()
    with pytest.raises(SubledgerError) as refused:
        evaluate()
    assert refused.value.code is code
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


def _use_up(bench: Bench | MatchBench, task: str = TASK) -> None:
    """Fill the quota of the task's holdout without scoring anything."""
    store = bench.project.protected()
    holdout_hash = store.holdout_state(task).holdout_hash
    assert holdout_hash is not None
    charge = Charge(task, "run_other", "synthetic", holdout_hash, "synthetic")
    for _ in range(store.controls().holdout_eval_quota):
        charge_quota(store, charge, "2026-01-01T00:00:00Z")


def _check_used_up(benches: Sequence[Bench], reads: list[str]) -> None:
    """A used-up quota is refused first, so no check reads a row (REQ-007-03)."""
    reads.clear()
    for bench in benches:
        _use_up(bench)
        _refusal(bench.evaluate, bench.evaluations, ErrorCode.E_HOLDOUT_QUOTA)
    assert reads == []


def _deep_chain(tmp_path: Path, make_bench: Callable[..., Bench]) -> Bench:
    """A chain whose upstream model holds a model of a run with a late row."""
    deep = make_bench(cutoff=CUTOFF)
    first = _upstream(tmp_path / "first", deep.project, train_dates=["2026-02-01"])
    second = _upstream(tmp_path / "second", deep.project, lock=False)
    _chain(second, first)
    _chain(deep, second)
    return deep


def _late_comparator(tmp_path: Path, make_bench: Callable[..., Bench]) -> Bench:
    """A comparator holds a model of a run with a late row; the served artifact has no member."""
    bench = make_bench(cutoff=CUTOFF)
    late = _upstream(tmp_path / "beside", bench.project, train_dates=["2026-02-01"])
    run = {"task": UP, "run_id": late.run_id}
    _add_member(_served(bench, "majority"), _served(late), run)
    return bench


def _check_load_faults(tmp_path: Path, make_bench: Callable[..., Bench], message: str) -> None:
    """With an upstream member, a fault after the check and before the charge reads like a failed
    check. Without one, the fault keeps its own error."""
    fault = SubledgerError(ErrorCode.E_BACKEND_UNAVAILABLE, "no such predictor: synthetic")

    def missing(directory: Path) -> Stub:
        raise fault

    def crash(directory: Path) -> Stub:
        raise RuntimeError("synthetic loader fault")

    chained = make_bench(cutoff=CUTOFF)
    _chain(chained, _upstream(tmp_path / "up", chained.project))
    for load in (missing, crash):
        score = partial(eval_run, chained.project, TASK, chained.run_id, load=load)
        assert _refusal(score, chained.evaluations) == message
    (chained.run_dir / "inputs" / "train.parquet").write_bytes(b"not a parquet file")
    assert _refusal(chained.evaluate, chained.evaluations) == message

    plain = make_bench()
    with pytest.raises(SubledgerError) as kept:
        eval_run(plain.project, TASK, plain.run_id, load=missing)
    assert kept.value is fault
    assert plain.evaluations() == []


def _redate(run_dir: Path, old: str, new: str) -> None:
    """Change a date in the train file and keep every row ID, so `dataset_hash` still matches."""
    path = run_dir / "inputs" / "train.parquet"
    with duckdb.connect() as db:
        db.execute("CREATE TABLE rows AS SELECT * FROM read_parquet(?)", [str(path)])
        db.execute("UPDATE rows SET input_json = replace(input_json, ?, ?)", [old, new])
        db.execute(f"COPY rows TO '{path}' (FORMAT parquet)")


def _trained_on(directory: Path, dataset_hash: str) -> None:
    trained = {"dataset_hash": dataset_hash, "n_train": 1, "n_dev": 10, "dev_correct": 10}
    _edit_manifest(directory, trained_on=trained)


def _shadow_local_cpu(patch: pytest.MonkeyPatch) -> None:
    """A second installed package puts its own loader behind the name `local-cpu`."""
    real = installed.entry_points

    def two_loaders(**select: str) -> Sequence[EntryPoint]:
        found = list(real(**select))
        if select["group"] == builtin_predictors.PREDICTOR_GROUP:
            found.append(EntryPoint("local-cpu", "foreign.module:load", select["group"]))
        return found

    patch.setattr(installed, "entry_points", two_loaders)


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
    reads = _count_reads(monkeypatch)
    messages = {refused(bench) for bench in (served, comparator, member)}
    assert reads == []  # a holdout with only real rows needs no read to know it has one
    messages.add(refused(mixed))
    assert reads == [TASK]
    assert len(messages) == 1
    assert loaded == []  # no loader ran
    assert not (served.run_dir / "report.json").exists()

    # A holdout that is fully synthetic may use any installed predictor.
    synthetic = make_bench()
    _edit_manifest(_served(synthetic), predictor="fake")
    reads.clear()
    synthetic.evaluate()
    assert len(synthetic.evaluations()) == 1
    assert reads == [TASK, TASK]  # the flag before the charge, then the scoring read

    # Another installed package puts its loader behind a built-in name.
    shadowed = make_bench(provenance="real")
    with monkeypatch.context() as patch:
        _shadow_local_cpu(patch)
        assert refused(shadowed) in messages

    # A used-up quota is refused first, so no check reads a row, whatever the predictor.
    builtin = make_bench(n_real=1)
    all_synthetic = make_bench()
    _edit_manifest(_served(all_synthetic), predictor="fake")
    _check_used_up([mixed, served, builtin, all_synthetic], reads)

    # Promotion repeats the check: a comparator is not bound by the receipt.
    promoted = make_bench(provenance="real", carved=True)
    promoted.evaluate()
    _edit_manifest(_served(promoted, "majority"), predictor="fake")
    assert _promotion_refusal(promoted) in messages
    assert promoted.project.protected().champion(TASK) is None


def _match_chain(down: MatchBench, run_dir: Path, rung: str, task: str, run_id: str) -> None:
    """Make the serving artifact of `down` hold a copy of the artifact `rung` of an upstream run."""
    served = down.run_dir / "artifacts" / MATCH_SERVING
    _add_member(served, run_dir / "artifacts" / rung, {"task": task, "run_id": run_id})


def _check_match_bound(
    tmp_path: Path, message: str, reads: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """A Match holdout is bounded by its earliest record, not by the date of that case. The carve
    stored that date, so the check reads no row and returns it nowhere."""
    for name, day, stored in (
        ("late", "2025-12-25", True),
        ("unstored", "2025-12-19", False),
        ("early", "2025-12-19", True),
        ("spent", "2025-12-25", True),
    ):
        match = build_match_bench(tmp_path / name, early=EARLIEST, stored_first=stored)
        upstream = _upstream(tmp_path / f"up_{name}", match.project, train_dates=[day])
        _match_chain(match, upstream.run_dir, SERVING, UP, upstream.run_id)
        reads.clear()
        if name == "early":
            result = match.evaluate()
            assert reads == [TASK_OF_MATCH]  # the scoring read and no other
            report = (match.run_dir / "report.json").read_text("utf-8")
            markdown = (match.run_dir / "report.md").read_text("utf-8")
            for text in (result.model_dump_json(), report, markdown, caplog.text):
                assert EARLIEST not in text
                assert "first_record" not in text
            continue
        if name == "spent":
            _use_up(match, TASK_OF_MATCH)
            _refusal(match.evaluate, match.evaluations, ErrorCode.E_HOLDOUT_QUOTA)
        else:
            assert _refusal(match.evaluate, match.evaluations) == message
        assert reads == []


def _check_match_upstream(tmp_path: Path, message: str, reads: list[str]) -> None:
    """An upstream Match run: every record of every train case is dated and early enough."""
    days: tuple[tuple[str, str | None], ...] = (
        ("accepted", "2025-12-31"),
        ("late", "2026-01-01"),
        ("undated", None),
        ("edited", "2025-12-31"),
    )
    for name, day in days:
        down = build_match_bench(tmp_path / name)
        upstream = build_match_bench(
            tmp_path / f"up_{name}",
            project=down.project,
            task="earlier-transfers",
            train_days=("2025-11-01", day),
        )
        _match_chain(down, upstream.run_dir, MATCH_SERVING, "earlier-transfers", upstream.run_id)
        if name == "edited":  # an earlier date, so only the row ID can show it
            _redate(upstream.run_dir, "2025-11-01", "2025-10-01")
        reads.clear()
        if name == "accepted":
            down.evaluate()
            assert reads == [TASK_OF_MATCH]
            continue
        assert _refusal(down.evaluate, down.evaluations) == message
        assert reads == []


def _check_rows(tmp_path: Path, make_bench: Callable[..., Bench]) -> None:
    """Check 3 of section 1.2b: each model was trained on the rows that its run names."""
    served = make_bench()
    _trained_on(_served(served), "dh_other")
    comparator = make_bench()
    _trained_on(_served(comparator, "majority"), "dh_other")
    foreign = make_bench()
    other = tmp_path / "other_rows"
    shutil.copytree(_served(foreign, "majority"), other)
    _trained_on(other, "dh_other")
    _add_member(_served(foreign), other, None)
    # A model copied from another run that does not say so.
    silent = make_bench(cutoff=CUTOFF)
    source = _upstream(tmp_path / "silent", silent.project)
    _add_member(_served(silent), _served(source), None)
    messages = {
        _refusal(bench.evaluate, bench.evaluations)
        for bench in (served, comparator, foreign, silent)
    }
    assert len(messages) == 1
    assert re.search(r"\d|dh_|run_", messages.pop()) is None
    own = make_bench()
    _add_member(_served(own), _served(own, "majority"), None)
    own.evaluate()

    # A member with `upstream` has the rows of that run, and so has each member that it holds.
    for name, holder, nested, allowed in (
        ("stale", "dh_other", None, False),
        ("inner_stale", None, "dh_other", False),
        ("inner", None, None, True),
    ):
        down = make_bench(cutoff=CUTOFF)
        upstream = _upstream(tmp_path / name, down.project)
        inner = tmp_path / f"{name}_member"
        shutil.copytree(_served(upstream, "majority"), inner)
        if nested is not None:
            _trained_on(inner, nested)
        _add_member(_served(upstream), inner, None)
        if holder is not None:
            _trained_on(_served(upstream), holder)
        _chain(down, upstream)
        if allowed:
            down.evaluate()
        else:
            _refusal(down.evaluate, down.evaluations)


def _check_load(
    tmp_path: Path, make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Check 4 of section 1.2b: a manifest swapped after the check is refused before any import."""
    imported: list[str] = []

    def load(point: EntryPoint) -> object:
        imported.append(point.name)
        raise AssertionError(point.name)

    monkeypatch.setattr(EntryPoint, "load", load)

    # Swapped between the check and the load of the scorer.
    swapped = make_bench()
    real_decision = evaluator.load_decision

    def swap_then_decide(directory: Path) -> object:
        _edit_manifest(directory, method="swapped")
        return real_decision(directory)

    with monkeypatch.context() as patch:
        patch.setattr(evaluator, "load_decision", swap_then_decide)
        score = lambda: eval_run(swapped.project, TASK, swapped.run_id)  # noqa: E731
        assert _refusal(score, swapped.evaluations) == CHANGED

    # A member swapped between its verification and the check of the chain.
    nested = make_bench(n_real=1)
    member = tmp_path / "swapped_member"
    shutil.copytree(_served(nested, "majority"), member)
    _edit_manifest(member, predictor="fake")
    _add_member(_served(nested), member, None)
    real_verify = evaluator.verify_manifest

    def verify_then_swap(directory: Path) -> ArtifactManifest:
        manifest = real_verify(directory)
        if manifest.members:
            _edit_manifest(directory / MEMBERS_DIR / "model", predictor="local-cpu")
        return manifest

    with monkeypatch.context() as patch:
        patch.setattr(evaluator, "verify_manifest", verify_then_swap)
        assert _refusal(nested.evaluate, nested.evaluations) == CHANGED

    # A member of a chain, swapped before the chain loads it.
    chain_dir = tmp_path / "chain"
    write_artifact(chain_dir, "majority", 0.5, LABELS)
    step = {
        "step": "output",
        "uses": "apply.classifier@1",
        "config": {},
        "models": {"model": "model"},
    }
    (chain_dir / "chain.json").write_bytes(canonical_json({"steps": [step]}))
    decision = json.loads((chain_dir / MANIFEST_FILE).read_bytes())["files"]
    listed = {
        "path": "chain.json",
        "sha256": sha256_file(chain_dir / "chain.json"),
        "bytes": (chain_dir / "chain.json").stat().st_size,
    }
    _edit_manifest(chain_dir, predictor="chain", files=[*decision, listed])
    source = tmp_path / "chain_member"
    write_artifact(source, "majority", 0.5, LABELS)
    target = _add_member(chain_dir, source, None)
    checked = verify_manifest(chain_dir)
    _edit_manifest(target, method="swapped")  # still a built-in predictor
    with pytest.raises(SubledgerError) as refused:
        load_chain_predictor(chain_dir, checked)
    assert refused.value.message == CHANGED
    assert imported == []


def test_req_007_53_upstream_dates_are_checked(
    tmp_path: Path,
    make_bench: Callable[..., Bench],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-007-53: `eval.run` MUST refuse, before the quota charge, a chain with an upstream member
    that fails check 2, 3 or 4 of section 1.2b, and the message MUST be the same for every date
    fault."""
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
    redated, upstream, _ = pair()  # an earlier date, so only the row ID can show it
    _redate(upstream.run_dir, "2025-11-01", "2025-10-01")
    # The upstream member of an upstream member is checked too.
    deep = _deep_chain(tmp_path, make_bench)
    beside = _late_comparator(tmp_path, make_bench)

    messages = {
        _refusal(bench.evaluate, bench.evaluations)
        for bench in [
            *faults,
            unknown,
            other,
            short,
            wrong_task,
            edited,
            other_spec,
            redated,
            deep,
            beside,
        ]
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

    # Whatever the upstream date.
    _check_used_up([pair(train_dates=[day])[0] for day in ("2025-12-31", "2026-03-01")], reads)

    _check_match_bound(tmp_path, message, reads, caplog)
    _check_match_upstream(tmp_path / "match_up", message, reads)
    _check_rows(tmp_path / "rows", make_bench)
    _check_load(tmp_path / "load", make_bench, monkeypatch)
    _check_load_faults(tmp_path / "faults", make_bench, message)
    assert caplog.text == ""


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
