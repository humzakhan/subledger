"""Run the checks of a task over labels or model outputs (SPEC-005 section 1.5)."""

from collections.abc import Iterable, Mapping
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.checks.base import (
    Check,
    CheckContext,
    CheckResult,
    CheckStatus,
    ContextTable,
    NoParams,
    Target,
)
from subledger.checks.registry import CHECKS, get_check
from subledger.core.types import JsonValue
from subledger.taskspec.loader import TaskSpecIssue
from subledger.taskspec.models import TaskSpec

__all__ = [
    "CheckCount",
    "CheckItem",
    "CheckReport",
    "RowCheckResult",
    "ratio_bp",
    "run_checks",
    "validate_check_refs",
]

_FROZEN = ConfigDict(extra="forbid", frozen=True)
# They run for the shape without being listed in `task.yaml` (REQ-005-21).
_DEFAULTS: Final = {"classify": ("schema_valid", "label_in_set", "money_wellformed")}


class CheckItem(BaseModel):
    model_config = _FROZEN

    row_ref: str
    input: dict[str, JsonValue]
    value: dict[str, JsonValue]


class RowCheckResult(BaseModel):
    model_config = _FROZEN

    row_ref: str
    results: list[CheckResult]
    ok: bool


class CheckCount(BaseModel):
    model_config = _FROZEN

    n_pass: int
    n_fail: int
    codes: dict[str, int]


class CheckReport(BaseModel):
    """Counts only: no `detail` and no row value (REQ-005-19)."""

    model_config = _FROZEN

    target: Target
    n_items: int
    n_rows_all_pass: int
    pass_rate_bp: int
    per_check: dict[str, CheckCount]
    uncovered_fields: list[str]


def ratio_bp(numerator: int, denominator: int) -> int:
    """`numerator / denominator` in basis points, half-up; 10000 when there is nothing."""
    if denominator == 0:
        return 10000
    return (numerator * 10000 + denominator // 2) // denominator


def _planned(task: TaskSpec, target: Target) -> list[tuple[str, dict[str, JsonValue]]]:
    """The shape's defaults, then the listed checks in `task.yaml` order.

    A listed check replaces its default only when it inspects the same thing, so that listing
    one can never drop the default test of the label or of an amount.
    """
    listed = [(c.name, c.params) for c in task.checks if c.target == target.value]
    label_field = task.shape_config.get("label_field")
    replaced = {
        name
        for name, params in listed
        if {key: value for key, value in params.items() if key != "values"}
        in ({}, {"field": label_field})
    }
    empty: dict[str, JsonValue] = {}
    defaults = [(name, empty) for name in _DEFAULTS.get(task.shape, ()) if name not in replaced]
    return [*defaults, *listed]


def _run_one(check: Check, params: dict[str, JsonValue], context: CheckContext) -> CheckResult:
    try:
        checked = context.model_copy(update={"params": check.ParamsModel.model_validate(params)})
        return check.run(checked)
    except Exception:  # noqa: BLE001 - a check that raises fails the row (REQ-005-16)
        return CheckResult(
            check=check.name, target=context.target, status=CheckStatus.FAIL, code="check_error"
        )


def _uncovered(
    task: TaskSpec, planned: list[tuple[type[Check], dict[str, JsonValue]]]
) -> list[str]:
    properties = task.output_schema.get("properties")
    if not isinstance(properties, dict):
        return []
    covered: set[str] = set()
    for check, params in planned:
        try:
            covered |= check.covers(check.ParamsModel.model_validate(params), task)
        except ValidationError:  # bad params cover nothing; each row fails with `check_error`
            continue
    return sorted(set(properties) - covered)


def _count(results: list[CheckResult]) -> CheckCount:
    codes: dict[str, int] = {}
    for code in sorted(r.code for r in results if r.code is not None):
        codes[code] = codes.get(code, 0) + 1
    n_fail = sum(codes.values())
    return CheckCount(n_pass=len(results) - n_fail, n_fail=n_fail, codes=codes)


def run_checks(
    task: TaskSpec,
    target: Target,
    items: Iterable[CheckItem],
    tables: Mapping[str, ContextTable],
) -> tuple[list[RowCheckResult], CheckReport]:
    """Run every check of `target` on every item. A row passes only if all of them do."""
    planned = [(get_check(name), params) for name, params in _planned(task, target)]
    checks = [(check(), params) for check, params in planned]  # one instance for all the rows
    rows: list[RowCheckResult] = []
    for item in items:
        context = CheckContext(
            target=target,
            input=item.input,
            value=item.value,
            task=task,
            tables=tables,
            params=NoParams(),  # each check puts its own in
        )
        results = [_run_one(check, params, context) for check, params in checks]
        ok = all(result.status is CheckStatus.PASS for result in results)
        rows.append(RowCheckResult(row_ref=item.row_ref, results=results, ok=ok))
    n_ok = sum(row.ok for row in rows)
    report = CheckReport(
        target=target,
        n_items=len(rows),
        n_rows_all_pass=n_ok,
        pass_rate_bp=ratio_bp(n_ok, len(rows)),
        per_check={
            check.name: _count([r for row in rows for r in row.results if r.check == check.name])
            for check, _ in planned
        },
        uncovered_fields=_uncovered(task, planned),
    )
    return rows, report


def validate_check_refs(task: TaskSpec) -> list[TaskSpecIssue]:
    """Return every problem of the `checks` list of a task (REQ-005-05)."""
    issues: list[TaskSpecIssue] = []

    def add(index: int, part: str, code: str, message: str) -> None:
        issues.append(TaskSpecIssue(path=f"/checks/{index}/{part}", code=code, message=message))

    declared = {context.name for context in task.context}
    for index, ref in enumerate(task.checks):
        check = CHECKS.get(ref.name)
        if check is None:
            add(index, "name", "check_unknown", "No check with that name.")
            continue
        if ref.target not in check.targets:
            add(index, "target", "check_target_unsupported", "The check has no such target.")
        try:
            params = check.ParamsModel.model_validate(ref.params)
        except ValidationError:
            add(index, "params", "check_params_invalid", "The params do not fit the check.")
            continue
        if check.required_tables(params) - declared:
            add(index, "params", "check_context_missing", "A context table is not declared.")
    return issues
