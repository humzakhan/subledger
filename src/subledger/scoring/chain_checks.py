"""The checks on the served artifacts before the quota charge (SPEC-007 section 1.2b, ADR-028).

They run on the artifact, on both comparators and on every member. They read manifests and the
files of an upstream run. They read no holdout row: the evaluator passes in the two facts they
need about this holdout, and each is one value.

No message holds a date, a count or an ID, and no cause is kept: a cause can hold row text.
"""

import json
import re
from collections.abc import Callable, Iterator, Sequence
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Final

from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    ArtifactMember,
    UpstreamRun,
)
from subledger.backends.builtin_predictors import is_builtin_predictor
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id, sha256_file
from subledger.core.types import JsonValue
from subledger.scoring.models import CANDIDATE
from subledger.scoring.receipt import artifact_dir
from subledger.shapes.enums import Shape
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file, spec_hash

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["check_artifacts", "parse_day", "record_days"]

_FOREIGN: Final = "A real holdout needs predictors that ship with Subledger."
_UPSTREAM: Final = "An upstream model of this chain failed a check."
_DAY: Final = re.compile(r"\d{4}-\d{2}-\d{2}")


def _refused() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, _UPSTREAM)


def parse_day(value: JsonValue) -> date:
    """A `YYYY-MM-DD` date. No date and any other form are refused."""
    if not isinstance(value, str) or _DAY.fullmatch(value) is None:
        raise _refused()
    return date.fromisoformat(value)


def record_days(row_input: dict[str, JsonValue], field: str, *, match: bool) -> list[date]:
    """The date of a row, or of every record of a case. Never empty, and none may be missing."""
    holders = row_input.get("records") if match else [row_input]
    if not isinstance(holders, list) or not holders:
        raise _refused()
    days: list[date] = []
    for holder in holders:
        if not isinstance(holder, dict):
            raise _refused()
        days.append(parse_day(holder.get(field)))
    return days


def _members(
    directory: Path, manifest: ArtifactManifest
) -> Iterator[tuple[ArtifactMember, ArtifactManifest]]:
    """Every member at any depth. `verify_manifest` has already checked the whole tree."""
    for member in manifest.members:
        folder = directory / MEMBERS_DIR / member.name
        nested = ArtifactManifest.model_validate_json((folder / MANIFEST_FILE).read_bytes())
        yield member, nested
        yield from _members(folder, nested)


def _visible_inputs(run_dir: Path) -> tuple[dict[str, JsonValue], list[str]]:
    """The row IDs of each split of a run, and the `input_json` of every row."""
    import duckdb  # noqa: PLC0415 - heavy, loaded only when needed

    ids: dict[str, JsonValue] = {}
    inputs: list[str] = []
    with duckdb.connect() as db:
        for split in ("train", "dev"):
            path = run_dir / "inputs" / f"{split}.parquet"
            rows = db.execute(
                "SELECT row_id, input_json FROM read_parquet(?) ORDER BY row_id", [str(path)]
            ).fetchall()
            ids[split] = [str(row_id) for row_id, _ in rows]
            inputs += [str(value) for _, value in rows]
    return ids, inputs


def _check_upstream(
    project: "Project", member: ArtifactMember, run: UpstreamRun, before: date
) -> None:
    """The run exists, made this member, and saw only rows dated before `before`."""
    record = RunStore(project).get(run.run_id)
    state = project.protected().holdout_state(run.task)
    spec = load_task_file(project.paths().task_dir(run.task) / "task.yaml")
    frozen = state.frozen
    # The frozen spec hash pins `time_field` and the shape to what the run's rows were split by.
    if (
        record.task != run.task
        or not state.locked
        or frozen is None
        or frozen.split.get("method") != "time"
        or spec.split.time_field is None
        or spec_hash(spec) != frozen.spec_hash
        or record.config.get("task_spec_hash") != frozen.spec_hash
    ):
        raise _refused()
    served = artifact_dir(record.run_dir, str(record.config.get("serving_rung", CANDIDATE)))
    if sha256_file(served / MANIFEST_FILE) != member.manifest_sha256:
        raise _refused()
    ids, inputs = _visible_inputs(record.run_dir)
    # The files must list the rows that the run was configured with, so none can be left out.
    if content_id("dh", ids) != record.config.get("dataset_hash"):
        raise _refused()
    match = spec.shape is Shape.MATCH
    for text in inputs:
        days = record_days(json.loads(text), spec.split.time_field, match=match)
        if max(days) >= before:
            raise _refused()


def check_artifacts(
    project: "Project",
    served: Sequence[tuple[Path, ArtifactManifest]],
    *,
    has_real_row: Callable[[], bool],
    earliest_day: Callable[[], date],
) -> list[UpstreamRun]:
    """Refuse a foreign predictor on real rows, and a failed upstream member (REQ-007-52, 53).

    `served` holds each verified artifact directory with its manifest. Each callable is used only
    when its answer is needed. Return the upstream runs, for the champion check of promotion.
    """
    members: list[tuple[ArtifactMember, ArtifactManifest]] = []
    for directory, manifest in served:
        members += _members(directory, manifest)
    manifests = [manifest for _, manifest in [*served, *members]]
    predictors = sorted({manifest.predictor for manifest in manifests})
    if not all(map(is_builtin_predictor, predictors)) and has_real_row():
        raise SubledgerError(ErrorCode.E_VALIDATION, _FOREIGN)
    copied = [(member, member.upstream) for member, _ in members if member.upstream is not None]
    if not copied:
        return []
    try:
        before = earliest_day()
        for member, run in copied:
            _check_upstream(project, member, run, before)
    except Exception:  # noqa: BLE001 - every fault gives the same refusal and carries no row text
        raise _refused() from None
    return [run for _, run in copied]
