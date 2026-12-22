"""Shared fixture: a tiny synthetic train and dev Parquet pair (SPEC-006 section 1.7 columns).

All rows are fictional. Every value in `input_json` and `label_json` is made up for tests.
The rows have the input and output shape of the SPEC-003 section 1.6 example task.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

import duckdb
from pydantic import JsonValue

from subledger.core.ids import canonical_json, content_id

__all__ = ["SplitPair", "write_split_pair"]

# (date, description, amount in USD cents, category)
_TRAIN: Final = (
    ("2026-01-05", "CAFE ORCHID #101", 450, "meals"),
    ("2026-01-09", "CAFE ORCHID #102", 525, "meals"),
    ("2026-01-12", "PAPERTRAIL SUPPLY 7781", 2310, "office_supplies"),
    ("2026-01-20", "NIMBUS SOFTWARE SUB", 1200, "software"),
    ("2026-02-03", "CAFE ORCHID #101", 610, "meals"),
    ("2026-02-09", "PAPERTRAIL SUPPLY 8120", 1895, "office_supplies"),
    ("2026-02-20", "NIMBUS SOFTWARE SUB", 1200, "software"),
    ("2026-02-25", "METRO RAIL TICKET 55", 320, "travel"),
)
_DEV: Final = (
    ("2026-03-02", "CAFE ORCHID #103", 480, "meals"),
    ("2026-03-07", "PAPERTRAIL SUPPLY 9004", 990, "office_supplies"),
    ("2026-03-20", "NIMBUS SOFTWARE SUB", 1200, "software"),
    ("2026-03-28", "HARBOR UTILITIES 03", 8140, "utilities"),
)


@dataclass(frozen=True, slots=True)
class SplitPair:
    train_path: Path
    dev_path: Path
    n_train: int
    n_dev: int


def _write(path: Path, rows: tuple[tuple[str, str, int, str], ...]) -> None:
    records: list[tuple[str, str, str]] = []
    for date, description, cents, category in rows:
        inputs: JsonValue = {
            "date": date,
            "description": description,
            "amount": {"amount_minor": cents, "currency": "USD"},
        }
        label: JsonValue = {"category": category}
        ids: JsonValue = {"i": content_id("in", inputs), "l": content_id("lb", label)}
        records.append(
            (
                content_id("row", ids),
                canonical_json(inputs).decode("utf-8"),
                canonical_json(label).decode("utf-8"),
            )
        )
    with duckdb.connect() as db:
        db.execute("CREATE TABLE r (row_id VARCHAR, input_json VARCHAR, label_json VARCHAR)")
        db.executemany("INSERT INTO r VALUES (?, ?, ?)", records)
        db.sql("SELECT * FROM r ORDER BY row_id").write_parquet(str(path))


def write_split_pair(out_dir: Path) -> SplitPair:
    """Write `train.parquet` and `dev.parquet` under `out_dir` and describe them."""
    out_dir.mkdir(parents=True, exist_ok=True)
    train_path, dev_path = out_dir / "train.parquet", out_dir / "dev.parquet"
    _write(train_path, _TRAIN)
    _write(dev_path, _DEV)
    return SplitPair(train_path, dev_path, len(_TRAIN), len(_DEV))
