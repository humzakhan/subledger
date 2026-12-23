"""Load `models.yaml` and answer what a model is allowed to do (SPEC-010 sections 1.1 and 1.2)."""

import re
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Final

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.registry.models import ModelEntry, ModelKind
from subledger.shapes.enums import Shape
from subledger.shapes.registry import get_descriptor
from subledger.taskspec.yamlread import read_yaml

__all__ = [
    "COMMIT",
    "MAX_PARAMS_TOTAL",
    "Registry",
    "check_ladders",
    "load_registry",
    "validate_entry",
]

MAX_PARAMS_TOTAL: Final = 9_000_000_000
COMMIT: Final = re.compile(r"[0-9a-f]{40}")  # a pinned revision
_NO_WEIGHTS: Final = frozenset({ModelKind.RULES, ModelKind.CLASSICAL})


def validate_entry(entry: ModelEntry) -> list[str]:
    """The issue codes of one entry, [] when valid."""
    issues: list[str] = []
    if entry.params_total is not None and entry.params_total > MAX_PARAMS_TOTAL:
        issues.append("too_large")
    complete = (
        entry.params_total is not None
        and entry.revision is not None
        and entry.verified_on is not None
        and entry.licence != "unverified"
        and bool(entry.memory_mb or entry.kind in _NO_WEIGHTS)
    )
    # A downloaded model is pinned to a commit and lists the files to check.
    unpinned = entry.source.startswith("hf:") and not (
        entry.file_sha256 and COMMIT.fullmatch(entry.revision or "")
    )
    if entry.verified and (unpinned or not complete):
        issues.append("incomplete_verified")
    if not entry.verified and (entry.licence != "unverified" or entry.params_total is not None):
        issues.append("unverified_shape")
    if entry.source == "builtin" and entry.revision != "builtin":
        issues.append("builtin_revision")
    return issues


@dataclass(frozen=True, slots=True)
class Registry:
    """The models that exist, in file order."""

    entries: tuple[ModelEntry, ...]

    def get(self, model_id: str) -> ModelEntry:
        """Return the entry, verified or not. Raise `E_MODEL_UNKNOWN`."""
        for entry in self.entries:
            if entry.id == model_id:
                return entry
        raise SubledgerError(ErrorCode.E_MODEL_UNKNOWN, "The registry has no model with that id.")

    def resolve_for_job(self, model_id: str) -> ModelEntry:
        """Return a verified entry. Raise `E_MODEL_UNKNOWN` or `E_MODEL_UNVERIFIED`."""
        entry = self.get(model_id)
        if not entry.verified:
            message = f"Model {entry.id} is not verified, so no job may use it."
            raise SubledgerError(ErrorCode.E_MODEL_UNVERIFIED, message)
        return entry

    def models_for(self, shape: Shape, *, verified_only: bool = True) -> list[ModelEntry]:
        """The entries that serve a shape."""
        return [
            entry
            for entry in self.entries
            if shape in entry.shapes and (entry.verified or not verified_only)
        ]


class _File(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    models: list[ModelEntry]


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, f"The model registry is invalid: {message}")


def _entries(text: str) -> list[ModelEntry]:
    try:
        document, duplicates = read_yaml(text)
        if duplicates:
            raise _invalid(f"duplicate key at {duplicates[0]}.")
        return _File.model_validate(document).models
    except ValidationError as err:
        pointer = "/".join(str(part) for part in err.errors()[0]["loc"])
        raise _invalid(f"see /{pointer}.") from None
    except (yaml.YAMLError, ValueError) as err:
        raise _invalid("it is not a YAML document.") from err


def load_registry(path: Path | None = None) -> Registry:
    """Read `path`, or the packaged `models.yaml`, and refuse any entry that breaks a rule."""
    source = resources.files("subledger.registry") / "models.yaml" if path is None else path
    entries = _entries(source.read_text(encoding="utf-8"))
    repeated = sorted(name for name, count in Counter(e.id for e in entries).items() if count > 1)
    if repeated:
        raise _invalid(f"duplicate id {repeated[0]}.")
    for entry in entries:
        issues = validate_entry(entry)
        if "too_large" in issues:
            message = f"Model {entry.id} has more than {MAX_PARAMS_TOTAL} total parameters."
            raise SubledgerError(ErrorCode.E_MODEL_TOO_LARGE, message)
        if issues:
            raise _invalid(f"model {entry.id}: {', '.join(issues)}.")
    return Registry(tuple(entries))


def check_ladders(registry: Registry) -> list[str]:
    """The `model_ref` values of the built shape ladders that the registry does not have."""
    refs: set[str] = set()
    for shape in Shape:
        try:
            ladder = get_descriptor(shape).ladder
        except SubledgerError as err:
            if err.code is not ErrorCode.E_SHAPE_NOT_IMPLEMENTED:
                raise
            continue
        refs.update(rung.model_ref for rung in ladder if rung.model_ref is not None)
    return sorted(refs - {entry.id for entry in registry.entries})
