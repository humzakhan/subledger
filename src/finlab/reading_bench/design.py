"""Hand-set fictional statement truth and four public structural layouts."""
from __future__ import annotations

import html
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .io import REPO, read

DESIGN_PATH = REPO / "configs/reader/m3-public-design-v1.json"
VOCAB_PATH = REPO / "configs/reader/m3-vocabulary-v1.json"
FAMILIES = {
    "f01": {"shape": "signed ledger", "positions": [0, 1, 2], "font": "M3Sans"},
    "f02": {"shape": "banded debit and credit", "positions": [0, 1, 3, 4], "font": "M3Serif"},
    "f03": {"shape": "compact amount-first", "positions": [2, 1, 0], "font": "M3Sans"},
    "f04": {"shape": "dual-date detail table", "positions": [0, 5, 1, 2], "font": "M3Serif"},
}
FONTS = {
    "M3Sans": REPO / "src/finlab/synth/assets/fonts/LiberationSans-Regular.ttf",
    "M3Serif": REPO / "src/finlab/synth/assets/fonts/DejaVuSerif.ttf",
}
WIDTHS = {"f01": [19, 58, 23], "f02": [16, 50, 17, 17],
          "f03": [22, 58, 20], "f04": [16, 21, 44, 19]}
COLUMN_EMPTY = "N/A"
TEXT = {
    "EN": dict(title="Moonfoil Statement Cooperative", account="Account",
               chequing="Chequing", credit_card="Credit card",
               balance="Opening", closing="Closing", period="Statement period", onward="Continued",
               labels=["Date", "Description", "Amount", "Debit", "Credit", "Posted"],
               refund="Refund", fee="Service fee", fx="Original", split="Paper-\nworks"),
    "FR": dict(title="Coopérative de relevés Lunefeuille", account="Compte",
               chequing="Compte courant", credit_card="Carte de crédit",
               balance="Ouverture", closing="Clôture", period="Période du relevé", onward="Suite",
               labels=["Date", "Description", "Montant", "Débit", "Crédit", "Comptabilisée"],
               refund="Remboursement", fee="Frais de service", fx="Montant d’origine",
               split="Papeterie-\ncréation"),
}


@dataclass(frozen=True)
class Parent:
    id: str
    split: str
    seed: int
    family: str
    lang: str
    currency: str
    variation: int


def parents() -> list[Parent]:
    design = read(DESIGN_PATH)
    result = []
    for split, seed in design["splits"].items():
        rng = random.Random(seed)
        for family, n in design["family_cells"].items():
            for lang in ("EN", "FR"):
                for cur in ("CAD", "USD"):
                    for i in range(n):
                        ident = f"{split}-{family}-{lang.lower()}-{cur.lower()}-{i:02}"
                        result.append(Parent(ident, split, rng.getrandbits(63), family, lang, cur, i))
    return result


def decimal_string(cents: int) -> str:
    return str(Decimal(str(cents)).scaleb(-2).quantize(Decimal("0.01")))


def amount_lexeme(value: str, lang: str, variant: int, group: bool = True) -> str:
    decimal = Decimal(value)
    text = format(decimal.copy_abs(), ",.2f" if group else ".2f")
    if lang == "FR":
        space = "\u00a0" if variant % 2 == 0 else "\u202f"
        text = text.replace(",", space).replace(".", ",")
    return ("-" if decimal < 0 else "") + text


def raw_date(value: date, lang: str, omit_year: bool) -> str:
    value_text = value.strftime("%d/%m" if lang == "FR" else "%m/%d")
    return value_text if omit_year else value_text + value.strftime("/%Y")


