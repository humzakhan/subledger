"""`model promote`: the refusals and the one human step. All data is synthetic."""

import shutil
import sqlite3
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import TextIO

import pytest
from pydantic import JsonValue

from subledger.api.model import ModelChampionRequest, show_champion
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.exitcodes import exit_code_for
from subledger.core.ids import canonical_json, sha256_file
from subledger.scoring import console, tier
from subledger.scoring.models import Champion, ScoringFailure
from subledger.scoring.promote import champion, promote
from subledger.scoring.report import scorer_hash
from subledger.storage.protected import ProtectedStore
from subledger.storage.records import Receipt
from subledger.storage.runs import RunStore
from tests.scoring.conftest import TASK, Bench, FakeTty, NoStdin, right_first


def _refusal(bench: Bench, run_id: str | None = None) -> SubledgerError | ScoringFailure:
    with pytest.raises((SubledgerError, ScoringFailure)) as refused:
        promote(bench.project, TASK, run_id or bench.run_id)
    return refused.value


def _code(bench: Bench, run_id: str | None = None) -> tuple[str, str]:
    raised = _refusal(bench, run_id)
    error = raised.errors[0] if isinstance(raised, ScoringFailure) else raised.to_item()
    return error.code.value, error.message


def _exit_and_warnings(bench: Bench) -> tuple[int, list[str]]:
    raised = _refusal(bench)
    assert isinstance(raised, ScoringFailure)
    return exit_code_for(raised.errors), [warning.code for warning in raised.warnings]


def _champions(bench: Bench) -> int:
    db = bench.project.protected().connect()
    try:
        return int(db.execute("SELECT count(*) FROM champions").fetchone()[0])
    finally:
        db.close()


