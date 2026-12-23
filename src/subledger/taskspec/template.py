"""The starting `task.yaml` of a custom task (SPEC-003 section 1.4)."""

import re
from typing import Final

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.enums import Shape
from subledger.shapes.registry import require_implemented

__all__ = ["render_template"]

_NAME: Final = re.compile(r"[a-z][a-z0-9-]{1,62}")

# The gate numbers are starting values, not targets.
_CLASSIFY: Final = """\
# A custom Classify task. Replace the description, the input fields, the label field and the labels.
spec_version: 1
name: "__NAME__"
version: 1
shape: classify
description: Assign a label to a transaction.
shape_config:
  label_field: category
  text_fields: [description]
  labels: [first_label, second_label]
  payee_field: description
input_schema:
  type: object
  additionalProperties: false
  required: [date, description, amount]
  properties:
    date: {type: string, format: date}
    description: {type: string, minLength: 1}
    amount: {$ref: "#/$defs/money"}
output_schema:
  type: object
  additionalProperties: false
  required: [category]
  properties:
    category: {type: string, enum: [first_label, second_label]}
metric:
  primary: macro_f1
  secondary: [accuracy]
  scored_fields: [category]
gate:
  floors: {macro_f1: 0.5, accuracy_at_coverage: 0.5}
  coverage: 0.5
  max_accepted_error: 0.1
  min_holdout_rows: 50
  min_units: 20
split: {method: time, train: 70, dev: 15, holdout: 15, time_field: date}
privacy: {class: local_only}
"""


def render_template(shape: Shape, name: str) -> str:
    """Return the YAML of a new task called `name` (REQ-003-24). Classify only."""
    require_implemented(shape)
    if _NAME.fullmatch(name) is None:
        message = "A task name must match ^[a-z][a-z0-9-]{1,62}$."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return _CLASSIFY.replace("__NAME__", name)
