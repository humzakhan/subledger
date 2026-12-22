"""The binding check comes before any data is read, written or printed."""

from pathlib import Path

from tests.cli.conftest import TASK, write_task


def _files(root: Path) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_req_013_36_binding_checked_before_any_output(locked, tmp_path: Path) -> None:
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
    # The second half of the `privacy:` mapping: `cloud_allowed` needs an allow list.
    for edited in ("cloud_allowed, allow: [local-cpu]", "public"):
        write_task(project.root, ("alpha", "bravo"), edited)
        for args in calls:
            before = _files(project.root), _files(tmp_path / "protected" / "outputs")
            result = project.run(*args)
            assert result.code == 8, result.stdout
            assert result.error_code == "E_PRIVACY_REFUSED"
            assert result.envelope["data"] is None
            assert result.envelope["warnings"] == []
            assert (_files(project.root), _files(tmp_path / "protected" / "outputs")) == before
