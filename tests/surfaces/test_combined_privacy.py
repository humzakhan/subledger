"""REQ-015-52: each surface takes the stricter of the stored class and the class of the task.

The class of a combined run is written into the config of a finished `public` run here, as a
chain of two tasks would write it. All data is synthetic.
"""

import json
import stat
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.backends.conformance import WORKER_GROUP
from subledger.cli.main import main
from subledger.core import ErrorCode, PrivacyClass, SubledgerError
from subledger.jobs.models import SubmitRequest
from subledger.jobs.service import submit_job
from subledger.taskspec.loader import load_task_file
from subledger.testing.fake_backend import FakeBackend
from subledger.testing.project import make_project, write_task
from tests.cli.conftest import TASK
from tests.jobs.conftest import Bench, NullRunner
from tests.surfaces.conftest import Serve, trained_project

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_LABELS = ("zqclassone", "zqclasstwo")
_CLOUD = "cloud_allowed, allow: [fake]"
# A combined class with no list of what both tasks allow: read it as `local_only`.
_NO_LIST: dict[str, object] = {
    "privacy_class": "cloud_allowed",
    "upstream": [{"task": "tag-kind", "run_id": "run_0123456789abcdef"}],
}


def _store_class(root: Path, run_id: str, **stored: object) -> None:
    path = root / "runs" / run_id / "config.json"
    path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    config = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**config, **stored}), encoding="utf-8")


def _chain(root: Path, run_id: str) -> Path:
    """A hand-written `local_only` chain in a run whose config is looser."""
    path = root / "runs" / run_id / "artifacts" / "chain" / "chain.json"
    path.parent.mkdir(parents=True)
    privacy = {"privacy_class": "local_only", "privacy_allow": [], "upstream": []}
    path.write_text(json.dumps({"steps": [], "privacy": privacy}), encoding="utf-8")
    return path


def _job_submission(tmp_path: Path, _serve: Serve, _capfd: pytest.CaptureFixture[str]) -> None:
    project = make_project(tmp_path)
    bench = Bench(project, load_task_file(write_task(project, privacy_class="public")))

    def submit(run_id: str, privacy_class: PrivacyClass, *, leaves: bool) -> ErrorCode | None:
        spec = bench.spec(run_id).model_copy(update={"privacy_class": privacy_class})
        try:
            submit_job(
                project,
                SubmitRequest(run_id=run_id, job_spec=spec),
                bench.task,
                FakeBackend(data_leaves_machine=leaves),
                NullRunner(),
                dry_run=True,
            )
        except SubledgerError as error:
            return error.code
        return None

    plain = bench.new_run()
    assert submit(plain, PrivacyClass.PUBLIC, leaves=True) is None  # no stored class: as before
    # A job may be stricter than its task, and then its own class is enforced.
    assert submit(plain, PrivacyClass.LOCAL_ONLY, leaves=False) is None
    assert submit(plain, PrivacyClass.LOCAL_ONLY, leaves=True) is ErrorCode.E_PRIVACY_REFUSED

    combined = bench.new_run()
    _store_class(bench.root, combined, privacy_class="local_only")
    assert submit(combined, PrivacyClass.PUBLIC, leaves=False) is ErrorCode.E_VALIDATION
    assert submit(combined, PrivacyClass.LOCAL_ONLY, leaves=False) is None
    assert submit(combined, PrivacyClass.LOCAL_ONLY, leaves=True) is ErrorCode.E_PRIVACY_REFUSED

    # The destinations that both tasks allow are read from the run, not from the job.
    for allow, expected in ((["other"], ErrorCode.E_PRIVACY_REFUSED), (["fake"], None)):
        shared = bench.new_run()
        _store_class(bench.root, shared, privacy_class="cloud_allowed", privacy_allow=allow)
        assert submit(shared, PrivacyClass.CLOUD_ALLOWED, leaves=True) == expected

    (tmp_path / "cloud").mkdir()
    project = make_project(tmp_path / "cloud")
    bench = Bench(project, load_task_file(write_task(project, privacy_class=_CLOUD)))
    one_task = bench.new_run()
    _store_class(bench.root, one_task, privacy_class="cloud_allowed")
    assert submit(one_task, PrivacyClass.CLOUD_ALLOWED, leaves=True) is None
    two_task = bench.new_run()
    _store_class(bench.root, two_task, **_NO_LIST)
    assert submit(two_task, PrivacyClass.CLOUD_ALLOWED, leaves=False) is ErrorCode.E_VALIDATION
    assert submit(two_task, PrivacyClass.LOCAL_ONLY, leaves=True) is ErrorCode.E_PRIVACY_REFUSED


def _cli(root: Path, capfd: pytest.CaptureFixture[str], *args: str) -> str:
    capfd.readouterr()
    assert main([*args, "--project", str(root), "--json"]) == 0
    return capfd.readouterr().out


