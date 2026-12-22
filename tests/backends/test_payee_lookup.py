import random
from collections.abc import Mapping

from subledger.backends.local_cpu.baselines import build_payee_lookup
from subledger.backends.local_cpu.predictor import load_model


class Recording(Mapping):
    """An input row that records every key it is asked for."""

    def __init__(self, data: dict[str, str]) -> None:
        self.data = data
        self.read: set[str] = set()

    def __getitem__(self, key: str) -> str:
        self.read.add(key)
        return self.data[key]

    def __iter__(self):
        self.read.update(self.data)
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)


def test_req_009_30_payee_lookup_counting_and_unseen_review(tmp_path) -> None:
    """REQ-009-30: counts per payee key; `num/den` when seen, 0.0 and majority when not."""
    table = [
        ("CAFE ORCHID #1", "meals"),
        ("Cafe Orchid #2", "meals"),
        ("CAFE ORCHID #3", "travel"),
        ("METRO RAIL 55", "travel"),
        ("METRO RAIL 56", "travel"),
        ("4821", "travel"),  # empty key: skipped
    ]
    rows = [({"payee": payee, "category": label}, label) for payee, label in table]
    built = build_payee_lookup(rows, ["meals", "travel"], "payee")
    assert {k: (e.label, e.num, e.den) for k, e in built.entries.items()} == {
        "cafe orchid": ("meals", 2, 3),
        "metro rail": ("travel", 2, 2),
    }
    shuffled = list(rows)
    random.Random(5).shuffle(shuffled)  # noqa: S311 - seeded test shuffle, not security
    again = build_payee_lookup(shuffled, ["meals", "travel"], "payee")
    assert again.model_dump_json() == built.model_dump_json()

    (tmp_path / "payee.json").write_text(built.model_dump_json())
    model = load_model(tmp_path, "payee_lookup")
    seen = Recording({"payee": "CAFE ORCHID #9", "category": "travel"})
    assert model.predict_one(seen) == ("meals", 2 / 3)
    assert seen.read == {"payee"}  # the predicted row's label is never read
    assert model.predict_one({"payee": "NEW VENDOR"}) == ("travel", 0.0)
    assert model.predict_one({"payee": "#77"}) == ("travel", 0.0)
    assert model.predict_one({}) == ("travel", 0.0)
