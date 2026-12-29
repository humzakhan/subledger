"""The Classify shape: `payee_key`, `shape_config` validation and the `classify/v1` recipe."""

import re
from typing import Final

from pydantic import JsonValue

from subledger.shapes.configs import (
    config_issue,
    properties_of,
    string_property,
    strings,
    unknown_keys,
)
from subledger.shapes.descriptors import (
    ConfigIssue,
    RecipeDescriptor,
    RungDescriptor,
    ShapeDescriptor,
)
from subledger.shapes.enums import RungKind, Shape

__all__ = [
    "ALLOWED_METRICS",
    "CLASSIFY_DESCRIPTOR",
    "DEFAULT_PRIMARY",
    "payee_key",
    "validate_config",
]

ALLOWED_METRICS: Final[tuple[str, ...]] = ("accuracy", "macro_f1", "accuracy_at_coverage")
DEFAULT_PRIMARY: Final = "macro_f1"

_CONFIG_KEYS: Final = frozenset({"label_field", "text_fields", "labels", "payee_field"})
_NOT_ALNUM: Final = re.compile(r"[^a-z0-9]")
_DIGIT: Final = re.compile(r"[0-9]")


def payee_key(text: str) -> str:
    """Return the normalised payee of `text` (SPEC-004 section 1.4). "" never matches."""
    tokens = _NOT_ALNUM.sub(" ", text.lower()).split()
    return " ".join(token for token in tokens if _DIGIT.search(token) is None)


def _label_issues(labels: JsonValue, label_prop: dict[str, JsonValue] | None) -> list[ConfigIssue]:
    items = strings(labels)
    if items is None:
        return [config_issue("/labels", "labels must be a list of non-empty strings.")]
    issues: list[ConfigIssue] = []
    if len(items) < 2:  # noqa: PLR2004 - a classifier needs two classes
        issues.append(config_issue("/labels", "labels needs at least 2 entries."))
    if len(set(items)) != len(items):
        issues.append(config_issue("/labels", "labels must not repeat."))
    if label_prop is not None:
        enum = strings(label_prop.get("enum"))
        if enum is None or set(enum) != set(items):
            issues.append(config_issue("/labels", "labels must equal the enum of the label field."))
    return issues


def validate_config(
    shape_config: dict[str, JsonValue],
    input_schema: dict[str, JsonValue],
    output_schema: dict[str, JsonValue],
) -> list[ConfigIssue]:
    """Return every problem in a Classify `shape_config`; [] means valid (REQ-004-05)."""
    issues = unknown_keys(shape_config, _CONFIG_KEYS)
    label_prop = string_property(output_schema, shape_config.get("label_field"))
    if label_prop is None:
        issues.append(
            config_issue("/label_field", "label_field must be a string property of output.")
        )
    if any(name != shape_config.get("label_field") for name in properties_of(output_schema)):
        issues.append(config_issue("/label_field", "The output must hold only the label field."))
    issues += _label_issues(shape_config.get("labels"), label_prop)
    text_fields = strings(shape_config.get("text_fields"))
    if not text_fields or any(string_property(input_schema, f) is None for f in text_fields):
        issues.append(
            config_issue("/text_fields", "text_fields must name string properties of input_schema.")
        )
    if shape_config.get("payee_field") not in (text_fields or []):
        issues.append(config_issue("/payee_field", "payee_field must be one of text_fields."))
    return issues


def _rung(
    order: int, kind: RungKind, model_ref: str | None = None, milestone: str = "M0"
) -> RungDescriptor:
    return RungDescriptor(order=order, kind=kind, model_ref=model_ref, min_milestone=milestone)


CLASSIFY_DESCRIPTOR: Final = ShapeDescriptor(
    shape=Shape.CLASSIFY,
    title="Classify",
    allowed_metrics=list(ALLOWED_METRICS),
    default_primary=DEFAULT_PRIMARY,
    evidence_kind="deterministic",
    implemented_in="M0",
    scoring_contract=(
        "The unit is one row, rows align by row_id, and the label field is compared by exact "
        "string equality."
    ),
    ladder=[
        _rung(0, RungKind.BASELINE),  # majority class
        _rung(1, RungKind.RULES),  # keyword rules
        _rung(2, RungKind.RULES),  # recurring-payee lookup
        _rung(3, RungKind.CLASSICAL, "classical-tfidf-logreg"),
        _rung(4, RungKind.EMBEDDING_HEAD, "qwen3-embedding-0.6b", "M1"),
        _rung(5, RungKind.ENCODER_FINETUNE, "modernbert-base", "M3"),
        _rung(6, RungKind.RERANKER, "qwen3-reranker-0.6b", "M3"),
        _rung(7, RungKind.LORA, "qwen3.5-0.8b", "M1"),
        _rung(8, RungKind.LORA, "qwen3.5-2b", "M1"),
        _rung(9, RungKind.LORA, "qwen3.5-4b", "M1"),
    ],
    recipe=RecipeDescriptor(
        recipe_id="classify/v1",
        data_build=(
            "one training example per accepted row: text from `text_fields`, target is the label"
        ),
        training_methods=["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"],
        backends=["local-cpu"],
        production_form_rule=(
            "training rows MUST have the same input form as production rows; they are validated "
            "against `input_schema` at import"
        ),
    ),
    validate_config=validate_config,
)
