"""REQ-001-20, 001-26, 001-27, 001-28, 001-31, 001-32, 001-43. All data is synthetic."""

import shutil
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from typing import Literal

import platformdirs
import pytest

import subledger
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id
from subledger.core.types import JsonValue
from subledger.storage import (
    FrozenControls,
    HoldoutRow,
    Project,
    ProtectedControls,
    ProtectedStore,
    Receipt,
    SplitKeys,
)
from subledger.storage.binding import binding_path, read_binding, user_cache_dir, user_data_dir
from subledger.testing.project import make_project

TASK = "classify-expense"


def _row(number: int, provenance: Literal["real", "synthetic"] = "synthetic") -> HoldoutRow:
    return HoldoutRow(
        row_id=f"row_{number:016x}",
        input_hash=f"in_{number:016x}",
        group_key=f"in_{number:016x}",
        input={"description": "fictional"},
        label={"category": "meals"},
        provenance=provenance,
    )


def _frozen(project: Project, **changes: str) -> FrozenControls:
    fields: dict[str, str] = {
        "spec_hash": "ts_0",
        "scorer_hash": "sc_stub",
        "project_id": project.config.project_id,
        "task": TASK,
        "privacy_class": "local_only",
        "dataset_id": "ds_0",
        **changes,
    }
    return FrozenControls.model_validate(
        {"gate": {"min_units": 1}, "metric": {"primary": "macro_f1"}, "split": {}, **fields}
    )


def _raises(code: ErrorCode, call: object) -> None:
    assert callable(call)
    with pytest.raises(SubledgerError) as caught:
        call()
    assert caught.value.code is code


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no POSIX mode bits")
def test_req_001_20_modes_0600_0700(tmp_path: Path) -> None:
    """REQ-001-20: every protected file MUST be 0600 and every directory 0700."""
    project = make_project(tmp_path)
    store = project.protected()
    source = tmp_path / "source.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    source.chmod(0o644)
    digest = __import__("hashlib").sha256(source.read_bytes()).hexdigest()

    store.begin_carve(
        TASK, source_name="source.csv", source_sha256=digest, ds_id="ds_0", context={}
    )
    store.stage_holdout(TASK, [_row(1)])
    store.seal_source(TASK, source, digest)
    store.promote_holdout(TASK, content_id("hh", [_row(1).row_id]))
    store.holdout_append(TASK, [_row(2)])
    store.holdout_write_predictions(TASK, "run_0", [{"label": "meals"}])
    store.write_outputs(TASK, "ref_0", [{"label": "meals"}])
    store.write_traceback("synthetic traceback")
    store.holdout_lock(TASK, _frozen(project))

    modes = {
        path.relative_to(store.root).as_posix(): (path.is_dir(), path.stat().st_mode & 0o777)
        for path in [store.root, *store.root.rglob("*")]
    }
    assert f"sealed/{TASK}/source.csv" in modes
    assert f"outputs/{TASK}/ref_0.jsonl" in modes
    assert modes["logs"] == (True, 0o700)
    assert [entry for name, entry in modes.items() if name.startswith("logs/")] == [(False, 0o600)]
    assert {
        name: mode for name, (is_dir, mode) in modes.items() if mode != 0o600 and not is_dir
    } == {}
    assert {name: mode for name, (is_dir, mode) in modes.items() if mode != 0o700 and is_dir} == {}


def test_req_001_26_append_after_lock_refused(tmp_path: Path) -> None:
    """REQ-001-26: append after lock MUST raise E_HOLDOUT_LOCKED and leave rows.jsonl
    byte-identical, and holdout_lock is callable once per task."""
    project = make_project(tmp_path)
    store = project.protected()
    store.holdout_append(TASK, [_row(1)])
    state = store.holdout_lock(TASK, _frozen(project))
    rows_file = store.root / "holdout" / TASK / "rows.jsonl"
    before = rows_file.read_bytes()

    assert state.locked
    assert state.n_rows == 1
    _raises(ErrorCode.E_HOLDOUT_LOCKED, lambda: store.holdout_append(TASK, [_row(2)]))
    _raises(ErrorCode.E_HOLDOUT_LOCKED, lambda: store.holdout_lock(TASK, _frozen(project)))
    assert rows_file.read_bytes() == before


