"""A changed chain member stops evaluation, promotion and serving (REQ-015-05).

SYNTHETIC: every row is made up. The carve says `real` only so that the evidence stamp allows a
promotion, as the `provenance="real"` scorer fixtures do.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, ArtifactManifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.core.errors import OpFailure, SubledgerError
from subledger.core.ids import sha256_file
from subledger.scoring import console
from subledger.scoring.promote import promote
from subledger.storage.project import Project
from subledger.testing.project import make_project
from tests.cli.conftest import Cli, write_csv, write_task
from tests.pipelines.conftest import TASK, document, write_pipeline
from tests.scoring.conftest import FakeTty

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_LABELS = ("alpha", "bravo")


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


def _edit_file(run_dir: Path) -> None:
    path = _member(run_dir) / "decision.json"
    path.write_bytes(path.read_bytes() + b" ")


def _rewrite_member(run_dir: Path) -> None:
    """A change with a matching member manifest: only the chain manifest can see it."""
    _edit_file(run_dir)
    directory = _member(run_dir)
    manifest = ArtifactManifest.model_validate_json((directory / MANIFEST_FILE).read_bytes())
    files = [
        entry.model_copy(update={"sha256": sha256_file(directory / entry.path)})
        for entry in manifest.files
    ]
    content = manifest.model_copy(update={"files": files}).model_dump(mode="json")
    (directory / MANIFEST_FILE).write_text(json.dumps(content), "utf-8")


def _add_member(run_dir: Path) -> None:
    (_member(run_dir).parent / "extra").mkdir()


@pytest.mark.parametrize("change", [_edit_file, _rewrite_member, _add_member])
def test_req_015_05_member_change_stops_evaluation(
    cli: Cli, tmp_path: Path, change: Callable[[Path], None]
) -> None:
    """REQ-015-05: a changed member fails the evaluation before anything is charged."""
    root, run_id = _composed_run(cli, tmp_path)
    change(root / "runs" / run_id)

    scored = cli("eval", "run", "--task", TASK, "--run", run_id, "--project", str(root), "--json")

    assert scored.code != 0, scored.stdout
    assert not (root / "runs" / run_id / "report.json").exists()
    db = Project.open(root).protected().connect()
    try:
        assert db.execute("SELECT count(*) FROM holdout_evals").fetchone() == (0,)
    finally:
        db.close()


def test_req_015_05_member_change_stops_promotion_and_use(
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-05: after an evaluation, a changed member stops promotion and champion serving."""
    shown = console.ConsoleWindow(visible=True, class_name="ConsoleWindowClass")
    monkeypatch.setattr(console, "console_window", lambda: shown)
    root, run_id = _composed_run(cli, tmp_path)
    run_dir = root / "runs" / run_id
    at = ("--project", str(root), "--json")
    scored = cli("eval", "run", "--task", TASK, "--run", run_id, *at)
    assert scored.code == 0, scored.stdout

    def approve() -> None:
        promote(Project.open(root), TASK, run_id, tty=FakeTty(f"promote {run_id}\n"))

    def predict() -> int:
        row = json.dumps([{"date": "2025-01-01", "description": "alpha ash memo"}])
        return cli("predict", "run", "--task", TASK, "--input", row, *at).code

    model = _member(run_dir) / "decision.json"
    scored_bytes = model.read_bytes()
    _edit_file(run_dir)
    with pytest.raises((SubledgerError, OpFailure)):
        approve()
    model.write_bytes(scored_bytes)

    approve()
    assert predict() == 0
    for change in (_edit_file, _add_member):
        change(run_dir)
        assert predict() != 0
        with pytest.raises((SubledgerError, OpFailure)):
            approve()
        model.write_bytes(scored_bytes)
