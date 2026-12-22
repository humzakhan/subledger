"""Find planted sentinels in files and captured output (REQ-001-33)."""

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

__all__ = ["LeakHit", "scan"]


@dataclass(frozen=True, slots=True)
class LeakHit:
    """A sentinel and where it was found. `where` is a path or a captured stream name."""

    sentinel: str
    where: str
    detail: str


def scan(  # noqa: PLR0913 - one argument per captured channel
    root: Path,
    sentinels: Sequence[str],
    *,
    stdout: str = "",
    stderr: str = "",
    log_records: Iterable[logging.LogRecord] = (),
    warnings: Iterable[object] = (),
) -> list[LeakHit]:
    """Scan every file under `root` and the captured output. Parquet and SQLite are decoded."""
    raise NotImplementedError
