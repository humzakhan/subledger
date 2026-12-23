import json
import random

import pytest

from subledger.backends import load_predictor
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.local_cpu.baselines import build_keyword_rules, build_majority
from subledger.backends.local_cpu.predictor import load_model

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def test_req_009_26_majority_baseline(bench, sklearn_extra) -> None:
    """REQ-009-26: the most frequent train label (ties: `labels` order) with its share."""
    _, dest, _ = bench.run("majority")
    stored = json.loads((dest / "majority.json").read_text())
    assert stored == {"label": "meals", "share_num": 3, "share_den": 8}
    outputs = load_predictor(dest).predict([{"description": "NIMBUS SOFTWARE SUB"}, {}])
    assert outputs == [{"label": "meals", "confidence": 3 / 8}] * 2
    tie = build_majority([({}, "travel"), ({}, "meals")], ["meals", "travel"])
    assert (tie.label, tie.share_num, tie.share_den) == ("meals", 1, 2)


def test_req_009_27_keyword_rules_counting_and_fallback(tmp_path) -> None:
    """REQ-009-27: rules by counting, the same in any row order; no match gives the majority."""
    table = [
        ("alpha beta rare", "a"),
        ("alpha beta", "a"),
        ("alpha beta", "b"),
        ("alpha rare", "a"),
        ("gamma", "b"),
        ("gamma", "b"),
        ("gamma", "b"),
    ]
    rows = [({"text": text}, label) for text, label in table]
    built = build_keyword_rules(rows, ["a", "b"], ["text"])
    # gamma 3/3 first, then alpha 3/4, then beta 2/3; `rare` is in fewer than 3 rows.
    assert [(r.token, r.label, r.num, r.den) for r in built.rules] == [
        ("gamma", "b", 3, 3),
        ("alpha", "a", 3, 4),
        ("beta", "a", 2, 3),
    ]
    shuffled = list(rows)
    random.Random(3).shuffle(shuffled)  # noqa: S311 - seeded test shuffle, not security
    assert build_keyword_rules(shuffled, ["a", "b"], ["text"]) == built

    (tmp_path / "rules.json").write_text(built.model_dump_json())
    model = load_model(tmp_path, "keyword_rules")
    assert model.predict_one({"text": "beta alpha gamma"}) == ("b", 1.0)  # rule order decides
    assert model.predict_one({"text": "beta alpha"}) == ("a", 3 / 4)
    assert model.predict_one({"text": "unknown"}) == ("b", 4 / 7)
