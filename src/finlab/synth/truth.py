"""Fictional statement truth, generated in code before any layout exists.

Money is integer minor units while generating and Decimal strings in the model.
`verify_truth` recomputes everything from the serialized strings so it does not
trust the generator. Nothing here reads private records, templates, or evidence.
"""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field

from finlab.contracts import ContractModel
from finlab.errors import FinlabError
from finlab.synth.spec import Language, Product

TRUTH_VERSION = "synth-truth-1"
MINOR_UNITS: dict[str, int] = {"CAD": 2, "USD": 2, "EUR": 2, "JPY": 0}
SCENARIO_TRUTH_VERSION = "synth-truth-2"
MAX_ROWS = 400
_AMOUNT = r"^[0-9]{1,15}(\.[0-9]{1,6})?$"
_SIGNED = r"^-?[0-9]{1,15}(\.[0-9]{1,6})?$"
_ISO = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"

_INSTITUTIONS = {
    "fam-a": "Harbourlight Demo Bank",
    "fam-b": "Birchwood Sample Savings",
    "fam-c": "Cedar Fictional Credit Union",
}
_FALLBACK_INSTITUTIONS = (
    "Alder Placeholder Bank", "Juniper Example Trust", "Quarry Fictional Savings",
)

# (description, long?) pools; entirely fictional merchants and counterparties.
_DESC: dict[str, dict[str, tuple[str, ...]]] = {
    "en": {
        "debit": (
            "Maple Street Grocer", "Lakeside Cafe", "Northgate Pharmacy", "Transit pass reload",
            "Corner Hardware", "Pine Valley Fuel", "Streaming service monthly",
            "Online purchase - Lakeside Outfitters seasonal clearance order reference 55812",
            "Interac e-Transfer sent to fictional contact",
        ),
        "credit": (
            "Payroll deposit - Example Employer", "Transfer received", "Refund - Corner Hardware",
            "Government benefit sample payment",
        ),
        "fee": ("Monthly account fee", "Service charge", "Interest charged on purchases"),
    },
    "fr": {
        "debit": (
            "Épicerie du Marché", "Café Lumière", "Pharmacie Beauséjour", "Recharge titre de transport",
            "Quincaillerie du Coin", "Station Pin-Vert carburant", "Abonnement vidéo mensuel",
            "Achat en ligne - Outilleur du Lac liquidation saisonnière commande référence 55812",
            "Virement Interac envoyé à un contact fictif",
        ),
        "credit": (
            "Dépôt de paie - Employeur Exemple", "Virement reçu", "Remboursement - Quincaillerie du Coin",
            "Paiement d'allocation fictif",
        ),
        "fee": ("Frais mensuels du compte", "Frais de service", "Intérêts sur achats"),
    },
}


class TruthRow(ContractModel):
    row_id: str
    transaction_date: str = Field(pattern=_ISO)
    posting_date: str = Field(pattern=_ISO)
    description: str
    debit: str | None = Field(default=None, pattern=_AMOUNT)
    credit: str | None = Field(default=None, pattern=_AMOUNT)
    balance: str = Field(pattern=_SIGNED)
    kind: Literal["debit", "credit", "fee"]


class SyntheticTruth(ContractModel):
    """Generator-only record; never part of model input or visible documents."""
    # v1: pilot (four-currency table, <=3 decimals). v2: scenario truth whose currency
    # scale came from a currency snapshot; verify_truth then checks self-consistency only.
    truth_version: Literal["synth-truth-1", "synth-truth-2"] = TRUTH_VERSION
    family_id: str
    parent_id: str
    seed: int = Field(ge=0)
    product: Product
    language: Language
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    minor_units: int = Field(ge=0, le=6)
    institution: str
    account_title: str
    account_number: str = Field(pattern=r"^[0-9]{8}$")
    period_start: str = Field(pattern=_ISO)
    period_end: str = Field(pattern=_ISO)
    opening_balance: str = Field(pattern=_SIGNED)
    closing_balance: str = Field(pattern=_SIGNED)
    rows: list[TruthRow] = Field(min_length=1, max_length=MAX_ROWS)
    difficulty: list[str] = Field(default_factory=list)


def institution_for(family_id: str) -> str:
    """Fictional institution name; stable per family."""
    return _INSTITUTIONS.get(family_id) or _FALLBACK_INSTITUTIONS[
        int(hashlib.sha256(family_id.encode()).hexdigest()[:8], 16) % len(_FALLBACK_INSTITUTIONS)]


