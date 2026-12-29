"""The check inside `run start`. All data is synthetic."""

from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.api import improving
from subledger.backends.conformance import WORKER_GROUP
from tests.cli.conftest import TASK, LockedProject

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_PLANTED = "zzplanted"


def test_req_018_10_diagnosis_fault_keeps_run(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    project = locked()
    args = ("run", "start", "--task", TASK, "--dataset", project.dataset_id)
    good = project.run(*args)
    assert good.code == 0, good.stdout
    data = good.envelope["data"]
    assert data["improve"] is not None, good.stdout
    again = project.run("improve", "diagnose", "--task", TASK, "--run", data["run_id"])
    assert again.code == 0, again.stdout
    assert again.envelope["data"] == data["improve"]

    def fail(*_args: object) -> None:
        raise RuntimeError(_PLANTED)

    monkeypatch.setattr(improving, "diagnose", fail)
    result = project.run(*args)
    assert result.code == 0, result.stdout
    assert result.envelope["data"]["improve"] is None
    assert [w["code"] for w in result.envelope["warnings"]] == ["improve_check_failed"]
    assert _PLANTED not in result.stdout
    assert (Path(project.root) / "runs").is_dir()
