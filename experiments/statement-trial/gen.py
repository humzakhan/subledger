"""Seeded fictional statement truth for the layout trial.

Card interest is a simplified product rule: daily simple interest at the purchase
APR on the balance carried past the payment (previous minus payment) for every day of
the cycle; new purchases stay in grace. Rounding is half-up to the cent.

Everything here is invented: people, addresses, account numbers, merchants and
institutions. Money is Decimal built from integers in minor units and serialized as
strings; every statement reconciles (opening + credits - debits = closing, or the
card equivalent) and `verify` re-checks that before rendering.
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")

FIRST = ["Avery", "Jordan", "Morgan", "Riley", "Casey", "Quinn", "Taylor", "Rowan", "Emerson", "Sasha",
         "Noor", "Imran", "Léa", "Mathis", "Chloé", "Gabriel", "Camille", "Élodie", "Priya", "Daniel"]
LAST = ["Ashford", "Brightwater", "Calloway", "Delacroix", "Everly", "Fairbanks", "Gauthier", "Holloway",
        "Lachance", "Mercier", "Northcott", "Ouellet", "Pemberton", "Rousseau", "Sinclair", "Tremblay-Vale"]
STREETS = ["Birchwood Ave", "Maple Ridge Rd", "Harbour St", "Cedar Lane", "Lakeshore Blvd", "Orchard Way"]
RUES = ["rue des Érables", "boul. Saint-Laurent-Ouest", "rue du Moulin", "avenue des Pins", "rue Champlain"]
CA_CITIES = [("Toronto", "ON", "M"), ("Ottawa", "ON", "K"), ("Vancouver", "BC", "V"), ("Calgary", "AB", "T"),
             ("Halifax", "NS", "B"), ("Winnipeg", "MB", "R")]
QC_CITIES = [("Montréal", "QC", "H"), ("Québec", "QC", "G"), ("Laval", "QC", "H"), ("Sherbrooke", "QC", "J")]
US_CITIES = [("Columbus", "OH"), ("Tacoma", "WA"), ("Raleigh", "NC"), ("Boise", "ID"), ("Madison", "WI")]

MERCH_CA_EN = ["Maple Grocer", "Northline Pharmacy", "Harbourfront Fuel", "Birch & Bean Cafe", "Tundra Outfitters",
               "Lakeside Hardware", "Pinecrest Books", "Cedar Valley Market", "Granite Fitness", "Blue Loon Diner"]
MERCH_FR = ["ÉPICERIE DU QUARTIER", "CAFÉ DU COIN", "PHARMACIE BOREALE", "STATION-SERVICE LAURIER",
            "LIBRAIRIE DES ÎLES", "RESTAURANT LE PHARE", "QUINCAILLERIE MOREAU", "TÉLÉCOMMUNICATIONS NORDIQUES",
            "VOYAGES HORIZON", "BOULANGERIE SAINT-ROCH"]
MERCH_US = ["BLUE HERON CAFE", "SUMMIT GROCERY #212", "RIVERBEND FUEL", "OAKLEAF PHARMACY", "PRAIRIE HOME GOODS",
            "COPPER KETTLE DINER", "NORTHWIND BOOKS", "HILLTOP HARDWARE", "BRIGHTPATH TRANSIT", "SILVERLAKE CINEMA"]

FR_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
             "octobre", "novembre", "décembre"]


def money(minor: int) -> Decimal:
    return (Decimal(minor) / 100).quantize(CENT)


def _postal_ca(rng: random.Random, first: str) -> str:
    L = "ABCEGHJKLMNPRSTVWXYZ"
    return f"{first}{rng.randint(1, 9)}{rng.choice(L)} {rng.randint(1, 9)}{rng.choice(L)}{rng.randint(1, 9)}"


def person(rng: random.Random, region: str) -> dict:
    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    num = rng.randint(12, 9890)
    if region == "us":
        city, st = rng.choice(US_CITIES)
        return {"name": name, "line1": f"{num} {rng.choice(STREETS)}",
                "line2": f"{city} {st} {rng.randint(10000, 99999)}"}
    if region == "qc":
        city, prov, p = rng.choice(QC_CITIES)
        return {"name": name, "line1": f"{num}, {rng.choice(RUES)}",
                "line2": f"{city} ({prov})  {_postal_ca(rng, p)}"}
    city, prov, p = rng.choice(CA_CITIES)
    return {"name": name, "line1": f"{num} {rng.choice(STREETS)}", "line2": f"{city} {prov}  {_postal_ca(rng, p)}"}


def _period(rng: random.Random, days: int) -> tuple[date, date]:
    start = date(2025, 1, 1) + timedelta(days=rng.randint(0, 600))
    return start, start + timedelta(days=days)


def chequing(seed: int, *, language: str = "en", n_range: tuple[int, int] = (9, 12)) -> dict:
    rng = random.Random(seed)
    start, end = _period(rng, 30)
    opening = rng.randint(80_000, 900_000)
    events: list[tuple[date, str, int]] = []  # (date, description, signed minor; + = deposit)
    pay = rng.randint(180_000, 340_000)
    for d in (start + timedelta(days=rng.randint(1, 6)), start + timedelta(days=rng.randint(15, 20))):
        events.append((d, "Payroll deposit FICTIVA CORP", pay))
    events.append((start + timedelta(days=rng.randint(2, 28)), "Interest paid", rng.randint(3, 95)))
    for _ in range(rng.randint(*n_range)):
        d = start + timedelta(days=rng.randint(1, 29))
        kind = rng.random()
        if kind < 0.45:
            events.append((d, f"Interac purchase - {rng.randint(1000, 9999)} - {rng.choice(MERCH_CA_EN)}",
                           -rng.randint(450, 18_000)))
        elif kind < 0.6:
            events.append((d, "ATM withdrawal", -rng.choice([2000, 4000, 6000, 10000])))
        elif kind < 0.72:
            events.append((d, f"Cheque #{rng.randint(100, 180)}", -rng.randint(5_000, 90_000)))
        elif kind < 0.86:
            events.append((d, f"Online Banking payment - {rng.randint(1000, 9999)} HYDRO NORTHCOTT",
                           -rng.randint(4_000, 21_000)))
        else:
            events.append((d, f"e-Transfer received {rng.choice(FIRST).upper()}", rng.randint(2_000, 40_000)))
    events.append((end - timedelta(days=1), "Monthly fee", -rng.choice([395, 1095, 1695])))
    events.sort(key=lambda e: e[0])
    bal = opening
    rows = []
    for i, (d, desc, amt) in enumerate(events):
        bal += amt
        last_of_day = i + 1 == len(events) or events[i + 1][0] != d
        rows.append({"date": d.isoformat(), "description": desc,
                     "withdrawal": str(money(-amt)) if amt < 0 else None,
                     "deposit": str(money(amt)) if amt > 0 else None,
                     "balance": str(money(bal)), "balance_printed": last_of_day})
    deposits = sum(a for _, _, a in events if a > 0)
    withdrawals = -sum(a for _, _, a in events if a < 0)
    return {"product": "chequing", "language": language, "currency": "CAD",
            "holder": person(rng, "ca"), "period_start": start.isoformat(), "period_end": end.isoformat(),
            "account_number": f"{rng.randint(10000, 99999)}-{rng.randint(1000000, 9999999)}",
            "transit": f"{rng.randint(10000, 99999)}", "plan_name": rng.choice(["Signature Plus", "Value Plus", "Day to Day"]),
            "opening": str(money(opening)), "total_deposits": str(money(deposits)),
            "total_withdrawals": str(money(withdrawals)), "closing": str(money(bal)), "rows": rows}


def card(seed: int, *, language: str = "en", region: str = "ca", min_floor: int = 1000,
         min_pct: str = "0.02", grace: int = 21, n_range: tuple[int, int] = (6, 12)) -> dict:
    rng = random.Random(seed)
    start, end = _period(rng, rng.choice([29, 30, 31]))
    limit = rng.choice([300_000, 500_000, 800_000, 1_200_000, 2_000_000])
    previous = rng.randint(0, limit // 3)
    pool = MERCH_FR if language == "fr" else (MERCH_US if region == "us" else MERCH_CA_EN)
    rows = []
    paid = 0
    if previous > 0:
        paid = previous if rng.random() < 0.6 else rng.randint(min(previous, 2_500), previous)
        d = start + timedelta(days=rng.randint(3, 12))
        rows.append({"kind": "payment", "trans_date": d.isoformat(), "post_date": d.isoformat(),
                     "description": "PAIEMENT REÇU - MERCI" if language == "fr" else "PAYMENT - THANK YOU",
                     "amount": str(money(paid)), "credit": True})
    purchases = 0
    headroom = limit - (previous - paid) - 10_000  # keep new balance under the limit (interest margin)
    for _ in range(rng.randint(*n_range)):
        td = start + timedelta(days=rng.randint(0, (end - start).days - 1))
        pd = td + timedelta(days=rng.choice([0, 1, 1, 2]))
        pd = min(pd, end)
        amt = rng.randint(299, 24_000)
        if purchases + amt > headroom:
            break
        purchases += amt
        rows.append({"kind": "purchase", "trans_date": td.isoformat(), "post_date": pd.isoformat(),
                     "description": rng.choice(pool), "amount": str(money(amt)), "credit": False})
    rows.sort(key=lambda r: (r["kind"] != "payment", r["trans_date"]))
    carried = previous - paid
    apr = Decimal(rng.choice(["19.99", "20.99", "21.99", "24.99"]))
    days = (end - start).days + 1
    interest_minor = 0
    if carried > 0:
        interest = (money(carried) * apr / 100 * days / 365).quantize(CENT, rounding=ROUND_HALF_UP)
        interest_minor = int(interest * 100)
    fees = 0
    new = previous - paid + purchases + interest_minor + fees
    if new <= 0:
        minimum = 0
    else:
        minimum = max(min(new, min_floor), int((money(new) * Decimal(min_pct)).quantize(CENT, rounding=ROUND_HALF_UP) * 100) + interest_minor)
        minimum = min(minimum, new)
    if interest_minor:
        rows.append({"kind": "interest", "trans_date": end.isoformat(), "post_date": end.isoformat(),
                     "description": ("FRAIS FINANCIERS - ACHATS" if language == "fr"
                                     else f"PURCHASE INTEREST {apr}%"),
                     "amount": str(money(interest_minor)), "credit": False})
    due = end + timedelta(days=grace)
    return {"product": "credit_card", "language": language, "currency": "USD" if region == "us" else "CAD",
            "holder": person(rng, "us" if region == "us" else ("qc" if language == "fr" else "ca")),
            "period_start": start.isoformat(), "period_end": end.isoformat(), "due_date": due.isoformat(),
            "billing_days": days,
            "account_number": " ".join(f"{rng.randint(0, 9999):04d}" for _ in range(4)),
            "previous": str(money(previous)), "payments": str(money(paid)), "purchases": str(money(purchases)),
            "cash_advances": "0.00", "balance_transfers": "0.00", "interest": str(money(interest_minor)),
            "fees": str(money(fees)), "new_balance": str(money(new)), "minimum": str(money(minimum)),
            "credit_limit": str(money(limit)), "available": str(money(max(limit - new, 0))),
            "cash_limit": str(money(limit // 5)), "available_cash": str(money(min(limit // 5, max(limit - new, 0)))), "apr_purchase": str(apr), "apr_cash": "22.99",
            "points_previous": rng.randint(0, 40_000), "points_earned": purchases // 100, "rows": rows}


class TruthError(ValueError):
    pass


def _check(ok: bool, msg: str) -> None:
    if not ok:
        raise TruthError(msg)


def verify(t: dict) -> None:
    """Re-derive every printed total from the rows; raises TruthError (not assert)."""
    D = Decimal
    start, end = date.fromisoformat(t["period_start"]), date.fromisoformat(t["period_end"])
    if t["product"] == "chequing":
        bal = D(t["opening"])
        for r in t["rows"]:
            _check(start <= date.fromisoformat(r["date"]) <= end, "row date outside period")
            bal += D(r["deposit"] or "0") - D(r["withdrawal"] or "0")
            _check(D(r["balance"]) == bal, "running balance mismatch")
        dep = sum((D(r["deposit"]) for r in t["rows"] if r["deposit"]), D("0"))
        wd = sum((D(r["withdrawal"]) for r in t["rows"] if r["withdrawal"]), D("0"))
        _check(dep == D(t["total_deposits"]) and wd == D(t["total_withdrawals"]), "deposit/withdrawal totals")
        _check(bal == D(t["closing"]) == D(t["opening"]) + dep - wd, "closing balance")
    else:
        rows = t["rows"]
        for r in rows:
            td, pd = date.fromisoformat(r["trans_date"]), date.fromisoformat(r["post_date"])
            _check(start <= td <= pd <= end, "card row dates outside period or posted before transaction")
        pay = sum((D(r["amount"]) for r in rows if r["kind"] == "payment"), D("0"))
        pur = sum((D(r["amount"]) for r in rows if r["kind"] == "purchase"), D("0"))
        intr = sum((D(r["amount"]) for r in rows if r["kind"] == "interest"), D("0"))
        _check(pay == D(t["payments"]) and pur == D(t["purchases"]) and intr == D(t["interest"]), "category totals")
        new = D(t["previous"]) - pay + pur + D(t["cash_advances"]) + intr + D(t["fees"])
        _check(new == D(t["new_balance"]), "card balance mismatch")
        _check(new <= D(t["credit_limit"]), "over credit limit")
        _check(D(t["available"]) == max(D(t["credit_limit"]) - new, D("0")), "available credit")
        _check(D("0") <= D(t["minimum"]) <= max(new, D("0")), "minimum payment range")
        _check(date.fromisoformat(t["due_date"]) > end, "due date not after period end")
        _check(t["billing_days"] == (end - start).days + 1, "billing days")
