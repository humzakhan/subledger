"""Operations on predictions (SPEC-013 section 1.7).

What is printed follows the stricter of the class the run stored and the class of its task.
"""

import json
from collections.abc import Iterable
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictStr, ValidationError

from subledger.api.context import (
    bound_controls,
    load_task,
    open_project,
    require_normal_run,
    run_of_task,
)
from subledger.api.models import (
    MatchPredictItem,
    MatchPredictResult,
    PredictItem,
    PredictResult,
    PredictSummary,
)
from subledger.api.schemas import MONEY_HINT
from subledger.backends.base import Predictor
from subledger.backends.links import accept_links, parse_link_output
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import decide, load_decision
from subledger.checks import run_default_checks
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, OpFailure, SubledgerError
from subledger.core.ids import random_id
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass, stricter_policy
from subledger.core.types import JsonValue
from subledger.pipelines.chain import ChainPredictor
from subledger.scoring.promote import verified_champion
from subledger.shapes.enums import Shape
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import MONEY_REF, strict_validator

__all__ = ["PredictRequest", "run_predict"]


class PredictRequest(BaseModel):
    """`predict.run` input. Without `run` the champion predicts (REQ-007-45)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task: str
    run: str | None = None
    input: str | None = None  # JSON text
    file: Path | None = None  # JSON object, JSON array or JSON Lines
    project: Path | None = None


def _invalid(message: str, hint: str | None = None) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message, hint)


def _parse(request: PredictRequest, root: Path, store: Path) -> list[dict[str, JsonValue]]:
    """Read a JSON object, a JSON array or JSON Lines. No message holds any of the text."""
    if (request.input is None) == (request.file is None):
        raise _invalid("Give exactly one of --input and --file.")
    try:
        text = request.input
        if request.file is not None:
            with open_caller_file(request.file, root, store=store) as handle:  # REQ-001-37
                text = handle.read().decode("utf-8-sig")
        assert text is not None  # noqa: S101 - exactly one source was checked above
        value: JsonValue
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            value = [json.loads(line) for line in text.split("\n") if line.strip()]
    except (OSError, UnicodeError, ValueError, RecursionError):
        raise _invalid("The input is not readable JSON or JSON Lines.") from None
    items = value if isinstance(value, list) else [value]
    objects = [item for item in items if isinstance(item, dict)]
    if not items or len(objects) != len(items):
        raise _invalid("The input must be one or more JSON objects.")
    return objects


def _property_names(schema: JsonValue) -> Iterable[str]:
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key == "properties" and isinstance(value, dict):
                yield from value
            yield from _property_names(value)
    elif isinstance(schema, list):
        for value in schema:
            yield from _property_names(value)


def _in_money_field(schema: JsonValue, schema_path: Iterable[str | int]) -> bool:
    """Whether a `jsonschema` error path goes through a money `$ref` of `schema`.

    The path leaves `$ref` out, so below a money property the next step is not a key of the node.
    """
    node = schema
    for step in schema_path:
        if isinstance(node, dict):
            if node.get("$ref") == MONEY_REF and step not in node:
                return True
            node = node.get(str(step))
        elif isinstance(node, list) and isinstance(step, int):
            node = node[step]
    return False


def _validate(
    items: list[dict[str, JsonValue]], schema: dict[str, JsonValue], what: str = "Input"
) -> None:
    known = set(_property_names(schema))
    validator = strict_validator(schema)  # a float is never integer money (ADR-004)
    for index, item in enumerate(items):
        # The stubs leave one `iter_errors` overload untyped.
        error = next(validator.iter_errors(item), None)  # pyright: ignore[reportUnknownMemberType]
        if error is None:
            continue
        # A key that the schema does not name came from the caller, so it is masked.
        parts = [str(p) if isinstance(p, int) or p in known else "*" for p in error.absolute_path]
        hint = MONEY_HINT if _in_money_field(schema, error.absolute_schema_path) else None
        raise _invalid(f"{what} {index} failed '{error.validator}' at /{'/'.join(parts)}.", hint)


class _Case(BaseModel):
    """One Match input. A record holds `record_id` and the properties of `input_schema`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: StrictStr = Field(min_length=1)
    records: list[dict[str, JsonValue]] = Field(min_length=1)


def _validate_cases(
    items: list[dict[str, JsonValue]], schema: dict[str, JsonValue]
) -> list[list[str]]:
    """Return the record IDs of each case. No message holds any of the text."""
    found: list[list[str]] = []
    for index, item in enumerate(items):
        try:
            case = _Case.model_validate(item)
        except ValidationError:
            raise _invalid(f"Input {index} is not a case: give case_id and records.") from None
        ids = [str(record.get("record_id") or "") for record in case.records]
        named = all(isinstance(record.get("record_id"), str) for record in case.records)
        if not named or "" in ids or len(set(ids)) != len(ids):
            raise _invalid(f"Input {index}: each record needs its own record_id.")
        properties = [{k: v for k, v in r.items() if k != "record_id"} for r in case.records]
        _validate(properties, schema, f"Input {index}, record")
        found.append(ids)
    return found


