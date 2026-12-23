"""A carved synthetic project for the tests of the M1 data operations."""

from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

import pytest

from subledger.data import CarveRequest, carve
from subledger.storage import Project
from subledger.testing.project import make_project, synthetic_rows, write_csv, write_task

TASK = "classify-expense"
TIME = "{method: time, train: 70, dev: 15, holdout: 15, time_field: date}"
GROUP = "{method: group, train: 70, dev: 15, holdout: 15, group_by: [description]}"
RANDOM = "{method: random, train: 70, dev: 15, holdout: 15, allow_random: true}"
_SALT = "0123456789abcdef" * 2


class Carved:
    """A project with a locked holdout, and where to put the next source file."""

    def __init__(
        self,
        root: Path,
        *,
        split: str = TIME,
        rows: Sequence[dict[str, str]] | None = None,
    ) -> None:
        root.mkdir(exist_ok=True)
        self.root = root
        self.project: Project = make_project(root)
        con = self.project.protected().connect()
        with con:  # one salt for every project, so that two group splits can be compared
            con.execute("UPDATE meta SET value = ? WHERE key = 'salt'", (_SALT,))
        con.close()
        write_task(self.project, split=split)
        self.rows = list(synthetic_rows(40) if rows is None else rows)
        outcome = carve(
            self.project,
            CarveRequest(task=TASK, file=self.csv(self.rows), provenance="synthetic"),
            scorer_hash="sc_stub",
            environ={},
        )
        assert outcome.data is not None
        self.ds_id = outcome.data.ds_id

    def csv(self, rows: Sequence[dict[str, str]], name: str = "rows.csv") -> Path:
        return write_csv(self.root / name, list(rows))


@pytest.fixture
def carved(tmp_path: Path) -> Carved:
    return Carved(tmp_path)


def dated(day: date, number: int, *, label: str = "meals", payee: str = "") -> dict[str, str]:
    """One synthetic row with a date of the caller's choice."""
    return {
        "date": (day + timedelta(days=number)).isoformat(),
        "description": payee or f"history shop #{number}",
        "amount": f"{number + 1}.50",
        "currency": "USD",
        "category": label,
    }
