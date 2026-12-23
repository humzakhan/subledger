"""The four Classify recipes (ADR-021)."""

from subledger.presets.loader import load_presets
from subledger.presets.manifest import DEFAULT_METRIC_TOLERANCE_BP, metric_tolerance_bp
from subledger.shapes.enums import Shape

_RECIPES = {
    "transaction-categorisation",
    "sales-tax-code",
    "business-or-personal",
    "capitalise-or-expense",
}


def test_req_014_15_four_recipes() -> None:
    """REQ-014-15: the repository ships four Classify recipes."""
    presets = load_presets()
    assert {preset.manifest.id for preset in presets} == _RECIPES
    assert {preset.task.shape for preset in presets} == {Shape.CLASSIFY}
    descriptions = {preset.manifest.id: preset.task.description for preset in presets}
    assert "not tax advice" in descriptions["sales-tax-code"]
    assert "not accounting advice" in descriptions["capitalise-or-expense"]
    assert "ignores amount thresholds" in descriptions["capitalise-or-expense"]


def test_req_014_18_tolerance_declared() -> None:
    """REQ-014-18: each `preset.yaml` states `metric_tolerance_bp` in basis points, and a custom
    task, which has no recipe, gets 100."""
    for preset in load_presets():
        assert "metric_tolerance_bp" in preset.manifest.model_fields_set
        assert type(preset.manifest.metric_tolerance_bp) is int
        assert metric_tolerance_bp(preset.manifest) == preset.manifest.metric_tolerance_bp
    assert DEFAULT_METRIC_TOLERANCE_BP == 100
    assert metric_tolerance_bp(None) == 100
