"""A changed chain member stops evaluation, promotion and serving (REQ-015-05).

SYNTHETIC: every row is made up. The carve says `real` only so that the evidence stamp allows a
promotion, as the `provenance="real"` scorer fixtures do.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, ArtifactManifest, verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.core.ids import sha256_file
from subledger.scoring import console
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.storage.project import Project
from subledger.testing.project import make_project
from tests.cli.conftest import Cli, write_csv, write_task
from tests.pipelines.conftest import TASK, document, write_pipeline
from tests.scoring.conftest import FakeTty

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_LABELS = ("alpha", "bravo")

Undo = Callable[[], None]
Change = Callable[[Path], Undo]  # makes a change and returns what takes it back


def _composed_run(cli: Cli, tmp_path: Path) -> tuple[Path, str]:
    """Carve synthetic rows as `real`, then run the composed pipeline. Return root and run id."""
    root = make_project(tmp_path, name="demo").root
    write_task(root, _LABELS, "local_only")
    write_csv(tmp_path / "rows.csv", _LABELS)
    project = ("--project", str(root), "--json")
    carve = cli(
        "data", "carve", "--task", TASK, str(tmp_path / "rows.csv"), "--provenance", "real",
        *project,
    )  # fmt: skip
    assert carve.code == 0, carve.stdout
    path = write_pipeline(root, document(carve.envelope["data"]["ds_id"]))
    ran = cli("pipeline", "run", "--file", str(path), *project)
    assert ran.code == 0, ran.stdout
    return root, ran.envelope["data"]["run_id"]


def _member(run_dir: Path) -> Path:
    return run_dir / "artifacts" / "chain" / "members" / "model"


def _edit_file(run_dir: Path) -> Undo:
    path = _member(run_dir) / "decision.json"
    saved = path.read_bytes()
    path.write_bytes(saved + b" ")

    def undo() -> None:
        path.write_bytes(saved)

    return undo


def _rewrite_member(run_dir: Path) -> Undo:
    """A change with a matching member manifest: only the chain manifest can see it."""
    directory = _member(run_dir)
    saved = (directory / MANIFEST_FILE).read_bytes()
    undo_file = _edit_file(run_dir)
    manifest = ArtifactManifest.model_validate_json(saved)
    files = [
        entry.model_copy(
            update={
                "sha256": sha256_file(directory / entry.path),
                "bytes": (directory / entry.path).stat().st_size,
            }
        )
        for entry in manifest.files
    ]
    content = manifest.model_copy(update={"files": files}).model_dump(mode="json")
    (directory / MANIFEST_FILE).write_text(json.dumps(content), "utf-8")
    verify_manifest(directory)  # the member agrees with itself: only the chain can refuse it

    def undo() -> None:
        undo_file()
        (directory / MANIFEST_FILE).write_bytes(saved)

    return undo


def _add_member(run_dir: Path) -> Undo:
    extra = _member(run_dir).parent / "extra"
    extra.mkdir()
    return extra.rmdir


_CHANGES = [_edit_file, _rewrite_member, _add_member]


def _charged(root: Path) -> int:
    db = Project.open(root).protected().connect()
    try:
        found = db.execute("SELECT count(*) FROM holdout_evals").fetchone()
        assert found is not None
        return int(str(found[0]))
    finally:
        db.close()


@pytest.mark.parametrize("change", _CHANGES)
def test_req_015_05_member_change_stops_evaluation(
    cli: Cli, tmp_path: Path, change: Change
) -> None:
    """REQ-015-05: a changed member fails the evaluation before anything is charged.

    The same call succeeds once the member is restored, so the change is what stopped it.
    """
    root, run_id = _composed_run(cli, tmp_path)
    run_dir = root / "runs" / run_id
    evaluate = ("eval", "run", "--task", TASK, "--run", run_id, "--project", str(root), "--json")

    undo = change(run_dir)
    refused = cli(*evaluate)

    assert refused.error_code == "E_VALIDATION", refused.stdout
    assert "artifact_hash_mismatch" in refused.stdout
    assert not (run_dir / "report.json").exists()
    assert _charged(root) == 0

    undo()
    scored = cli(*evaluate)
    assert scored.code == 0, scored.stdout
    assert _charged(root) == 1


@pytest.mark.parametrize("change", _CHANGES)
def test_req_015_05_member_change_stops_promotion_and_use(
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: Change
) -> None:
    """REQ-015-05: after an evaluation, a changed member stops promotion and champion serving.

    Each refused call succeeds once the member is restored.
    """
    shown = console.ConsoleWindow(visible=True, class_name="ConsoleWindowClass")
    monkeypatch.setattr(console, "console_window", lambda: shown)
    root, run_id = _composed_run(cli, tmp_path)
    run_dir = root / "runs" / run_id
    at = ("--project", str(root), "--json")
    scored = cli("eval", "run", "--task", TASK, "--run", run_id, *at)
    assert scored.code == 0, scored.stdout

    def approve() -> None:
        promote(Project.open(root), TASK, run_id, tty=FakeTty(f"promote {run_id}\n"))

    row = json.dumps([{"date": "2025-01-01", "description": "alpha ash memo"}])
    predict = ("predict", "run", "--task", TASK, "--input", row, *at)

    undo = change(run_dir)
    with pytest.raises(ScoringFailure, match="artifact_hash_mismatch"):
        approve()
    undo()
    approve()

    assert cli(*predict).code == 0
    undo = change(run_dir)
    refused = cli(*predict)
    assert refused.error_code == "E_VALIDATION", refused.stdout
    assert "artifact_hash_mismatch" in refused.stdout
    undo()
    served = cli(*predict)
    assert served.code == 0, served.stdout