def derive_seed(namespace: str, case_id: str) -> int:
    digest = hashlib.sha256(f"{namespace}\x1f{case_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _dec(minor: int, places: int) -> str:
    return f"{Decimal(minor).scaleb(-places):f}"


def _title(product: str, language: str, currency: str, rng: random.Random) -> str:
    if product == "credit_card":
        return "Credit card" if language == "en" else "Carte de crédit"
    savings = rng.random() < 0.34
    if language == "fr":
        return "Épargne" if savings else "Compte chèques"
    if savings:
        return "Savings"
    return "Checking" if currency == "USD" else "Chequing"


def generate_truth(*, family_id: str, parent_id: str, product: Product, language: Language,
                   currency: str, seed: int) -> SyntheticTruth:
    """Seeded local generation; the same arguments always give the same JSON."""
    if currency not in MINOR_UNITS:
        raise FinlabError("invalid_synth_truth", "Unsupported pilot currency.", exit_code=2)
    places = MINOR_UNITS[currency]
    rng = random.Random(seed)
    is_card = product == "credit_card"
    pool = _DESC[language]

    start = date(2025, 1, 1) + timedelta(days=rng.randint(0, 560))
    start = start.replace(day=rng.randint(1, 28))
    length = rng.randint(28, 31)
    end = start + timedelta(days=length - 1)
    count = rng.randint(16, 34)
    offsets = sorted(rng.randint(0, length - 1) for _ in range(count))

    opening = rng.randint(50_000, 400_000) if is_card else rng.randint(120_000, 900_000)
    balance = opening
    rows: list[TruthRow] = []
    repeated = False
    for index, offset in enumerate(offsets, start=1):
        day = start + timedelta(days=offset)
        post = min(day + timedelta(days=rng.randint(0, 2)), end)
        previous = rows[-1] if rows else None
        # A legitimate repeated row: same day, description, amount as the previous one.
        if previous and rng.random() < 0.1 and previous.transaction_date == day.isoformat():
            kind, text = previous.kind, previous.description
            amount = int(Decimal(previous.debit or previous.credit or "0").scaleb(places))
            repeated = True
        else:
            roll = rng.random()
            kind = "fee" if roll < 0.08 else ("credit" if roll < 0.35 else "debit")
            text = rng.choice(pool[kind])
            amount = rng.randint(350, 38_000) if kind != "fee" else rng.randint(150, 2_500)
            if kind == "credit":
                amount = rng.randint(2_500, 160_000)
        # Deposits cannot go negative and card payments cannot exceed the balance owed.
        reduces = (kind == "credit") if is_card else (kind != "credit")
        if reduces and amount > balance:
            if balance >= 100:
                amount = balance // 2
            else:  # nothing meaningful to reduce: switch to a balance-raising row
                kind = "debit" if is_card else "credit"
                text = rng.choice(pool[kind])
                amount = rng.randint(2_500, 38_000)
        # Card: charges/fees raise the balance owed; deposit: credits raise the balance.
        raises = (kind != "credit") if is_card else (kind == "credit")
        balance = balance + amount if raises else balance - amount
        is_debit = kind != "credit"
        rows.append(TruthRow(
            row_id=f"r{index:03d}", transaction_date=day.isoformat(), posting_date=post.isoformat(),
            description=text, debit=_dec(amount, places) if is_debit else None,
            credit=None if is_debit else _dec(amount, places), balance=_dec(balance, places),
            kind=kind,
        ))

    difficulty: list[str] = []
    if repeated:
        difficulty.append("repeated_row")
    if any(len(r.description) > 40 for r in rows):
        difficulty.append("wrapped_description")
    if len(rows) > 26:
        difficulty.append("multi_page_expected")
    if start.year != end.year:
        difficulty.append("period_year_rollover")
    if places == 0:
        difficulty.append("zero_minor_unit_currency")
    if language == "fr":
        difficulty.append("fr_number_grouping")

    names = institution_for(family_id)
    truth = SyntheticTruth(
        family_id=family_id, parent_id=parent_id, seed=seed, product=product, language=language,
        currency=currency, minor_units=places, institution=names,
        account_title=_title(product, language, currency, rng),
        account_number=str(rng.randint(10_000_000, 99_999_999)),
        period_start=start.isoformat(), period_end=end.isoformat(),
        opening_balance=_dec(opening, places), closing_balance=_dec(balance, places),
        rows=rows, difficulty=difficulty,
    )
    verify_truth(truth)
    return truth


def _fail(reason: str) -> FinlabError:
    return FinlabError("invalid_synth_truth", f"Synthetic truth check failed: {reason}.", exit_code=4)


def verify_truth(truth: SyntheticTruth) -> None:
    """Independent recomputation from the serialized strings only."""
    places = truth.minor_units
    if truth.truth_version == TRUTH_VERSION and MINOR_UNITS.get(truth.currency) != places:
        raise _fail("currency scale")
    try:
        start, end = date.fromisoformat(truth.period_start), date.fromisoformat(truth.period_end)

        def amount(text: str) -> Decimal:
            value = Decimal(text)
            if -value.as_tuple().exponent != places:  # type: ignore[operator]
                raise _fail("minor-unit scale")
            return value

        balance = amount(truth.opening_balance)
        last = start
        for row in truth.rows:
            day, post = date.fromisoformat(row.transaction_date), date.fromisoformat(row.posting_date)
            if not (start <= day <= end and day <= post <= end and day >= last):
                raise _fail("date order")
            last = day
            if (row.debit is None) == (row.credit is None):
                raise _fail("exactly one amount per row")
            value = amount(row.debit or row.credit or "0")
            if value <= 0:
                raise _fail("non-positive amount")
            debit = row.debit is not None
            if (debit != (row.kind != "credit")):
                raise _fail("row kind")
            # Card: debit raises the liability. Deposit: debit lowers the balance.
            balance += value if debit == (truth.product == "credit_card") else -value
            if balance < 0 or amount(row.balance) != balance:
                raise _fail("running balance")
        if amount(truth.closing_balance) != balance:
            raise _fail("closing balance")
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise _fail("malformed value") from exc
