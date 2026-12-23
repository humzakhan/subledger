from subledger.checks import run_default_checks
from subledger.checks.base import Target
from subledger.checks.runner import CheckItem, run_checks
from subledger.taskspec.models import TaskSpec


def test_req_005_21_three_checks_run_without_listing(task: TaskSpec) -> None:
    """REQ-005-21: For a Classify task all three MUST run on every imported label and every
    `predict run` output without being listed in `task.yaml`, and a failing output MUST be
    `needs_review`."""
    assert task.checks == []
    item = CheckItem(row_ref="r", input={}, value={"category": "meals"})
    for target in (Target.LABEL, Target.OUTPUT):
        rows, _ = run_checks(task, target, [item], {})
        assert [r.check for r in rows[0].results] == [
            "schema_valid",
            "label_in_set",
            "money_wellformed",
        ]
    outputs = [{"category": "meals"}, {"category": "nope"}, {}]
    # `False` is what `predict run` marks `needs_review`.
    assert run_default_checks(task, outputs) == [True, False, False]
