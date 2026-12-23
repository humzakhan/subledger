"""REQ-006-23 and 006-25. All data is synthetic."""

import shutil
import tempfile
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import sha256_file
from subledger.data import CarveRequest, CarveStep, carve
from subledger.storage import HoldoutRow, Project
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.testing.leakscan import scan
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)

TASK = "classify-expense"


class InterruptedCarveError(Exception):
    """Stands for a crash between two carve steps."""


def _stop_at(step: CarveStep):
    def checkpoint(reached: CarveStep) -> None:
        if reached == step:
            raise InterruptedCarveError

    return checkpoint


def _stray_row() -> HoldoutRow:
    return HoldoutRow(
        row_id="row_0000000000000000",
        input_hash="in_0000000000000000",
        group_key="in_0000000000000000",
        input={"description": "fictional"},
        label={"category": "meals"},
        provenance="synthetic",
    )


def _setup(tmp_path: Path, name: str) -> tuple[Project, Path, CarveRequest]:
    project = make_project(tmp_path, name=name)
    write_task(project)
    rows = synthetic_rows(40)
    for row in rows[34:]:  # the latest dates, so these are the holdout
        row["description"] = f"HOLDOUTONLY {row['description']}"
    source = write_csv(tmp_path / f"{name}.csv", rows)
    request = CarveRequest(task=TASK, file=source, provenance="synthetic")
    return project, source, request


def _interrupt(project: Project, request: CarveRequest, step: CarveStep) -> None:
    with pytest.raises(InterruptedCarveError):
        carve(project, request, scorer_hash="sc_stub", checkpoint=_stop_at(step))


def _code(project: Project, request: CarveRequest, environ: dict[str, str] | None = None):
    with pytest.raises(SubledgerError) as caught:
        carve(project, request, scorer_hash="sc_stub", environ=environ)
    return caught.value


def _assert_stray_rows_refused(tmp_path: Path) -> None:
    # Rows that are already in the protected store are never locked unchecked.
    project, source, request = _setup(tmp_path, "stray")
    store = project.protected()
    store.holdout_append(TASK, [_stray_row()])
    assert _code(project, request).code is ErrorCode.E_VALIDATION
    assert store.carve_record(TASK) is None
    assert source.is_file()

    project, source, request = _setup(tmp_path, "appended")
    store = project.protected()
    _interrupt(project, request, "recorded")
    store.holdout_append(TASK, [_stray_row()])
    resumed = _code(project, request.model_copy(update={"resume": True}))
    assert resumed.code is ErrorCode.E_VALIDATION
    assert source.is_file()
    assert not store.holdout_state(TASK).locked


def _assert_resume_refusals(tmp_path: Path) -> None:
    """A second pending record, an agent resume of real data, an unknown provenance."""
    project, source, request = _setup(tmp_path, "twice")
    _interrupt(project, request, "recorded")
    with pytest.raises(SubledgerError) as second:
        project.protected().begin_carve(
            TASK, source_name=source.name, source_sha256="0" * 64, ds_id="ds_0", context={}
        )
    assert second.value.code is ErrorCode.E_HOLDOUT_NOT_LOCKED

    project, source, request = _setup(tmp_path, "agent-resume")
    _interrupt(project, request.model_copy(update={"provenance": "real"}), "recorded")
    resume = request.model_copy(update={"provenance": "real", "resume": True})
    refusal = _code(project, resume, {"SUBLEDGER_AGENT": "1"})
    assert refusal.code is ErrorCode.E_APPROVAL_REQUIRED
    assert source.is_file()
    assert not project.protected().holdout_state(TASK).locked

    con = project.protected().connect()
    with con:
        con.execute(
            "UPDATE meta SET value = replace(value, '\"real\"', '\"other\"') WHERE key = ?",
            (f"carve:{TASK}",),
        )
    con.close()
    unknown = _code(project, resume, {"SUBLEDGER_AGENT": "1"})
    assert unknown.code is ErrorCode.E_VALIDATION
    assert "unknown provenance" in unknown.message
    assert source.is_file()


