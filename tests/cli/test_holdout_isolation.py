"""No command prints a holdout row."""

import logging
import warnings

import pytest

from subledger.api.registry import COMMANDS
from subledger.backends.conformance import WORKER_GROUP
from subledger.testing import leakscan
from tests.cli.conftest import TASK, carve_project
from tests.pipelines.conftest import document, write_pipeline

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_SENTINEL = "zqholdoutsentinel"


def test_req_013_21_no_command_prints_holdout_sentinels(
    locked,
    cli,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-013-21: After a project with a locked holdout containing sentinel strings is created,
    no command in the table MUST print a sentinel on stdout or stderr, in `--json` or human
    mode."""
    monkeypatch.chdir(tmp_path)
    caplog.set_level(logging.DEBUG)
    project = locked(holdout_marker=_SENTINEL)
    _, human_carve = carve_project(cli, tmp_path, (), name="human", holdout_marker=_SENTINEL)
    run_id = project.start()
    write_pipeline(tmp_path, document(project.dataset_id))
    task = ["--task", TASK]
    calls = {
        ("project", "init"): [str(tmp_path / "second")],
        ("data", "carve"): [*task, str(tmp_path / "rows.csv"), "--provenance", "synthetic"],
        ("data", "import"): [*task, str(tmp_path / "rows.csv"), "--provenance", "synthetic"],
        ("data", "profile"): [*task, "--dataset", project.dataset_id],
        ("data", "correct"): [
            *task, "--row-id", "row_0000000000000000", "--correct-output", '{"category":"meals"}'
        ],
        ("run", "start"): [*task, "--dataset", project.dataset_id],
        ("task", "new"): [
            "--name", "new-memo", "--description", "d", "--label", "a", "--label", "b"
        ],
        ("task", "plan"): task,
        ("eval", "report"): ["--run", run_id],
        ("eval", "run"): [*task, "--run", run_id],
        ("model", "promote"): [*task, "--run", run_id],
        ("model", "champion"): task,
        ("predict", "run"): [
            *task, "--run", run_id, "--input", '{"date":"2024-01-01","description":"alpha memo"}'
        ],
        ("model", "list"): [],
        ("model", "fetch"): ["classical-rules"],  # built in: no download
        ("hardware", "show"): [],
        ("job", "status"): ["job_0000000000000000"],
        ("job", "wait"): ["job_0000000000000000"],
        ("job", "events"): ["job_0000000000000000"],
        ("job", "cancel"): ["job_0000000000000000"],
        ("job", "list"): [],
        ("preset", "list"): [],
        ("block", "list"): [],
        ("block", "show"): ["fit.threshold@1"],
        ("pipeline", "show"): ["--run", run_id],
        ("pipeline", "cancel"): ["--run", run_id],
        ("pipeline", "check"): ["--file", str(tmp_path / "pipeline.yaml")],
        ("pipeline", "run"): ["--file", str(tmp_path / "pipeline.yaml")],
        ("commands",): [],
        ("schema",): ["report"],
        ("doctor",): [],
    }  # fmt: skip
    assert set(calls) == {tuple(c.path) for c in COMMANDS}
    # The `data carve` in the table fails; the two successful carves are scanned too.
    out = [project.carve.stdout, human_carve.stdout]
    err = [project.carve.stderr, human_carve.stderr]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for path, args in calls.items():
            root = [] if path == ("project", "init") else ["--project", str(project.root)]
            for mode in (["--json"], []):
                result = cli(*path, *args, *root, *mode)
                out.append(result.stdout)
                err.append(result.stderr)
                if mode and path == ("eval", "run"):
                    assert result.code in (0, 4), result.stdout
                    assert result.envelope["data"] is not None
                if path == ("predict", "run"):
                    assert result.code in (0, 6), result.stdout
    hits = leakscan.scan(
        project.root,
        [_SENTINEL],
        stdout="".join(out),
        stderr="".join(err),
        log_records=caplog.records,
        warnings=caught,
    )
    assert hits == []
