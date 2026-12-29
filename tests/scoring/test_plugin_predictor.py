"""A chain with a plugin part never reaches a real holdout (SPEC-015 1.9, SPEC-007 1.2b).

SYNTHETIC: every row, label and package here is made up. Rows marked `real` only exercise the
built-in predictor rule.
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.backends.base import MEMBERS_DIR, verify_manifest
from subledger.storage.project import Project
from subledger.testing.fake_block import PREDICTOR, install_fake
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_csv, write_task
from tests.pipelines.conftest import cli, document, write_pipeline
from tests.pipelines.test_plugins import site, softened

__all__ = ["cli", "site"]

_LABELS = ("alpha", "bravo")
_REFUSAL = "A real holdout needs predictors that ship with Subledger."


def _carved(cli: Cli, root: Path, provenance: str) -> LockedProject:
    made = make_project(root, name="demo").root
    write_task(made, _LABELS, "local_only")
    write_csv(root / "rows.csv", _LABELS)
    result = cli(
        "data", "carve", "--task", TASK, str(root / "rows.csv"), "--provenance", provenance,
        "--project", str(made), "--json",
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return LockedProject(made, result.envelope["data"]["ds_id"], cli, result)


def _trained_by_plugin(dataset_id: str) -> dict[str, object]:
    """Built-in served steps only; the model they use has the plugin's own predictor."""
    content = document(dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["model"] = {"uses": "fake.constant@1", "in": {"train": "rows.rows"}}
    return content


def _evaluations(project: LockedProject) -> int:
    db = Project.open(project.root).protected().connect()
    try:
        [(count,)] = db.execute("SELECT count(*) FROM holdout_evals").fetchall()
    finally:
        db.close()
    return int(count)


@pytest.mark.parametrize(
    "pipeline", [softened, _trained_by_plugin], ids=["served_step", "model_predictor"]
)
def test_req_015_42_plugin_is_refused_on_real_rows_uncharged(
    pipeline: Callable[[str], dict[str, object]], tmp_path: Path, cli: Cli, site: Path
) -> None:
    """REQ-015-42: A chain that serves a plugin step, or holds a model with a predictor that does
    not ship with Subledger, MUST be refused on a real holdout before the quota charge, and MUST
    be scored on a synthetic one."""
    install_fake(site)
    for provenance in ("real", "synthetic"):
        folder = tmp_path / provenance
        folder.mkdir()
        project = _carved(cli, folder, provenance)
        path = write_pipeline(project.root, pipeline(project.dataset_id))
        ran = project.run("pipeline", "run", "--file", str(path))
        assert ran.code == 0, ran.stdout
        run_id = ran.envelope["data"]["run_id"]
        run_dir = project.root / "runs" / run_id
        chain = verify_manifest(run_dir / "artifacts" / "chain")
        assert chain.predictor == "chain-unvetted"
        if pipeline is _trained_by_plugin:
            member = verify_manifest(run_dir / "artifacts" / "chain" / MEMBERS_DIR / "model")
            assert member.predictor == PREDICTOR

        scored = project.run("eval", "run", "--task", TASK, "--run", run_id)
        if provenance == "real":
            assert scored.error_code == "E_VALIDATION", scored.stdout
            assert scored.envelope["errors"][0]["message"] == _REFUSAL
            assert _evaluations(project) == 0
            assert not (run_dir / "report.json").exists()
        else:
            assert scored.code in (0, 4), scored.stdout  # scored; the gate may fail
            assert _evaluations(project) == 1
