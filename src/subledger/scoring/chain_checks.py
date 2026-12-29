"""The checks on the served artifacts before the quota charge (SPEC-007 section 1.2b, ADR-028).

They run on the artifact, on both comparators and on every member and sibling at any depth. A
sibling is a model that a `lookup_first` or `blend` artifact names beside itself. The checks read
manifests, the files of an upstream run and the dates that the carve stored. They read no holdout
row: the evaluator passes in the one fact that needs one.

No message holds a date, a count or an ID, and no cause is kept: a cause can hold row text.
"""

import json
import re
from collections.abc import Callable, Generator, Iterator, Sequence
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Final

from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    ArtifactMember,
    UpstreamRun,
    sibling_artifacts,
)
from subledger.backends.builtin_predictors import is_builtin_predictor
from subledger.backends.registry import read_listed_manifest, read_member_manifest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id, sha256_bytes, sha256_file
from subledger.core.types import JsonValue
from subledger.data.dataset import make_record
from subledger.scoring.models import CANDIDATE
from subledger.scoring.receipt import artifact_dir
from subledger.shapes.enums import Shape
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file, spec_hash

if TYPE_CHECKING:
    from subledger.storage.project import Project
    from subledger.storage.records import FrozenControls
    from subledger.taskspec.models import TaskSpec

__all__ = ["check_artifacts", "earliest_day", "one_refusal", "verified_digest"]

_FOREIGN: Final = "A real holdout needs predictors that ship with Subledger."
_ROWS: Final = "A model of this run was not trained on the rows that the run names."
_UPSTREAM: Final = "An upstream model of this chain failed a check."
_TREE: Final = "An artifact of this run names a model outside the run folder, or itself."
# A member or a sibling: its member entry if it is one, its manifest and the run of its rows.
type _Held = tuple["ArtifactMember | None", ArtifactManifest, "UpstreamRun | None"]
_DAY: Final = re.compile(r"\d{4}-\d{2}-\d{2}")


def _refused(message: str = _UPSTREAM) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _parse_day(value: JsonValue) -> date:
    """A `YYYY-MM-DD` date. No date and any other form are refused."""
    if not isinstance(value, str) or _DAY.fullmatch(value) is None:
        raise _refused()
    return date.fromisoformat(value)


def earliest_day(spec: "TaskSpec", frozen: "FrozenControls") -> date:
    """The date that no upstream row may reach (REQ-007-53). The carve stored it: `holdout_cut`
    for Classify and `first_record` for Match, where a case is split by its latest record."""
    if frozen.split.get("method") != "time":
        raise _refused()
    if spec.shape is Shape.MATCH:
        return _parse_day(frozen.split.get("first_record"))
    cutoff = frozen.split.get("cutoff")
    return _parse_day(cutoff.get("holdout_cut") if isinstance(cutoff, dict) else None)


def _record_days(row_input: dict[str, JsonValue], field: str, *, match: bool) -> list[date]:
    """The date of a row, or of every record of a case. Never empty, and none may be missing."""
    holders = row_input.get("records") if match else [row_input]
    if not isinstance(holders, list) or not holders:
        raise _refused()
    days: list[date] = []
    for holder in holders:
        if not isinstance(holder, dict):
            raise _refused()
        days.append(_parse_day(holder.get(field)))
    return days


def _held(
    directory: Path,
    manifest: ArtifactManifest,
    holder: UpstreamRun | None,
    root: Path,
    above: frozenset[Path],
) -> Iterator[_Held]:
    """Every member and sibling at any depth and in any mix, each with the run whose rows it was
    trained on: its own `upstream`, or else that of what holds it. None is the run being scored.

    `verify_manifest` has checked the tree. Each manifest is read again against the hash that its
    parent lists, so no other manifest can be the one that is checked. A directory outside the run
    folder `root`, or one that holds itself, is refused.
    """
    real = directory.resolve()
    if not real.is_relative_to(root) or real in above:
        raise _refused(_TREE)
    here = above | {real}
    for member in manifest.members:
        nested = read_member_manifest(directory, member)
        run = member.upstream or holder
        yield member, nested, run
        yield from _held(directory / MEMBERS_DIR / member.name, nested, run, root, here)
    for sibling, digest in sibling_artifacts(directory, manifest):
        nested = read_listed_manifest(sibling, digest)
        yield None, nested, holder
        yield from _held(sibling, nested, holder, root, here)


