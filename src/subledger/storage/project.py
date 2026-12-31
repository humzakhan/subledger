"""The project directory and `project.toml` (SPEC-001 sections 1.5 to 1.7)."""

import json
import os
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.ids import random_id
from subledger.storage.binding import (
    StoreBinding,
    binding_path,
    read_binding,
    user_data_dir,
    write_binding,
)
from subledger.storage.fsperm import safe_segment
from subledger.storage.protected import ProtectedStore
from subledger.storage.records import ProtectedControls

__all__ = ["PrivacyClassName", "Project", "ProjectConfig", "ProjectPaths"]

PrivacyClassName = Literal["local_only", "cloud_allowed", "public"]

_TOML_NAME: Final = "project.toml"
_PROJECT_KEYS: Final = frozenset({"schema_version", "project_id", "name", "created_at"})
_TABLE: Final = TypeAdapter(dict[str, object])


class ProjectConfig(BaseModel):
    """Mirrors `project.toml`. Unknown keys are errors."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1]
    project_id: str = Field(pattern=r"^prj_[0-9a-f]{16}$")
    name: str
    created_at: str
    default_privacy_class: PrivacyClassName


@dataclass(frozen=True, slots=True)
class ProjectPaths:
    """Where things live inside a project. It creates nothing."""

    root: Path

    def task_dir(self, name: str) -> Path:
        return self.root / "tasks" / safe_segment(name)

    def dataset_dir(self, task: str, ds_id: str) -> Path:
        return self.root / "data" / safe_segment(task) / safe_segment(ds_id)

    def run_dir(self, run_id: str) -> Path:
        return self.root / "runs" / safe_segment(run_id)

    def job_dir(self, job_id: str) -> Path:
        return self.root / ".subledger" / "jobs" / safe_segment(job_id)


def _invalid(message: str, hint: str | None = None) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message, hint)


def _render_toml(config: ProjectConfig) -> str:
    # A JSON string is a valid TOML basic string for printable text.
    quote = json.dumps
    return (
        "[project]\n"
        f"schema_version = {config.schema_version}\n"
        f"project_id = {quote(config.project_id)}\n"
        f"name = {quote(config.name, ensure_ascii=False)}\n"
        f"created_at = {quote(config.created_at)}\n"
        "\n[privacy]\n"
        f"default_class = {quote(config.default_privacy_class)}\n"
    )


def _read_config(path: Path) -> ProjectConfig:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as err:
        raise _invalid("project.toml is not valid TOML.") from err
    unknown = "project.toml has an unknown or missing key."
    try:
        project = _TABLE.validate_python(data.get("project"))
        privacy = _TABLE.validate_python(data.get("privacy"))
    except ValidationError as err:
        raise _invalid(unknown) from err
    if (
        set(data) != {"project", "privacy"}
        or frozenset(project) != _PROJECT_KEYS
        or set(privacy) != {"default_class"}
    ):
        raise _invalid(unknown)
    version = project["schema_version"]
    if isinstance(version, int) and version > 1:
        raise SubledgerError(
            ErrorCode.E_PROJECT_VERSION_UNSUPPORTED, "The project schema is newer than this build."
        )
    try:
        return ProjectConfig.model_validate(
            {**project, "default_privacy_class": privacy["default_class"]}
        )
    except ValidationError as err:
        raise _invalid("project.toml holds a value of the wrong kind.") from err


def _find_root(start: Path) -> Path:
    resolved = start.resolve()
    for directory in (resolved, *resolved.parents):
        if (directory / _TOML_NAME).is_file():
            return directory
    raise SubledgerError(ErrorCode.E_PROJECT_NOT_FOUND, "No project.toml was found.")


class Project:
    """One bookkeeping entity's directory plus its protected store."""

    def __init__(self, root: Path, config: ProjectConfig, store: ProtectedStore | None) -> None:
        """Use `init`, `open` or `open_visible`."""
        self.root = root
        self.config = config
        self._store = store

    @classmethod
    def init(
        cls,
        path: Path,
        name: str,
        *,
        protected_home: Path | None = None,
        controls: ProtectedControls | None = None,
        default_privacy_class: PrivacyClassName = "local_only",
    ) -> "Project":
        """Create the layout, the protected store and the binding record."""
        root = path.resolve()
        if (root / _TOML_NAME).exists():
            raise SubledgerError(ErrorCode.E_PROJECT_EXISTS, "This directory is already a project.")
        if binding_path(root).is_file() and Path(read_binding(root).protected_path).exists():
            raise SubledgerError(
                ErrorCode.E_PROJECT_EXISTS,
                "A protected store is still bound to this directory.",
                "Restore project.toml, or use another directory.",
            )
        if not name or not name.isprintable():
            raise _invalid("The project name must be non-empty printable text.")
        override = os.environ.get("SUBLEDGER_PROTECTED_HOME")
        home = protected_home or (Path(override) if override else user_data_dir() / "protected")
        home = home.resolve()
        if home.is_relative_to(root) or root.is_relative_to(home):
            raise _invalid(
                "The protected store and the project directory overlap.",
                "protected store must be outside the project directory",
            )
        config = ProjectConfig(
            schema_version=1,
            project_id=random_id("prj"),
            name=name,
            created_at=f"{datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}",
            default_privacy_class=default_privacy_class,
        )
        root.mkdir(parents=True, exist_ok=True)
        store = ProtectedStore.create(
            home, config.project_id, controls or ProtectedControls(), project_root=root
        )
        write_binding(
            StoreBinding(
                project_id=config.project_id, protected_path=str(store.root), root=str(root)
            )
        )
        for directory in (".subledger", "tasks", "data", "runs"):
            (root / directory).mkdir(exist_ok=True)
        # Written last: a directory is a project only once everything behind it exists.
        atomic_write_text(root / _TOML_NAME, _render_toml(config))
        return cls(root, config, store)

    @classmethod
    def open(cls, path: Path | None = None) -> "Project":
        """Search upward from `path`, else `SUBLEDGER_PROJECT`, else the working directory."""
        root, config, binding = cls._locate(path)
        return cls(root, config, ProtectedStore.open(binding))

    @classmethod
    def open_visible(cls, path: Path) -> "Project":
        """Open the visible project for read-only replay diagnostics (REQ-016-33)."""
        root, config, _ = cls._locate(path)
        return cls(root, config, None)

    @staticmethod
    def _locate(path: Path | None) -> tuple[Path, ProjectConfig, StoreBinding]:
        from_env = os.environ.get("SUBLEDGER_PROJECT")
        start = path or (Path(from_env) if from_env else Path.cwd())
        root = _find_root(start)
        config = _read_config(root / _TOML_NAME)
        binding = read_binding(root)
        if binding.project_id != config.project_id or binding.root != str(root):
            raise _invalid("project.toml and the binding record name different projects.")
        return root, config, binding

    def paths(self) -> ProjectPaths:
        return ProjectPaths(self.root)

    def protected(self) -> ProtectedStore:
        if self._store is None:
            raise _invalid("Protected access is unavailable in this operation.")
        return self._store
