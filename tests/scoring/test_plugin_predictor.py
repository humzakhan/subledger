"""A chain with a plugin part never reaches a real holdout (SPEC-015 1.9, SPEC-007 1.2b).

SYNTHETIC: every row, label and package here is made up. Rows marked `real` only exercise the
built-in predictor rule.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Final

import pytest

from subledger.backends.base import MEMBERS_DIR, verify_manifest
from subledger.backends.builtin_predictors import is_builtin_predictor
from subledger.backends.registry import load_predictor
from subledger.pipelines import chain as chain_module
from subledger.scoring import report
from subledger.storage.project import Project
from subledger.testing.fake_block import PREDICTOR, install_fake, write_package
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_csv, write_task
from tests.pipelines.conftest import cli, document, write_pipeline
from tests.pipelines.test_plugins import (
    PREDICTOR_FAILED,
    _call,
    install_faulty_predictor,
    site,
    softened,
    trained_by_plugin,
)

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


def _evaluations(project: LockedProject) -> int:
    db = Project.open(project.root).protected().connect()
    try:
        [(count,)] = db.execute("SELECT count(*) FROM holdout_evals").fetchall()
    finally:
        db.close()
    return int(count)


@pytest.mark.parametrize(
    "pipeline", [softened, trained_by_plugin], ids=["served_step", "model_predictor"]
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
        if pipeline is trained_by_plugin:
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


@pytest.mark.parametrize("fault", ["load_known", "predict_known"])
def test_req_013_35_a_faulty_predictor_says_nothing_in_an_evaluation(
    fault: str, tmp_path: Path, cli: Cli, site: Path
) -> None:
    """REQ-013-35: No error of a predictor that a plugin supplies may reach the output of an
    evaluation, over CLI or MCP."""
    install_faulty_predictor(site)
    project = _carved(cli, tmp_path, "synthetic")
    path = write_pipeline(project.root, trained_by_plugin(project.dataset_id))
    ran = project.run("pipeline", "run", "--file", str(path))
    assert ran.code == 0, ran.stdout
    run_id = ran.envelope["data"]["run_id"]
    (site / "fault.txt").write_text(fault, "utf-8")

    scored = project.run("eval", "run", "--task", TASK, "--run", run_id)
    assert scored.code != 0, scored.stdout
    _, line = _call("eval_run", {"task": TASK, "run": run_id, "project": str(project.root)})
    said = scored.stdout + scored.stderr + line
    assert PREDICTOR_FAILED in scored.stdout, said
    assert not [word for word in (" memo", "birch", "cedar") if word in said], said


_SERVED: Final = """
from dataclasses import replace

from subledger.testing.fake_block import SOFTEN


def apply(config, models, table):
    return [dict(row) for row in table]


def block(name):
    descriptor = SOFTEN.descriptor.model_copy(update={"name": name})
    return replace(SOFTEN, descriptor=descriptor, apply=apply)


FIRST = block("bad.first")
SECOND = block("bad.second")
"""


def test_req_015_41_a_broken_entry_does_not_break_the_chain_of_its_neighbours(
    tmp_path: Path, cli: Cli, site: Path
) -> None:
    """REQ-015-41: An entry that does not load MUST NOT stop the other blocks of its package,
    also not when their chain is scored or loaded again."""
    write_package(
        site,
        "bad_plugin",
        entries={
            "subledger.blocks": {
                "bad.first@1": "bad_plugin:FIRST",
                "bad.second@1": "bad_plugin:SECOND",
                "bad.zzz@1": "bad_plugin.broken:BLOCK",  # the last in name order
            }
        },
        modules={
            "bad_plugin/__init__.py": _SERVED,
            "bad_plugin/broken.py": "import synthetic_absent_module\n",
        },
    )
    project = _carved(cli, tmp_path, "synthetic")
    content = softened(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["soft"]["uses"] = "bad.first@1"
    steps["again"] = {"uses": "bad.second@1", "in": {"predictions": "soft.predictions"}}
    steps["threshold"]["in"]["output"] = "again.predictions"
    steps["chain"]["in"]["output"] = "again.predictions"

    ran = project.run("pipeline", "run", "--file", str(write_pipeline(project.root, content)))
    assert ran.code == 0, ran.stdout
    run_id = ran.envelope["data"]["run_id"]
    scored = project.run("eval", "run", "--task", TASK, "--run", run_id)

    assert scored.code in (0, 4), scored.stdout  # scored; the gate may fail
    chain = project.root / "runs" / run_id / "artifacts" / "chain"
    for _ in range(2):
        [served] = load_predictor(chain).predict([{"date": "2025-01-01", "description": "a"}])
        assert served["label"] in _LABELS


def test_req_007_52_a_malformed_file_of_entry_points_keeps_the_list_of_shipped_predictors(
    tmp_path: Path, cli: Cli, site: Path
) -> None:
    """REQ-007-52: With one malformed `entry_points.txt`, a built-in chain MUST still be scored
    and only the predictors on the list MUST count as shipped."""
    info = site / "zz-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Name: zz\nVersion: 1.0\n", "utf-8")
    (info / "entry_points.txt").write_text("[subledger.blocks]\nno equals sign\n", "utf-8")

    assert is_builtin_predictor("chain")
    assert not is_builtin_predictor("fake")
    assert not chain_module._shipped_predictor("fake")  # pyright: ignore[reportPrivateUsage] - the member rule
    assert "backends/installed.py" in report._SHARED_SCORING_FILES  # pyright: ignore[reportPrivateUsage] - in scorer_hash
    project = _carved(cli, tmp_path, "real")
    path = write_pipeline(project.root, document(project.dataset_id))
    ran = project.run("pipeline", "run", "--file", str(path))
    assert ran.code == 0, ran.stdout
    scored = project.run("eval", "run", "--task", TASK, "--run", ran.envelope["data"]["run_id"])
    assert scored.code in (0, 4), scored.stdout
