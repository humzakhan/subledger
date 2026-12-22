from pathlib import Path

from pydantic import JsonValue

from subledger.shapes.classify import payee_key, validate_config
from subledger.shapes.enums import RungKind, Shape
from subledger.shapes.registry import require_implemented
from subledger.taskspec.loader import validate_task_file
from tests.taskspec.conftest import EXAMPLE

_INPUT: dict[str, JsonValue] = {
    "type": "object",
    "properties": {"description": {"type": "string"}, "count": {"type": "integer"}},
}
_OUTPUT: dict[str, JsonValue] = {
    "type": "object",
    "properties": {"category": {"type": "string", "enum": ["meals", "rent"]}},
}
_CONFIG: dict[str, JsonValue] = {
    "label_field": "category",
    "text_fields": ["description"],
    "labels": ["rent", "meals"],
    "payee_field": "description",
}


def test_req_004_05_labels_validation(tmp_path: Path) -> None:
    """Classify `validate_config` reports `shape_config_invalid` for each bad setting."""
    assert validate_config(_CONFIG, _INPUT, _OUTPUT) == []

    bad: list[dict[str, JsonValue]] = [
        {"labels": ["meals"]},
        {"labels": ["meals", "rent", "rent"]},
        {"labels": ["meals", "rent", ""]},
        {"labels": ["meals", "travel"]},
        {"label_field": "missing"},
        {"text_fields": []},
        {"text_fields": ["description", "count"]},
        {"payee_field": None},
        {"payee_field": "count"},
    ]
    for change in bad:
        issues = validate_config({**_CONFIG, **change}, _INPUT, _OUTPUT)
        assert issues, change
        assert {issue.code for issue in issues} == {"shape_config_invalid"}

    # Every output property other than the label field would go unscored.
    extra: dict[str, JsonValue] = {
        "type": "object",
        "properties": {"category": {"type": "string", "enum": ["meals", "rent"]}, "tax_code": {}},
    }
    assert [issue.path for issue in validate_config(_CONFIG, _INPUT, extra)] == ["/label_field"]

    # The loader calls `validate_config`.
    path = tmp_path / "classify-expense" / "task.yaml"
    path.parent.mkdir()
    text = EXAMPLE.read_text(encoding="utf-8")
    labels = (
        "labels: [meals, office_supplies, software, travel, utilities, rent, payroll, bank_fees]"
    )
    assert text.count(labels) == 1
    path.write_text(text.replace(labels, "labels: [meals]"), encoding="utf-8", newline="\n")
    assert {(i.path, i.code) for i in validate_task_file(path)} == {
        ("/shape_config/labels", "shape_config_invalid")
    }

    descriptor = require_implemented(Shape.CLASSIFY)
    assert descriptor.allowed_metrics == ["accuracy", "macro_f1", "accuracy_at_coverage"]
    assert descriptor.default_primary == "macro_f1"


def test_req_004_10_recipe_descriptor() -> None:
    """The recipe is `classify/v1` with four M0 rungs, and `payee_key` equals the vectors."""
    descriptor = require_implemented(Shape.CLASSIFY)
    recipe = descriptor.recipe
    assert recipe is not None
    assert recipe.recipe_id == "classify/v1"
    assert recipe.training_methods == ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"]
    assert recipe.backends == ["local-cpu"]
    assert [(r.order, r.kind, r.model_ref, r.min_milestone) for r in descriptor.ladder] == [
        (0, RungKind.BASELINE, None, "M0"),
        (1, RungKind.RULES, None, "M0"),
        (2, RungKind.RULES, None, "M0"),
        (3, RungKind.CLASSICAL, "classical-tfidf-logreg", "M0"),
    ]
    assert payee_key("STARBUCKS #4821") == "starbucks"
    assert payee_key("Uber *Trip 8F3K") == "uber trip"
    assert payee_key("  ") == ""
