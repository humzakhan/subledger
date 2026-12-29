"""The other task behind a `model.from_task` step: open it, check it (V13) and copy its model.

This module reads the project; `pipelines.builtin.tasks` holds the rule over plain facts
(SPEC-015 section 1.10). Nothing here returns, prints or logs a date of the other task.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final

from subledger.api.context import load_task
from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    UpstreamRun,
    verify_manifest,
)
from subledger.backends.builtin_predictors import is_builtin_predictor
from subledger.backends.registry import read_member_manifest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_file
from subledger.core.privacy import PrivacyPolicy, combine_policies, stricter_policy
from subledger.core.types import JsonValue
from subledger.jobs.models import JobState
from subledger.jobs.service import list_jobs, refresh
from subledger.pipelines.builtin.tasks import (
    FromTaskConfig,
    ScoredFacts,
    UpstreamFacts,
    check_v13,
)
from subledger.pipelines.checker import CheckedStep
from subledger.pipelines.faults import Faults
from subledger.pipelines.reuse import copy_artifact
from subledger.pipelines.types import ModelValue, Record
from subledger.scoring.chain_checks import earliest_day
from subledger.scoring.models import CANDIDATE
from subledger.scoring.receipt import artifact_dir
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["Upstream", "check", "combined", "models", "open_upstreams", "recorded"]

_DAY: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_TYPE_KEYS: Final = ("type", "$ref", "format")


@dataclass(frozen=True, slots=True)
class Upstream:
    step: str
    run: UpstreamRun
    facts: UpstreamFacts | None = None  # None: that task has no such run
    served: Path | None = None  # the artifact that the run serves
    manifest_sha256: str = ""
    policy: PrivacyPolicy | None = None
    dataset_ids: tuple[str, ...] = ()


def _field_types(spec: TaskSpec, names: Sequence[str] | None = None) -> dict[str, str]:
    """The `type`, `$ref` and `format` of each named property; of every property with no names."""
    properties = spec.input_schema.get("properties")
    if not isinstance(properties, dict):
        return {}
    found: dict[str, str] = {}
    for name in properties if names is None else names:
        schema = properties.get(name)
        if isinstance(schema, dict):
            kept = {key: schema[key] for key in _TYPE_KEYS if key in schema}
            found[name] = canonical_json(kept).decode()
    return found


def _read_fields(spec: TaskSpec) -> dict[str, str]:
    """The fields that a model of a Classify task reads."""
    config = spec.shape_config
    text = config.get("text_fields")
    names = [str(name) for name in text] if isinstance(text, list) else []
    if isinstance(payee := config.get("payee_field"), str):
        names.append(payee)
    return _field_types(spec, names)


def _artifact_fault(served: Path) -> str | None:
    """Why a chain cannot hold the artifact of `served`, or None."""
    # `lookup_first` and `blend` keep their parts in other run folders: a copy would break them.
    if next(served.rglob("members.json"), None) is not None:
        return "keeps parts of itself in other run folders"
    try:
        pending: list[tuple[Path, ArtifactManifest]] = [(served, verify_manifest(served))]
        while pending:
            directory, manifest = pending.pop()
            if manifest.predictor == "chain":
                return "is itself a chain"
            if not is_builtin_predictor(manifest.predictor):
                return "holds a predictor that Subledger does not ship"
            pending += [
                (directory / MEMBERS_DIR / member.name, read_member_manifest(directory, member))
                for member in manifest.members
            ]
    except SubledgerError:
        return "does not verify"
    return None


def _succeeded(project: Project, record: RunRecord) -> bool:
    if not (record.run_dir / "dev_metrics.json").is_file():
        return False
    if (record.run_dir / "failed.json").is_file():
        return False
    jobs = list_jobs(project, record.run_id)
    return all(refresh(project, job.job_id).state is JobState.SUCCEEDED for job in jobs)


def _open(project: Project, step: str, config: FromTaskConfig) -> Upstream:
    run = UpstreamRun(task=config.task, run_id=config.run)
    try:
        spec = load_task(project, config.task)
        record = RunStore(project).get(config.run)
    except SubledgerError:
        return Upstream(step, run)
    if record.task != config.task:
        return Upstream(step, run)
    state = project.protected().holdout_state(config.task)
    frozen = state.frozen if state.locked else None
    first: date | None = None
    policy = spec.privacy
    if frozen is not None:
        policy = stricter_policy(policy, {"privacy_class": frozen.privacy_class})
        try:
            first = earliest_day(spec, frozen)
        except (SubledgerError, ValueError):
            first = None  # V13 refuses it with the text of every other date fault
    try:
        served = artifact_dir(record.run_dir, str(record.config.get("serving_rung", CANDIDATE)))
    except SubledgerError:  # not the name of a rung
        served = record.run_dir / "artifacts" / CANDIDATE
        fault = "has no artifact"
    else:
        fault = _artifact_fault(served) if (served / MANIFEST_FILE).is_file() else "has no artifact"
    manifest = served / MANIFEST_FILE
    facts = UpstreamFacts(
        shape=spec.shape,
        succeeded=_succeeded(project, record),
        replay=record.config.get("purpose") == "replay",
        run_spec_hash=str(record.config.get("task_spec_hash", "")),
        spec_hash=spec_hash(spec),
        frozen_spec_hash=None if frozen is None else frozen.spec_hash,
        split_method=None if frozen is None else str(frozen.split.get("method")),
        first_holdout_day=first,
        read_fields=_read_fields(spec) if spec.shape is Shape.CLASSIFY else {},
        artifact_fault=fault,
    )
    ids = record.config.get("dataset_ids")
    return Upstream(
        step=step,
        run=run,
        facts=facts,
        served=served,
        manifest_sha256=sha256_file(manifest) if manifest.is_file() else "",
        policy=stricter_policy(policy, record.config),
        dataset_ids=tuple(map(str, ids)) if isinstance(ids, list) else (),
    )


def open_upstreams(project: Project, steps: Sequence[CheckedStep]) -> tuple[Upstream, ...]:
    """One for each `model.from_task` step. Reads no dataset and no holdout row."""
    return tuple(
        _open(project, step.name, step.config)
        for step in steps
        if isinstance(step.config, FromTaskConfig)
    )


def _day(value: JsonValue) -> date | None:
    if not isinstance(value, str) or _DAY.fullmatch(value) is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _scored(project: Project, spec: TaskSpec, records: Sequence[Record]) -> ScoredFacts:
    state = project.protected().holdout_state(spec.name)
    frozen = state.frozen if state.locked else None
    days: list[date | None] = []
    for record in records:
        held = record.values.get("records")
        found = [
            _day(item.get(spec.split.time_field or "")) if isinstance(item, dict) else None
            for item in (held if isinstance(held, list) else [])
        ]
        days += found or [None]  # a case with no records shows no date
    return ScoredFacts(
        record_fields=_field_types(spec),
        spec_hash=spec_hash(spec),
        frozen_spec_hash=None if frozen is None else frozen.spec_hash,
        split_method=None if frozen is None else str(frozen.split.get("method")),
        days=days,
    )


def check(
    project: Project,
    spec: TaskSpec,
    upstreams: Sequence[Upstream],
    records: Sequence[Record],
) -> None:
    """Rule V13 for each step. `records` are the train and dev rows of the scored task."""
    scored = _scored(project, spec, records)
    faults = Faults()
    for item in upstreams:
        for fault in check_v13(item.facts, scored):
            faults.add(
                "V13",
                ("steps", item.step, "config"),
                fault.text,
                expected=fault.expected or "a run that this pipeline may use",
                actual=fault.actual or "refused",
            )
    faults.stop()


def combined(own: PrivacyPolicy, upstreams: Sequence[Upstream]) -> PrivacyPolicy:
    """The policy of a run that uses `own` rows and the models of `upstreams`."""
    for item in upstreams:
        if item.policy is not None:
            own = combine_policies(own, item.policy)
    return own


def recorded(policy: PrivacyPolicy, upstreams: Sequence[Upstream]) -> dict[str, JsonValue]:
    """What the run config and the chain keep of a run that uses another task."""
    return {
        "privacy_class": policy.privacy_class.value,
        "privacy_allow": list(policy.allow),
        "upstream": [item.run.model_dump(mode="json") for item in upstreams],
    }


def models(upstreams: Sequence[Upstream], artifacts: Path | None) -> Mapping[str, ModelValue]:
    """The model of each step. With `artifacts`, a copy in the run folder that is the artifact
    that was checked; without, the artifact of the upstream run itself, to plan with."""
    found: dict[str, ModelValue] = {}
    for item in upstreams:
        assert item.served is not None  # noqa: S101 - `check` refused a step with no run
        directory = item.served
        if artifacts is not None:
            directory = artifacts / item.step
            copy_artifact(item.served, directory)
            verify_manifest(directory)
            if sha256_file(directory / MANIFEST_FILE) != item.manifest_sha256:
                message = "The upstream artifact changed after it was checked."
                raise SubledgerError(ErrorCode.E_VALIDATION, message)
        found[item.step] = ModelValue(item.step, directory, item.run)
    return found
