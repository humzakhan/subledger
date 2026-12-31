"""The `top1_v1` challenger of a replay: a second model may only withhold (SPEC-016 1.14).

The two models are never joined. The label and confidence stay those of the entry's own model.
"""

import math
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

from subledger.api.batch import AGREEMENT_OPTIONS, RunEntry, entry_request
from subledger.api.run import Prepared, Step, prepare_run
from subledger.backends.base import verify_manifest
from subledger.backends.lookup_first import (
    LOOKUP_CONFIDENCE,
    PAYEE_LOOKUP,
    lookup_first_dev,
    route_lookup,
)
from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.backends.registry import load_predictor
from subledger.backends.rows import read_rows
from subledger.backends.threshold import decide, load_decision, select_threshold
from subledger.core.errors import ErrorCode, SubledgerError, WarningItem
from subledger.core.types import JsonValue
from subledger.replay import Choice
from subledger.replay.agreement import CapStatus, lookup_cap_status
from subledger.scoring.models import COMPARATORS
from subledger.storage.parquet import ColumnKind

__all__ = [
    "AGREEMENT_COLUMNS",
    "COMPANION",
    "AgreementPrediction",
    "HeadStore",
    "agreement_summary",
    "predict_agreement_window",
    "require_linear_heads",
    "require_references",
    "tune_agreement",
    "with_companion",
]

COMPANION = "companion"  # the artifact folder of the second model
AGREEMENT_COLUMNS: dict[str, ColumnKind] = {
    "route": "string",
    "companion_label": "string",
    "threshold": "string",  # the cut that applied to this row
}
_TOLERANCE = 1e-6


@dataclass(frozen=True, slots=True)
class AgreementPrediction:
    label: str
    confidence: float
    companion_label: str | None  # none when the lookup answered
    threshold: float | None

    @property
    def filed(self) -> bool:
        agrees = self.companion_label is None or self.companion_label == self.label
        return agrees and decide(self.confidence, self.threshold)

    def columns(self) -> dict[str, object]:
        return {
            "route": "lookup" if self.companion_label is None else "model",
            "companion_label": self.companion_label,
            "threshold": None if self.threshold is None else repr(self.threshold),
            "filed": int(self.filed),  # replaces the filing of the model's confidence alone
        }


def tune_agreement(
    artifacts: Path, model: str, dev_path: Path, limit: str, *, lookup_first: bool
) -> tuple[float | None, float | None]:
    """Return the cut of lookup answers and the cut of model rows, from outer tune rows.

    The first is the ordinary threshold, so a lookup answer is filed exactly as without the
    companion. The second is chosen on the rows that the challenger could file.
    """
    model_dir = artifacts / model
    manifest = verify_manifest(model_dir)
    other = verify_manifest(artifacts / COMPANION)
    if (manifest.labels, manifest.label_field) != (other.labels, other.label_field):
        raise SubledgerError(ErrorCode.E_VALIDATION, "The two artifacts have different labels.")
    second = {
        p.row_id: p.label
        for p in read_dev_predictions(artifacts / COMPANION / DEV_PREDICTIONS_FILE)
    }
    if lookup_first:
        routed = lookup_first_dev(artifacts / PAYEE_LOOKUP, model_dir, dev_path)
    else:
        own = {p.row_id: p for p in read_dev_predictions(model_dir / DEV_PREDICTIONS_FILE)}
        truths = read_rows(dev_path, manifest.label_field, manifest.labels)
        if own.keys() != {row.row_id for row in truths}:
            raise SubledgerError(
                ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match."
            )
        routed = [(row, own[row.row_id], False) for row in truths]
    if second.keys() != {row.row_id for row, _, _ in routed}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")
    reference = select_threshold(
        [(p.confidence, p.label == row.label) for row, p, _ in routed], limit
    )
    lookup_filed = decide(LOOKUP_CONFIDENCE, reference)
    eligible = [
        (p.confidence, p.label == row.label)
        for row, p, lookup in routed
        if (lookup_filed if lookup else second[row.row_id] == p.label)
    ]
    return reference, select_threshold(eligible, limit)


