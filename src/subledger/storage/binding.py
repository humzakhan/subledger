"""The owner-controlled binding record that leads to a project's protected store (REQ-001-31)."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict

__all__ = ["StoreBinding", "binding_path", "read_binding", "write_binding"]


class StoreBinding(BaseModel):
    """`{project_id, protected_path, root}`. `protected_path` is the store directory itself."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project_id: str
    protected_path: str
    root: str


def binding_path(root: Path) -> Path:
    """Return `<user_data_dir>/bindings/<sha256(canonical root)[:16]>.json`."""
    raise NotImplementedError


def write_binding(binding: StoreBinding) -> Path:
    """Write the record with mode 0600 and return its path."""
    raise NotImplementedError


def read_binding(root: Path) -> StoreBinding:
    """Read the record of `root`. `E_VALIDATION` when it is missing or unreadable."""
    raise NotImplementedError