def truth_for(parent: Parent) -> dict:
    rng = random.Random(parent.seed)
    vocab = read(VOCAB_PATH)
    text = TEXT[parent.lang]
    month = 2 if parent.split == "dev" else 8
    year = rng.choice([2024, 2025, 2026])
    start = date(year, month, 1)
    accounts = []
    rows = []
    n_pages = 1 if parent.variation % 3 == 2 else 2 + (parent.variation % 4 == 0)
    n_rows = 20 + rng.randrange(5)
    n_accounts = 2 if parent.variation % 3 == 0 else 1
    fx = parent.variation % 3 != 2
    seen_ids: set[str] = set()
    for account_no in range(n_accounts):
        product = "chequing" if (parent.variation + account_no) % 2 == 0 else "credit_card"
        account_id = "M" + str(rng.randrange(100000, 999999))
        while account_id in seen_ids:
            account_id = "M" + str(rng.randrange(100000, 999999))
        seen_ids.add(account_id)
        opening = decimal_string(rng.randrange(90000, 240000))
        balance = Decimal(opening)
        account_rows = []
        for i in range(n_rows // n_accounts + (account_no == 0 and n_rows % n_accounts)):
            if i == 5:
                row = account_rows[-1].copy()
            else:
                trans = start + timedelta(days=i)
                post = trans + timedelta(days=1)
                omit_year = (i % 4 == 0)
                word_bank = vocab["reserved" if i % 2 == 0 else "common"][parent.lang]
                description = word_bank[(rng.randrange(len(word_bank)) + i) % len(word_bank)]
                cents = rng.randrange(248, 97000)
                if i == 0:
                    description = text["fee"]
                if i == 2:
                    description = text["refund"] + " " + description
                if i == 3:
                    description = "Atelier ﬁl" if parent.lang == "FR" else "Aster ﬁlm room"
                if i == 6:
                    description = text["split"].replace("\n", "")
                if i == 7:
                    cents = rng.randrange(130000, 193000)
                sign = -1 if product == "chequing" else 1
                if i in (2, 9, 14, 19):
                    sign *= -1
                amount = decimal_string(sign * cents)
                row = {"account_id": account_id, "transaction_date": trans.isoformat(),
                       "posting_date": post.isoformat() if parent.family == "f04" else None,
                       "description": description, "amount": amount, "currency": parent.currency,
                       "original_amount": decimal_string(sign * (cents + 1733)) if fx and i in (8, 17) else None,
                       "original_currency": ("USD" if parent.currency == "CAD" else "CAD")
                       if fx and i in (8, 17) else None, "omit_year": omit_year, "index": i}
            balance += Decimal(row["amount"])
            account_rows.append(row)
        accounts.append({"account_id": account_id, "product": product, "currency": parent.currency,
                         "opening": opening, "closing": str(balance)})
        rows.extend(account_rows)
    return {"id": parent.id, "family": parent.family, "language": parent.lang,
            "currency": parent.currency, "year": year, "period_from": start.isoformat(),
            "period_to": (start + timedelta(days=27)).isoformat(), "pages": n_pages,
            "accounts": accounts, "rows": rows}


def _row_parts(row: dict, parent: Parent) -> tuple[list[str], str | None, dict]:
    raw = raw_date(date.fromisoformat(row["transaction_date"]), parent.lang, row["omit_year"])
    post = raw_date(date.fromisoformat(row["posting_date"]), parent.lang, False) if row["posting_date"] else None
    description = row["description"]
    phen = {}
    amount = amount_lexeme(row["amount"], parent.lang, parent.variation)
    original = (amount_lexeme(row["original_amount"], parent.lang, parent.variation)
                if row["original_amount"] is not None else None)
    signed = amount.startswith("-")
    sign = "-" if signed else None
    debit, credit = COLUMN_EMPTY, COLUMN_EMPTY
    if parent.family == "f02":
        # Card debit increases the liability. Chequing debit decreases the balance.
        is_debit = signed == (row["_product"] == "chequing")
        amount = amount.lstrip("-")
        debit, credit = (amount, COLUMN_EMPTY) if is_debit else (COLUMN_EMPTY, amount)
        sign = TEXT[parent.lang]["labels"][3 if is_debit else 4]
        phen["interleaved_columns"] = COLUMN_EMPTY
    elif signed and row["index"] % 2 == 0:
        sign = "CR" if row["_product"] == "credit_card" else "-"
        amount = amount[1:] + (" CR" if sign == "CR" else "-")
        phen["credit_suffix" if sign == "CR" else "trailing_minus"] = sign
    fields = [raw, description, amount, debit, credit, post or ""]
    if row["omit_year"]:
        phen["missing_year"] = raw
    if "\u00a0" in amount:
        phen["nbsp"] = "\u00a0"
    if "\u202f" in amount:
        phen["thin_space"] = "\u202f"
    if row["index"] == 3:
        phen["ligature"] = "ﬁ"
    if row["index"] == 6:
        fields[1] = TEXT[parent.lang]["split"]
        phen["split_token"] = "-\n"
        phen["wrapped"] = "\n"
    if row["index"] == 0:
        phen["fee"] = description
    if row["index"] == 2:
        phen["refund"] = TEXT[parent.lang]["refund"]
    if row["index"] == 4:
        phen["repeat"] = description
    if original:
        phen["fx"] = row["original_currency"]
    details = {"raw_date": raw, "raw_posting_date": post, "description": fields[1],
               "raw_amount": amount, "raw_sign": sign, "raw_original_amount": original,
               "raw_original_currency": row["original_currency"], "phenomena": phen}
    return fields, original, details


def render_source(parent: Parent, truth: dict) -> tuple[str, list[list[dict]]]:
    styles = """
      @page { size: Letter; margin: 40pt }
      body { font-size: 10pt; color: #1a2632; }
      section { break-after: page; } section:last-child { break-after: auto; }
      h1 { margin: 0 0 8pt; font-size: 16pt; } h2 { margin: 12pt 0 3pt; font-size: 12pt; }
      p { margin: 2pt 0 3pt; } table { width: 100%; border-collapse: collapse; table-layout: fixed }
      td, th { text-align: left; padding: 2pt 4pt; vertical-align: top; white-space: nowrap; }
      th { border-bottom: 0.8pt solid #606770; }
      .f02 .entry:nth-child(2n) { background: #edf0f3; }
      .f04 .fx td { padding-left: 100pt; } .fx td { font-size: 9pt; }
      .f04 th { background: #e0e8ef; }
      .foot { margin-top: 5pt; }
    """
    font = FAMILIES[parent.family]["font"]
    positions = FAMILIES[parent.family]["positions"]
    colgroup = "<colgroup>" + "".join(f'<col style="width:{pct}%">' for pct in WIDTHS[parent.family]) + "</colgroup>"
    font_css = f"@font-face {{font-family:{font};src:url('{FONTS[font].as_uri()}')}} body {{font-family:{font}}}"
    text = TEXT[parent.lang]
    pages = []
    mappings = []
    n = len(truth["rows"])
    per_page = [(n * i // truth["pages"], n * (i + 1) // truth["pages"]) for i in range(truth["pages"])]
    for page_no, (lo, hi) in enumerate(per_page):
        markup = [f'<section class="{parent.family}"><h1>{text["title"]}</h1>']
        period = f'{text["period"]}: {truth["period_from"]} — {truth["period_to"]}'
        markup.append(f"<p>{period}</p>")
        mapping: list[dict] = [{"kind": "period", "lines": [period]}]
        for account in truth["accounts"]:
            account_id = account["account_id"]
            rows = [r for r in truth["rows"][lo:hi] if r["account_id"] == account_id]
            if not rows:
                continue
            previous = lo > 0 and truth["rows"][lo - 1]["account_id"] == account_id
            subsequent = hi < n and truth["rows"][hi]["account_id"] == account_id
            heading = f'{text["account"]} {account_id} — {text[account["product"]]} — {parent.currency}'
            if previous:
                heading += " — " + text["onward"]
            markup.append(f"<h2>{heading}</h2>")
            mapping.append({"kind": "account", "lines": [heading], **account,
                            "product_label": text[account["product"]]})
            if not previous:
                raw_open = amount_lexeme(account["opening"], parent.lang, parent.variation)
                opening = f'{text["balance"]}: {raw_open} {parent.currency}'
                markup.append(f"<p>{opening}</p>")
                mapping.append({"kind": "opening", "lines": [opening], "raw": raw_open, **account})
            labels = [text["labels"][i] for i in positions]
            header = "".join(f"<th>{html.escape(label)}</th>" for label in labels)
            markup.append(f"<table>{colgroup}<thead><tr>{header}</tr></thead><tbody>")
            mapping.append({"kind": "columns", "lines": [" ".join(labels)],
                            "repeated_header": previous and page_no > 0})
            for row in rows:
                parts, fx, details = _row_parts(row | {"_product": account["product"]}, parent)
                cells = [parts[i] for i in positions]
                row_html = "".join("<td>" + html.escape(value).replace("\n", "<br>") + "</td>"
                                   for value in cells)
                markup.append('<tr class="entry">' + row_html + "</tr>")
                lines = [" ".join(cell.split("\n")[0] for cell in cells)]
                if "\n" in parts[1]:
                    lines.append(parts[1].split("\n")[1])
                if fx:
                    fx_line = f'{text["fx"]}: {fx} {row["original_currency"]}'
                    markup.append(f'<tr class="fx"><td colspan="{len(cells)}">{fx_line}</td></tr>')
                    lines.append(fx_line)
                mapping.append({"kind": "row", "lines": lines, **row, **details})
            markup.append("</tbody></table>")
            if not subsequent:
                raw_close = amount_lexeme(account["closing"], parent.lang, parent.variation)
                closing = f'{text["closing"]}: {raw_close} {parent.currency}'
                markup.append(f'<p class="foot">{closing}</p>')
                mapping.append({"kind": "closing", "lines": [closing], "raw": raw_close, **account})
        markup.append("</section>")
        pages.append("".join(markup))
        mappings.append(mapping)
    source = '<!doctype html><meta charset="utf-8"><style>' + styles + font_css + "</style>"
    return source + "".join(pages), mappings