def predict_agreement_window(  # noqa: PLR0913 - the parts of one outer window
    artifacts: Path,
    model: str,
    inputs: Sequence[Mapping[str, JsonValue]],
    dev_path: Path,
    limit: str,
    *,
    lookup_first: bool,
) -> tuple[list[AgreementPrediction], float | None]:
    """Tune, then answer the test rows. Also return the cut of the model rows."""
    lookup_cut, model_cut = tune_agreement(
        artifacts, model, dev_path, limit, lookup_first=lookup_first
    )
    outputs: list[dict[str, JsonValue]] = [{} for _ in inputs]
    rest = list(range(len(inputs)))
    if lookup_first:
        folder = artifacts / PAYEE_LOOKUP
        sure = load_predictor(folder)
        outputs, rest = route_lookup(inputs, sure, load_decision(folder).threshold)
    found: list[AgreementPrediction] = [
        AgreementPrediction(str(output.get("label")), LOOKUP_CONFIDENCE, None, lookup_cut)
        for output in outputs
    ]
    if rest:
        asked = [inputs[index] for index in rest]
        answers = load_predictor(artifacts / model).predict(asked)
        others = load_predictor(artifacts / COMPANION).predict(asked)
        for index, answer, other in zip(rest, answers, others, strict=True):
            confidence = answer["confidence"]
            assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
            found[index] = AgreementPrediction(
                str(answer["label"]), float(confidence), str(other["label"]), model_cut
            )
    return found, model_cut


def with_companion(
    entry: RunEntry,
    ready: Prepared,
    project: Path | None,
    task: str,
    dataset: list[str],
) -> tuple[Prepared, Step]:
    """The checked companion step, and `ready` with the backend that trains it."""
    member = entry.companion
    assert member is not None  # noqa: S101 - the caller checked it
    asked = entry.model_copy(
        update={
            "rung": member.rung,
            "backend": member.backend,
            "params": member.params,
            "lookup_first": False,
        }
    )
    second = prepare_run(entry_request(asked, project, task, dataset))
    pairs = ((ready, ready.models[0]), (second, second.models[0]))
    if any(
        step.method in COMPARATORS
        or owner.backends[step.backend].capabilities().data_leaves_machine
        for owner, step in pairs
    ):
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "agreement needs two local models, not baselines."
        )
    merged = replace(ready, backends={**second.backends, **ready.backends})
    return merged, replace(second.models[0], folder=COMPANION)


def require_references(entries: Sequence[tuple[str, RunEntry]], reference: str) -> None:
    """Each challenger is paired with the reference entry of its seed (section 1.14)."""
    omit = {"name", *AGREEMENT_OPTIONS}
    plain = {
        entry.seed: entry.model_dump(exclude=omit)
        for name, entry in entries
        if name == reference and entry.companion is None and not entry.experiments
    }
    for _, entry in entries:
        if entry.companion and plain.get(entry.seed) != entry.model_dump(exclude=omit):
            raise SubledgerError(
                ErrorCode.E_VALIDATION,
                "agreement needs a reference entry that differs in nothing else.",
            )


def require_linear_heads(candidates: Sequence[tuple[Prepared, Step | None]]) -> None:
    """`--keep-heads` keeps small linear heads only."""
    for ready, companion in candidates:
        steps = [ready.models[0], *([companion] if companion else [])]
        if ready.blend_percent is not None or any(
            step.method not in ("tfidf_logreg", "embedding_head")
            or step.params.get("head", "logreg") != "logreg"
            for step in steps
        ):
            raise SubledgerError(
                ErrorCode.E_VALIDATION,
                "--keep-heads needs logreg embedding heads or tfidf_logreg models.",
            )


def agreement_summary(  # noqa: PLR0913, PLR0917 - the parts of one aggregate
    challengers: Sequence[tuple[str, RunEntry]],
    predictions: Sequence[Mapping[str, object]],
    truths: Mapping[str, str],
    limit: Fraction,
    reference: str,
    choice: Choice,
) -> list[dict[str, object]]:
    """One counts-free summary for each challenger name, from `(name, entry)` pairs.

    The confirm months are read only for the entry that the choice rule chose.
    """
    opened = choice.reason not in ("too_few_months", "reference_incomplete")
    found: list[dict[str, object]] = []
    for name, lookup_first in dict.fromkeys((name, e.lookup_first) for name, e in challengers):
        seeds = {entry.seed for other, entry in challengers if other == name}
        found.append(
            _agreement_entry(
                name,
                [row for row in predictions if row["entry"] == name],
                [r for r in predictions if r["entry"] == reference and r["seed"] in seeds],
                truths,
                limit,
                seeds=seeds,
                months=(*choice.choose_months, *choice.confirm_months),
                selection=choice.choose_months if opened and lookup_first else (),
                confirmation=choice.confirm_months
                if opened and lookup_first and choice.chosen == name
                else (),
            )
        )
    return found


