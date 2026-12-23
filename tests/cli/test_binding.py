"""The binding check comes before any data is read, written or printed."""

from pathlib import Path

import pytest

from subledger.backends.conformance import WORKER_GROUP
from subledger.storage.project import Project
from tests.cli.conftest import TASK, write_task

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def _files(root: Path) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_req_013_36_binding_checked_before_any_output(locked) -> None:
    """REQ-013-36: `run start`, `eval run` and `predict run` MUST call
    `ProtectedStore.check_binding` before they read, train on, score, print or write any data, and
    MUST refuse with `E_PRIVACY_REFUSED` (exit 8) when the task's privacy class differs from the
    frozen class, with no file written and no output before the refusal."""
    project = locked()
    run_id = project.start()
    run = ["--task", TASK, "--run", run_id]
    calls = (
        ["run", "start", "--task", TASK, "--dataset", project.dataset_id],
        ["eval", "run", *run],
        ["predict", "run", *run, "--input", '{"date":"2024-01-01","description":"alpha memo"}'],
    )
    # `predict run` saves items in the protected store, so there is something to compare.
    assert project.run(*calls[2]).code in (0, 6)
    outputs = Project.open(project.root).protected().root / "outputs"
    assert outputs.is_dir()
    assert _files(outputs)
    # The second half of the `privacy:` mapping: `cloud_allowed` needs an allow list.
    for edited in ("cloud_allowed, allow: [local-cpu]", "public"):
        write_task(project.root, ("alpha", "bravo"), edited)
        for args in calls:
            before = _files(project.root), _files(outputs)
            result = project.run(*args)
            assert result.code == 8, result.stdout
            assert result.error_code == "E_PRIVACY_REFUSED"
            assert result.envelope["data"] is None
            assert result.envelope["warnings"] == []
            assert (_files(project.root), _files(outputs)) == before

    # A tightened class is refused too, and so is a dataset that is not the carved one.
    public = locked(name="open", privacy_class="public")
    other = public.run("run", "start", "--task", TASK, "--dataset", "ds_" + "0" * 16)
    assert other.error_code == "E_VALIDATION", other.stdout
    write_task(public.root, ("alpha", "bravo"), "local_only")
    tightened = public.run("run", "start", "--task", TASK, "--dataset", public.dataset_id)
    assert tightened.error_code == "E_PRIVACY_REFUSED", tightened.stdout
