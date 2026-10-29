"""Bounded, fictional-only rendering of three skeleton-derived statement layouts.

Run with /home/humza/statement-trial/.venv/bin/python -I. The renderer never
reads real files. Its input is statement-truth-2 with the documented real-like
extensions; see REALLIKE.md. The expected extraction is planned BEFORE rendering.
No extractor output is used to construct truth or to adjust amounts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import runpy
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
VERSION = "reallike-render-3.2-1"
FAMILIES = {
    "amex_cc": (558, 756, "RLBenton", "amex", "credit-card"),
    "tangerine_cc": (612, 1008, "RLHelv", "tangerine", "credit-card"),
    "tangerine_chq": (612, 792, "RLHelv", "tangerine", "chequing"),
}
FONT_SUBSTITUTIONS = {
    "BentonSans-Book": "OpenSans-Regular.ttf",
    "BentonSans-Bold": "OpenSans-Bold.ttf",
    "Helvetica": "NimbusSans-Regular.otf",
    "Helvetica-Bold": "NimbusSans-Bold.otf",
}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FX_NAMES = {"USD": "US dollars", "EUR": "Euros", "GBP": "Pound sterling"}


@lru_cache(maxsize=8)
def text_font(family: str, size: int) -> Any:
    from PIL import ImageFont

    filename = "OpenSans-Regular.ttf" if family == "amex_cc" else "NimbusSans-Regular.otf"
    path = Path.home() / "statement-trial" / "fonts" / filename
    return ImageFont.truetype(str(path), int(size * 100))


def line_width(text: str, family: str, size: int) -> float:
    return text_font(family, size).getlength(text) / 100


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def monetary(value: Any) -> Decimal:
    if not isinstance(value, str) or not re.fullmatch(r"-?\d{1,9}\.\d{2}", value):
        raise ValueError("money must be a bounded exact two-place string")
    return Decimal(value)


def fmt(value: str, dollar: bool = False) -> str:
    number = monetary(value)
    return ("-" if number < 0 else "") + ("$" if dollar else "") + f"{abs(number):,.2f}"


def ds(value: str, style: str = "long") -> str:
    d = date.fromisoformat(value)
    mon = MONTHS[d.month - 1]
    if style == "amex":
        return f"{mon}{d.day}"
    if style == "card":
        return f"{d.day:02d}-{mon}-{d.year}"
    if style == "chq":
        return f"{d.day:02d} {mon} {d.year}"
    return f"{mon} {d.day}, {d.year}"


def signed(row: dict[str, Any], deposit: bool) -> str:
    amount = monetary(row["amount"])
    if amount < 0 or row["direction"] not in {"credit", "debit", "neutral"} or (row['direction'] == 'neutral' and amount != 0):
        raise ValueError("row amount/direction")
    return f"{amount if (row['direction'] == 'credit') == deposit else -amount:.2f}"


def row_kind(row: dict[str, Any], family: str) -> str:
    kind = row["kind"]
    if family == "tangerine_chq":
        if monetary(row['amount']) == 0:
            # The extractor groups signed zero with nonnegative entries. The
            # canonical truth retains its neutral direction and original kind.
            return 'deposits'
        return "interest" if kind == "interest" else "deposits" if row["direction"] == "credit" else "withdrawals"
    if monetary(row['amount']) == 0 and row.get('ledger_kind') == 'card_payment':
        return 'payments'
    return {"payment": "payments", "refund": "purchases" if family == "amex_cc" else "credits",
            "purchase": "purchases", "interest": "interest", "fee": "fees", "reward": "rewards",
            "cash_advance": "cash_advances"}[kind]


def validate_truth(family: str, truth: dict[str, Any]) -> None:
    if family not in FAMILIES or truth.get("schema") != "statement-truth-2":
        raise ValueError("template/schema")
    if truth.get("fictional") is not True or truth.get("language") != "en" or truth.get("currency") != "CAD":
        raise ValueError("requires explicitly fictional English CAD truth")
    if truth.get("product") != ("chequing" if family == "tangerine_chq" else "credit_card"):
        raise ValueError("template/product mismatch")
    start, end = date.fromisoformat(truth["period_start"]), date.fromisoformat(truth["period_end"])
    extended = truth.get('overlap') is True or 'DATE-LONG-CYCLE' in truth.get('edge_ids', ())
    if not 0 <= (end - start).days <= (70 if extended else 35):
        raise ValueError("period bound")
    accounts = truth.get("accounts", []) if family == "tangerine_chq" else [truth]
    if family == "tangerine_chq" and not 1 <= len(accounts) <= 2:
        raise ValueError("one or two accounts required")
    total_rows = 0
    for account in accounts:
        if not isinstance(account["account_number"], str) or not re.fullmatch(r"[A-Z0-9x *-]{4,24}", account["account_number"]):
            raise ValueError("account number")
        deposit = family == "tangerine_chq"
        balance = monetary(account["opening"] if deposit else account["previous"])
        rows = account["rows"]
        total_rows += len(rows)
        if not isinstance(rows, list) or total_rows > 1000:
            raise ValueError("row bound")
        for row in rows:
            row_kind(row, family)
            if deposit:
                if row["kind"] not in {"deposit", "withdrawal", "interest"}:
                    raise ValueError("deposit row kind")
                prefix = " ".join(row["description"].split()).casefold()
                credit = re.match(r"(?:internet |eft |atm |abm |cheque-in )?deposit\b|interest paid\b|interac e-transfer from\b|(?:visa debit|interac)\s*-\s*(?:refund|reversal)\b", prefix)
                debit = re.match(r"(?:internet |eft |atm |abm )?withdrawal\b|bill payment\b|tangerine credit card payment\b|visa debit\s*-\s*(?:purchase|funds transfer)\b|interac\s*-\s*purchase\b|interac e-transfer to\b", prefix)
                if not (credit if row["direction"] == "credit" else debit):
                    raise ValueError("deposit prefix/direction unsupported")
            elif row["direction"] != 'neutral' and row["direction"] != ("credit" if row["kind"] in {"payment", "refund", "reward"} else "debit"):
                raise ValueError("card kind/direction")
            for key in ("trans_date", "post_date"):
                earliest = start - timedelta(days=7) if key == 'trans_date' else start
                if not earliest <= date.fromisoformat(row[key]) <= end:
                    raise ValueError("date outside cycle")
            desc = row["description"]
            if not isinstance(desc, str) or not desc.strip() or len(desc) > 200 or any(ord(c) < 32 and c != "\n" for c in desc):
                raise ValueError("description bound")
            if len(desc.split("\n")) > (4 if family == "amex_cc" else 2):
                raise ValueError("description lines")
            fx = row.get("fx")
            if fx:
                if fx["currency"] not in FX_NAMES or not re.fullmatch(r"\d{1,2}\.\d{1,6}", fx["rate"]):
                    raise ValueError("FX currency/rate")
                if family == "amex_cc" and fx["currency"] == "GBP":
                    raise ValueError("Amex continuation extractor supports USD/EUR only")
                if (monetary(fx["amount"]) * Decimal(fx["rate"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) != monetary(row["amount"]):
                    raise ValueError("FX arithmetic")
                if family != "amex_cc" and "\n" in desc:
                    raise ValueError("FX row exceeds two description lines")
            balance += Decimal(signed(row, deposit))
            if deposit and monetary(row["balance"]) != balance:
                raise ValueError("running balance")
            if not deposit and (not isinstance(row.get("card", 0), int) or not 0 <= row.get("card", 0) < len(truth["cards"])):
                raise ValueError("card member")
        if balance != monetary(account["closing"] if deposit else account["new_balance"]):
            raise ValueError("closing balance")
    if family != "tangerine_chq":
        if not 1 <= len(truth["cards"]) <= 4:
            raise ValueError("card member bound")
        for member in truth["cards"]:
            if not re.fullmatch(r"[A-Z ]{3,50}", member["holder"]):
                raise ValueError("fictional holder")
        for key in ("minimum", "credit_limit", "available", "cash_limit", "available_cash"):
            monetary(truth[key])
        for key in ("apr_purchase", "apr_cash"):
            rate = truth.get(key, "19.99")
            if not isinstance(rate, str) or not re.fullmatch(r"\d{1,2}\.\d{2}", rate):
                raise ValueError("APR string bound")
        due = date.fromisoformat(truth["due_date"])
        if not end <= due <= end + timedelta(days=50):
            raise ValueError("due date")


class Layout:
    """A bounded physical page plan and independently authored semantic truth."""

    def __init__(self, family: str, truth: dict[str, Any]):
        self.family, self.truth = family, truth
        self.pages: list[dict[str, Any]] = []
        self.expected: dict[str, Any] = {"statement": {}, "summary": [], "transactions": [], "account_sections": []}
        self.page: dict[str, Any] = {}
        self._word_calls: list[dict[str, Any]] = []
        self._summary_cursor = 0

    def new_page(self) -> None:
        if len(self.pages) >= 100:
            raise ValueError("page bound")
        self.page = {"words": [], "boxes": [], "rules": [], "page_number": len(self.pages)+1}
        self.pages.append(self.page)

    def word(self, x: float, y: float, text: str, size: float = 8, bold: bool = False,
             right: float | None = None, max_width: float | None = None) -> str:
        # CSS line-box top differs from pdfplumber glyph top. Calibrated against
        # these allowlisted fonts, keeping the measured target in points.
        offset = size * (0.181 if self.family == "amex_cc" else 0.0)
        scale = min(1., max_width / max(.01, line_width(text, self.family, size))) if max_width else 1.
        if scale < .5:
            raise ValueError('description horizontal scale bound')
        source_ref = f'p{self.page["page_number"]}w{len(self.page["words"])}'
        word = {"x": x, "y": y, "css_top": y - offset, "text": text, "source_ref": source_ref,
                                   "size": size, "weight": 700 if bold else 400, "right": right,
                                   "scale_x": scale}
        self.page["words"].append(word)
        self._word_calls.append(word)
        return source_ref

    def rule(self, x: float, y: float, width: float) -> None:
        self.page["rules"].append({"x": x, "y": y, "w": width})

    def box(self, x: float, y: float, width: float, height: float) -> None:
        self.page["boxes"].append({"x": x, "y": y, "w": width, "h": height})

    def summary(self, field: str, label: str, value: str, x: float, y: float, value_x: float,
                right: float, section: str | None = None, dollar: bool = True, **extras: Any) -> None:
        raw = fmt(value, dollar)
        label_ref = self.word(x, y, label)
        value_ref = self.word(value_x, y, raw, right=right)
        self.summaries({"field": field, "label": label, "raw": raw,
                        "value": value, "section": section,
                        "label_word_refs": [label_ref], "value_word_refs": [value_ref], **extras})

    def summaries(self, *items: dict[str, Any]) -> None:
        for item in items:
            if item.get("field") == "interest_rate":
                item.update(field="annual_interest_rate", rate_type="annual")
            if 'label_word_refs' not in item or 'value_word_refs' not in item:
                raise ValueError('summary_render_cell_identity_required')
            item["page"] = len(self.pages)
            if item.get("value") is not None:
                item.setdefault("unit", "percent" if "%" in item["raw"] else "amount")
            self.expected["summary"].append(item)

    def expected_row(self, row: dict[str, Any], section: str | None, descriptions: list[str]) -> dict[str, Any]:
        deposit = self.family == "tangerine_chq"
        style = "amex" if self.family == "amex_cc" else "chq" if deposit else "card"
        amount = signed(row, deposit)
        expected = {"transaction_date": row["trans_date"], "posting_date": None if deposit else row["post_date"],
                    "raw_transaction_date": ds(row["trans_date"], style),
                    "raw_posting_date": None if deposit else ds(row["post_date"], style),
                    "description": " ".join(descriptions), "lines": descriptions,
                    "amount": amount, "raw_amount": fmt(row["amount"] if deposit else amount, self.family == "tangerine_cc"),
                    "currency": "CAD", "section": section, "kind": row_kind(row, self.family),
                    "page": len(self.pages), "row_index": len(self.expected["transactions"]),
                    "foreign_currency": [], "sign_convention": "chequing-credit-positive-debit-negative-description-rule" if deposit else "card-debit-positive-credit-negative"}
        fx = row.get("fx")
        if fx:
            expected["foreign_currency"] = [{"currency_raw": self.fx_name(fx["currency"]), "currency": fx["currency"],
                "amount": fx["amount"], "raw_amount": fmt(fx["amount"]), "rate": fx["rate"],
                "raw_rate": fx["rate"], "raw": descriptions[-1]}]
        if deposit:
            expected.update(running_balance=row["balance"], running_balance_raw=fmt(row["balance"]))
        if self.family == "tangerine_cc":
            expected.update(reward=row.get("reward", "$0.00"), reward_category=row.get("reward_category", "–"))
        self.expected["transactions"].append(expected)
        return expected

    def description_size(self, row: dict[str, Any]) -> float:
        """Fit long card descriptors within the extractor's fixed two-line band."""
        if self.family != 'tangerine_cc':
            return 10 if self.family == 'amex_cc' else 9
        for size in (8,):
            try:
                self.descriptions(row, size)
                return size
            except ValueError:
                continue
        raise ValueError('description cannot fit at minimum 5pt')

    def descriptions(self, row: dict[str, Any], font_size: float | None = None) -> list[str]:
        width = {"amex_cc": 358, "tangerine_cc": 240, "tangerine_chq": 221}[self.family]
        size = font_size if font_size is not None else self.description_size(row) if self.family == 'tangerine_cc' else 10 if self.family == 'amex_cc' else 9
        result = []
        for paragraph in row["description"].split("\n"):
            line = ""
            for word in paragraph.split():
                candidate = (line + " " + word).strip()
                # A bank's compact store/reference token can be unbroken. Keep
                # its characters intact and use bounded horizontal condensation.
                fit_width = width * 2 if self.family == 'tangerine_cc' and size == 5 else width
                if line_width(candidate, self.family, size) > fit_width:
                    if not line:
                        if line_width(word, self.family, size) <= width * 2:
                            result.append(word)
                            continue
                        raise ValueError("description token exceeds column")
                    result.append(line)
                    line = word
                    if line_width(line, self.family, size) > fit_width:
                        if line_width(line, self.family, size) <= width * 2:
                            result.append(line)
                            line = ''
                            continue
                        raise ValueError("description token exceeds column")
                else:
                    line = candidate
            if line:
                result.append(line)
        if row.get("fx"):
            fx = row["fx"]
            result.append(f"{self.fx_name(fx['currency'])} {fmt(fx['amount'])} @ {fx['rate']}")
        if len(result) > (5 if self.family == "amex_cc" else 2):
            raise ValueError("description exceeds bounded row height")
        for index, line in enumerate(result):
            actual_size = 8 if self.family == "amex_cc" and index else size
            if line_width(line, self.family, actual_size) > width * 2:
                raise ValueError("description line exceeds column")
        return result

    def fx_name(self, currency: str) -> str:
        return "United States dollars" if self.family == "amex_cc" and currency == "USD" else FX_NAMES[currency]

    def amex_header(self, first: bool = False) -> None:
        t = self.truth
        if len(t["account_number"].replace(" ", "")) == 16:
            t["account_number"] = "**** **** **** " + t["account_number"][-4:]
        title = "FICTIVA EXAMPLE CREDIT CARD"
        self.word(64.8 if first else 67, 39.864 if first else 42.264, title, 14, True)
        self.word(64.8 if first else 67, 56.664 if first else 59.064, "Fictional financial services", 12, True)
        self.word(17, 127.5 if first else 121.044, "Prepared for", 6)
        self.word(17, 135.2 if first else 128.448, t["cards"][0]["holder"], 10)
        self.word(278.2, 135.2 if first else 128.448, t["account_number"], 8)
        self.word(396, 135.2 if first else 128.448, ds(t["period_start"]), 8)
        self.word(472.8, 135.2 if first else 128.448, ds(t["period_end"]), 8)
        self.word(439.2, 25.864 if first else 80.688, "Fictional support", 8)
        if first:
            self.word(439.2, 35.464, "Canadian dollars", 8)
        self.rule(17, 147 if first else 142, 519)

    def amex(self) -> None:
        t = self.truth
        self.new_page()
        self.amex_header(True)
        self.expected["statement"] = {"account_number": t["account_number"], "product": "FICTIVA EXAMPLE CREDIT CARD",
            "period_start": t["period_start"], "period_end": t["period_end"], "statement_date": t["period_end"], "currency": "CAD"}
        values = self.components()
        specs = [("previous_balance", "Previous Balance", t["previous"], 164.1),
                 ("payments", "Less Payments", values["payments"], 173.5),
                 ("credits", "Less Other Credits", f"{Decimal(values['credits']) + Decimal(values['rewards']):.2f}", 183.1),
                 ("cash_advances", "Plus Funds Advance", values["cash_advances"], 192.7),
                 ("purchases", "Plus Purchases", values["purchases"], 202.3),
                 ("fees", "Plus Fees", values["fees"], 211.9),
                 ("interest", "Plus Interest", values["interest"], 221.5),
                 ("closing_balance", "New Balance", t["new_balance"], 240.7)]
        self.box(17, 153, 251, 116)
        for field, label, value, y in specs:
            self.summary(field, label, value, 17.3, y, 217, 266)
        for field, label, value, y in [("credit_limit", "Credit Limit", t["credit_limit"], 164.1),
            ("available_credit", "Available Credit", t["available"], 173.5),
            ("cash_advance_limit", "Cash Advance Limit", t["cash_limit"], 183.1)]:
            self.summary(field, label, value, 275.5, y, 480, 536)
        # Due date occupies its own column so the unchanged extractor can parse it.
        due_label = self.word(17.3, 259.9, "Minimum Payment Due", 8)
        due_value = self.word(121.4, 259.9, ds(t["due_date"]), 8)
        minimum_value = self.word(217, 259.9, fmt(t["minimum"], True), right=266)
        self.summaries(
            {"field": "minimum_payment", "label": "Minimum Payment Due " + ds(t["due_date"]), "value": t["minimum"], "raw": fmt(t["minimum"], True), "section": None, 'label_word_refs':[due_label], 'value_word_refs':[minimum_value]},
            {"field": "due_date", "label": "Payment due date", "raw": ds(t["due_date"]), "date": t["due_date"], "value": None, 'label_word_refs':[due_label], 'value_word_refs':[due_value]})
        self.word(17, 304.4, "We value your membership. Fictional sample for layout research.", 10)
        self.box(350, 532, 186, 70)
        for field, label, value, y in [("closing_balance", "New Balance", t["new_balance"], 548.1),
                                       ("minimum_payment", "Minimum Due", t["minimum"], 557.7)]:
            self.summary(field, label, value, 352.8, y, 485, 536, box="remittance")
        due_label = self.word(352.8, 567.3, "Payment Due Date", 8)
        due_value = self.word(483.4, 567.3, ds(t["due_date"]), 8)
        self.summaries({"field": "due_date", "label": "Payment Due Date", "raw": ds(t["due_date"]), "date": t["due_date"], "value": None, "box": "remittance", 'label_word_refs':[due_label], 'value_word_refs':[due_value]})
        self.word(79.2, 651.2, t["cards"][0]["holder"], 10)
        self.word(79.2, 665, "999 FICTIVA LANE", 9)
        self.word(79.2, 678, "EXAMPLE CITY QC A0A 0A0", 9)

        def table() -> float:
            self.new_page()
            self.amex_header()
            self.word(19.4, 153.276, "Your Transactions", 12, True)
            for x, label in [(18, "Transaction"), (57.6, "Posting"), (97.2, "Details"), (500.6, "Amount ($)")]:
                self.word(x, 175.758, label, 6)
            self.word(18, 182.958, "Date", 6)
            self.word(57.6, 182.958, "Date", 6)
            self.rule(18, 194, 518)
            return 200.9

        groups: list[tuple[str, list[dict[str, Any]]]] = []
        other = [r for r in t["rows"] if r["kind"] in {"payment", "reward"}]
        if other:
            groups.append(("New Payments", other))
        for index, member in enumerate(t["cards"]):
            groups.append(("New Transactions for " + member["holder"],
                           [r for r in t["rows"] if r["kind"] not in {"payment", "reward"} and r.get("card", 0) == index]))
        y = table()
        for section, rows in groups:
            if y + 48 > 730:
                y = table()
            self.word(18, y, section, 10, True)
            y += 18.2
            for row in rows:
                descs = self.descriptions(row)
                step = 15.6 + (len(descs) - 1) * 10.2
                if y + step > 730:
                    y = table()
                    self.word(18, y, section, 10, True)
                    y += 18.2
                self.word(18, y, ds(row["trans_date"], "amex"), 10)
                self.word(57.6, y, ds(row["post_date"], "amex"), 10)
                for j, desc in enumerate(descs):
                    self.word(100.8, y + j * 10.2, desc, 10 if j == 0 else 8, max_width=358)
                self.word(480, y, fmt(signed(row, False)), 10, right=533)
                self.expected_row(row, section, descs)
                y += step
            self.word(18, y, "Total activity", 10, True)
            self.word(480, y, fmt(f"{sum((Decimal(signed(r, False)) for r in rows), Decimal(0)):.2f}"), 10, right=536)
            y += 30.3
        self.amex_information()

    def amex_information(self) -> None:
        """Fictional rate/points boxes, preserving the observed trailing order."""
        t = self.truth
        self.new_page()
        self.amex_header()
        self.word(18, 155.2, "About Your Credit", 14, True)
        self.word(18, 183.72, "Actual/365 interest; grace applies when the previous balance is paid in full by its due date.", 9)
        self.word(18, 218.8, "About Your Interest Rates", 14, True)
        header_refs = {}
        for x, label, top in [(18, "Category", 250.571), (143.52, "Daily Periodic Rate", 250.571),
            (226.8, "Interest", 254.171), (270.48, "Current Annual", 250.571),
            (408.5, "Preferred", 268.571), (452.2, "Standard", 268.571), (501.6, "Basic", 268.571)]:
            header_refs[label] = self.word(x, top, label, 7)
        self.rule(18, 278, 518)
        for index, category in enumerate(("Purchases", "Funds Advance", "Balance Transfers")):
            category_ref = self.word(18, 282.733 + index * 21.6, category, 8)
            y = 290.171 + index * 21.6
            charged = self.components()["interest"] if index == 0 else "0.00"
            annual = t.get("apr_cash" if index == 1 else "apr_purchase", "19.99")
            daily = f"{(Decimal(annual) / 365).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP):.4f}%"
            for x, raw, rate_type in [(157.2, daily, "daily_periodic"), (229.7, charged, "interest_charged"),
                (283, annual + "%", "current_annual"), (412.6, annual + "%", "preferred_annual"),
                (455, annual + "%", "standard_annual"), (498.2, annual + "%", "basic_annual")]:
                value_ref = self.word(x, y, raw, 8)
                header = {'daily_periodic':'Daily Periodic Rate','interest_charged':'Interest',
                          'current_annual':'Current Annual','preferred_annual':'Preferred',
                          'standard_annual':'Standard','basic_annual':'Basic'}[rate_type]
                self.summaries({"field": "interest_charged" if rate_type == "interest_charged" else "daily_periodic_rate" if rate_type == "daily_periodic" else "annual_interest_rate", "label": "", "raw": raw, "value": raw.rstrip("%"),
                    "rate_category": category, "rate_type": rate_type, "section": None,
                    'label_word_refs':[category_ref,header_refs[header]], 'value_word_refs':[value_ref]})
        total_label_ref = self.word(18, 348.25, "Total", 8)
        total_interest = self.components()["interest"]
        value_ref = self.word(227.3, 348.25, fmt(total_interest, True), 8)
        self.summaries({"field": "interest_charged", "label": "Total", "raw": fmt(total_interest, True), "value": total_interest,
            "rate_category": "Total", "rate_type": "interest_charged", "section": None,
            'label_word_refs':[total_label_ref,header_refs['Interest']], 'value_word_refs':[value_ref]})
        self.new_page()
        self.amex_header()
        self.word(18, 151.6, "Membership Rewards", 14, True)
        self.word(18, 176.45, "Fictional points activity", 10)
        self.box(18, 198, 432, 42)
        # A null opening points balance means unknown: do not invent a balance.
        # Omit the optional box; monetary fields and supplied points remain truth.
        if t.get('points_previous', 1000) is None:
            self.word(18, 204.01, 'Opening points balance unavailable', 8)
            return
        values = [t.get("points_previous", 1000), t.get("points_earned", 100), 0, 0, 0,
                  t.get("points_previous", 1000) + t.get("points_earned", 100)]
        specs = [(28.3, "Previous Points", 46.1, "previous_balance"), (96.2, "Points Earned", 111.6, "earned"),
                 (163.2, "Bonus Points", 196.3, "bonus"), (230, "Adjustments", 275.5, "adjustments"),
                 (300.2, "Redeemed", 326.6, "redeemed"), (367.9, "New Points", 414.5, "closing_balance")]
        for (x, label, value_x, name), value in zip(specs, values):
            if not isinstance(value, int) or not 0 <= value <= 999999:
                raise ValueError("fictional points bound")
            label_ref = self.word(x, 204.01, label, 8)
            raw = f"{value:,}"
            value_ref = self.word(value_x, 226.85, raw, 8)
            self.summaries({"field": "points", "name": name, "raw": raw,
                "value": str(value), "unit": "points", "label": label,
                'label_word_refs':[label_ref], 'value_word_refs':[value_ref]})

    def components(self) -> dict[str, str]:
        totals = {k: Decimal(0) for k in ("payments", "credits", "purchases", "rewards", "interest", "fees", "cash_advances")}
        for row in self.truth["rows"]:
            kind = row_kind(row, self.family)
            amount = Decimal(signed(row, False))
            totals[kind] += -amount if kind in {"payments", "credits", "rewards"} else amount
        return {k: f"{v:.2f}" for k, v in totals.items()}

    def tangerine_card(self) -> None:
        t = self.truth
        self.new_page()
        self.word(36, 31.032, "FICTIVA SAMPLE", 16)
        self.word(36, 50.232, "Fictional reward card statement", 16)
        self.word(36, 78.432, "All amounts in Canadian dollars", 16)
        self.word(36, 128.18, "Fictional financial services", 21)
        self.word(36, 287.9, "Dear " + t["cards"][0]["holder"], 10)
        self.word(36, 319.7, "Fictional reward credit card", 10)
        # Left narrative occupies its own band, away from summary-row baselines.
        self.word(36, 175, "Monthly account statement", 10)
        self.word(36, 197, "Use your card for all your purchases.", 10)
        self.word(36, 219, "Grocery and Recurring Bill Payments.", 10)
        self.word(36, 241, "Sincerely,", 10)
        self.word(36, 257, "Credit Services", 10)
        self.word(36, 273, "FICTIVA", 10)
        self.word(387.36, 287.9, "Account number", 8)
        self.word(500.3, 287.9, t["account_number"], 8)
        self.word(387.36, 299.5, "Statement period", 8)
        self.word(496.2, 299.5, ds(t["period_start"], "amex") + " to " + ds(t["period_end"]), 8)
        self.word(387.36, 319.7, "Your statement summary", 10)
        self.expected["statement"] = {"account_number": t["account_number"], "product": "Fictional reward credit card",
            "period_start": t["period_start"], "period_end": t["period_end"], "statement_date": t["period_end"], "currency": "CAD"}
        v = self.components()
        specs = [("previous_balance", "Previous Balance", t["previous"], 336.89),
            ("payments_and_credits", "Payments & other credits", f"{-Decimal(v['payments']) - Decimal(v['credits']):.2f}", 349.7),
            ("rewards", "Money-Back Reward redeemed", f"{-Decimal(v['rewards']):.2f}", 361.3),
            ("purchases", "Transactions", v["purchases"], 372.9),
            ("cash_advances", "Cash Advances", v["cash_advances"], 384.5),
            ("adjustments", "Adjustments", "0.00", 396.1),
            ("interest", "Interest", v["interest"], 408.7),
            ("fees", "Fees", v["fees"], 421.3),
            ("closing_balance", "New Balance", t["new_balance"], 437.9)]
        self.box(385, 330, 197, 129)
        for field, label, value, y in specs:
            self.summary(field, label, value, 387.36, y, 534, 579)
        due_label = self.word(387.36, 449.5, "Minimum payment due by", 8)
        due_value = self.word(487.3, 449.5, ds(t["due_date"]), 8)
        minimum_value = self.word(540, 449.5, fmt(t["minimum"], True), right=579)
        self.summaries(
            {"field": "minimum_payment", "label": "Minimum payment due by " + ds(t["due_date"]), "value": t["minimum"], "raw": fmt(t["minimum"], True), "section": None, "label_word_refs": [due_label], "value_word_refs": [minimum_value]},
            {"field": "due_date", "label": "Minimum payment due by", "raw": ds(t["due_date"]), "date": t["due_date"], "value": None, "label_word_refs": [due_label], "value_word_refs": [due_value]})
        self.word(387.36, 490.43, "Your Reward summary", 10)
        earned = sum((Decimal(r.get("reward", "$0.00").lstrip("$")) for r in t["rows"]), Decimal(0))
        for label, y, value in [("Grocery", 511.9, f"{earned:.2f}"), ("Recurring Bill Payments", 524.9, "0.00"), ("Other Spending", 537.9, "0.00")]:
            self.summary("rewards", label, value, 387.36, y, 534, 579)
        for field, label, value, y in [("credit_limit", "Credit limit", t["credit_limit"], 677.86),
            ("available_credit", "Credit available", t["available"], 689.46),
            ("cash_advance_limit", "Cash advance limit", t["cash_limit"], 701.06),
            ("cash_advance_available", "Cash advance available", t["available_cash"], 712.66)]:
            self.summary(field, label, value, 387.36, y, 530, 579)
        self.rule(386, 757, 193)
        self.word(386.6, 785.61, "Account number", 8)
        self.word(501, 785.61, t["account_number"], 8)
        self.summary("closing_balance", "New Balance", t["new_balance"], 386.6, 814.81, 534, 579)
        self.summary("minimum_payment", "Minimum payment", t["minimum"], 386.6, 829.41, 534, 579)
        due_label = self.word(386.6, 846.51, "Minimum payment due by", 8)
        due_value = self.word(532.4, 846.51, ds(t["due_date"]), 8)
        self.summaries({"field": "due_date", "label": "Minimum payment due by", "raw": ds(t["due_date"]), "date": t["due_date"], "value": None, "label_word_refs": [due_label], "value_word_refs": [due_value]})
        self.word(36, 861.52, t["cards"][0]["holder"], 12)
        self.word(36, 875.92, "999 FICTIVA LANE", 12)
        self.word(36, 890.32, "EXAMPLE CITY QC A0A 0A0", 12)

        # Rates and legend get a distinct page. A narrow two-column table had
        # forced 5pt condensed text and conflicting wrapped-row reading orders.
        # Keep every field, but give the transaction table the printable width.
        self.new_page()
        self.word(42, 45, 'Interest rates', 12)
        self.word(42, 70, 'Transaction Type', 8)
        rate_header = self.word(260, 70, 'Annual interest rates', 8)
        interest_header = self.word(460, 70, 'Interest', 8)
        for label, top in [('Purchases', 95), ('Cash Advances', 115)]:
            category_ref = self.word(42, top, label, 8)
            rate = t.get('apr_purchase' if label == 'Purchases' else 'apr_cash', '19.99')
            rate_ref = self.word(260, top, rate + '%', 8)
            charged = v['interest'] if label == 'Purchases' else '0.00'
            charged_ref = self.word(460, top, fmt(charged, True), 8)
            self.summaries(
                {'field': 'interest_rate', 'label': label + ' ' + fmt(charged, True), 'value': rate, 'raw': rate + '%', 'section': None, 'label_word_refs': [category_ref, rate_header], 'value_word_refs': [rate_ref]},
                {'field': 'interest', 'label': label + ' ' + rate + '%', 'value': charged, 'raw': fmt(charged, True), 'section': None, 'label_word_refs': [category_ref, interest_header], 'value_word_refs': [charged_ref]})
        self.word(42, 180, 'Reward Category legend', 12)
        for j, label in enumerate(['Grocery', 'Recurring Bill Payments', 'Drug Store', 'Eating Places', 'Entertainment', 'Foreign Currency Spend', 'Gas', 'Public Transportation & Parking']):
            self.word(42, 210 + j * 18, label, 8)
        self.word(42, 400, 'Questions or Concerns?', 12)
        self.word(42, 425, 'Contact fictional support', 8)

        def table(first: bool) -> float:
            self.new_page()
            y = 82.755 if first else 33.355
            if first:
                self.word(36, 41.3, "How you used your Credit Card", 10)
                self.summary("previous_balance", "Previous Balance", t["previous"], 42, 61.66, 292, 321)
            for x, label in [(42, "Transaction"), (95, "Posted"), (150, "Description"), (400, "Category"), (470, "Amount"), (540, "Reward")]:
                self.word(x, y, label, 6)
            for x in (42, 95):
                self.word(x, y + 7.2, "Date", 6)
            self.word(540, y + 7.2, "Amount", 6)
            self.rule(42, y + 14, 537)
            return y + 18.065

        y = table(True)
        for row in t["rows"]:
            descriptions = self.descriptions(row)
            step = 6 + 10 * len(descriptions)
            if y + step > 970:
                y = table(False)
                # Keep a wrapped first transaction below the continuation
                # header band, matching the measured real-like layout.
                if len(descriptions) == 2:
                    y += 5.4
            self.word(42, y, ds(row["trans_date"], "card"), 7)
            self.word(95, y, ds(row["post_date"], "card"), 7)
            for j, desc in enumerate(descriptions):
                self.word(150, y + j * 10, desc, self.description_size(row), max_width=240)
            self.word(410, y, row.get("reward_category", "–"), 7)
            self.word(455, y, fmt(signed(row, False), True), 7, right=510)
            self.word(540, y, row.get("reward", "$0.00"), 7, right=579)
            self.expected_row(row, None, descriptions)
            y += step

    def chequing(self) -> None:
        t = self.truth
        self.new_page()
        self.word(462.8, 44.759, "FICTIVA", 22, True)
        self.word(465, 71.159, "FICTIONAL", 16)
        self.word(440.2, 123.559, "example.invalid", 12)
        self.word(388.4, 170.0, ds(t["period_start"]) + " to " + ds(t["period_end"]), 9)
        self.word(43.2, 205.6, "AVERY FICTIVA", 10)
        self.word(43.2, 217.6, "999 FICTIONAL LANE", 10)
        self.word(43.2, 229.6, "EXAMPLE CITY QC A0A 0A0", 10)
        self.word(48, 275.9, "Your Orange Key is FICTIONAL", 12)
        self.word(43.2, 303, "Accounts at a Glance", 22, True)
        self.word(43.2, 321.3, "Account Registration: AVERY FICTIVA", 10)
        self.word(43.2, 345, "Canadian dollars", 9)
        account_headers = {}
        for x, label in [(43.2, "Account Type"), (268.9, "Account Number"), (474.9, "Account Balance($)")]:
            account_headers[label] = self.word(x, 364.1, label, 10)
        for i, account in enumerate(t["accounts"]):
            y = 376.1 + i * 12
            account_label = self.word(43.2, y, "Fictiva Chequing Account", 9)
            account_number = self.word(268.9, y, account["account_number"], 9)
            account_value = self.word(515, y, fmt(account["closing"]), 9, right=568.2)
            self.summaries({"field": "account_balance", "label": "Fictiva Chequing Account " + account["account_number"], "value": account["closing"], "raw": fmt(account["closing"]), "section": None, "label_word_refs": [account_label, account_number, account_headers['Account Balance($)']], "value_word_refs": [account_value]})
        self.expected["statement"] = {"account_number": t["accounts"][0]["account_number"], "product": "Fictiva Chequing Account",
            "period_start": t["period_start"], "period_end": t["period_end"], "statement_date": t["period_end"], "currency": "CAD"}

        def header(y: float) -> float:
            for x, label in [(43.2, "Transaction"), (96, "Date"), (202.7, "Transaction"),
                             (255.494, "Description"), (438.5, "Amount($)"), (522.7, "Balance($)")]:
                self.word(x, y, label, 9)
            self.rule(43.2, y + 10, 525)
            return y + 13.099

        def balance_row(y: float, account: dict[str, Any], opening: bool, section: str) -> float:
            value = account["opening"] if opening else account["closing"]
            label = "Opening Balance" if opening else "Closing Balance"
            date_ref = self.word(43.2, y, ds(t["period_start"] if opening else t["period_end"], "chq"), 9)
            label_ref = self.word(202.7, y, label, 9)
            self.word(440, y, "0.00", 9, right=483.4)
            value_ref = self.word(515, y, fmt(value), 9, right=568.2)
            self.summaries({"field": "opening_balance" if opening else "closing_balance", "value": value,
                "raw": fmt(value), "section": section, "label": ds(t["period_start"] if opening else t["period_end"], "chq") + " " + label + " 0.00", "label_word_refs": [date_ref, label_ref], "value_word_refs": [value_ref]})
            return y + 14.1

        y = 420.013
        for index, account in enumerate(t["accounts"]):
            if y + 120 > 730:
                self.new_page()
                y = 54.562
            self.word(43.2, y, "The Details - Fictiva Chequing Account -", 12, True)
            self.word(293.9, y, account["account_number"], 12, True)
            section = f"section-{index}"
            heading = "The Details - Fictiva Chequing Account - " + account["account_number"]
            self.expected["account_sections"].append({"id": section, "heading": heading, "product": "Fictiva Chequing Account", "account_number": account["account_number"], "page": len(self.pages)})
            rate_label_ref = self.word(43.2, y + 25.812, "Current Interest Rate", 9)
            earned_label_ref = self.word(200.7, y + 25.812, "Interest Earned Year To Date", 9)
            rate_value_ref = self.word(43.2, y + 36.612, "0.10%", 9)
            earned = f"{sum((monetary(r['amount']) for r in account['rows'] if r['kind'] == 'interest'), Decimal(0)):.2f}"
            earned_value_ref = self.word(200.7, y + 36.612, fmt(earned, True), 9)
            for field, raw, value in [("interest_rate", "0.10%", "0.10"), ("interest_earned_year_to_date", fmt(earned, True), earned)]:
                self.summaries({"field": field, "label": fmt(earned, True) if field == "interest_rate" else "0.10%", "raw": raw, "value": value, "section": section,
                    'label_word_refs': [rate_label_ref if field == 'interest_rate' else earned_label_ref],
                    'value_word_refs': [rate_value_ref if field == 'interest_rate' else earned_value_ref]})
            y = header(y + 63.410)
            y = balance_row(y, account, True, section)
            for row in account["rows"]:
                descriptions = self.descriptions(row)
                step = 14.1 if len(descriptions) == 1 else 24.9
                if y + step > 730:
                    self.new_page()
                    y = header(54.562)
                    if len(descriptions) == 2:
                        y += 5.4
                self.word(43.2, y, ds(row["trans_date"], "chq"), 9)
                for j, desc in enumerate(descriptions):
                    self.word(202.7, y + (j * 10.8 - 5.4 if len(descriptions) == 2 else 0), desc, 9, max_width=221)
                self.word(440, y, fmt(row["amount"]), 9, right=483.4)
                self.word(515, y, fmt(row["balance"]), 9, right=568.2)
                self.expected_row(row, section, descriptions)
                y += step
            if y + 15 > 730:
                self.new_page()
                y = header(54.562)
            y = balance_row(y, account, False, section) + 7.187

    def build(self) -> None:
        {"amex_cc": self.amex, "tangerine_cc": self.tangerine_card, "tangerine_chq": self.chequing}[self.family]()
        for i, page in enumerate(self.pages):
            self.page = page
            x, y = (18, 738) if self.family == "amex_cc" else (540.475, 987.521) if self.family == "tangerine_cc" else (283.162, 749.362)
            self.word(x, y, f"Page {i + 1} of {len(self.pages)}", 7 if self.family == "tangerine_cc" else 9)
        self.expected["statement"].update(period_start_raw=ds(self.truth["period_start"], "amex" if self.family == "tangerine_cc" else "long"), period_end_raw=ds(self.truth["period_end"]))
        self.expected["statement"]["page_count"] = len(self.pages)
        self.expected["statement"].update(institution="FICTIVA",
            currency_status="explicit_text", metadata_source="manifest", unresolved_fields=[],
            currency_raw="All amounts in Canadian dollars" if self.family == "tangerine_cc" else "Canadian dollars")


