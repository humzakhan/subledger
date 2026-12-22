"""Operations on predictions (SPEC-013 section 1.7)."""

import json
from collections.abc import Iterable

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project, run_of_task
from subledger.api.models import PredictItem, PredictResult, PredictRunRequest, PredictSummary
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import decide, load_decision
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, OpFailure, SubledgerError
from subledger.core.ids import random_id
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.taskspec.schemas import MONEY_REF, strict_validator

__all__ = ["run_predict"]

# The field names are spelled out because an MCP `use` client cannot run the command.
_MONEY_HINT = (
    "Money is an object with amount_minor (integer minor units) and currency (3-letter code). "
    "Run `subledger schema money`."
)


def _invalid(message: str, hint: str | None = None) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message, hint)


def _parse(request: PredictRunRequest) -> list[dict[str, JsonValue]]:
    """Read a JSON object, a JSON array or JSON Lines. No message holds any of the text."""
    if (request.input is None) == (request.file is None):
        raise _invalid("Give exactly one of --input and --file.")
    try:
        text = request.input
        if request.file is not None:
            text = request.file.read_text(encoding="utf-8-sig")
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
        hint = _MONEY_HINT if _in_money_field(schema, error.absolute_schema_path) else None
        raise _invalid(f"Input {index} failed '{error.validator}' at /{'/'.join(parts)}.", hint)


def run_predict(request: PredictRunRequest) -> OpResult[BaseModel]:
    """`predict.run`: `PredictSummary` for `local_only`, else `PredictResult`."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    frozen = bound_controls(project, spec)
    record = run_of_task(project, spec.name, request.run)
    inputs = _parse(request)
    _validate(inputs, spec.input_schema)
    rung = str(record.config["serving_rung"])
    artifact_dir = record.run_dir / "artifacts" / rung
    predictor = load_predictor(artifact_dir)
    threshold = load_decision(artifact_dir).threshold  # the one `eval run` uses
    items: list[PredictItem] = []
    for output in predictor.predict(inputs):
        confidence = output["confidence"]
        assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
        items.append(
            PredictItem(
                label=str(output["label"]),
                confidence=confidence,
                needs_review=not decide(confidence, threshold),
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