def _eval_run(tmp_path: Path, _serve: Serve, capfd: pytest.CaptureFixture[str]) -> None:
    root, run_id = trained_project(tmp_path, "open", _CLOUD, _LABELS)
    command = ("eval", "run", "--task", TASK, "--run", run_id)
    assert '"metrics"' in _cli(root, capfd, *command)
    chain = _chain(root, run_id)
    assert '"metrics"' not in _cli(root, capfd, *command)
    chain.unlink()
    _store_class(root, run_id, privacy_class="local_only")
    data = json.loads(_cli(root, capfd, *command))["data"]
    assert data["report_path"] == f"runs/{run_id}/report.json"
    assert "metrics" not in data
    _store_class(root, run_id, privacy_class="cloud_allowed")
    assert '"metrics"' in _cli(root, capfd, *command)
    _store_class(root, run_id, **_NO_LIST)
    assert '"metrics"' not in _cli(root, capfd, *command)


def _predict(tmp_path: Path, _serve: Serve, capfd: pytest.CaptureFixture[str]) -> None:
    root, run_id = trained_project(tmp_path, "open", _CLOUD, _LABELS)
    text = json.dumps({"date": "2025-06-01", "description": "zqclassone ash memo"})
    command = ("predict", "run", "--task", TASK, "--run", run_id, "--input", text)
    assert "zqclass" in _cli(root, capfd, *command)
    _store_class(root, run_id, privacy_class="local_only")
    closed = _cli(root, capfd, *command)
    assert "zqclass" not in closed  # no label leaves the protected output
    assert json.loads(closed)["ok"] is True
    _store_class(root, run_id, privacy_class="cloud_allowed")
    assert "zqclass" in _cli(root, capfd, *command)
    _store_class(root, run_id, **_NO_LIST)
    assert "zqclass" not in _cli(root, capfd, *command)


def _cli_output(tmp_path: Path, _serve: Serve, capfd: pytest.CaptureFixture[str]) -> None:
    root, run_id = trained_project(tmp_path, "open", _CLOUD, _LABELS)
    command = ("eval", "report", "--run", run_id)
    assert '"metrics"' in _cli(root, capfd, *command)
    chain = _chain(root, run_id)
    assert '"metrics"' not in _cli(root, capfd, *command)
    chain.unlink()
    _store_class(root, run_id, privacy_class="local_only")
    data = json.loads(_cli(root, capfd, *command))["data"]
    assert data["report_path"] == f"runs/{run_id}/report.json"
    assert "metrics" not in data
    _store_class(root, run_id, privacy_class="cloud_allowed")
    assert '"metrics"' in _cli(root, capfd, *command)
    _store_class(root, run_id, **_NO_LIST)
    assert '"metrics"' not in _cli(root, capfd, *command)


def _model_promote(tmp_path: Path, _serve: Serve, capfd: pytest.CaptureFixture[str]) -> None:
    root, run_id = trained_project(tmp_path, "open", "public", _LABELS)

    def warnings() -> list[dict[str, str]]:
        capfd.readouterr()
        command = ["model", "promote", "--task", TASK, "--run", run_id]
        assert main([*command, "--project", str(root), "--json"]) != 0  # smoke evidence
        return json.loads(capfd.readouterr().out)["warnings"]

    assert any(warning["message"] != warning["code"] for warning in warnings())
    chain = _chain(root, run_id)
    assert all(warning["message"] == warning["code"] for warning in warnings())
    chain.unlink()
    assert any(warning["message"] != warning["code"] for warning in warnings())
    _store_class(root, run_id, privacy_class="local_only")
    closed = warnings()
    assert closed
    assert all(warning["message"] == warning["code"] for warning in closed)


def _mcp_report(tmp_path: Path, serve: Serve, _capfd: pytest.CaptureFixture[str]) -> None:
    root, run_id = trained_project(tmp_path, "open", "public", _LABELS)
    server = serve("--profile", "research", cwd=root)
    uri = f"subledger://runs/{run_id}/report"
    assert "result" in server.request("resources/read", {"uri": uri})
    chain = _chain(root, run_id)
    hidden = server.request("resources/read", {"uri": uri})
    assert hidden["error"]["data"] == {"code": "E_PRIVACY_REFUSED"}
    chain.unlink()
    _store_class(root, run_id, privacy_class="local_only")
    refused = server.request("resources/read", {"uri": uri})
    assert refused["error"]["data"] == {"code": "E_PRIVACY_REFUSED"}
    server.close()


_SURFACES: dict[str, Callable[[Path, Serve, pytest.CaptureFixture[str]], None]] = {
    "job_submission": _job_submission,
    "eval_run": _eval_run,
    "predict": _predict,
    "cli_output": _cli_output,
    "model_promote": _model_promote,
    "mcp_report_resource": _mcp_report,
}


@pytest.mark.parametrize("surface", list(_SURFACES))
def test_req_015_52_each_surface_applies_it(
    surface: str, tmp_path: Path, serve: Serve, capfd: pytest.CaptureFixture[str]
) -> None:
    """REQ-015-52: job submission, eval run, predict, CLI output, with `model promote`, and
    the MCP report resource."""
    _SURFACES[surface](tmp_path, serve, capfd)