def _visible_rows(run_dir: Path) -> dict[str, list[tuple[str, str, str]]]:
    """`(row_id, input_json, label_json)` of every train and dev row of a run."""
    import duckdb  # noqa: PLC0415 - heavy, loaded only when needed

    found: dict[str, list[tuple[str, str, str]]] = {}
    with duckdb.connect() as db:
        for split in ("train", "dev"):
            path = run_dir / "inputs" / f"{split}.parquet"
            rows = db.execute(
                "SELECT row_id, input_json, label_json FROM read_parquet(?) ORDER BY row_id",
                [str(path)],
            ).fetchall()
            found[split] = [(str(a), str(b), str(c)) for a, b, c in rows]
    return found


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
    splits = _visible_rows(record.run_dir)
    ids: dict[str, JsonValue] = {name: [row[0] for row in rows] for name, rows in splits.items()}
    # The files must list the rows that the run was configured with, so none can be left out.
    if content_id("dh", ids) != record.config.get("dataset_hash"):
        raise _refused()
    match = spec.shape is Shape.MATCH
    for row_id, input_json, label_json in [*splits["train"], *splits["dev"]]:
        row_input = json.loads(input_json)
        # `dataset_hash` covers IDs only. An ID covers the input, so an edited date changes it.
        made = make_record(row_input, json.loads(label_json), split="", group_by=(), source_row=0)
        if made.row_id != row_id:
            raise _refused()
        if max(_record_days(row_input, spec.split.time_field, match=match)) >= before:
            raise _refused()


@contextmanager
def one_refusal(upstreams: Sequence[UpstreamRun]) -> Generator[None]:
    """Around what runs between `check_artifacts` and the charge. With an upstream member, any
    fault there gives the refusal of a failed upstream check. A different answer would show that
    the check passed, and free tries could then find `first_record` (REQ-007-53)."""
    try:
        yield
    except Exception:
        if not upstreams:
            raise
        raise _refused() from None


def verified_digest(verified: Sequence[tuple[str, Path, ArtifactManifest]], rung: str) -> str:
    """The hash of the manifest bytes of `rung`, which must still hold the verified manifest.

    Take it before `predict` runs, so the report and the receipt name what was scored and not
    what the directory holds afterwards (REQ-007-39).
    """
    directory, manifest = next((path, held) for name, path, held in verified if name == rung)
    content = (directory / MANIFEST_FILE).read_bytes()
    if ArtifactManifest.model_validate_json(content) != manifest:
        raise _refused("The artifact changed after it was checked.")
    return sha256_bytes(content)


def check_artifacts(
    project: "Project",
    served: Sequence[tuple[Path, ArtifactManifest]],
    *,
    dataset_hash: str,
    has_real_row: Callable[[], bool],
    earliest_day: Callable[[], date],
) -> list[UpstreamRun]:
    """Refuse a foreign predictor on real rows, a model trained on other rows than its run names,
    a failed upstream member and a tree that leaves the run folder (REQ-007-52, REQ-007-53).

    `served` holds each verified artifact directory with its manifest, and `dataset_hash` is that
    of the scored run. Each callable is used only when its answer is needed. Return the upstream
    runs, for the champion check of promotion.
    """
    held: list[_Held] = []
    for directory, manifest in served:
        run_folder = directory.parents[1].resolve()  # `<run>/artifacts/<rung>`
        held += _held(directory, manifest, None, run_folder, frozenset())
    manifests = [manifest for _, manifest in served] + [nested for _, nested, _ in held]
    predictors = sorted({manifest.predictor for manifest in manifests})
    if not all(map(is_builtin_predictor, predictors)) and has_real_row():
        raise _refused(_FOREIGN)
    own = [manifest for _, manifest in served]
    own += [nested for _, nested, run in held if run is None]
    if any(manifest.trained_on.get("dataset_hash") != dataset_hash for manifest in own):
        raise _refused(_ROWS)
    copied = [(member, nested, run) for member, nested, run in held if run is not None]
    if not copied:
        return []
    try:
        before = earliest_day()
        for member, nested, run in copied:  # a holder comes before what it holds
            if member is not None and member.upstream is not None:
                _check_upstream(project, member, run, before)
            trained = RunStore(project).get(run.run_id).config.get("dataset_hash")
            if nested.trained_on.get("dataset_hash") != trained:
                raise _refused()
    except Exception:  # noqa: BLE001 - every fault gives the same refusal and carries no row text
        raise _refused() from None
    return [member.upstream for member, _, _ in held if member and member.upstream is not None]
