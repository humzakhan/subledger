"""Gate part 4: the paper exercise has its parts (SPEC-004 REQ-004-24)."""

import re
from pathlib import Path

import yaml

_DOC = Path(__file__).resolve().parents[2] / "docs/exercises/statement-extraction-paper.md"
_ID = re.compile(r"\b(SPEC-\d{3}|REQ-\d{3}-\d{2})\b")


def _section(text: str, title: str) -> str:
    match = re.search(rf"^## {title}\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    assert match, f"missing section: {title}"
    return match.group(1)


def test_req_004_24_paper_exercise_has_gaps_with_ids() -> None:
    """REQ-004-24: the paper exercise MUST hold a draft `task.yaml`, its metric definitions and
    a `## Gaps` section in which every gap cites a SPEC or REQ ID."""
    text = _DOC.read_text(encoding="utf-8")

    block = re.search(r"^```yaml\n(.*?)^```", _section(text, "Draft task.yaml"), re.M | re.S)
    assert block, "missing draft task.yaml"
    task = yaml.safe_load(block.group(1))
    assert task["shape"] == "extract"
    assert {"input_schema", "output_schema", "metric", "gate", "split", "privacy"} <= set(task)

    definitions = _section(text, "Metric definitions")
    metric = task["metric"]
    for name in (metric["primary"], *metric["secondary"]):
        assert f"- `{name}`:" in definitions

    # Every non-blank line belongs to a numbered gap, so no gap can hide in loose prose.
    gaps = _section(text, "Gaps").strip()
    assert re.match(r"\d+\. ", gaps), "no gaps listed"
    for gap in re.split(r"\n(?=\d+\. )", gaps):
        assert all(line.startswith("   ") for line in gap.splitlines()[1:]), gap
        assert _ID.search(gap), gap
