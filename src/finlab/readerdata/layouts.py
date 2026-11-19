"""Train-only layout registry and internal text presentation for M4."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import batched, groupby
from typing import Literal, TypedDict

Language = Literal["en", "fr"]
Currency = Literal["CAD", "USD"]
Product = Literal["chequing", "credit_card"]
TRAIN_NAMESPACE = "m4-reader-train-v1"
SMOKE_NAMESPACE = "m4-reader-phase-a-smoke-v1"
MAX_ROWS = 400
MAX_PAGES = 12
CENT = Decimal("0.01")
MAX_MONEY = Decimal("99999999.99")


@dataclass(frozen=True)
class Layout:
    name: str
    role: Literal["seen_shared", "train_only"]
    columns: tuple[str, ...]
    rows_per_page: int
    font: Literal["liberation", "serif", "sans"]
    date_style: Literal["iso", "short", "locale"] = "locale"
    money_style: Literal["sign", "trailing", "cr"] = "sign"


class SharedDesign(TypedDict):
    shape: str
    positions: list[int]
    font: Literal["M3Sans", "M3Serif"]


# Design-only projection of M3's public FAMILIES mapping. Keep the M3
# truth generator, wording pools, and presets outside the M4 render path.
SHARED_DESIGNS: dict[str, SharedDesign] = {
    "f01": {"shape": "signed ledger", "positions": [0, 1, 2], "font": "M3Sans"},
    "f02": {"shape": "banded debit and credit", "positions": [0, 1, 3, 4], "font": "M3Serif"},
    "f03": {"shape": "compact amount-first", "positions": [2, 1, 0], "font": "M3Sans"},
    "f04": {"shape": "dual-date detail table", "positions": [0, 5, 1, 2], "font": "M3Serif"},
}
_SHARED_COLUMNS = ("date", "details", "signed", "debit", "credit", "posting")


def _shared(family: str, name: str, capacity: int, *, short_dates: bool = False) -> Layout:
    design = SHARED_DESIGNS[family]
    return Layout(name, "seen_shared", tuple(_SHARED_COLUMNS[i] for i in design["positions"]),
                  capacity, "serif" if design["font"] == "M3Serif" else "liberation",
                  "short" if short_dates else "locale")


TRAIN_LAYOUTS = {
    "f01": _shared("f01", "ledger", 28),
    "f02": _shared("f02", "banded", 26),
    "f03": _shared("f03", "compact", 32, short_dates=True),
    "f04": _shared("f04", "dual-date", 27),
    "f09": Layout("day-blocks", "train_only", (), 16, "serif"),
    "f10": Layout("parallel-registers", "train_only", ("date", "details", "signed"), 32, "sans"),
    "f11": Layout("transaction-slips", "train_only", (), 8, "liberation", "iso", "cr"),
    "f12": Layout("transposed-register", "train_only", (), 12, "sans", "short"),
    "f13": Layout("account-sheets", "train_only", ("signed", "date", "details", "balance"),
                  24, "serif", "iso"),
    "f14": Layout("balance-appendix", "train_only", ("date", "details", "signed"), 25, "liberation"),
    "f15": Layout("calendar-register", "train_only", (), 14, "serif", "short"),
    "f16": Layout("consolidated-timeline", "train_only", ("date", "account", "details", "signed"),
                  25, "sans", "iso", "trailing"),
}


@dataclass(frozen=True)
class FxOriginal:
    currency: Currency
    magnitude: Decimal


@dataclass(frozen=True)
class Transaction:
    transaction_date: date
    posting_date: date | None
    description: str
    effect: Decimal
    original: FxOriginal | None = None


@dataclass(frozen=True)
class Account:
    masked_number: str
    product: Product
    currency: Currency
    opening: Decimal
    transactions: tuple[Transaction, ...]


@dataclass(frozen=True)
class Statement:
    language: Language
    start: date
    end: date
    accounts: tuple[Account, ...]


@dataclass(frozen=True)
class PrintedRow:
    when: date
    cells: dict[str, str]


@dataclass(frozen=True)
class PrintedAccount:
    title: str
    code: str
    currency: str
    opening: str
    closing: str
    rows: tuple[PrintedRow, ...]


@dataclass(frozen=True)
class Page:
    mode: str
    account: PrintedAccount | None = None
    rows: tuple[PrintedRow, ...] = ()
    continued: bool = False
    finishes_account: bool = False


def seed_key(family_id: str, index: int, *, smoke: bool = False) -> str:
    """Give callers an M4-only seed key, with smoke isolated from future train."""
    if family_id not in TRAIN_LAYOUTS or type(index) is not int or index < 0:
        raise ValueError("invalid M4 family or seed ordinal")
    namespace = SMOKE_NAMESPACE if smoke else TRAIN_NAMESPACE
    return f"{namespace}:{family_id}:{index}"


def _money(value: Decimal, language: Language, layout: Layout, *, card: bool = False) -> str:
    positive = f"{abs(value):,.2f}"
    if language == "fr":
        group = "\u00a0" if layout.name == "compact" else "\u202f"
        positive = positive.replace(",", group).replace(".", ",")
    if value >= 0:
        return positive
    if layout.money_style == "trailing":
        return positive + "-"
    if layout.money_style == "cr" and card:
        return positive + " CR"
    return "-" + positive


def _date(value: date, language: Language, layout: Layout) -> str:
    if layout.date_style == "iso":
        return value.isoformat()
    first, second = (value.day, value.month) if language == "fr" else (value.month, value.day)
    short = f"{first:02}/{second:02}"
    return short if layout.date_style == "short" else f"{short}/{value.year}"


def _check_money(value: Decimal) -> None:
    if (not isinstance(value, Decimal) or not value.is_finite()
            or abs(value) > MAX_MONEY or value.as_tuple().exponent < -2):
        raise ValueError("money must be an in-range Decimal with at most two places")


def _print_account(statement: Statement, account: Account, layout: Layout) -> PrintedAccount:
    if account.currency not in ("CAD", "USD") or account.product not in ("credit_card", "chequing"):
        raise ValueError("unsupported currency or product")
    if (not account.masked_number.startswith("•••• ") or len(account.masked_number) != 9
            or not account.masked_number[-4:].isascii() or not account.masked_number[-4:].isdigit()):
        raise ValueError("expected a four-digit masked account")
    _check_money(account.opening)
    balance = account.opening
    card = account.product == "credit_card"
    rows = []
    previous = statement.start
    for index, tx in enumerate(account.transactions):
        when = tx.posting_date or tx.transaction_date
        if not previous <= when <= statement.end or tx.transaction_date > when:
            raise ValueError("rows must be in posting order within the statement period")
        if (not 1 <= len(tx.description) <= 96 or not tx.description.strip()
                or not tx.description.isprintable()):
            raise ValueError("description must be printable and at most 96 characters")
        _check_money(tx.effect)
        if not tx.effect:
            raise ValueError("transaction effect must be nonzero")
        balance += tx.effect
        _check_money(balance)
        previous = when

        language = statement.language
        debit = (tx.effect > 0) == card
        magnitude = _money(abs(tx.effect), language, layout)
        original = ""
        if tx.original is not None:
            _check_money(tx.original.magnitude)
            if (tx.original.currency not in ("CAD", "USD") or tx.original.currency == account.currency
                    or tx.original.magnitude <= 0):
                raise ValueError("invalid original FX amount or currency")
            original = f"{_money(tx.original.magnitude, language, layout)} {tx.original.currency}"
        # CR means a debt-reducing card entry. Deposit withdrawals retain a minus.
        signed = _money(tx.effect, language, layout, card=card)
        if layout.role == "seen_shared" and tx.effect < 0 and index % 2 == 0:
            signed = magnitude + (" CR" if card else "-")
        blank = "—" if layout.name == "banded" else ""
        rows.append(PrintedRow(when, {
            "date": _date(tx.transaction_date, language, layout),
            "posting": _date(tx.posting_date, language, layout) if tx.posting_date else "",
            "effective": _date(when, language, layout),
            "details": tx.description,
            "original": original,
            "account": f"{account.masked_number} · {account.currency}",
            "debit": magnitude if debit else blank,
            "credit": blank if debit else magnitude,
            "signed": signed,
            "balance": _money(balance, language, layout),
        }))
    titles = {"credit_card": ("Credit card", "Carte de crédit"),
              "chequing": ("Chequing", "Compte chèques")}
    return PrintedAccount(
        titles[account.product][statement.language == "fr"], account.masked_number, account.currency,
        _money(account.opening, statement.language, layout, card=card),
        _money(balance, statement.language, layout, card=card), tuple(rows),
    )


def printed_pages(statement: Statement, layout: Layout) -> tuple[tuple[PrintedAccount, ...], tuple[Page, ...]]:
    """Validate bounded truth, derive balances and assemble the planned physical sections."""
    if (statement.language not in ("en", "fr") or not 1 <= len(statement.accounts) <= 4
            or not 0 <= (statement.end - statement.start).days <= 62):
        raise ValueError("invalid language, account count or statement period")
    if (len({a.masked_number for a in statement.accounts}) != len(statement.accounts)
            or sum(len(a.transactions) for a in statement.accounts) > MAX_ROWS):
        raise ValueError("duplicate masked account or statement row cap exceeded")
    accounts = tuple(_print_account(statement, account, layout) for account in statement.accounts)
    if layout.name == "consolidated-timeline":
        ordered = sorted((row for account in accounts for row in account.rows), key=lambda r: r.when)
        pages = [Page("timeline", rows=chunk, continued=index != 0)
                 for index, chunk in enumerate(batched(ordered, layout.rows_per_page))]
        if not pages:
            pages = [Page("timeline")]
    else:
        pages = []
        for account in accounts:
            ordered = account.rows[::-1] if layout.name == "account-sheets" else account.rows
            chunks = list(batched(ordered, layout.rows_per_page)) or [()]
            pages.extend(Page(layout.name, account, chunk, index != 0, index == len(chunks) - 1)
                         for index, chunk in enumerate(chunks))
            if layout.name == "balance-appendix" and account.rows:
                daily = tuple(tuple(rows)[-1] for _, rows in groupby(account.rows, key=lambda r: r.when))
                pages.extend(Page("appendix", account, chunk, index != 0)
                             for index, chunk in enumerate(batched(daily, 32)))
    if len(pages) > MAX_PAGES:
        raise ValueError("layout capacity exceeded the planned page cap")
    return accounts, tuple(pages)


def day_groups(rows: tuple[PrintedRow, ...]) -> tuple[tuple[date, tuple[PrintedRow, ...]], ...]:
    return tuple((day, tuple(group)) for day, group in groupby(rows, key=lambda row: row.when))


def calendar_weeks(rows: tuple[PrintedRow, ...]) -> tuple[tuple[tuple[PrintedRow, ...], ...], ...]:
    by_day: dict[date, list[PrintedRow]] = defaultdict(list)
    for row in rows:
        by_day[row.when].append(row)
    weeks: dict[int, list[tuple[PrintedRow, ...]]] = {}
    for day, group in by_day.items():
        monday = day.toordinal() - day.weekday()
        weeks.setdefault(monday, [()] * 7)[day.weekday()] = tuple(group)
    return tuple(tuple(week) for week in weeks.values())
