"""The run store: one directory per run, `config.json` written once (REQ-001-21)."""

from dataclasses import dataclass
from pathlib import Path

from subledger.core.types import JsonValue
from subledger.storage.project import Project

__all__ = ["RunRecord", "RunStore"]


@dataclass(frozen=True, slots=True)
class RunRecord:
    """A stored run. `config` is the exact content of `config.json`."""

    run_id: str
    task: str
    config: dict[str, JsonValue]
    idempotency_key: str | None
    created_at: str
    run_dir: Path


class RunStore:
    """Creates and reads `runs/<run_id>/`."""

    def __init__(self, project: Project) -> None:
        self.project = project

    def create(
        self, task: str, config: dict[str, JsonValue], idempotency_key: str | None
    ) -> RunRecord:
        """Generate the run ID once and return it. `E_IDEMPOTENCY_CONFLICT` on a reused key."""
        raise NotImplementedError

    def get(self, run_id: str) -> RunRecord:
        """`E_RUN_NOT_FOUND` when the run does not exist."""
        raise NotImplementedError

    def list(self, task: str | None = None) -> list[RunRecord]:
        """Return runs ordered by `(created_at, run_id)`."""
        raise NotImplementedError
