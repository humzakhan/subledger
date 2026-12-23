"""The owner-controlled binding record that leads to a project's protected store (REQ-001-31)."""

from pathlib import Path

import platformdirs
from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.ids import sha256_bytes
from subledger.storage.fsperm import private_mkdir

__all__ = [
    "StoreBinding",
    "binding_path",
    "read_binding",
    "user_cache_dir",
    "user_data_dir",
    "write_binding",
]


class StoreBinding(BaseModel):
    """`{project_id, protected_path, root}`. `protected_path` is the store directory itself."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project_id: str
    protected_path: str
    root: str


def user_data_dir() -> Path:
    """Return the fixed per-user data directory of Subledger."""
    return Path(platformdirs.user_data_dir("subledger"))


def user_cache_dir(app: str) -> Path:
    """Return the per-user cache directory of `app`. Nothing is created."""
    return Path(platformdirs.user_cache_dir(app))


def binding_path(root: Path) -> Path:
    """Return `<user_data_dir>/bindings/<sha256(canonical root)[:16]>.json`."""
    digest = sha256_bytes(str(root.resolve()).encode("utf-8"))[:16]
    return user_data_dir() / "bindings" / f"{digest}.json"


def write_binding(binding: StoreBinding) -> Path:
    """Write the record with mode 0600 and return its path."""
    path = binding_path(Path(binding.root))
    private_mkdir(path.parent)
    atomic_write_text(path, binding.model_dump_json() + "\n", mode=0o600)
    return path


def read_binding(root: Path) -> StoreBinding:
    """Read the record of `root`. `E_VALIDATION` when it is missing or unreadable."""
    try:
        return StoreBinding.model_validate_json(binding_path(root).read_bytes())
    except (OSError, ValidationError) as err:
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "The binding record of this project is missing or damaged.",
            "A project is found only where `project init` made it. A moved project is a new one.",
        ) from err