def test_req_001_27_evidence_from_provenance(tmp_path: Path) -> None:
    """REQ-001-27: evidence is smoke with any synthetic row, real when all are real, else empty."""
    store = make_project(tmp_path).protected()

    assert store.holdout_state(TASK).evidence == "empty"
    store.holdout_append(TASK, [_row(1, "real")])
    assert store.holdout_state(TASK).evidence == "real"
    store.holdout_append(TASK, [_row(2, "synthetic")])
    assert store.holdout_state(TASK).evidence == "smoke"


def test_req_001_28_only_storage_touches_protected_paths() -> None:
    """REQ-001-28: no module outside storage/ opens protected paths or imports platformdirs."""
    package = Path(subledger.__file__).parent
    offenders = [
        (path.relative_to(package).as_posix(), needle)
        for path in sorted(package.rglob("*.py"))
        # `storage` owns the paths; `testing` (test-only) passes `protected_home` to init.
        if path.relative_to(package).parts[0] not in {"storage", "testing"}
        for needle in ("protected_home", "holdout/", "sealed/", "platformdirs")
        if needle in path.read_text(encoding="utf-8")
    ]
    assert offenders == []


def test_req_001_31_binding_record_reopen_and_exchanged_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-001-31: the store is found only through the binding record; a mismatch or a missing
    part is E_VALIDATION and creates nothing."""
    custom = tmp_path / "custom-home"
    monkeypatch.setenv("SUBLEDGER_PROTECTED_HOME", str(custom))
    first = Project.init(tmp_path / "first", "first")
    second = Project.init(tmp_path / "second", "second")
    assert first.protected().root == custom / first.config.project_id
    assert binding_path(first.root).is_file()
    assert not binding_path(first.root).is_relative_to(first.root)
    _raises(
        ErrorCode.E_VALIDATION,
        lambda: Project.init(tmp_path / "in", "in", protected_home=tmp_path / "in" / "p"),
    )
    assert not (tmp_path / "in").exists()

    monkeypatch.delenv("SUBLEDGER_PROTECTED_HOME")
    script = (
        "import sys; from pathlib import Path; from subledger.storage import Project; "
        "print(Project.open(Path(sys.argv[1])).protected().root)"
    )
    done = subprocess.run(
        [sys.executable, "-c", script, str(first.root)], capture_output=True, text=True, check=True
    )
    assert done.stdout.strip() == str(first.protected().root)

    first_toml = first.root / "project.toml"
    second_toml = second.root / "project.toml"
    first_text = first_toml.read_text(encoding="utf-8")
    second_text = second_toml.read_text(encoding="utf-8")
    ids = (first.config.project_id, second.config.project_id)
    first_toml.write_text(first_text.replace(ids[0], ids[1]), encoding="utf-8")
    second_toml.write_text(second_text.replace(ids[1], ids[0]), encoding="utf-8")
    _raises(ErrorCode.E_VALIDATION, lambda: Project.open(first.root))
    _raises(ErrorCode.E_VALIDATION, lambda: Project.open(second.root))
    first_toml.write_text(first_text, encoding="utf-8")
    second_toml.write_text(second_text, encoding="utf-8")

    outer = tmp_path / "outer"
    _raises(ErrorCode.E_VALIDATION, lambda: Project.init(outer / "in", "in", protected_home=outer))
    assert not outer.exists()
    third = Project.init(tmp_path / "third", "third")
    con = third.protected().connect()
    con.execute("DROP TABLE frozen")
    con.close()
    _raises(ErrorCode.E_VALIDATION, lambda: Project.open(third.root))

    shutil.rmtree(first.protected().root)
    _raises(ErrorCode.E_VALIDATION, lambda: Project.open(first.root))
    assert not first.protected().root.exists()
    binding_path(second.root).unlink()
    _raises(ErrorCode.E_VALIDATION, lambda: Project.open(second.root))


def test_req_001_32_controls_and_frozen_gate_in_protected_store(tmp_path: Path) -> None:
    """REQ-001-32: controls live in the protected store, the lock freezes gate and binding, and
    check_binding raises E_PRIVACY_REFUSED or E_VALIDATION on a mismatch."""
    controls = ProtectedControls(
        budget_total_micro_usd=5_000_000, holdout_eval_quota=3, min_cell_size=7
    )
    project = Project.init(
        tmp_path / "p", "p", protected_home=tmp_path / "protected", controls=controls
    )
    store: ProtectedStore = project.protected()
    assert store.controls() == controls
    toml_text = (project.root / "project.toml").read_text(encoding="utf-8")
    assert not any(word in toml_text for word in ("budget", "quota", "min_cell"))

    _raises(
        ErrorCode.E_HOLDOUT_NOT_LOCKED,
        lambda: store.check_binding(TASK, privacy_class="local_only"),
    )
    frozen = _frozen(project)
    store.holdout_lock(TASK, frozen)
    assert Project.open(project.root).protected().holdout_state(TASK).frozen == frozen

    store.check_binding(TASK, privacy_class="local_only", dataset_id="ds_0")
    for other in ("public", "cloud_allowed"):
        _raises(
            ErrorCode.E_PRIVACY_REFUSED,
            lambda other=other: store.check_binding(TASK, privacy_class=other),
        )
    _raises(
        ErrorCode.E_VALIDATION,
        lambda: store.check_binding(TASK, privacy_class="local_only", dataset_id="ds_1"),
    )
    con = store.connect()
    with con:
        con.execute("UPDATE frozen SET project_id = 'prj_0000000000000000'")
    con.close()
    _raises(ErrorCode.E_VALIDATION, lambda: store.check_binding(TASK, privacy_class="local_only"))


# SPEC-007 section 1.6, the M1 tables.
_M1_COLUMNS = {
    "approvals": ["seq", "record_sha256", "task", "run_id", "report_id", "confirmed_at"],
    "receipts": [
        "report_id",
        "task",
        "run_id",
        "project_id",
        "holdout_hash",
        "scorer_hash",
        "report_sha256",
        "artifact_sha256",
        "threshold",
        "created_at",
    ],
}


def _dump(store: ProtectedStore) -> dict[str, tuple[list[str], list[object]]]:
    """Every table: its columns and its rows."""
    with closing(store.connect()) as db:
        names = [
            row[0]
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        ]
        return {
            name: (
                [column[1] for column in db.execute(f"PRAGMA table_info({name})")],
                db.execute(f"SELECT * FROM {name}").fetchall(),  # noqa: S608 - own table names
            )
            for name in names
        }


def test_req_001_43_new_tables_and_upgrade(tmp_path: Path) -> None:
    """REQ-001-43: The protected schema MUST add the `approvals` and `receipts` tables of SPEC-007
    section 1.6, and opening a store of an earlier version MUST add them without changing an
    existing row."""
    project = make_project(tmp_path / "project")
    store = project.protected()
    assert {name: _dump(store)[name][0] for name in _M1_COLUMNS} == _M1_COLUMNS

    # Turn it into an M0 store with rows in it.
    with closing(store.connect()) as db, db:
        db.execute("DROP TABLE approvals")
        db.execute("DROP TABLE receipts")
        db.execute(
            "INSERT INTO champions (task, run_id, report_id, spec_hash, promoted_at) "
            "VALUES ('t', 'run_0', 'rp_0', 'ts_0', '2026-01-01T00:00:00Z')"
        )
    before = _dump(store)

    reopened = ProtectedStore.open(read_binding(project.root))
    after = _dump(reopened)
    assert {name: after[name] for name in before} == before
    assert {name: after[name] for name in _M1_COLUMNS} == {
        name: (columns, []) for name, columns in _M1_COLUMNS.items()
    }


def test_req_006_15_filter_excluded_picks_the_key_of_the_frozen_split(tmp_path: Path) -> None:
    """REQ-006-15 (store method): `ProtectedStore.filter_excluded` returns booleans only. The
    caller gives every split key of a row, so it cannot send the key of another split method."""
    shares: dict[str, JsonValue] = {"train": 70, "dev": 15, "holdout": 15}
    cutoff: dict[str, JsonValue] = {"holdout_cut": "2026-06-01", "dev_cut": "2026-04-01"}

    def store_frozen_with(method: str) -> ProtectedStore:
        project = make_project(tmp_path / method)
        split = {**shares, "method": method, "cutoff": cutoff if method == "time" else None}
        store = project.protected()
        store.holdout_lock(TASK, _frozen(project).model_copy(update={"split": split}))
        return store

    def pair(store: ProtectedStore) -> tuple[str, str]:
        """One key that the store sends to the holdout, and one that it does not."""
        keys = [f"key-{number}" for number in range(200)]
        return (
            next(key for key in keys if store.bucket(key) >= 85),
            next(key for key in keys if store.bucket(key) < 85),
        )

    for method in ("group", "random"):
        store = store_frozen_with(method)
        held, kept = pair(store)
        rows = [
            SplitKeys(row_id=kept, group_key=held, time="2026-07-01"),
            SplitKeys(row_id=held, group_key=kept, time=None),
        ]
        expected = [True, False] if method == "group" else [False, True]
        assert store.filter_excluded(TASK, rows) == expected

    store = store_frozen_with("time")
    rows = [
        SplitKeys(row_id="row_a", group_key="in_a", time="2026-06-01"),
        SplitKeys(row_id="row_b", group_key="in_b", time="2026-05-31"),
    ]
    assert store.filter_excluded(TASK, rows) == [True, False]
    undated = [SplitKeys(row_id="row_c", group_key="in_c", time=None)]
    _raises(ErrorCode.E_VALIDATION, lambda: store.filter_excluded(TASK, undated))


def test_req_010_14_user_cache_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-010-14 (path helper): The cache is `$SUBLEDGER_MODEL_CACHE` when set, otherwise
    `user_cache_dir("subledger")/models` from `storage`."""
    local = tmp_path / "cache-home"
    for name in ("LOCALAPPDATA", "WIN_PD_OVERRIDE_LOCAL_APPDATA", "XDG_CACHE_HOME"):
        monkeypatch.setenv(name, str(local))
    assert user_cache_dir("subledger") == Path(platformdirs.user_cache_dir("subledger"))
    assert user_cache_dir("subledger").is_relative_to(local)
    assert user_cache_dir("subledger") != user_data_dir()


