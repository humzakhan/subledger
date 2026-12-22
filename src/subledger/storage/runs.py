"""The run store: one directory per run, `config.json` written once (REQ-001-21)."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath, PureWindowsPath

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, content_id, random_id
from subledger.core.types import JsonValue, utc_now_iso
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


def _holds_absolute_path(value: JsonValue) -> bool:
    if isinstance(value, str):
        return PurePosixPath(value).is_absolute() or PureWindowsPath(value).is_absolute()
    if isinstance(value, list):
        return any(_holds_absolute_path(item) for item in value)
    if isinstance(value, dict):
        return any(
            _holds_absolute_path(key) or _holds_absolute_path(item) for key, item in value.items()
        )
    return False


class RunStore:
    """Creates and reads `runs/<run_id>/`."""

    def __init__(self, project: Project) -> None:
        self.project = project

    def create(
        self, task: str, config: dict[str, JsonValue], idempotency_key: str | None
    ) -> RunRecord:
        """Generate the run ID once and return it. `E_IDEMPOTENCY_CONFLICT` on a reused key."""
        if _holds_absolute_path(config):
            raise SubledgerError(
                ErrorCode.E_VALIDATION,
                "A run config holds an absolute path. Use paths relative to the project root.",
            )
        if idempotency_key is not None:
            for record in self.list():
                if record.idempotency_key != idempotency_key:
                    continue
                if record.task == task and canonical_json(record.config) == canonical_json(config):
                    return record
                raise SubledgerError(
                    ErrorCode.E_IDEMPOTENCY_CONFLICT,
                    "This idempotency key was used for a different run.",
                )
        run_id = content_id("run", {"config": config, "key": idempotency_key or random_id("n")})
        run_dir = self.project.paths().run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        meta: dict[str, JsonValue] = {
            "task": task,
            "idempotency_key": idempotency_key,
            "created_at": utc_now_iso(lambda: datetime.now(UTC)),
        }
        atomic_write_bytes(run_dir / "record.json", canonical_json(meta))
        # config.json last: its presence is what makes the directory a run.
        atomic_write_bytes(run_dir / "config.json", canonical_json(config), mode=0o444)
        return self.get(run_id)

    def get(self, run_id: str) -> RunRecord:
        """`E_RUN_NOT_FOUND` when the run does not exist."""
        run_dir = self.project.paths().run_dir(run_id)
        try:
            config: dict[str, JsonValue] = json.loads((run_dir / "config.json").read_bytes())
            meta = json.loads((run_dir / "record.json").read_bytes())
        except FileNotFoundError as err:
            raise SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "The run does not exist.") from err
        return RunRecord(
            run_id=run_id,
            task=meta["task"],
            config=config,
            idempotency_key=meta["idempotency_key"],
            created_at=meta["created_at"],
            run_dir=run_dir,
        )

    def list(self, task: str | None = None) -> list[RunRecord]:
        """Return runs ordered by `(created_at, run_id)`."""
        found = sorted((self.project.root / "runs").glob("*/config.json"))
        records = [self.get(path.parent.name) for path in found]
        chosen = [record for record in records if task is None or record.task == task]
        return sorted(chosen, key=lambda record: (record.created_at, record.run_id))
