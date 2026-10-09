"""Compact dataset recipe with lazy case expansion.

A recipe declares a bounded family list (each family fixed to one split and one
group) plus per-family case counts and scenario ranges. Cases are never stored:
`iter_cases` derives every case from recipe identity, family and ordinal, so the
same recipe always yields the same IDs, seeds and settings. Money and statements
are produced later by `scenarios.generate_scenario`; nothing here reads data.
"""

from __future__ import annotations

import bisect
import hashlib
import json
import random
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from finlab.contracts import ContractModel, Split
from finlab.errors import FinlabError
from finlab.synth.spec import Language, Layout, Product
from finlab.synth.truth import derive_seed
from finlab.util import identity

RECIPE_VERSION = "scale-recipe-v1"
MAX_RECIPE_BYTES = 262_144
MAX_FAMILIES = 64
MAX_FAMILY_CASES = 1_000_000
MAX_TOTAL_CASES = 10_000_000
MAX_SCENARIO_ROWS = 400
_ID = r"^[a-z0-9][a-z0-9-]{0,63}$"
_FAMILY_ID = r"^[a-z0-9][a-z0-9-]{0,39}$"
_ISO = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
_SHA = r"^[0-9a-f]{64}$"
ScanVariant = Literal["clean-scan", "compressed-scan", "rotated-scan", "cropped-scan"]


class ScenarioParams(ContractModel):
    """Ranges a family draws from. Defaults reproduce the pilot's ranges.

    Repeating a value in `products`/`languages`/`currencies` weights it.
    Probabilities are integer permille so selection never uses floats.
    """
    products: tuple[Product, ...] = Field(default=("deposit", "credit_card"), min_length=1, max_length=8)
    languages: tuple[Language, ...] = Field(default=("en", "fr"), min_length=1, max_length=8)
    currencies: tuple[str, ...] = Field(default=("CAD",), min_length=1, max_length=32)
    row_min: int = Field(default=16, ge=1, le=MAX_SCENARIO_ROWS, strict=True)
    row_max: int = Field(default=34, ge=1, le=MAX_SCENARIO_ROWS, strict=True)
    period_days_min: int = Field(default=28, ge=5, le=93, strict=True)
    period_days_max: int = Field(default=31, ge=5, le=93, strict=True)
    period_start_min: str = Field(default="2025-01-01", pattern=_ISO)
    period_start_max: str = Field(default="2026-07-24", pattern=_ISO)
    rollover_permille: int = Field(default=0, ge=0, le=1000, strict=True)
    duplicate_permille: int = Field(default=100, ge=0, le=1000, strict=True)
    fee_permille: int = Field(default=80, ge=0, le=500, strict=True)
    credit_permille: int = Field(default=270, ge=0, le=900, strict=True)

    @field_validator("currencies")
    @classmethod
    def _codes(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(len(c) != 3 or not (c.isascii() and c.isalpha() and c.isupper()) for c in value):
            raise ValueError("currency codes are three uppercase ASCII letters")
        return value

    @model_validator(mode="after")
    def _ranges(self) -> ScenarioParams:
        if self.row_min > self.row_max or self.period_days_min > self.period_days_max:
            raise ValueError("range minimum exceeds maximum")
        try:
            low, high = date.fromisoformat(self.period_start_min), date.fromisoformat(self.period_start_max)
        except ValueError as exc:
            raise ValueError("invalid period start date") from exc
        if low > high:
            raise ValueError("range minimum exceeds maximum")
        if self.fee_permille + self.credit_permille > 1000:
            raise ValueError("fee and credit probabilities exceed 1000 permille")
        return self


class RecipeFamily(ContractModel):
    family_id: str = Field(pattern=_FAMILY_ID)
    group_id: str = Field(pattern=_ID)
    split: Split
    layout: Layout
    case_count: int = Field(ge=1, le=MAX_FAMILY_CASES, strict=True)
    scenario: ScenarioParams | None = None
    template_options: dict[str, str | bool] = Field(default_factory=dict, max_length=4)
    profile_approval_artifact_id: str | None = Field(default=None, pattern=_SHA)

    @field_validator("template_options")
    @classmethod
    def _template_options(cls, value: dict[str, str | bool]) -> dict[str, str | bool]:
        presets = {"margin_x": {"narrow", "standard", "wide"},
                   "font_scale": {"small", "base", "large"},
                   "density": {"tight", "normal", "loose"}}
        for key, item in value.items():
            if key == "header_repeat":
                if type(item) is not bool:
                    raise ValueError("header_repeat is a boolean")
            elif key not in presets or type(item) is not str or item not in presets[key]:
                raise ValueError("unknown template preset")
        return value


class DatasetRecipe(ContractModel):
    recipe_version: Literal["scale-recipe-v1"] = RECIPE_VERSION
    generator_version: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$")
    seed_namespace: str = Field(min_length=1, max_length=80)
    source_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    snapshot_id: str = Field(min_length=1, max_length=100)
    wording_id: str | None = Field(default=None, pattern=_SHA)
    # Scan presets root derives after each canonical case; variants keep the parent,
    # group and split. Names only: this module generates no variant output.
    variants: tuple[ScanVariant, ...] = Field(default=(), max_length=4)
    scenario: ScenarioParams = Field(default_factory=ScenarioParams)
    families: tuple[RecipeFamily, ...] = Field(min_length=1, max_length=MAX_FAMILIES)

    @model_validator(mode="after")
    def _consistent(self) -> DatasetRecipe:
        if len({f.family_id for f in self.families}) != len(self.families):
            raise ValueError("duplicate family")
        if len({f.group_id for f in self.families}) != len(self.families):
            raise ValueError("duplicate group")
        if len(set(self.variants)) != len(self.variants):
            raise ValueError("duplicate variant")
        if sum(f.case_count for f in self.families) > MAX_TOTAL_CASES:
            raise ValueError("too many cases")
        return self


class RecipeCase(ContractModel):
    """One lazily expanded case. Everything `generate_scenario` needs is explicit."""
    case_index: int = Field(ge=0, strict=True)
    ordinal: int = Field(ge=0, strict=True)
    case_id: str = Field(pattern=_ID)
    recipe_id: str = Field(pattern=_SHA)
    family_id: str = Field(pattern=_FAMILY_ID)
    parent_id: str = Field(pattern=_ID)
    group_id: str = Field(pattern=_ID)
    split: Split
    layout: Layout
    product: Product
    language: Language
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    seed: int = Field(ge=0, strict=True)
    snapshot_id: str
    wording_id: str | None
    row_count: int = Field(ge=1, le=MAX_SCENARIO_ROWS, strict=True)
    period_start: str = Field(pattern=_ISO)
    period_days: int = Field(ge=5, le=93, strict=True)
    duplicate_permille: int = Field(ge=0, le=1000, strict=True)
    fee_permille: int = Field(ge=0, le=500, strict=True)
    credit_permille: int = Field(ge=0, le=900, strict=True)


def load_recipe(path: Path) -> DatasetRecipe:
    """Bounded UTF-8 JSON read; errors carry no file content."""
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_RECIPE_BYTES + 1)
        if len(payload) > MAX_RECIPE_BYTES:
            raise FinlabError("invalid_recipe", "Recipe exceeds size limit.", exit_code=2)
        return DatasetRecipe.model_validate(json.loads(payload.decode("utf-8")))
    except (OSError, UnicodeError, ValueError, ValidationError) as exc:
        raise FinlabError("invalid_recipe", "Cannot read a valid dataset recipe.", exit_code=2) from exc


