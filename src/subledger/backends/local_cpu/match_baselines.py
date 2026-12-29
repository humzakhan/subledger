"""The Match comparators: `no_link` and `exact_rule`. Each is a JSON file and a predictor."""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.base import ArtifactManifest
from subledger.backends.local_cpu.matching import MatchFields, exact_rule_output, links_output
from subledger.core import (
    ErrorCode,
    JsonValue,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
)

__all__ = [
    "BASELINE_FILES",
    "LinksPredictor",
    "load_links_predictor",
    "write_baseline",
]

BASELINE_FILES: Final[dict[str, str]] = {
    "no_link": "no_link.json",
    "exact_rule": "exact_rule.json",
}


class _NoLink(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule: Literal["no_link"] = "no_link"


class _ExactRule(MatchFields):
    rule: Literal["exact_rule"] = "exact_rule"


def write_baseline(method: str, fields: MatchFields, out_dir: Path) -> None:
    content = _NoLink() if method == "no_link" else _ExactRule.model_validate(fields.model_dump())
    atomic_write_bytes(out_dir / BASELINE_FILES[method], canonical_json(content.model_dump()))


class LinksPredictor:
    """One output for each case, in order."""

    def __init__(
        self,
        manifest: ArtifactManifest,
        answer: Callable[[Mapping[str, JsonValue]], dict[str, JsonValue]],
    ) -> None:
        self.manifest = manifest
        self._answer = answer

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [self._answer(case) for case in inputs]


def load_links_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> LinksPredictor:
    """Build the predictor of a verified comparator artifact."""
    path = artifact_dir / BASELINE_FILES[manifest.method]
    if path.name not in {entry.path for entry in manifest.files}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")
    try:
        if manifest.method == "no_link":
            _NoLink.model_validate_json(path.read_bytes())
            return LinksPredictor(manifest, lambda _case: links_output({}))
        rule = _ExactRule.model_validate_json(path.read_bytes())
    except (OSError, ValidationError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, f"Cannot read {path.name}.") from err
    fields = MatchFields(
        amount_field=rule.amount_field,
        date_field=rule.date_field,
        text_fields=rule.text_fields,
    )
    return LinksPredictor(manifest, lambda case: exact_rule_output(case, fields))
