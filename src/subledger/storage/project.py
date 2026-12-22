"""The project directory and `project.toml` (SPEC-001 sections 1.5 to 1.7)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from subledger.storage.protected import ProtectedStore
from subledger.storage.records import ProtectedControls

__all__ = ["PrivacyClassName", "Project", "ProjectConfig", "ProjectPaths"]

PrivacyClassName = Literal["local_only", "cloud_allowed", "public"]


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
        raise NotImplementedError

    def dataset_dir(self, task: str, ds_id: str) -> Path:
        raise NotImplementedError

    def run_dir(self, run_id: str) -> Path:
        raise NotImplementedError

    def job_dir(self, job_id: str) -> Path:
        raise NotImplementedError


class Project:
    """One bookkeeping entity's directory plus its protected store."""

    def __init__(self, root: Path, config: ProjectConfig, store: ProtectedStore) -> None:
        """Use `init` or `open`."""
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
        raise NotImplementedError

    @classmethod
    def open(cls, path: Path | None = None) -> "Project":
        """Search upward from `path`, else `SUBLEDGER_PROJECT`, else the working directory."""
        raise NotImplementedError

    def paths(self) -> ProjectPaths:
        raise NotImplementedError

    def protected(self) -> ProtectedStore:
        raise NotImplementedError