def test_req_007_33_promote_refusals_and_no_champion(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-33: each refusal has its code, and no champion row is ever written."""
    unscored = make_bench()
    assert _code(unscored)[0] == "E_RUN_NOT_FOUND"
    assert _code(unscored, "run_missing")[0] == "E_RUN_NOT_FOUND"

    smoke = make_bench()
    smoke.evaluate()
    assert _code(smoke)[0] == "E_GATE_EVIDENCE_NOT_REAL"
    assert _exit_and_warnings(smoke) == (4, ["smoke_evidence"])

    # Smoke comes before a failed gate (section 1.6, rows 2 and 3).
    both = make_bench(guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        both.evaluate()
    assert _code(both)[0] == "E_GATE_EVIDENCE_NOT_REAL"
    assert _exit_and_warnings(both) == (4, ["smoke_evidence"])

    failed = make_bench(provenance="real", guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        failed.evaluate()
    assert _code(failed)[0] == "E_GATE_FAILED"

    passed = make_bench(provenance="real")
    passed.evaluate()
    assert _code(passed)[0] == "E_APPROVAL_REQUIRED"
    assert _exit_and_warnings(passed) == (6, [])

    stale = make_bench(provenance="real")
    stale.evaluate()
    db = stale.project.protected().connect()
    try:
        db.execute("UPDATE frozen SET spec_hash = 'changed'")
        db.commit()
    finally:
        db.close()
    assert _code(stale) == ("E_GATE_FAILED", "report is stale")

    benches = (unscored, smoke, both, failed, passed, stale)
    assert [_champions(bench) for bench in benches] == [0] * 6


def _passed(make_bench: Callable[..., Bench]) -> Bench:
    bench = make_bench(provenance="real")
    bench.evaluate()
    return bench


def _yes(bench: Bench) -> FakeTty:
    return FakeTty(f"promote {bench.run_id}\n")


def _promote(bench: Bench, tty: TextIO | None = None) -> Champion:
    return promote(bench.project, TASK, bench.run_id, tty=tty)


def _refused(bench: Bench, tty: TextIO | None = None) -> ScoringFailure:
    with pytest.raises(ScoringFailure) as refused:
        _promote(bench, tty)
    assert exit_code_for(refused.value.errors) in (4, 6)
    return refused.value


def _approvals(bench: Bench) -> int:
    db = bench.project.protected().connect()
    try:
        return int(db.execute("SELECT count(*) FROM approvals").fetchone()[0])
    finally:
        db.close()


def _rows(bench: Bench) -> tuple[int, int]:
    return _champions(bench), _approvals(bench)


def _terminal(monkeypatch: pytest.MonkeyPatch, tty: FakeTty) -> list[str]:
    """Stand in for the console devices and record the names that were opened."""
    opened: list[str] = []

    def opener(name: str, mode: str) -> TextIO:
        opened.append(name)
        screen = FakeTty("")
        return tty if mode == "r" else screen

    monkeypatch.setattr(console, "open_device", opener)
    return opened


def test_req_007_19_promote_reads_dev_tty_and_refuses_without(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-19: `model promote` MUST read the confirmation from `/dev/tty`, MUST refuse with
    `E_APPROVAL_REQUIRED` when it cannot be opened or the typed text is not exactly
    `promote <run_id>`, and MUST NOT read stdin."""
    monkeypatch.setattr("sys.stdin", NoStdin())
    assert console.device_names("linux") == console.device_names("darwin") == ("/dev/tty",) * 2
    bench = _passed(make_bench)

    assert _refused(bench).errors[0].code is ErrorCode.E_APPROVAL_REQUIRED  # nothing to open
    for typed in ("", "yes\n", "promote\n", f"promote {bench.run_id} \n", "promote run_0\n"):
        _terminal(monkeypatch, FakeTty(typed))
        assert _refused(bench).errors[0].code is ErrorCode.E_APPROVAL_REQUIRED, repr(typed)
    assert _rows(bench) == (0, 0)

    tty = _yes(bench)
    opened = _terminal(monkeypatch, tty)
    assert _promote(bench).run_id == bench.run_id
    assert tuple(opened) == console.device_names(sys.platform)
    assert tty.reads == 1


def test_req_007_21_check_order_and_token_not_consumed(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-21: `promote` MUST apply the checks in the order of section 1.6 and MUST NOT insert
    any champion or audit row when an earlier check fails."""
    unscored = make_bench()
    smoke = make_bench(guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        smoke.evaluate()
    failed = make_bench(provenance="real", guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        failed.evaluate()

    tty = _yes(unscored)
    with pytest.raises(SubledgerError) as missing:
        _promote(unscored, tty)
    assert missing.value.code is ErrorCode.E_RUN_NOT_FOUND
    for bench, code, warnings in (
        (smoke, ErrorCode.E_GATE_EVIDENCE_NOT_REAL, ["smoke_evidence"]),
        (failed, ErrorCode.E_GATE_FAILED, []),
    ):
        tty = _yes(bench)
        refusal = _refused(bench, tty)
        assert refusal.errors[0].code is code
        assert [warning.code for warning in refusal.warnings] == warnings
        assert (tty.reads, tty.shown) == (0, "")  # no person is asked
        assert _rows(bench) == (0, 0)

    # A refused confirmation spends nothing: the next correct one still works.
    passed = _passed(make_bench)
    _refused(passed, FakeTty("no\n"))
    assert _rows(passed) == (0, 0)
    assert _promote(passed, _yes(passed)).run_id == passed.run_id


def test_req_007_23_champion_row_and_single_use(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-23: a successful promote MUST insert exactly one `champions` row and one audit row
    in the same transaction, and `model.champion` MUST return that row."""
    bench = _passed(make_bench)
    with pytest.raises(SubledgerError) as none:
        champion(bench.project, TASK)
    assert none.value.code is ErrorCode.E_CHAMPION_NOT_FOUND

    promoted = _promote(bench, _yes(bench))
    report_id = bench.evaluations()[0][1]
    assert (promoted.task, promoted.run_id, promoted.report_id) == (TASK, bench.run_id, report_id)
    assert champion(bench.project, TASK) == promoted
    request = ModelChampionRequest(task=TASK, project=bench.project.root)
    assert show_champion(request).data == promoted
    store = bench.project.protected()
    record = store.champion(TASK)
    assert record is not None
    assert record.model_dump() == promoted.model_dump()
    assert _rows(bench) == (1, 1)

    _refused(bench, FakeTty(""))  # the first confirmation does not carry over
    assert _rows(bench) == (1, 1)

    # A failing audit insert takes the champion row with it.
    db = store.connect()
    try:
        db.execute(
            "CREATE TRIGGER no_audit BEFORE INSERT ON approvals "
            "BEGIN SELECT RAISE(ABORT, 'no audit'); END"
        )
        db.commit()
    finally:
        db.close()
    with pytest.raises(sqlite3.IntegrityError):
        store.insert_champion_with_audit(
            task=TASK, run_id=bench.run_id, report_id=report_id, spec_hash=record.spec_hash
        )
    assert _rows(bench) == (1, 1)


def test_req_007_24_stale_report_refused(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-24: `promote` MUST refuse a report whose `spec_hash` differs from the frozen one."""
    bench = _passed(make_bench)
    db = bench.project.protected().connect()
    try:
        db.execute("UPDATE frozen SET spec_hash = 'changed'")
        db.commit()
    finally:
        db.close()
    tty = _yes(bench)
    refusal = _refused(bench, tty)
    assert (refusal.errors[0].code, refusal.errors[0].message) == (
        ErrorCode.E_GATE_FAILED,
        "report is stale",
    )
    assert (tty.reads, _rows(bench)) == (0, (0, 0))


def test_req_007_35_promote_on_tty_single_process(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-35: the human step of ADR-017 is promotion: `model promote` MUST open `/dev/tty`,
    require the typed confirmation text, insert exactly one `champions` row and one audit row, and
    refuse with `E_APPROVAL_REQUIRED` when no terminal is available."""
    bench = _passed(make_bench)
    refusal = _refused(bench)
    assert refusal.errors[0].code is ErrorCode.E_APPROVAL_REQUIRED
    assert _rows(bench) == (0, 0)

    tty, screen = _yes(bench), FakeTty("")

    def opener(_name: str, mode: str) -> TextIO:
        return tty if mode == "r" else screen

    monkeypatch.setattr(console, "open_device", opener)
    promoted = _promote(bench)

    assert _rows(bench) == (1, 1)
    for text in (bench.run_id, promoted.spec_hash, "PASSED", f"promote {bench.run_id}"):
        assert text in screen.shown


def _check_changed_while_scoring(bench: Bench) -> None:
    """A manifest changed during `predict` is named by neither the report nor the receipt."""
    manifest = bench.run_dir / "artifacts" / "tfidf_logreg" / "manifest.json"
    checked = sha256_file(manifest)
    stub = bench.predictors["tfidf_logreg"]
    predict = stub.predict

    def swap_then_predict(inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        content = manifest.read_bytes()
        manifest.write_bytes(content.replace(b"synthetic-tfidf", b"swapped-tfidf"))
        return predict(inputs)

    stub.predict = swap_then_predict
    report = bench.evaluate().data
    assert report is not None
    assert report.lineage.artifact_manifest_sha256 == checked != sha256_file(manifest)
    store = bench.project.protected()
    receipt = store.get_receipt(report_id=report.report_id, run_id=bench.run_id)
    assert receipt is not None
    assert receipt.artifact_sha256 == checked


def test_req_007_39_receipt_binds_report_artifact_threshold(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-39: promotion MUST revalidate a protected receipt binding project, task, holdout
    hash, scorer hash, report body hash, serving artifact digest and decision threshold, and MUST
    refuse a report or artifact that no longer matches it. An agent principal MUST fail even with
    a terminal."""

    def not_matching(bench: Bench, tty: FakeTty) -> None:
        assert _refused(bench, tty).errors[0].code is ErrorCode.E_APPROVAL_REQUIRED
        assert _rows(bench) == (0, 0)

    bench = _passed(make_bench)
    store = bench.project.protected()
    report_id = bench.evaluations()[0][1]
    receipt = store.get_receipt(report_id=report_id, run_id=bench.run_id)
    assert receipt is not None
    manifest = bench.run_dir / "artifacts" / "tfidf_logreg" / "manifest.json"
    report = bench.run_dir / "report.json"
    original = report.read_bytes()
    assert (receipt.task, receipt.run_id, receipt.project_id) == (
        TASK,
        bench.run_id,
        bench.project.config.project_id,
    )
    assert receipt.holdout_hash == store.holdout_state(TASK).holdout_hash
    assert receipt.scorer_hash == scorer_hash()
    assert receipt.report_sha256 == sha256_file(report)  # the bytes, not a re-dump
    assert receipt.artifact_sha256 == sha256_file(manifest)
    assert receipt.threshold == canonical_json(0.5).decode()

    _check_receipt_methods(store, receipt)

    # Both an edited value and a change that no parsed field shows are refused.
    for edited in (original.replace(b'"n_holdout": 120', b'"n_holdout": 121'), original + b" "):
        assert edited != original
        report.write_bytes(edited)
        not_matching(bench, _yes(bench))
    report.write_bytes(original)

    changed = manifest.read_bytes().replace(b"synthetic-tfidf_logreg", b"swapped-tfidf_logreg")
    saved = manifest.read_bytes()
    manifest.write_bytes(changed)
    not_matching(bench, _yes(bench))
    manifest.write_bytes(saved)

    # A change while the person reads the summary is caught after they type.
    def swap() -> None:
        manifest.write_bytes(changed)

    not_matching(bench, FakeTty(f"promote {bench.run_id}\n", swap))
    manifest.write_bytes(saved)

    store.set_agent_user("agent")
    monkeypatch.setattr(tier, "host_facts", lambda: _facts_of(uid=1001))
    tty = _yes(bench)
    not_matching(bench, tty)
    assert tty.reads == 0
    monkeypatch.setattr(tier, "host_facts", lambda: _facts_of(uid=1000))
    assert _promote(bench, _yes(bench)).run_id == bench.run_id

    missing = _passed(make_bench)
    _drop_receipts(missing)
    not_matching(missing, _yes(missing))

    _check_rescoring(_passed(make_bench))
    _check_identical_runs(_passed(make_bench))
    _check_changed_while_scoring(make_bench(provenance="real", carved=True))


def _drop_receipts(bench: Bench) -> None:
    db = bench.project.protected().connect()
    try:
        db.execute("DELETE FROM receipts")
        db.commit()
    finally:
        db.close()


def _check_rescoring(bench: Bench) -> None:
    """A fresh score replaces the receipt; a replay of the stored report writes none."""
    store = bench.project.protected()
    key = {"report_id": bench.evaluations()[0][1], "run_id": bench.run_id}
    first = store.get_receipt(**key)
    assert first is not None

    report = bench.run_dir / "report.json"
    report.unlink()  # nothing to replay, so the run is scored again at another time
    bench.evaluate(3)
    second = store.get_receipt(**key)
    assert second is not None
    assert second.report_sha256 == sha256_file(report) != first.report_sha256

    _drop_receipts(bench)
    bench.evaluate(4)
    assert store.get_receipt(**key) is None
    with pytest.raises(ScoringFailure) as refused:
        _promote(bench, _yes(bench))
    assert refused.value.errors[0].code is ErrorCode.E_APPROVAL_REQUIRED


def _check_identical_runs(bench: Bench) -> None:
    """Two runs with identical artifacts share a report id and are both promotable."""
    runs = RunStore(bench.project)
    twin = runs.create(TASK, runs.get(bench.run_id).config, None)
    for part in ("artifacts", "inputs"):
        shutil.copytree(bench.run_dir / part, twin.run_dir / part, dirs_exist_ok=True)
    other = replace(bench, run_id=twin.run_id, run_dir=twin.run_dir)
    other.evaluate(3)
    (_, first_id), (_, second_id) = bench.evaluations()
    assert first_id == second_id
    for each in (other, bench):
        assert _promote(each, _yes(each)).run_id == each.run_id


def _check_receipt_methods(store: ProtectedStore, receipt: Receipt) -> None:
    other = receipt.model_copy(update={"run_id": "run_other"})
    store.write_receipt(other)  # the same report of another run is another receipt
    store.write_receipt(other.model_copy(update={"report_sha256": "0" * 64}))  # and is replaced
    key = {"report_id": receipt.report_id, "run_id": receipt.run_id}
    assert store.get_receipt(**key) == receipt
    replaced = store.get_receipt(report_id=receipt.report_id, run_id="run_other")
    assert replaced is not None
    assert replaced.report_sha256 == "0" * 64
    assert store.get_receipt(report_id="rep_missing", run_id=receipt.run_id) is None


def _facts_of(uid: int) -> tier.HostFacts:
    """A process with this uid on a host where `agent` is uid 1001."""

    def unreadable(path: object) -> str:
        raise OSError(str(path))

    return tier.HostFacts(
        platform="linux",
        ruid=uid,
        euid=uid,
        uid=lambda _name: 1001,
        account=lambda _name: tier.Account(uid=1001, gids=frozenset(), groups=frozenset()),
        status=lambda path: tier.Status(1000, 1000, 0o700),
        resolve=lambda path: path,
        executable=Path("/usr/bin/python3"),
        search_path=(),
        read_text=unreadable,
        list_dir=lambda _path: [],
    )


def test_req_007_44_agent_refused_with_console(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-44: with `SUBLEDGER_AGENT=1` `model promote` MUST refuse `E_APPROVAL_REQUIRED` even
    when a console opens."""
    bench = _passed(make_bench)
    tty = _yes(bench)
    opened = _terminal(monkeypatch, tty)
    for value in ("1", ""):
        monkeypatch.setenv("SUBLEDGER_AGENT", value)
        assert _refused(bench).errors[0].code is ErrorCode.E_APPROVAL_REQUIRED
        assert _refused(bench, tty).errors[0].code is ErrorCode.E_APPROVAL_REQUIRED
    assert (opened, tty.reads, _rows(bench)) == ([], 0, (0, 0))