def recipe_identity(recipe: DatasetRecipe) -> str:
    """Full SHA-256 of the canonical recipe; any change yields new case IDs."""
    return identity(recipe)


def total_cases(recipe: DatasetRecipe) -> int:
    return sum(f.case_count for f in recipe.families)


def _bounds(recipe: DatasetRecipe) -> list[int]:
    """Cumulative end index of each family (at most 64 entries)."""
    ends: list[int] = []
    running = 0
    for family in recipe.families:
        running += family.case_count
        ends.append(running)
    return ends


def _expand(recipe: DatasetRecipe, recipe_id: str, family: RecipeFamily, first_index: int,
            ordinal: int) -> RecipeCase:
    params = family.scenario or recipe.scenario
    digest = hashlib.sha256(f"{recipe_id}\x1f{family.family_id}\x1f{ordinal}".encode()).hexdigest()[:56]
    case_id, parent_id = f"c-{digest}", f"p-{digest}"
    # Settings come from a stream separate from the truth stream (`seed`).
    rng = random.Random(derive_seed(f"{recipe.seed_namespace}:{recipe_id}:select", case_id))
    product = rng.choice(params.products)
    language = rng.choice(params.languages)
    currency = rng.choice(params.currencies)
    days = rng.randint(params.period_days_min, params.period_days_max)
    low = date.fromisoformat(params.period_start_min)
    span = (date.fromisoformat(params.period_start_max) - low).days
    start = low + timedelta(days=rng.randint(0, span))
    if rng.randrange(1000) < params.rollover_permille:
        # Dec 31 minus 3..days-2 leaves a period that ends in January.
        year = start.year
        start = date(year, 12, 31) - timedelta(days=rng.randint(3, days - 2))
    return RecipeCase(
        case_index=first_index + ordinal, ordinal=ordinal, case_id=case_id, recipe_id=recipe_id,
        family_id=family.family_id, parent_id=parent_id, group_id=family.group_id,
        split=family.split, layout=family.layout, product=product, language=language,
        currency=currency, seed=derive_seed(f"{recipe.seed_namespace}:{recipe_id}", case_id),
        snapshot_id=recipe.snapshot_id, wording_id=recipe.wording_id,
        row_count=rng.randint(params.row_min, params.row_max), period_start=start.isoformat(),
        period_days=days, duplicate_permille=params.duplicate_permille,
        fee_permille=params.fee_permille, credit_permille=params.credit_permille,
    )


def iter_cases(recipe: DatasetRecipe, *, start: int = 0, stop: int | None = None) -> Iterator[RecipeCase]:
    """Lazily yield cases with global index in [start, stop); O(families) setup."""
    ends = _bounds(recipe)
    total = ends[-1]
    stop = total if stop is None else min(stop, total)
    if start < 0 or (stop is not None and stop < 0):
        raise FinlabError("invalid_recipe_range", "Case range must not be negative.", exit_code=2)
    recipe_id = recipe_identity(recipe)
    index = start
    while index < stop:
        position = bisect.bisect_right(ends, index)
        family = recipe.families[position]
        first = ends[position - 1] if position else 0
        yield _expand(recipe, recipe_id, family, first, index - first)
        index += 1


def case_at(recipe: DatasetRecipe, index: int) -> RecipeCase:
    """Single case by global index."""
    for case in iter_cases(recipe, start=index, stop=index + 1):
        return case
    raise FinlabError("invalid_recipe_range", "Case index is outside the recipe.", exit_code=2)