def render(family: str, truth: dict[str, Any], out_pdf: Path, *, url_fetcher: Any = None,
           metadata_only: bool = False) -> dict[str, Any]:
    """Render fictional truth and an independent truth sidecar; no real inputs."""
    if truth.get('schema') == 'statement-truth-3':
        from world_truth import render_truth
        truth = render_truth(truth, family)
    validate_truth(family, truth)
    api = runpy.run_path(str(HERE / "render.py"))
    plan = Layout(family, deepcopy(truth))
    plan.build()
    env = api["_env"]()
    width, height, font, _, _ = FAMILIES[family]
    html = env.get_template(f"reallike/{family}.html.j2").render(
        pages=plan.pages, width=width, height=height, family=font)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    from weasyprint import HTML, __version__ as weasyprint_version
    logging.getLogger("weasyprint").setLevel(logging.CRITICAL)
    document = HTML(string=html, base_url=(HERE / "templates").as_uri() + "/", url_fetcher=url_fetcher or api["fetcher"]).render()
    if len(document.pages) > 32:
        raise ValueError('pilot page bound')
    if not metadata_only:
        document.write_pdf(out_pdf)
    from pilot_render import summary_provenance
    record = {"schema": "reallike-truth-receipt-1", "truth": truth, "expected_extraction": plan.expected,
              'summary_provenance': summary_provenance(out_pdf, document, expected=plan.expected),
              "render": {"version": VERSION, "family": family, "page_size_pt": [width, height],
                         "weasyprint_version": weasyprint_version,
                         "truth_sha256": hashlib.sha256(json.dumps(truth, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                         "font_substitutions": FONT_SUBSTITUTIONS,
                         "source_sha256": {p.name: digest(p) for p in [Path(__file__), HERE / "render.py", *sorted((HERE / "templates" / "reallike").glob("*.j2"))]},
                         "font_sha256": {p: digest(api["FONT_DIR"] / p) for p in FONT_SUBSTITUTIONS.values()},
                         "pdf_sha256": digest(out_pdf)}}
    if not metadata_only:
        dump(out_pdf.with_suffix(".truth.json"), record)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=FAMILIES)
    parser.add_argument("truth", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.truth.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("truth byte bound")
    render(args.family, json.loads(args.truth.read_text(encoding="utf-8")), args.output)
    print("pass\trendered\t1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