def _matches(mine: Mapping[str, object], reference: Mapping[str, object]) -> bool:
    """The same answer, and the same filing of a lookup answer."""
    if mine["route"] == "lookup" and mine["filed"] != reference["filed"]:
        return False
    return mine["label"] == reference["label"] and math.isclose(
        float(str(mine["confidence"])),
        float(str(reference["confidence"])),
        rel_tol=0,
        abs_tol=_TOLERANCE,
    )


def _agreement_entry(  # noqa: PLR0913 - one entry of the aggregate
    name: str,
    mine: Sequence[Mapping[str, object]],
    reference: Sequence[Mapping[str, object]],
    truths: Mapping[str, str],
    limit: Fraction,
    *,
    seeds: set[int],
    months: Sequence[str],
    selection: Sequence[str],
    confirmation: Sequence[str],
) -> dict[str, object]:
    """The counts-free summary of one challenger.

    An empty `selection` or `confirmation` means that the choice rule did not open those months.
    """

    def key(row: Mapping[str, object]) -> tuple[str, str, str]:
        return str(row["seed"]), str(row["month"]), str(row["row_id"])

    base = {key(row): row for row in reference}
    matched = bool(mine) and {key(row) for row in mine} == base.keys()

    def part(seed: int, wanted: Sequence[str]) -> list[Mapping[str, object]] | None:
        """The rows of one configured seed, or None when one of the months has none."""
        found = [row for row in mine if row["seed"] == seed and row["month"] in wanted]
        return found if {str(row["month"]) for row in found} == set(wanted) else None

    def cap(wanted: Sequence[str]) -> CapStatus:
        # Each seed is judged alone: pooled seeds would count one row more than once.
        statuses: set[CapStatus] = set()
        for seed in sorted(seeds):
            rows = part(seed, wanted) if wanted else None
            if rows is None:
                return "unavailable"
            decided = [
                (row["route"] == "lookup", row["label"] == truths[str(row["row_id"])])
                for row in rows
                if row["route"] == "model" or row["filed"]
            ]
            statuses.add(lookup_cap_status(decided, limit))
        return statuses.pop() if len(statuses) == 1 else "unavailable"

    return {
        "name": name,
        "reference_match": matched
        and all(part(seed, months) is not None for seed in seeds)
        and all(_matches(row, base[key(row)]) for row in mine),
        "selection": cap(selection),
        "confirmation": cap(confirmation),
    }


@dataclass(frozen=True, slots=True)
class HeadStore:
    """Where `--keep-heads` copies the fitted heads, and the windows that it could not keep."""

    folder: Path
    lost: list[tuple[int, str]] = field(default_factory=list[tuple[int, str]])

    def keep(self, artifacts: Path, folders: Sequence[str], index: int, month: str) -> None:
        """Copy the heads of one window to their folder, or to the next free suffix of it.

        A head that cannot be kept is recorded and fails nothing (REQ-016-53).
        """
        target = self.folder / f"e{index}-{month}"
        partial = target.with_name(f"{target.name}.partial")
        try:
            shutil.rmtree(partial, ignore_errors=True)  # what a stopped copy left
            for folder in folders:
                shutil.copytree(artifacts / folder, partial / folder)
            free, place = target, 1
            while free.exists():
                place += 1
                free = target.with_name(f"{target.name}.{place}")
            partial.rename(free)
        except OSError:  # its text may hold a path
            shutil.rmtree(partial, ignore_errors=True)
            self.lost.append((index, month))

    def warnings(self) -> list[WarningItem]:
        message = "The head of entry {}, month {} was not kept. The replay counts stand."
        return [
            WarningItem(code="head_not_kept", message=message.format(index, month))
            for index, month in self.lost
        ]
