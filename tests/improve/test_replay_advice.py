"""Advice for a replay (SPEC-018 section 1.6). Every row and count is synthetic."""

import json
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from subledger.api.context import load_task
from subledger.api.improving_replay import replay_advice
from subledger.backends.conformance import WORKER_GROUP
from subledger.improve.menu import load_menu, parse_menu
from subledger.improve.models import Improve
from subledger.improve.replay import ReplayFacts, advise
from subledger.replay.report import Counts, PooledCounts
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.surfaces.conftest import Serve

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

type _Cells = tuple[int, int, int, int]  # rows, filed, wrong filed, right


def _pooled(repeat: _Cells, new: _Cells) -> PooledCounts:
    def counts(cells: _Cells) -> Counts:
        return Counts(n_rows=cells[0], n_filed=cells[1], filed_errors=cells[2], n_correct=cells[3])

    both = (
        repeat[0] + new[0],
        repeat[1] + new[1],
        repeat[2] + new[2],
        repeat[3] + new[3],
    )
    return PooledCounts(**counts(both).model_dump(), repeat=counts(repeat), new=counts(new))


# Repeat rows: 475 right and 25 wrong filed, 50 right and 50 wrong held.
# New rows: 95 right and 5 wrong filed, 200 right and 100 wrong held.
_REPEAT: _Cells = (600, 500, 25, 525)
_NEW: _Cells = (400, 100, 5, 295)


def _facts(pooled: PooledCounts | None = None) -> ReplayFacts:
    return ReplayFacts(
        run_id="run_synthetic",
        entry="reference",
        pooled=pooled or _pooled(_REPEAT, _NEW),
        complete=True,
        n_months=8,
        n_seeds=1,
        n_settings_tried=3,
        max_accepted_error=Fraction(1, 100),
        coverage=0.8,
        current_isolation_tier="T1",
        current_scorer_hash="synthetic",
    )


def _ids(result: Improve) -> list[str]:
    return [item.id for item in result.symptoms]


