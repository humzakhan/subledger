"""The report files, the report id and the scorer code hash (SPEC-007 section 1.3)."""

from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Final

from pydantic import ValidationError

from subledger.core.errors import ErrorCode, SubledgerError, WarningItem
from subledger.core.fsio import atomic_write_bytes, atomic_write_text
from subledger.core.ids import canonical_json, content_id, sha256_bytes
from subledger.scoring.models import MATCH_RULE, Metric, Report, RungRow
from subledger.storage.runs import RunStore

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = [
    "load_report",
    "read_report",
    "render_markdown",
    "report_id_for",
    "report_warnings",
    "scorer_hash",
    "write_report",
]

_OUTSIDE_BODY: Final = {"report_id", "run_id", "generated_at", "n_prior_evaluations"}
# Version 4 body fields. A version 3 body never had them, so its id must not cover them.
_NEW_BODY_FIELDS: Final = {"n_cases", "n_distinct_unit_values"}
# Beside `scoring/*.py`, the files of the package that decide a score (REQ-007-29).
_SHARED_SCORING_FILES: Final = (
    "backends/threshold.py",
    "backends/links.py",
    "backends/builtin_predictors.py",
    "backends/installed.py",
    "shapes/classify.py",
    "shapes/match.py",
)
_CLASSIFY_COLUMNS: Final = ("accuracy", "macro_f1", "accuracy_at_coverage")
_MATCH_COLUMNS: Final = (
    "unit_precision",
    "unit_recall",
    "link_precision",
    "link_recall",
    "candidate_recall",
    "false_link_rate",
)
_TIERS: Final = {"T0": "convention", "T1": "sealed", "T2": "isolated"}
_SMOKE_LINE: Final = (
    "**SMOKE TEST ONLY.** Synthetic holdout. This score is not evidence of real-world performance."
)


def scorer_hash() -> str:
    """Return the SHA-256 over the bytes of the scoring code (REQ-007-29).

    The scoring `*.py` files in name order, then the shared rules they score with.
    """
    scoring = Path(__file__).parent
    package = scoring.parent
    shared = [package / name for name in _SHARED_SCORING_FILES]
    digest = sha256()
    for path in [*sorted(scoring.glob("*.py"), key=lambda p: p.name), *shared]:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def report_id_for(report: Report) -> str:
    """Return the content id of the body: no `run_id`, no time, no path (REQ-007-15)."""
    exclude = _OUTSIDE_BODY | _NEW_BODY_FIELDS if report.scorer_version == "3" else _OUTSIDE_BODY
    return content_id("rep", report.model_dump(mode="json", exclude=exclude))


def report_warnings(report: Report) -> list[WarningItem]:
    """Return the warnings that every result about this report carries."""
    warnings: list[WarningItem] = []
    if report.evidence == "smoke":
        warnings.append(
            WarningItem(code="smoke_evidence", message="Synthetic holdout: smoke test only.")
        )
    if report.split.get("method") == "random":
        warnings.append(WarningItem(code="random_split", message="The holdout is a random split."))
    if report.sampling_unit == "match_unit" and report.gate_inputs.candidate == MATCH_RULE:
        warnings.append(
            WarningItem(code="rule_is_candidate", message="Only no_link is left to beat.")
        )
    return warnings


def _bounds(lower: float | None, upper: float | None) -> str:
    return "no interval" if lower is None or upper is None else f"[{lower:.3f}, {upper:.3f}]"


def _cell(metric: Metric) -> str:
    return f"{metric.value:.3f} {_bounds(metric.lower, metric.upper)}"


def _table(rows: list[RungRow], names: tuple[str, ...]) -> list[str]:
    lines = [
        "| rung | " + " | ".join([*names, "achieved_coverage"]) + " |",
        "|---" * (len(names) + 2) + "|",
    ]
    for row in rows:
        # `candidate_recall` is absent for a rung that lists no candidates.
        cells = [_cell(row.metrics[name]) if name in row.metrics else "-" for name in names]
        cells.append(_cell(row.automation.achieved_coverage))
        lines.append(f"| {row.rung} | " + " | ".join(cells) + " |")
    return lines