def _labels(
    spec: TaskSpec,
    predictor: Predictor,
    threshold: float | None,
    inputs: list[dict[str, JsonValue]],
) -> list[PredictItem]:
    """The Classify answers: one label for each input."""
    items: list[PredictItem] = []
    outputs = predictor.predict(inputs)
    [field] = spec.metric.scored_fields  # a Classify task scores exactly its label field
    # The checks see the object of `output_schema`, not the Predictor's `{label, confidence}`.
    checked = run_default_checks(spec, [{field: output["label"]} for output in outputs])
    for output, passed in zip(outputs, checked, strict=True):
        confidence = output["confidence"]
        assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
        items.append(
            PredictItem(
                label=str(output["label"]),
                confidence=confidence,
                needs_review=not (decide(confidence, threshold) and passed),
            )
        )
    return items


def _links(
    spec: TaskSpec,
    predictor: Predictor,
    threshold: float | None,
    inputs: list[dict[str, JsonValue]],
    records: list[list[str]],
) -> list[MatchPredictItem]:
    """The Match answers: the accepted links and the links for review of each case."""
    outputs = predictor.predict(inputs)
    decisions = [
        accept_links(parse_link_output(output, ids), threshold)
        for output, ids in zip(outputs, records, strict=True)
    ]
    checked = run_default_checks(
        spec, [{"links": [list(link) for link in d.accepted]} for d in decisions]
    )
    items: list[MatchPredictItem] = []
    for case, decision, passed in zip(inputs, decisions, checked, strict=True):
        links = list(decision.accepted) if passed else []
        review = list(decision.review) if passed else sorted(decision.accepted + decision.review)
        items.append(
            MatchPredictItem(
                case_id=str(case["case_id"]),
                links=links,
                review=review,
                needs_review=bool(review) or not passed,
            )
        )
    return items


def run_predict(request: PredictRequest) -> OpResult[BaseModel]:
    """`predict.run`: `PredictSummary` for `local_only`, else the answers of the shape."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    bound_controls(project, spec)
    if request.run is None:
        run_id, rung = verified_champion(project, spec.name)  # before any artifact is loaded
        record = run_of_task(project, spec.name, run_id)
    else:
        record = run_of_task(project, spec.name, request.run)
        rung = str(record.config["serving_rung"])
        # A pipeline run writes its metrics last: without them its artifacts are not a result.
        if "pipeline_hash" in record.config and not (record.run_dir / "dev_metrics.json").is_file():
            message = "This pipeline run did not finish."
            raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, message)
    require_normal_run(record)
    inputs = _parse(request, project.root, project.protected().root)
    match = spec.shape is Shape.MATCH
    records = _validate_cases(inputs, spec.input_schema) if match else []
    if not match:
        _validate(inputs, spec.input_schema)
    artifact_dir = record.run_dir / "artifacts" / rung
    predictor = load_predictor(artifact_dir)
    policy = stricter_policy(spec.privacy, record.config)
    # A chain of two tasks keeps its own class: the stricter of the two holds.
    if (kept := getattr(predictor, "privacy", None)) is not None:
        policy = stricter_policy(policy, kept)
    if isinstance(predictor, ChainPredictor):  # V9 again, for what the task allows now
        predictor.check_privacy(policy)
    threshold = load_decision(artifact_dir).threshold  # the one `eval run` uses
    items = (
        _links(spec, predictor, threshold, inputs, records)
        if match
        else _labels(spec, predictor, threshold, inputs)
    )
    n_review = sum(item.needs_review for item in items)
    data: BaseModel
    if policy.privacy_class is PrivacyClass.LOCAL_ONLY:
        ref = random_id("out")
        rows: list[dict[str, JsonValue]] = [item.model_dump(mode="json") for item in items]
        project.protected().write_outputs(spec.name, ref, rows)
        data = PredictSummary(
            run_id=record.run_id,
            rung=rung,
            n_items=len(items),
            n_needs_review=n_review,
            result_ref=ref,
        )
    elif match:
        data = MatchPredictResult(
            run_id=record.run_id,
            rung=rung,
            items=[item for item in items if isinstance(item, MatchPredictItem)],
        )
    else:
        data = PredictResult(
            run_id=record.run_id,
            rung=rung,
            items=[item for item in items if isinstance(item, PredictItem)],
        )
    if n_review:
        error = ErrorItem(
            code=ErrorCode.E_NEEDS_REVIEW,
            message=f"{n_review} of {len(items)} item(s) need review.",
            hint=DEFAULT_HINTS[ErrorCode.E_NEEDS_REVIEW],
        )
        raise OpFailure([error], data, record.run_id)
    return OpResult[BaseModel](data=data, run_id=record.run_id)
