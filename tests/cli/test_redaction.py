"""A `local_only` task shows counts and references, never row content."""

import logging
import sys
import warnings

import pytest

from subledger.api import predict as predict_module
from subledger.backends.conformance import WORKER_GROUP
from subledger.storage.project import Project
from subledger.testing import leakscan
from tests.cli.conftest import TASK, carve_project, write_task

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_LABELS = ("zqclassone", "zqclasstwo")
_HEADER = "zqheader"
_INPUT = "zqinput"
_ERROR = "zqexception"


def test_req_013_35_local_only_output_has_no_row_content(
    locked,
    cli,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-013-35: For a `local_only` task, no output of any M0 command on stdout or stderr, in
    `--json` or human mode, on success or failure, MUST contain row content, a label value or a
    class name (visible or holdout), or an exception message or traceback."""
    caplog.set_level(logging.DEBUG)
    project = locked(labels=_LABELS, holdout_marker="zqholdout", extra_header=_HEADER)
    # The successful carve is scanned in both modes: it warns about the unmapped header.
    assert [w["code"] for w in project.carve.envelope["warnings"]] == ["unmapped_columns"]
    _, human_carve = carve_project(
        cli,
        tmp_path,
        (),
        name="human",
        labels=_LABELS,
        holdout_marker="zqholdout",
        extra_header=_HEADER,
    )
    assert "unmapped_columns" in human_carve.stdout + human_carve.stderr
    run_id = project.start()
    task = ["--task", TASK]
    predict = ["predict", "run", *task, "--run", run_id, "--input"]
    good = f'{{"date":"2024-01-01","description":"{_INPUT}"}}'
    calls = [
        ["data", "carve", *task, str(tmp_path / "rows.csv"), "--provenance", "synthetic"],
        ["run", "start", *task, "--dataset", project.dataset_id],
        ["eval", "run", *task, "--run", run_id],
        ["model", "promote", *task, "--run", run_id],
        [*predict, good],
        [*predict, f'{{"date":"{_INPUT}","{_INPUT}":"{_INPUT}"}}'],
        [*predict, f"{_INPUT} not json"],
        ["run", "start", *task, "--dataset", _INPUT, "--param", f"{_INPUT}={_INPUT}"],
        ["run", "start", *task, "--dataset", project.dataset_id, "--seed", _INPUT],
        ["doctor"],
    ]
    out = [project.carve.stdout, human_carve.stdout]
    err = [project.carve.stderr, human_carve.stderr]

    def every_mode(args: list[str]) -> None:
        for mode in (["--json"], []):
            result = cli(*args, "--project", str(project.root), *mode)
            out.append(result.stdout)
            err.append(result.stderr)
            if mode and args[:2] == ["eval", "run"]:
                assert result.code in (0, 4), result.stdout
                assert result.envelope["data"] is not None
            if args[-1] == good:
                assert result.code in (0, 6), result.stdout

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for args in calls:
            every_mode(args)

        def explode(*_: object) -> None:
            raise RuntimeError(_ERROR)

        monkeypatch.setattr(predict_module, "load_predictor", explode)
        for mode in (["--json"], []):
            result = cli(*predict, good, "--project", str(project.root), *mode)
            out.append(result.stdout)
            err.append(result.stderr)

    assert "E_INTERNAL" in out[-2]
    assert "RuntimeError" in err[-2]
    # The traceback is kept in the protected store only, one file per failed call.
    logs = list((Project.open(project.root).protected().root / "logs").iterdir())
    assert len(logs) == 2
    for log in logs:
        text = log.read_text(encoding="utf-8")
        assert "Traceback" in text
        assert _ERROR in text
        if sys.platform != "win32":  # Windows has no POSIX mode bits
            assert log.stat().st_mode & 0o777 == 0o600
    empty = tmp_path / "empty"
    empty.mkdir()
    hits = leakscan.scan(
        empty,
        [*_LABELS, _HEADER, _INPUT, _ERROR, "zqholdout"],
        stdout="".join(out),
        stderr="".join(err),
        log_records=caplog.records,
        warnings=caught,
    )
    assert hits == []

    # `model promote` keeps the report warning as a code (REQ-007-33). The frozen class decides,
    # so relaxing task.yaml does not bring the message back.
    for privacy_class in ("local_only", "public"):
        write_task(project.root, _LABELS, privacy_class)
        promoted = project.run("model", "promote", *task, "--run", run_id)
        assert promoted.envelope["warnings"] == [
            {"code": "smoke_evidence", "message": "smoke_evidence"}
        ], privacy_class