def test_req_006_23_carve_seals_source_and_keeps_holdout_protected(tmp_path: Path) -> None:
    """REQ-006-23: pending row first, holdout rows only in the protected store, source sealed
    then deleted, lock last; a failure before the delete leaves the source and no lock."""
    project, source, request = _setup(tmp_path, "early")
    store = project.protected()
    for step in ("recorded", "staged", "sealed"):
        current = request.model_copy(update={"resume": step != "recorded"})
        _interrupt(project, current, step)
        record = store.carve_record(TASK)
        assert record is not None
        assert record.state == "pending"
        assert record.source_sha256 == sha256_file(source)
        assert not store.holdout_state(TASK).locked

    with pytest.raises(SubledgerError) as wrong:
        store.seal_source(TASK, source, "0" * 64)
    assert "source_digest_mismatch" in wrong.value.message

    _assert_stray_rows_refused(tmp_path)

    project, source, request = _setup(tmp_path, "full")
    store = project.protected()
    digest = sha256_file(source)
    seen: list[tuple[str, bool]] = []
    outcome = carve(
        project,
        request,
        scorer_hash="sc_stub",
        checkpoint=lambda step: seen.append((step, store.holdout_state(TASK).locked)),
    )

    assert seen == [(s, False) for s in ("recorded", "staged", "sealed", "deleted", "moved")]
    assert not source.exists()
    assert store.sealed_matches(TASK) is True
    assert sha256_file(store.root / "sealed" / TASK / source.name) == digest
    assert len(store.holdout_read(TASK)) == 6
    assert scan(project.root, ["HOLDOUTONLY"]) == []
    state = store.holdout_state(TASK)
    assert state.locked
    assert state.frozen is not None
    assert state.frozen.scorer_hash == "sc_stub"
    assert outcome.data is not None
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    assert state.frozen.privacy_class == "local_only"
    assert state.frozen.spec_hash == spec_hash(spec)
    assert state.frozen.project_id == project.config.project_id
    assert state.frozen.dataset_id == outcome.data.ds_id
    assert state.frozen.split["cutoff"] == {"dev_cut": "2026-01-29", "holdout_cut": "2026-02-04"}
    con = store.connect()
    (salt,) = con.execute("SELECT value FROM meta WHERE key = 'salt'").fetchone()
    con.close()
    assert scan(project.root, [salt], stdout=outcome.model_dump_json()) == []


def test_req_006_25_carve_resume_and_agent_real_refused(tmp_path: Path) -> None:
    """REQ-006-25: an interrupted carve stays pending and unlocked, resume completes it or
    stops on a digest mismatch, and an agent cannot carve real data."""
    for step in ("recorded", "staged", "sealed", "deleted", "moved"):
        project, source, request = _setup(tmp_path, step)
        store = project.protected()
        _interrupt(project, request, step)

        state = store.holdout_state(TASK)
        assert (state.carve_state, state.locked) == ("pending", False)
        with pytest.raises(SubledgerError) as refused:
            store.check_binding(TASK, privacy_class="local_only")
        assert refused.value.code is ErrorCode.E_HOLDOUT_NOT_LOCKED
        assert _code(project, request).code is ErrorCode.E_HOLDOUT_NOT_LOCKED

        outcome = carve(project, request.model_copy(update={"resume": True}), scorer_hash="sc_stub")

        assert outcome.data is not None
        assert outcome.data.n_holdout == 6
        assert not source.exists()
        assert store.holdout_state(TASK).carve_state == "complete"
        assert len(store.holdout_read(TASK)) == 6
        dataset = project.paths().dataset_dir(TASK, outcome.data.ds_id)
        assert [path.name for path in dataset.parent.iterdir()] == [dataset.name]

    project, source, request = _setup(tmp_path, "changed")
    _interrupt(project, request, "sealed")
    source.write_text(source.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    error = _code(project, request.model_copy(update={"resume": True}))
    assert error.code is ErrorCode.E_VALIDATION
    assert "source_digest_mismatch" in error.message
    assert source.is_file()
    assert not project.protected().holdout_state(TASK).locked

    _assert_resume_refusals(tmp_path)

    project, source, request = _setup(tmp_path, "agent")
    real = request.model_copy(update={"provenance": "real"})
    refusal = _code(project, real, {"SUBLEDGER_AGENT": "1"})
    assert refusal.code is ErrorCode.E_APPROVAL_REQUIRED
    assert source.is_file()
    assert project.protected().carve_record(TASK) is None


def test_req_006_23_no_copy_of_the_source_stays_under_the_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-006-23: holdout rows never enter the project directory (SPEC-006, RISK-02). No
    scratch copy of the source is written, so none is left when a removal fails."""
    project, source, request = _setup(tmp_path, "copy")
    # The column is not mapped, so no dataset holds it: a hit is a copy of the source.
    write_csv(source, [{**row, "note": "RAWSOURCE"} for row in synthetic_rows(40)])
    temporary = tmp_path / "temporary"
    temporary.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temporary))

    def keep(path: str, ignore_errors: bool = False) -> None:
        """A removal that fails, as on Windows while another program reads the file."""

    monkeypatch.setattr(shutil, "rmtree", keep)
    before = set(project.root.rglob("*"))

    outcome = carve(project, request, scorer_hash="sc_stub")

    assert outcome.data is not None
    assert not source.exists()
    assert scan(project.root, ["RAWSOURCE"]) == []
    assert list(temporary.iterdir()) == []
    dataset = project.root / "data" / TASK
    lock = project.root / ".subledger" / "lock"
    written = set(project.root.rglob("*")) - before
    assert [p for p in written if p != lock and not p.is_relative_to(dataset)] == []
