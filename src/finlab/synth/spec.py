"""Pilot synthetic-generation spec: declared families, parents, and case budget.

The spec is the only source of family/parent/split declarations. The freeze
command turns it into split groups *before* any truth is generated.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, ValidationError, model_validator

from finlab.contracts import ContractModel, Split, SplitGroup
from finlab.errors import FinlabError
from finlab.util import identity

_ID = r"^[a-z0-9][a-z0-9-]{0,63}$"
Product = Literal["deposit", "credit_card"]
Language = Literal["en", "fr"]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
Layout = Literal["ledger", "banded", "compact"]
MAX_SPEC_BYTES = 262_144


class SynthFamily(ContractModel):
    family_id: str = Field(pattern=_ID)
    split: Split
    layout: Layout
    group_id: str = Field(pattern=_ID)


class SynthCase(ContractModel):
    case_id: str = Field(pattern=_ID)
    family_id: str = Field(pattern=_ID)
    parent_id: str = Field(pattern=_ID)
    product: Product
    language: Language
    currency: Currency


class SynthSpec(ContractModel):
    spec_version: Literal["pilot-synth-v1"] = "pilot-synth-v1"
    generator_version: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$")
    seed_namespace: str = Field(min_length=1, max_length=80)
    source_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    families: list[SynthFamily] = Field(min_length=1, max_length=8)
    cases: list[SynthCase] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def _consistent(self) -> SynthSpec:
        family_ids = [f.family_id for f in self.families]
        if len(set(family_ids)) != len(family_ids):
            raise ValueError("duplicate family")
        if len({f.group_id for f in self.families}) != len(self.families):
            raise ValueError("duplicate group")
        if len({c.case_id for c in self.cases}) != len(self.cases):
            raise ValueError("duplicate case")
        if len({c.parent_id for c in self.cases}) != len(self.cases):
            raise ValueError("each case needs its own parent record")
        if any(c.family_id not in family_ids for c in self.cases):
            raise ValueError("case uses an undeclared family")
        return self

    def family(self, family_id: str) -> SynthFamily:
        return next(f for f in self.families if f.family_id == family_id)


def load_spec(path: Path) -> SynthSpec:
    """Bounded UTF-8 JSON read; errors carry no file content."""
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_SPEC_BYTES + 1)
        if len(payload) > MAX_SPEC_BYTES:
            raise FinlabError("invalid_synth_spec", "Spec exceeds size limit.", exit_code=2)
        return SynthSpec.model_validate(json.loads(payload.decode("utf-8")))
    except (OSError, UnicodeError, ValueError, ValidationError) as exc:
        raise FinlabError("invalid_synth_spec", "Cannot read a valid synthetic spec.",
                          exit_code=2) from exc


def spec_identity(spec: SynthSpec) -> str:
    return identity(spec)


def synth_split_groups(spec: SynthSpec) -> list[SplitGroup]:
    """One group per family; document IDs are unknown until generation."""
    return [
        SplitGroup(
            group_id=family.group_id,
            split=family.split,
            family_ids=[family.family_id],
            parent_ids=[c.parent_id for c in spec.cases if c.family_id == family.family_id],
        )
        for family in spec.families
    ]