def _increment_block(report: Report) -> list[str]:
    increment = report.increment
    lines = [f"## Incremental automation over {increment.versus}", ""]
    if not increment.sufficient:
        units = "units" if report.sampling_unit == "match_unit" else "payees"
        lines += [f"evidence_insufficient: too few {units} for an interval.", ""]
    deltas = [
        ("reviews saved per 100", increment.reviews_saved_per_100),
        ("accepted errors per 100", increment.accepted_errors_per_100),
    ]
    for group, delta in sorted((increment.by_novelty or {}).items()):
        deltas.append((f"reviews saved per 100, {group} payees", delta))
    lines += [f"- {name}: {d.value:+.2f} {_bounds(d.lower, d.upper)}" for name, d in deltas]
    return lines


def render_markdown(report: Report) -> str:
    """Return `report.md` for a report, in the line order of SPEC-007 section 1.3."""
    head = f"Tier {report.tier} ({_TIERS[report.tier]})"
    if report.tier != "T2":
        head += ": an agent in the loop is not isolated from the holdout."
    # The smoke line is line two, so no blank line sits between it and the tier line.
    lines = [head, _SMOKE_LINE] if report.evidence == "smoke" else [head]
    lines += ["", f"Gate: {'PASSED' if report.gate.passed else 'FAILED'}", ""]
    for reason in report.gate.reasons:
        observed = "none" if reason.observed is None else f"{reason.observed:.4g}"
        lines.append(
            f"- {reason.code}: {reason.metric} required {reason.required:.4g}, observed {observed}"
        )
    if report.gate.reasons:
        lines.append("")
    match = report.sampling_unit == "match_unit"
    columns = _MATCH_COLUMNS if match else _CLASSIFY_COLUMNS
    lines += _table([report.candidate, *report.baselines], columns)
    lines += ["", *_increment_block(report), "", "## Lineage", ""]
    lines += [f"- {name}: {value}" for name, value in report.lineage.model_dump().items()]
    lines += [
        f"- split: {report.split.get('method')} ({report.split.get('evaluation_kind')})",
        f"- holdout: {report.n_cases} cases, {report.n_holdout} records, "
        f"{report.n_units} units with a true link, {report.holdout_hash}"
        if match
        else f"- holdout: {report.n_holdout} rows, {report.n_units} payees, {report.holdout_hash}",
        f"- report_id: {report.report_id}",
        f"- scorer_hash: {report.scorer_hash}",
    ]
    if match:
        lines.append(f"- distinct unit values: {report.n_distinct_unit_values}")
    if report.n_prior_evaluations is not None:
        lines.append(f"- prior evaluations on this holdout: {report.n_prior_evaluations}")
    return "\n".join(lines) + "\n"


def write_report(run_dir: Path, report: Report) -> str:
    """Write `metrics.json`, `report.md` and, last, `report.json`.

    Return the SHA-256 of the `report.json` bytes written.
    """
    metrics = report.model_dump(
        mode="json",
        include={"candidate", "baselines", "increment", "n_holdout", "evidence", "tier"},
    )
    atomic_write_text(run_dir / "metrics.json", canonical_json(metrics).decode("utf-8") + "\n")
    atomic_write_text(run_dir / "report.md", render_markdown(report))
    data = (report.model_dump_json(indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(run_dir / "report.json", data)
    return sha256_bytes(data)


def read_report(run_dir: Path) -> tuple[Report, str]:
    """Return the report of a run directory and the SHA-256 of the bytes it was parsed from."""
    path = run_dir / "report.json"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "The run has no evaluation report.")
    data = path.read_bytes()
    try:
        return Report.model_validate_json(data), sha256_bytes(data)
    except ValidationError:
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "The stored report is not a valid report."
        ) from None


def load_report(project: "Project", run_id: str) -> Report:
    """Return the stored `report.json` of a run (`eval.report`); `E_RUN_NOT_FOUND` if none."""
    return read_report(RunStore(project).get(run_id).run_dir)[0]
