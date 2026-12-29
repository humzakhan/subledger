"""Operations on predictions (SPEC-013 section 1.7)."""

import json
from collections.abc import Iterable
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.api.context import (
    bound_controls,
    load_task,
    open_project,
    require_normal_run,
    run_of_task,
)
from subledger.api.models import PredictItem, PredictResult, PredictSummary
from subledger.api.schemas import MONEY_HINT
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import decide, load_decision
from subledger.checks import run_default_checks
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, OpFailure, SubledgerError
from subledger.core.ids import random_id
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.scoring.promote import verified_champion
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


def _validate(items: list[dict[str, JsonValue]], schema: dict[str, JsonValue]) -> None:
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
        raise _invalid(f"Input {index} failed '{error.validator}' at /{'/'.join(parts)}.", hint)


def run_predict(request: PredictRequest) -> OpResult[BaseModel]:
    """`predict.run`: `PredictSummary` for `local_only`, else `PredictResult`."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    frozen = bound_controls(project, spec)
    if request.run is None:
        run_id, rung = verified_champion(project, spec.name)  # before any artifact is loaded
        record = run_of_task(project, spec.name, run_id)
    else:
        record = run_of_task(project, spec.name, request.run)
        rung = str(record.config["serving_rung"])
    require_normal_run(record)
    inputs = _parse(request, project.root, project.protected().root)
    _validate(inputs, spec.input_schema)
    artifact_dir = record.run_dir / "artifacts" / rung
    predictor = load_predictor(artifact_dir)
    threshold = load_decision(artifact_dir).threshold  # the one `eval run` uses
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
    n_review = sum(item.needs_review for item in items)
    data: BaseModel
    if frozen.privacy_class == "local_only":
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
    else:
        data = PredictResult(run_id=record.run_id, rung=rung, items=items)
    if n_review:
        error = ErrorItem(
            code=ErrorCode.E_NEEDS_REVIEW,
            message=f"{n_review} of {len(items)} item(s) need review.",
            hint=DEFAULT_HINTS[ErrorCode.E_NEEDS_REVIEW],
        )
        raise OpFailure([error], data, record.run_id)
    return OpResult[BaseModel](data=data, run_id=record.run_id)
