"""Visible wording, column order, and number printing shared by render and align.

Both sides derive printed lexemes from the same truth through this module, so the
aligner never has to guess a format. Labels are ordinary generic aliases; no
family, parent, or generator identifiers are ever printed.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
from decimal import Decimal
import math

from finlab.errors import FinlabError
from finlab.synth.truth import SyntheticTruth

PAGE_W, PAGE_H = 612.0, 792.0  # US Letter, points
MARGIN_TOP, MARGIN_BOTTOM, MARGIN_X = 48.0, 60.0, 40.0
NNBSP, NBSP = " ", " "

LAYOUT_BY_FAMILY = {"fam-a": "ledger", "fam-b": "banded", "fam-c": "compact"}

_HEADERS = {
    "date": ("Date", "Date"),
    "posting": ("Posting date", "Date comptabilisation"),
    "description": ("Description", "Libellé"),
    "debit": ("Debit", "Débit"),
    "credit": ("Credit", "Crédit"),
    "signed": ("Signed amount", "Montant signé"),
    "balance": ("Balance", "Solde"),
}
_FACTS = {
    "account": ("Account", "Compte"),
    "currency": ("Currency", "Devise"),
    "period": ("Statement period", "Période du relevé"),
    "period_start": ("Period start", "Début de période"),
    "period_end": ("Period end", "Fin de période"),
    "opening": ("Opening balance", "Solde d'ouverture"),
    "closing": ("Closing balance", "Solde de clôture"),
}
_TITLE = ("Monthly statement", "Relevé mensuel")
_FOOTER = (
    "Fictional synthetic sample - not a real bank statement",
    "Échantillon synthétique fictif - relevé bancaire non réel",
)


@dataclass(frozen=True)
class LayoutDef:
    name: str
    fact_keys: tuple[str, ...]
    deposit_columns: tuple[str, ...]
    card_columns: tuple[str, ...]
    fr_group: str
    details_label: bool = False  # EN "Details" instead of "Description"


LAYOUTS = {
    "ledger": LayoutDef(
        "ledger", ("account", "currency", "period", "opening", "closing"),
        ("date", "description", "debit", "credit", "balance"),
        ("date", "description", "debit", "credit", "balance"), NNBSP),
    "banded": LayoutDef(
        "banded", ("account", "currency", "period_start", "period_end", "opening", "closing"),
        ("date", "posting", "description", "signed", "balance"),
        ("date", "posting", "description", "debit", "credit", "balance"), NNBSP),
    "compact": LayoutDef(
        "compact", ("period", "account", "currency", "opening", "closing"),
        ("date", "description", "credit", "debit", "balance"),
        ("date", "description", "credit", "debit", "balance"), NBSP, details_label=True),
}


@dataclass(frozen=True)
class Column:
    key: str
    header: str
    align: str  # "left" | "right"


@dataclass(frozen=True)
class Fact:
    key: str
    label: str
    parts: tuple[str, ...]  # printed value pieces, e.g. two ISO dates for a period

    @property
    def value(self) -> str:
        return " ".join(self.parts)


@dataclass(frozen=True)
class PrintedRow:
    row_id: str
    cells: dict[str, str]


@dataclass(frozen=True)
class PrintedStatement:
    layout: str
    title: str
    footer: str
    institution: str
    columns: tuple[Column, ...]
    facts: tuple[Fact, ...]
    rows: tuple[PrintedRow, ...]


def layout_for(family_id: str, *, layout_name: str | None = None) -> LayoutDef:
    """Return a trusted packaged layout; an explicit name wins over the family fallback."""
    if layout_name is not None:
        layout = LAYOUTS.get(layout_name) if isinstance(layout_name, str) else None
        if layout is None:
            raise FinlabError("unknown_layout", "Layout is not a reviewed packaged layout.",
                              exit_code=2)
        return layout
    try:
        return LAYOUTS[LAYOUT_BY_FAMILY[family_id]]
    except KeyError:
        raise FinlabError("unknown_family", "No reviewed layout for this family.", exit_code=2) from None


# Allowlisted native layout variation. Only these constants ever reach CSS; top and
# bottom page margins stay fixed so evidence alignment keeps its table-area bounds.
MARGIN_X_PRESETS = {"narrow": 28.0, "standard": MARGIN_X, "wide": 56.0}
FONT_SCALE_PRESETS = {"small": 0.9, "base": 1.0, "large": 1.12}
DENSITY_PRESETS = {"tight": 0.6, "normal": 1.0, "loose": 1.5}  # row padding multiplier


@dataclass(frozen=True)
class TemplateOptions:
    margin_x: str = "standard"
    font_scale: str = "base"
    density: str = "normal"
    header_repeat: bool = True  # repeat the column header on every page

    def __post_init__(self) -> None:
        if (self.margin_x not in MARGIN_X_PRESETS or self.font_scale not in FONT_SCALE_PRESETS
                or self.density not in DENSITY_PRESETS or not isinstance(self.header_repeat, bool)):
            raise FinlabError("invalid_template_options", "Template option is not allowlisted.",
                              exit_code=2)

    def as_dict(self) -> dict[str, str | bool]:
        return {"margin_x": self.margin_x, "font_scale": self.font_scale,
                "density": self.density, "header_repeat": self.header_repeat}


def template_options_from(raw: Mapping[str, object] | None) -> TemplateOptions:
    """Validate an untrusted mapping; unknown keys are rejected."""
    raw = dict(raw or {})
    unknown = set(raw) - {"margin_x", "font_scale", "density", "header_repeat"}
    if unknown:
        raise FinlabError("invalid_template_options", "Unknown template option.", exit_code=2)
    return TemplateOptions(**raw)  # type: ignore[arg-type]


def _nearest(presets: Mapping[str, float], value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise FinlabError("invalid_profile_geometry", "Geometry value must be a finite number.",
                          exit_code=2)
    return min(presets, key=lambda k: abs(presets[k] - float(value)))


def template_options_from_profile(geometry: Mapping[str, object]) -> TemplateOptions:
    """Snap numeric profile geometry to the nearest reviewed preset.

    Recognised keys: `margin_x_pt`, `font_scale`, `row_density`, `header_repeats`.
    Nothing but a preset name is derived, so profile content cannot reach markup.
    """
    fields: dict[str, object] = {}
    if "margin_x_pt" in geometry:
        fields["margin_x"] = _nearest(MARGIN_X_PRESETS, geometry["margin_x_pt"])
    if "font_scale" in geometry:
        fields["font_scale"] = _nearest(FONT_SCALE_PRESETS, geometry["font_scale"])
    if "row_density" in geometry:
        fields["density"] = _nearest(DENSITY_PRESETS, geometry["row_density"])
    if "header_repeats" in geometry:
        if not isinstance(geometry["header_repeats"], bool):
            raise FinlabError("invalid_profile_geometry", "header_repeats must be boolean.",
                              exit_code=2)
        fields["header_repeat"] = geometry["header_repeats"]
    return TemplateOptions(**fields)  # type: ignore[arg-type]


def format_amount(value: str, *, language: str, group: str) -> str:
    """Print a Decimal string with locale grouping; negative uses ASCII hyphen-minus."""
    number = Decimal(value)
    text = f"{abs(number):f}"
    whole, _, frac = text.partition(".")
    sep, point = (",", ".") if language == "en" else (group, ",")
    groups: list[str] = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    printed = sep.join([whole, *groups]) + (point + frac if frac else "")
    return ("-" if number < 0 else "") + printed


def print_statement(truth: SyntheticTruth, family_id: str | None = None, *,
                    layout_name: str | None = None) -> PrintedStatement:
    layout = layout_for(family_id or truth.family_id, layout_name=layout_name)
    lang = 0 if truth.language == "en" else 1
    keys = layout.card_columns if truth.product == "credit_card" else layout.deposit_columns

    def money(value: str) -> str:
        return format_amount(value, language=truth.language, group=layout.fr_group)

    columns = []
    for key in keys:
        header = _HEADERS[key][lang]
        if key == "description" and layout.details_label and lang == 0:
            header = "Details"
        columns.append(Column(key, header, "right" if key in {"debit", "credit", "signed", "balance"}
                              else "left"))

    values = {
        "account": (f"{truth.account_title} {truth.account_number}",),
        "currency": (truth.currency,),
        "period": (truth.period_start, truth.period_end),
        "period_start": (truth.period_start,),
        "period_end": (truth.period_end,),
        "opening": (money(truth.opening_balance),),
        "closing": (money(truth.closing_balance),),
    }
    facts = tuple(Fact(k, _FACTS[k][lang], values[k]) for k in layout.fact_keys)

    rows = []
    for row in truth.rows:
        cells = {
            "date": row.transaction_date,
            "posting": row.posting_date,
            "description": row.description,
            "debit": money(row.debit) if row.debit else "",
            "credit": money(row.credit) if row.credit else "",
            "balance": money(row.balance),
            "signed": money(row.credit if row.credit else f"-{row.debit}"),
        }
        rows.append(PrintedRow(row.row_id, {k: cells[k] for k in keys}))
    return PrintedStatement(layout.name, _TITLE[lang], _FOOTER[lang], truth.institution,
                            tuple(columns), facts, tuple(rows))