def test_req_001_43_receipts_keyed_by_report_and_run(tmp_path: Path) -> None:
    """REQ-001-43, SPEC-007 section 1.6: identical runs share a `report_id`, so receipts are keyed
    by `(report_id, run_id)`, and each fresh score replaces the receipt of its key."""
    store = make_project(tmp_path).protected()
    first = Receipt(
        report_id="rp_0",
        task=TASK,
        run_id="run_1",
        project_id="prj_0",
        holdout_hash="hh_0",
        scorer_hash="sc_0",
        report_sha256="0" * 64,
        artifact_sha256="1" * 64,
        threshold=None,
    )
    second = first.model_copy(update={"run_id": "run_2", "artifact_sha256": "2" * 64})
    store.write_receipt(first)
    store.write_receipt(second)
    assert store.get_receipt(report_id="rp_0", run_id="run_1") == first
    assert store.get_receipt(report_id="rp_0", run_id="run_2") == second
    assert store.get_receipt(report_id="rp_0", run_id="run_3") is None

    rescored = first.model_copy(update={"scorer_hash": "sc_1"})
    store.write_receipt(rescored)
    assert store.get_receipt(report_id="rp_0", run_id="run_1") == rescored
    assert store.get_receipt(report_id="rp_0", run_id="run_2") == second
