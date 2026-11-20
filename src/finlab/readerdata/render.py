"""Render one bounded, fictional statement using the packaged offline assets."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from finlab.readerdata.layouts import (
    LAYOUTS,
    MAX_PAGES,
    SHARED_DESIGNS,
    Statement,
    direction_groups,
    printed_pages,
)
from finlab.synth import assets
from finlab.util import identity

RENDER_VERSION = "m4-reader-pdf-b1"
WEASYPRINT_VERSION = "70.0"
PDF_CREATED = "2000-01-01T00:00:00Z"
MAX_HTML_BYTES = 1_048_576
MAX_PDF_BYTES = 8_388_608
TEMPLATE = Path(__file__).with_name("statement.html.j2")
_FONTS = {
    "liberation": ("LiberationSans-Regular", "LiberationSans-Bold"),
    "serif": ("DejaVuSerif", "DejaVuSerif-Bold"),
    "sans": ("DejaVuSans", "DejaVuSans-Bold"),
}
_WORDS = {
    "en": {
        "title": "Monthly statement", "fictional": "Fictional statement sample",
        "period": "Statement period", "continued": "continued", "account": "Account",
        "opening": "Opening balance", "closing": "Closing balance", "currency": "Currency",
        "date": "Date", "posting": "Posting date", "effective": "Activity date",
        "details": "Description", "debit": "Debit", "credit": "Credit", "signed": "Amount",
        "balance": "Balance", "original": "Original", "empty": "No activity during this period.",
        "appendix": "Daily closing balances", "timeline": "Combined account activity",
        "debits": "Debits", "credits": "Credits",
    },
    "fr": {
        "title": "Relevé mensuel", "fictional": "Exemple de relevé fictif",
        "period": "Période du relevé", "continued": "suite", "account": "Compte",
        "opening": "Solde d’ouverture", "closing": "Solde de clôture", "currency": "Devise",
        "date": "Date", "posting": "Comptabilisé le", "effective": "Date d’activité",
        "details": "Libellé", "debit": "Débit", "credit": "Crédit", "signed": "Montant",
        "balance": "Solde", "original": "Montant d’origine", "empty": "Aucune activité durant la période.",
        "appendix": "Soldes quotidiens de clôture", "timeline": "Activité de tous les comptes",
        "debits": "Débits", "credits": "Crédits",
    },
}


@dataclass(frozen=True)
class RenderReceipt:
    family_id: str
    role: str
    layout_sha256: str
    shared_design_sha256: str | None
    input_sha256: str
    pdf_sha256: str
    pdf_bytes: int
    pages: int
    rows: int
    renderer: str
    weasyprint_version: str
    source_sha256: dict[str, str]
    font_sha256: dict[str, str]


def render_source_pins(template: bytes) -> dict[str, str]:
    here = Path(__file__).parent
    files = {
        "layouts.py": (here / "layouts.py").read_bytes(),
        "render.py": Path(__file__).read_bytes(),
        TEMPLATE.name: template,
        "finlab/synth/assets.py": Path(assets.__file__).read_bytes(),
    }
    return {
        name: hashlib.sha256(contents.replace(b"\r\n", b"\n")).hexdigest()
        for name, contents in files.items()
    }


def _controlled_fonts(names: tuple[str, str], characters: set[str]) -> dict[str, str]:
    from fontTools.ttLib import TTFont  # required by the locked WeasyPrint dependency

    verified = assets.verify_assets()
    pins = {}
    for name in names:
        relative = f"fonts/{name}.ttf"
        with TTFont(assets.ASSET_ROOT / relative) as font:
            if missing := characters - {chr(codepoint) for codepoint in font.getBestCmap()}:
                raise ValueError(f"font coverage missing for {len(missing)} visible characters")
        pins[relative] = verified[relative]
    return pins


def layout_sha256(family_id: str, sources: dict[str, str]) -> str:
    return identity({"family_id": family_id, "layout": asdict(LAYOUTS[family_id]), "sources": sources})


def render_pdf(statement: Statement, output: Path, *, family_id: str) -> RenderReceipt:
    """Render in a deadline-controlled worker to a new file in caller-owned staging."""
    from jinja2 import StrictUndefined
    from jinja2.sandbox import SandboxedEnvironment
    from weasyprint import HTML, __version__
    from weasyprint.text.fonts import FontConfiguration

    if family_id not in LAYOUTS or __version__ != WEASYPRINT_VERSION:
        raise ValueError("unrecognized M4 family or unpinned WeasyPrint version")
    if not output.parent.is_dir() or output.exists() or output.is_symlink():
        raise ValueError("render output must be a new file in an existing staging directory")
    layout = LAYOUTS[family_id]
    accounts, pages = printed_pages(statement, layout)
    words = _WORDS[statement.language]
    visible = {character for word in words.values() for character in word}
    visible.update("0123456789.,/- ·–—•\u00a0\u202fCRCADUSD")
    for account in accounts:
        visible.update(account.title)
        for row in account.rows:
            visible.update(row.cells["details"])
    font_sha256 = _controlled_fonts(_FONTS[layout.font], visible)
    regular, bold = (assets.asset_url(name) for name in font_sha256)

    with TEMPLATE.open("rb") as stream:
        template = stream.read(MAX_HTML_BYTES + 1)
    if len(template) > MAX_HTML_BYTES:
        raise ValueError("template exceeds byte cap")
    env = SandboxedEnvironment(autoescape=True, undefined=StrictUndefined, trim_blocks=True,
                               lstrip_blocks=True)
    html = env.from_string(template.decode("utf-8")).render(
        statement=statement, accounts=accounts, pages=pages, layout=layout, words=words,
        regular=regular, bold=bold, direction_groups=direction_groups, pdf_created=PDF_CREATED,
    )
    if len(html.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError("rendered HTML exceeds byte cap")

    document = HTML(string=html, url_fetcher=assets.make_fetcher()).render(
        font_config=FontConfiguration(),
    )
    if len(document.pages) != len(pages) or not 1 <= len(document.pages) <= MAX_PAGES:
        raise ValueError("rendered pagination differs from the bounded page plan")
    # WeasyPrint's fontTools subset fallback can rewrite the TTF head timestamp.
    # Keep the verified fonts intact. WeasyPrint sets Producer from its pinned version.
    pdf: bytes = document.write_pdf(full_fonts=True, pdf_identifier=False)
    if len(pdf) > MAX_PDF_BYTES:
        raise ValueError("rendered PDF exceeds byte cap")

    source_sha256 = render_source_pins(template)
    input_json: Any = json.loads(json.dumps(asdict(statement), default=str))
    shared_design_sha256 = None
    if family_id in SHARED_DESIGNS:
        # M3's canonical JSON includes one trailing LF.
        encoded = json.dumps(SHARED_DESIGNS[family_id], sort_keys=True, separators=(",", ":"))
        shared_design_sha256 = hashlib.sha256((encoded + "\n").encode()).hexdigest()
    receipt = RenderReceipt(
        family_id, layout.role, layout_sha256(family_id, source_sha256), shared_design_sha256,
        identity(input_json),
        hashlib.sha256(pdf).hexdigest(), len(pdf), len(pages),
        sum(len(account.rows) for account in accounts), RENDER_VERSION, __version__,
        source_sha256, font_sha256,
    )
    stream = output.open("xb")
    try:
        with stream:
            stream.write(pdf)
    except OSError:
        output.unlink()
        raise
    return receipt
