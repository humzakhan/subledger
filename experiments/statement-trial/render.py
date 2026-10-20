"""Render fictional truth through a reviewed local template to PDF.

The URL fetcher accepts only host-less file:// URLs whose decoded, resolved path lies
inside this directory's `templates/` or the trial font directory.
"""
from __future__ import annotations

import calendar
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

import jinja2
from weasyprint import HTML, default_url_fetcher

HERE = Path(__file__).resolve().parent
FONT_DIR = Path.home() / "statement-trial" / "fonts"
ALLOWED = (HERE / "templates", FONT_DIR)

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FR_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
             "octobre", "novembre", "décembre"]


def fetcher(url: str, *args, **kwargs):
    parts = urlsplit(url)
    if parts.scheme != "file" or parts.netloc or parts.query or parts.fragment:
        raise ValueError(f"blocked URL: {url[:60]}")
    path = Path(url2pathname(unquote(parts.path))).resolve()
    if not any(path.is_relative_to(root.resolve()) for root in ALLOWED):
        raise ValueError(f"blocked path outside allowlist: {path}")
    return default_url_fetcher(path.as_uri(), *args, **kwargs)


def amt(value: str | None, style: str = "en") -> str:
    if value is None:
        return ""
    d = Decimal(value)
    neg = d < 0
    d = abs(d)
    if style == "fr_plain":
        s = f"{d:.2f}".replace(".", ",")
    elif style == "fr":
        s = f"{d:,.2f}".replace(",", " ").replace(".", ",")
    else:
        s = f"{d:,.2f}"
        if style == "rbc" and d < 1:
            s = s[1:]  # RBC prints sub-dollar amounts as ".15"
        if style == "dollar":
            s = "$" + s
    return ("-" if neg else "") + s


def dt(value: str, fmt: str) -> str:
    d = date.fromisoformat(value)
    if fmt == "dd Mon":
        return f"{d.day} {MON[d.month - 1]}"
    if fmt == "dd-Mon":
        return f"{d.day:02d}-{MON[d.month - 1]}"
    if fmt == "Month d, yyyy":
        return f"{calendar.month_name[d.month]} {d.day}, {d.year}"
    if fmt == "MONTH d, yyyy":
        return f"{calendar.month_name[d.month].upper()} {d.day}, {d.year}"
    if fmt == "MON dd, yyyy":
        return f"{MON[d.month - 1].upper()} {d.day:02d}, {d.year}"
    if fmt == "mm/dd/yyyy":
        return d.strftime("%m/%d/%Y")
    if fmt == "mm/dd/yy":
        return d.strftime("%m/%d/%y")
    if fmt == "mm/dd":
        return d.strftime("%m/%d")
    if fmt == "Mon yyyy":
        return f"{calendar.month_name[d.month]} {d.year}"
    if fmt == "fr d month":
        return f"{d.day}{'er' if d.day == 1 else ''} {FR_MONTHS[d.month - 1]}"
    if fmt == "fr d month yyyy":
        return f"{d.day}{'er' if d.day == 1 else ''} {FR_MONTHS[d.month - 1]} {d.year}"
    raise ValueError(fmt)


def month_grid(value: str) -> list[list[tuple[int, bool]]]:
    """Sunday-first 5/6-week grid for the due-date month: (day, in_month)."""
    d = date.fromisoformat(value)
    cal = calendar.Calendar(firstweekday=6)
    return [[(x.day, x.month == d.month) for x in week] for week in cal.monthdatescalendar(d.year, d.month)]


def _env() -> jinja2.Environment:
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE / "templates"),
                             autoescape=jinja2.select_autoescape(["html", "j2"]),
                             undefined=jinja2.StrictUndefined)
    env.filters.update(amt=amt, dt=dt)
    env.globals.update(month_grid=month_grid, font_dir=FONT_DIR.as_uri(), D=Decimal)
    return env


def provenance(template: str) -> dict:
    import hashlib
    import weasyprint

    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    return {"template": template,
            "template_sha256": {p.name: sha(p) for p in sorted((HERE / "templates").glob("*.j2"))},
            "code_sha256": {p.name: sha(p) for p in (HERE / "gen.py", HERE / "render.py")},
            "weasyprint": weasyprint.__version__,
            "fonts_sha256": {p.name: sha(p) for p in sorted(FONT_DIR.iterdir()) if p.is_file()},
            "fonts_source": "Ubuntu 22.04 packages fonts-liberation2, fonts-open-sans, fonts-urw-base35, "
                            "fonts-noto-core (SIL OFL / Apache-2.0 / AGPL+font-exception; not re-verified)"}


def render(template: str, truth: dict, out_pdf: Path, meta: dict | None = None) -> None:
    html = _env().get_template(template).render(t=truth)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html, base_url=(HERE / "templates").as_uri() + "/", url_fetcher=fetcher).write_pdf(out_pdf)
    record = {"truth": truth, "generator": meta or {}, "render": provenance(template)}
    out_pdf.with_suffix(".truth.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
