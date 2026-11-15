"""Conservative, local categorization levers; no data access or external services.

R1 trusts a nonempty matcher pair_id as ownership evidence; payment wording on
this leg upgrades it to card settlement. A bad matcher can still mislabel a pair;
the other leg's description is unavailable here.
R2 requires a card credit and explicit payment acknowledgement, not PAYMENT alone.
R3 uses bank fee/interest phrases; earned interest requires a chequing credit.
R4 uses withdrawal/advance phrases or leading ABM; merchant names can imitate them.
R5 requires a chequing credit and leading payroll/direct-deposit wording; generic
direct deposits can include non-income receipts, so this remains a bank convention.
R6 requires a leading government identifier and a known direction: debits are tax
payments, credits are income (benefits/refunds). This product choice includes tax
refunds as income, not reversal of tax expense. Identifiers alone cannot prove
purpose; government vendor refunds and ambiguous RQ/EI/CPP remain residual risks.
R7 recognizes e-transfers but abstains unless explicit own-account wording exists;
a sign never establishes their purpose. INTERAC PURCHASE is not an e-transfer.
R8 trusts explicit transfer wording as bank ownership evidence. Banks sometimes
use the same wording for third-party transfers; bare TRANSFER is insufficient.

Rules inspect folded RAW descriptions, never merchant-normalized keys. All bank
phrases must begin the description (optional government suffixes are allowed).
Malformed/unknown direction conventions abstain on direction-dependent rules.

Normalization is intentionally lossy, not an identity guarantee: requested case,
accent, processor, Amazon and terminal folding can collide. Only listed cities
with a region suffix are removed; unknown cities remain. Brand words and short
numbers survive. Numeric merchant brands and reference-like merchant names are
inherent risks of suffix removal; do not treat a normalized key as verified gold.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

NORMALIZER_VERSION = "merchant-conservative-v1"
RULES_VERSION = "bank-precision-v1"
RULE_IDS: tuple[str, ...] = tuple(f"R{i}" for i in range(1, 9))


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.upper())
                   if not unicodedata.combining(c))


_SPACE = _rx(r"\s+")
_PUNCT = _rx(r"[^\w\s]|_")
_SCHEME = _rx(r"\bHTTPS?://")
_PROCESSOR = _rx(r"^(?:(?:SQ|SQU|TST|PAYPAL|PP|SP|IZ|CLV|ZTL|DD)\s*[*+\-]\s*|WWW\.)")
_UBER = _rx(r"^UBER\s*\*\s*")
_APPLE = _rx(r"^APPLE\.COM/BILL(?=$|\s)")
_AMAZON = _rx(r"^(?:AMZN\s+MKTP(?:\s+(?:CA|US))?|AMAZON\.(?:CA|COM)|AMZN\.COM/BILL)(?=$|\s|[*])")
_PHONE = _rx(r"(?:\s+|^)(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]\d{3}[ .-]\d{4}\s*$")
_STORE = _rx(r"(?<!\w)(?:#\s*\d+|(?:STORE|TERMINAL|TERM)\s*#?\s*\d+)(?!\w)")
_DIGITS = _rx(r"\s+\d{5,}$")  # 3-4 digit tails can be brand (CAFE 360); store numbers handled by _STORE
_REFERENCE = _rx(r"\s+(?:(?:REF|REFERENCE|AUTH|AUTORISATION)\s+)?(?=[A-Z0-9]{10,}$)(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]+$")
_REGIONS = ("QC ON BC AB MB SK NS NB NL PE YT NT NU AL AK AZ AR CA CO CT DE FL GA "
            "HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC "
            "ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
# Explicit spellings prevent guessing how many trailing words belong to a city.
_CITIES = ("MONTREAL", "QUEBEC", "QUEBEC CITY", "LAVAL", "LONGUEUIL", "SHERBROOKE",
           "GATINEAU", "LEVIS", "TROIS RIVIERES", "TORONTO", "OTTAWA", "VANCOUVER",
           "CALGARY", "EDMONTON", "WINNIPEG", "HALIFAX", "NEW YORK", "BOSTON",
           "SEATTLE", "LOS ANGELES", "SAN FRANCISCO")
_LOCATION = _rx(r"\s+(?:" + "|".join(sorted(_CITIES, key=len, reverse=True))
                + r")\s+(?:" + "|".join(_REGIONS) + r")(?:\s+(?:CA|CAN|US|USA))?$")
_COUNTRY = _rx(r"\s+USA$")  # CA/US/CAN alone are ambiguous brand words (RECYCLE CAN); CAN only via _LOCATION.


def normalize(desc: str) -> str:
    """Return a deterministic merchant key; never infer a category here."""
    text = _SPACE.sub(" ", _fold(desc)).strip()
    text = _SCHEME.sub("", text)
    while True:
        stripped = _PROCESSOR.sub("", text).strip()
        if stripped == text:
            break
        text = stripped
    text = _UBER.sub("UBER ", text)
    text = _APPLE.sub("APPLE COM BILL", text)
    text = _AMAZON.sub("AMAZON ", text)
    text = _PHONE.sub("", text)
    text = _STORE.sub(" ", text)
    text = _SPACE.sub(" ", _PUNCT.sub(" ", text)).strip()
    # Suffixes may be stacked: terminal after city, reference after terminal, etc.
    while True:
        prior = text
        for pattern in (_REFERENCE, _DIGITS, _LOCATION, _COUNTRY):
            text = pattern.sub("", text).strip()
        if text == prior:
            return text


def _statement(desc: str) -> str:
    return _SPACE.sub(" ", _PUNCT.sub(" ", _fold(desc))).strip()


def _start(choices: str) -> re.Pattern[str]:
    return _rx(r"^(?:" + choices + r")(?!\w)")


_PAYMENT = _start(r"PAYMENT THANK YOU|PAIEMENT MERCI|PAYMENT RECEIVED|"
                  r"CREDIT CARD PAYMENT|CARD PAYMENT|PAIEMENT CARTE(?: DE CREDIT)?|"
                  r"PAYMENT TO (?:CREDIT CARD|VISA|MASTERCARD|AMEX)")
_FEES = _start(r"INTEREST CHARGE|PURCHASE INTEREST|FRAIS D INTERETS?|"
               r"FRAIS DINTERETS?|ANNUAL FEE|FRAIS ANNUELS|SERVICE CHARGE|"
               r"NSF(?: FEE)?|OVERLIMIT FEE|FOREIGN TRANSACTION FEE")
_EARNED = _start(r"INTEREST EARNED|INTERETS? (?:CREDITE|CREDITES|GAGNES|CREDITEURS)")
_CASH = _start(r"ATM WITHDRAWAL|RETRAIT GAB|RETRAIT AU GAB|ABM (?:WITHDRAWAL|DEPOSIT|CASH)|"
               r"CASH ADVANCE|AVANCE DE FONDS")
_PAYROLL = _start(r"PAYROLL|PAY DEPOSIT|PAIE|SALAIRE")  # bare PAY and direct deposit excluded (PAYPAL, refunds, claims)
_GOV = _start(r"CRA (?:TAX|TAXES|PAYMENT|REFUND)|CANADA REVENUE(?: AGENCY)?|REVENU QUEBEC|GST HST CREDIT|"
              r"CANADA CHILD BENEFIT|SERVICE CANADA|EI CANADA|CPP CANADA|RQ IMPOT")  # bare short codes excluded
_ETRANSFER = _rx(r"(?<!\w)(?:INTERAC E TRANSFER|VIREMENT INTERAC|E TFR)(?!\w)")
_OWN_ETRANSFER = _rx(r"(?<!\w)(?:TO SAVINGS|FROM SAVINGS|"
                    r"TRANSFER (?:TO|FROM) (?:[A-Z0-9]+ ){0,4}(?:ACCT|ACCOUNT))(?!\w)")
_OWN = _start(r"VIREMENT ENTRE COMPTES")
_OWN_START = _start(r"TRANSFER TO|TRANSFER FROM|ONLINE TRANSFER")  # needs _OWN_ETRANSFER ownership tail
_CARDPAY = _rx(r"(?<!\w)(?:PAYMENT|PMT|PAIEMENT)(?!\w)")
_CARDWORD = _rx(r"(?<!\w)(?:VISA|MASTERCARD|MC|AMEX|CARD|CARTE)(?!\w)")
_DIRECTION = _rx(r"^(?:.*:)?(card-debit-positive-credit-negative|"
                 r"chequing-credit-positive-debit-negative(?:-description-rule)?):([+-])$")


def is_etransfer(desc: str) -> bool:
    """Recognize transfer channel only; INTERAC purchases do not qualify."""
    return _ETRANSFER.search(_statement(desc)) is not None


def _credit(row: dict[str, Any]) -> bool | None:
    direction = row.get("direction")
    if not isinstance(direction, str):
        return None
    match = _DIRECTION.fullmatch(direction)
    if match is None:
        return None
    convention, sign = match.groups()
    account = row.get("account_type")
    if account == "credit-card" and convention.startswith("card-"):
        return sign == "-"
    if account == "chequing" and convention.startswith("chequing-"):
        return sign == "+"
    return None


def apply_rules(row: dict[str, Any]) -> tuple[str | None, str | None]:
    """Apply R1..R8, with the R7 ambiguity guard preceding unpaired rules."""
    raw = row.get("raw_description", "")
    text = _statement(raw) if isinstance(raw, str) else ""
    payment = _PAYMENT.match(text) is not None
    if row.get("pair_id"):
        card_leg = row.get("account_type") == "credit-card" or (_CARDPAY.search(text) and _CARDWORD.search(text))
        return ("credit_card_payment" if payment or card_leg else "internal_transfer", "R1")
    if is_etransfer(raw if isinstance(raw, str) else ""):
        if _OWN_ETRANSFER.search(text):
            return "internal_transfer", "R7"
        return None, None
    credit = _credit(row)
    account = row.get("account_type")
    if account == "credit-card" and credit is True and payment:
        return "credit_card_payment", "R2"
    if _FEES.match(text):
        return "fees_interest", "R3"
    if account == "chequing" and credit is True and _EARNED.match(text):
        return "income", "R3"
    if _CASH.match(text):
        return "cash_atm", "R4"
    if account == "chequing" and credit is True and _PAYROLL.match(text):
        return "income", "R5"
    if account == "chequing" and credit is not None and _GOV.match(text):
        return ("income" if credit else "government_taxes"), "R6"
    if _OWN.match(text) or (_OWN_START.match(text) and _OWN_ETRANSFER.search(text)):
        return "internal_transfer", "R8"
    return None, None


def _demo() -> None:
    """Inert fictional strings only; asserts are deliberately local to this demo."""
    normal_cases = (
        ("SQ *Cafe Fictif #1234 Montreal QC CA", "CAFE FICTIF"),
        ("SQU* Boutique Imaginaire STORE 0456", "BOUTIQUE IMAGINAIRE"),
        ("TST- Bistro Invente 987", "BISTRO INVENTE 987"),
        ("PAYPAL *Atelier Fictif", "ATELIER FICTIF"),
        ("PP* SP+ WWW.ExampleFictif.test", "EXAMPLEFICTIF TEST"),
        ("IZ *CLV* ZTL* DD *Cafe Invente", "CAFE INVENTE"),
        ("UBER* EATS Fictif", "UBER EATS FICTIF"),
        ("https://www.Fictif.test", "FICTIF TEST"),
        ("APPLE.COM/BILL", "APPLE COM BILL"),
        ("AMZN MKTP CA #4567", "AMAZON"),
        ("AMAZON.CA", "AMAZON"),
        ("AMZN.COM/BILL", "AMAZON"),
        ("Cafe Fictif 514-555-0123", "CAFE FICTIF"),
        ("Atelier Fictif AUTH A1B2C3D4E5", "ATELIER FICTIF"),
        ("Studio 54", "STUDIO 54"),
        ("BEIGNE FICTIF", "BEIGNE FICTIF"),
        ("Fictif New York NY USA", "FICTIF"),
        ("Fictif Unknownville QC", "FICTIF UNKNOWNVILLE QC"),
    )
    for raw, expected in normal_cases:
        assert normalize(raw) == expected, (raw, normalize(raw), expected)
        assert normalize(expected) == expected, ("idempotence", expected)
    # Every string below is invented for this demonstration.
    rule_cases: tuple[tuple[str, str, bool, str | None, str | None], ...] = (
        ("PAYMENT THANK YOU FICTIF", "credit-card", True, "credit_card_payment", "R2"),
        ("PAIEMENT MERCI FICTIF", "credit-card", True, "credit_card_payment", "R2"),
        ("PAYMENT RECEIVED FICTIF", "credit-card", False, None, None),
        ("INTEREST CHARGE FICTIF", "credit-card", False, "fees_interest", "R3"),
        ("FRAIS D'INTERET FICTIF", "chequing", False, "fees_interest", "R3"),
        ("INTEREST EARNED FICTIF", "chequing", True, "income", "R3"),
        ("ATM WITHDRAWAL FICTIF", "chequing", False, "cash_atm", "R4"),
        ("RETRAIT GAB FICTIF", "chequing", False, "cash_atm", "R4"),
        ("PAYROLL FICTIF", "chequing", True, "income", "R5"),
        ("DEPOT DIRECT FICTIF", "chequing", False, None, None),
        ("CRA PAYMENT FICTIF", "chequing", False, "government_taxes", "R6"),
        ("RQ IMPOT FICTIF", "chequing", True, "income", "R6"),
        ("CRA FICTIF", "chequing", False, None, None),
        ("EI SUSHI FICTIF", "credit-card", False, None, None),
        ("CRA PAYMENT FICTIF", "credit-card", True, None, None),
        ("PAY PAL FICTIF", "chequing", True, None, None),
        ("ABM INDUSTRIES FICTIF", "credit-card", False, None, None),
        ("TRANSFER TO J FICTIF", "chequing", False, None, None),
        ("BEIGNE FICTIF", "chequing", True, None, None),
        ("BATMAN FICTIF", "chequing", False, None, None),
        ("INTERAC PURCHASE FICTIF STORE", "chequing", False, None, None),
        ("SEND E-TFR FICTIF", "chequing", False, None, None),
        ("INTERAC E-TRANSFER TO SAVINGS", "chequing", False, "internal_transfer", "R7"),
        ("VIREMENT INTERAC TRANSFER FROM FICTIF ACCT", "chequing", True, "internal_transfer", "R7"),
        ("TRANSFER TO FICTIF SAVINGS ACCOUNT", "chequing", False, "internal_transfer", "R8"),
        ("VIREMENT ENTRE COMPTES FICTIFS", "chequing", True, "internal_transfer", "R8"),
    )
    for raw, account, credit, category, rule in rule_cases:
        convention = ("card-debit-positive-credit-negative" if account == "credit-card"
                      else "chequing-credit-positive-debit-negative-description-rule")
        sign = ("-" if credit else "+") if account == "credit-card" else ("+" if credit else "-")
        row = dict(raw_description=raw, account_type=account,
                   direction=f"{convention}:{sign}", amount="12.34")
        assert apply_rules(row) == (category, rule), (raw, apply_rules(row))
    assert apply_rules(dict(pair_id="fictional-pair", raw_description="Fictif")) == ("internal_transfer", "R1")
    assert apply_rules(dict(pair_id="fictional-pair", raw_description="CARD PAYMENT FICTIF")) == ("credit_card_payment", "R1")
    assert apply_rules(dict(pair_id="fictional-pair", raw_description="FICTIF MC PAYMENT", account_type="chequing")) == ("credit_card_payment", "R1")
    assert normalize("CAFE 360") != normalize("CAFE 365")
    assert normalize("RECYCLE CAN") == "RECYCLE CAN"
    assert apply_rules(dict(raw_description="PAYROLL FICTIF", account_type="chequing", direction="?")) == (None, None)
    assert is_etransfer("E-TFR FICTIF")
    assert not is_etransfer("INTERAC PURCHASE FICTIF")
    print(f"PASS: {len(normal_cases)} normalization cases, {len(rule_cases) + 3} rule cases, 2 channel cases; 0 failures")


if __name__ == "__main__":
    _demo()