def _replay(project: LockedProject, *more: str) -> str:
    result = project.run(
        "replay", "run", "--task", TASK, "--dataset", project.dataset_id,
        "--file", str(project.root / "candidates.yaml"), "--windows", "3",
        "--confirm-months", "1", *more,
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return result.envelope["data"]["run_id"]


def test_req_018_11_cli_mcp_and_entry_selection(
    months_project: LockedProject, serve: Serve
) -> None:
    """REQ-018-11: a replay run is accepted with the reference or a named entry."""
    run_id = _replay(months_project)

    def diagnose(run: str, *more: str) -> Any:
        return months_project.run("improve", "diagnose", "--task", TASK, "--run", run, *more)

    default = diagnose(run_id)
    assert default.code == 0, default.stdout
    data = default.envelope["data"]
    assert data["replay"]["entry"] == "linear"
    assert (data["replay"]["run_id"], data["replay"]["n_months"]) == (run_id, 3)
    named = diagnose(run_id, "--entry", "lookup")
    assert named.envelope["data"]["replay"]["entry"] == "lookup"
    assert diagnose(run_id, "--entry", "nobody").error_code == "E_VALIDATION"
    human = months_project.cli(
        "improve", "diagnose", "--task", TASK, "--run", run_id,
        "--project", str(months_project.root),
    )  # fmt: skip
    assert human.code == 0, human.stdout

    server = serve("--profile", "research", cwd=months_project.root)
    server.request("tools/list")
    reply = server.call("improve_diagnose", {"task": TASK, "run": run_id, "entry": "lookup"})
    assert reply["data"] == named.envelope["data"]
    server.close()
    # The task is `local_only`: no class name and no row text.
    everything = default.stdout + human.stdout + json.dumps(reply)
    assert not any(word in everything for word in ("alpha", "bravo", " memo "))

    normal = months_project.start()
    plain = diagnose(normal)
    assert plain.code == 0, plain.stdout
    assert "replay" not in plain.envelope["data"]
    assert all("stop" not in item for item in plain.envelope["data"]["symptoms"])
    assert diagnose(normal, "--entry", "lookup").error_code == "E_VALIDATION"


def test_req_018_12_items_have_a_person_step_and_no_target_claim() -> None:
    """REQ-018-12: counts, one person step and a stop rule, for new keys and not the lookup."""
    result = advise(_facts())
    assert result.state == "development_only"
    assert result.checks == []
    assert _ids(result) == ["filed_errors_over_limit", "right_but_deferred", "new_keys_deferred"]
    errors, right, new = result.symptoms
    assert (errors.measured["filed_errors"], errors.measured["filed_rows"]) == (30, 600)
    assert errors.measured["repeat_key_filed_errors"] == 25
    assert errors.measured["new_key_filed_errors"] == 5
    assert (right.measured["right_held_rows"], right.measured["held_rows"]) == (250, 400)
    assert (new.measured["new_key_held_rows"], new.measured["held_rows"]) == (300, 400)
    assert "not the lookup route" in str(new.stop)
    for item in result.symptoms:
        assert item.stop
        assert len(item.options) == 1
    steps = [(option.id, option.who, option.status, option.call) for option in result.options]
    assert steps == [
        ("check_filed_errors", "person", "needs_person", None),
        ("check_deferred", "person", "needs_person", None),
        ("label_new_keys", "person", "needs_person", None),
    ]
    for option in result.options:  # where the rows are, on the machine that holds them
        assert "replay/predictions.parquet" in option.summary
        assert "rows.parquet" in option.summary
        assert "corrections.jsonl" in option.summary
        assert "out of the project" in option.summary
    assert result.replay is not None
    assert result.replay.withheld == []
    assert result.replay.current_isolation_tier == "T1"
    assert result.replay.current_scorer_hash == "synthetic"
    assert result.replay.replay_isolation_tier == "unavailable"
    assert result.replay.replay_scorer_hash == "unavailable"
    assert "meets_target" not in result.model_dump_json()

    good = advise(_facts(_pooled((600, 590, 0, 590), (400, 390, 0, 390))))
    assert (good.state, good.symptoms, good.options) == ("development_only", [], [])
    assert "not a pass" in good.next

    # A rule of a replay can only ever ask a person.
    with pytest.raises(ValueError, match="person"):
        parse_menu(
            "version: 1\nsymptoms: {}\nfallback: []\nreplay:\n  right_but_deferred:\n"
            "    option: x\n    stop: s\noptions:\n  x:\n    summary: x\n    who: agent\n"
            "    cost: minutes_cpu\n    operation: run.start\n"
        )
    assert all(
        load_menu().options[rule.option].operation is None for rule in load_menu().replay.values()
    )


def test_req_018_13_small_tables_are_withheld() -> None:
    """REQ-018-13: a count under 5 a seed, its complement and what gives it back."""

    def check(facts: ReplayFacts) -> tuple[Improve, list[str]]:
        result = advise(facts)
        assert result.replay is not None
        floor = 5 * facts.n_seeds
        for item in result.symptoms:
            counts = [v for k, v in item.measured.items() if isinstance(v, int)]
            assert all(v == 0 or v >= floor for v in counts)
        return result, result.replay.withheld

    # 3 wrong filed rows: no error count, and none of the right held rows that depend on it.
    few, withheld = check(_facts(_pooled((600, 500, 3, 547), (400, 100, 0, 300))))
    assert "filed_errors_over_limit" not in _ids(few)
    assert "right_but_deferred" not in _ids(few)
    assert set(withheld) >= {"filed_errors", "held_right", "repeat_new"}
    assert "not a pass" in few.next

    # 2 new wrong filed rows: the totals show, the split does not.
    split, withheld = check(_facts(_pooled(_REPEAT, (400, 100, 2, 298))))
    assert _ids(split) == ["filed_errors_over_limit", "right_but_deferred"]
    assert not any("_key_" in name for name in split.symptoms[0].measured)
    assert withheld == ["repeat_new"]

    # Two seeds count one row twice, so the floor is 10: 30 wrong rows show and 8 do not.
    shown, _ = check(replace(_facts(), n_seeds=2))
    assert "filed_errors_over_limit" in _ids(shown)
    eight = _facts(_pooled((600, 500, 8, 542), (400, 100, 0, 300)))
    hidden, withheld = check(replace(eight, n_seeds=2, max_accepted_error=Fraction(0)))
    assert "filed_errors_over_limit" not in _ids(hidden)
    assert "filed_errors" in withheld

    # 3 held rows: the complement of the filed rows.
    complement, withheld = check(_facts(_pooled((600, 599, 30, 569), (400, 398, 20, 378))))
    assert (complement.state, complement.symptoms) == ("cannot_tell", [])
    assert "filed" in withheld


def test_req_018_14_missing_evidence_fails_closed(months_project: LockedProject) -> None:
    """REQ-018-14: an unfinished entry gives no item, and a wrong report is refused."""
    unfinished = advise(replace(_facts(), complete=False))
    assert (unfinished.state, unfinished.symptoms, unfinished.options) == ("cannot_tell", [], [])

    run_id = _replay(months_project)
    record = RunStore(Project.open(months_project.root)).get(run_id)
    path = record.run_dir / "replay" / "report.json"
    stored = path.read_text(encoding="utf-8")

    def diagnose(change: Callable[[dict[str, Any]], object]) -> Any:
        report = json.loads(stored)
        change(report)
        path.write_text(json.dumps(report), encoding="utf-8")
        return months_project.run("improve", "diagnose", "--task", TASK, "--run", run_id)

    lost = diagnose(lambda report: report["entries"][0]["windows"].pop())
    assert lost.envelope["data"]["state"] == "cannot_tell", lost.stdout
    assert lost.envelope["data"]["symptoms"] == []

    def fail(report: dict[str, Any]) -> None:
        report["entries"][0]["state"] = "failed"

    assert diagnose(fail).envelope["data"]["state"] == "cannot_tell"
    other = diagnose(lambda report: report.update(dataset_hash="dh_other"))
    assert other.error_code == "E_VALIDATION"
    gone = diagnose(lambda report: report["entries"].pop())
    assert gone.error_code == "E_VALIDATION"

    # The reference, names, seeds and settings are those of the run config.
    changes: list[Callable[[dict[str, Any]], object]] = [
        lambda report: report.update(reference="lookup"),
        lambda report: report["entries"][1].update(name="other"),
        lambda report: report["entries"][0].update(seed=report["entries"][0]["seed"] + 1),
        lambda report: report["entries"][0].update(settings_hash="0" * 64),
    ]
    assert diagnose(lambda report: None).code == 0
    assert [diagnose(change).error_code for change in changes] == ["E_VALIDATION"] * 4

    def impossible(report: dict[str, Any]) -> None:
        window = report["entries"][0]["windows"][0]
        window["filed_errors"] = window["n_filed"] + 1

    assert diagnose(impossible).error_code == "E_VALIDATION"
    path.unlink()
    none = months_project.run("improve", "diagnose", "--task", TASK, "--run", run_id)
    assert none.error_code == "E_JOB_NOT_FINISHED"


def test_req_018_15_guide_only_for_an_uncalibrated_dedicated_rerank(
    months_project: LockedProject,
) -> None:
    """REQ-018-15: one fixed guide pointer, from the run config, and nothing else changes."""
    run_id = _replay(months_project)
    project = Project.open(months_project.root)
    spec = load_task(project, TASK)
    record = RunStore(project).get(run_id)
    path = record.run_dir / "replay" / "report.json"
    report = json.loads(path.read_text(encoding="utf-8"))

    def advice(
        options: dict[str, str], *, last: int | None = None, short: bool = False, **monthly: int
    ) -> Improve:
        """The reference entry with these config options and synthetic counts in each month."""
        changed = json.loads(json.dumps(report))
        counts = {"n_rows": 60, "n_filed": 20, "filed_errors": 0, "n_correct": 55} | monthly
        for window in changed["entries"][0]["windows"]:
            window.update(counts, repeat=dict(counts), new=dict.fromkeys(counts, 0))
        if last is not None:
            window = changed["entries"][0]["windows"][-1]
            window["n_correct"] = window["repeat"]["n_correct"] = last
        if short:
            changed["entries"][0]["windows"].pop()
        path.write_text(json.dumps(changed), encoding="utf-8")
        entries: Any = json.loads(json.dumps(record.config["entries"]))
        entries[0].update(options)
        config = record.config | {"entries": entries}
        return replay_advice(project, spec, replace(record, config=config), None)

    def guides(result: Improve) -> dict[str, str]:
        return {item.id: item.guide for item in result.symptoms if item.guide is not None}

    dedicated = {"category_rerank": "qwen3_4b_fp16_v1"}
    guide = "docs/exercises/replay-advice.md#paired-replay-with-evidence-confidence"
    pointed = advice(dedicated)
    assert guides(pointed) == {"right_but_deferred": guide}
    plain = advice({})
    assert "guide" not in plain.model_dump_json()
    data = pointed.model_dump(mode="json")
    for item in data["symptoms"]:
        item.pop("guide", None)
    assert data == plain.model_dump(mode="json")

    assert _ids(plain) == ["right_but_deferred"]
    both = advice(dedicated, filed_errors=5)  # a second item fires with it and gets no guide
    assert _ids(both) == ["filed_errors_over_limit", "right_but_deferred"]
    assert [item.guide for item in both.symptoms] == [None, guide]
    for unsupported in (
        {"category_rerank": "top5_neighbour_logit_v1"},
        dedicated | {"rerank_confidence": "evidence_logistic_v1"},
    ):
        assert guides(advice(unsupported)) == {}
    withheld = advice(dedicated, n_correct=60, last=58)  # 2 wrong held rows: the table is hidden
    assert withheld.replay is not None
    assert "held_right" in withheld.replay.withheld
    covered = advice(dedicated, n_filed=50, n_correct=58)  # held rows are right, coverage is met
    unfinished = advice(dedicated, short=True)
    assert unfinished.state == "cannot_tell"
    assert [guides(item) for item in (withheld, covered, unfinished)] == [{}, {}, {}]
