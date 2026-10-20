"""Randomized fictional statement truth (schema statement-truth-2).

Everything is invented: institutions, people, addresses, account numbers, merchants.
Money is integer minor units internally, emitted as Decimal strings; `verify` re-derives
every printed total from the rows before anything is rendered.

Sign convention: each row has `direction` from the account holder's point of view.
  deposit accounts (chequing/savings): credit = money in, debit = money out.
  credit card / line of credit:        credit = payment or refund (reduces amount owed),
                                       debit  = purchase, advance, fee or interest.
Balances: deposit `balance` is the running balance after the row (may be negative when
overdrawn). Card/LOC balances are amounts owed (negative = credit balance).

Interest product rules (simplified, documented):
  card: daily simple interest at the purchase APR on the balance carried past the payment
        (previous - payments, if positive) for every day of the cycle; new purchases in grace;
        cash advances carry a fee but cash-advance interest is not modelled.
  line of credit / overdraft / savings: exact daily-balance interest (APR/365 per day on the
        end-of-day balance), rounded half-up once at statement end.
FX rows keep the original amount, original currency and rate; posted = round_half_up(orig*rate).
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

SCHEMA = "statement-truth-2"
CENT = Decimal("0.01")


def m(minor: int) -> str:
    return str((Decimal(minor) / 100).quantize(CENT))


def to_minor(d: Decimal) -> int:
    return int((d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------- name pools
FIRST = ["Avery", "Jordan", "Morgan", "Riley", "Casey", "Quinn", "Taylor", "Rowan", "Emerson", "Sasha", "Noor",
         "Imran", "Léa", "Mathis", "Chloé", "Gabriel", "Camille", "Élodie", "Priya", "Daniel", "Wei", "Mei", "Arjun",
         "Fatima", "Omar", "Hiroshi", "Ana", "Mateo", "Sofia", "Liam", "Olivia", "Noah", "Zara", "Kofi", "Amara",
         "Tomasz", "Ingrid", "Mikael", "Siobhan", "Declan", "Aaliyah", "Benoît", "Josée", "Rémi", "Hugo", "Yusuf"]
LAST = ["Ashford", "Brightwater", "Calloway", "Delacroix", "Everly", "Fairbanks", "Gauthier", "Holloway", "Lachance",
        "Mercier", "Northcott", "Ouellet", "Pemberton", "Rousseau", "Sinclair", "Tremblay-Vale", "Okafor", "Nakamura",
        "Haddad", "Kowalczyk", "Lindqvist", "Fitzgerald", "Bergeron", "Desrosiers", "Chen-Whitfield", "Patel-Morrow",
        "Abernathy", "Villeneuve", "Ramírez", "Osei", "Thibodeau", "MacAllister", "Van der Berg", "O'Connell"]
STREET_N = ["Birchwood", "Maple Ridge", "Harbour", "Cedar", "Lakeshore", "Orchard", "Spruce Hollow", "Kingfisher",
            "Granite", "Willow Bend", "Copperfield", "Elmhurst", "Riverside", "Prospect", "Sumac", "Juniper"]
STREET_T = ["Ave", "Rd", "St", "Lane", "Blvd", "Way", "Cres", "Dr", "Court", "Place"]
RUES = ["rue des Érables", "boul. Saint-Laurent-Ouest", "rue du Moulin", "avenue des Pins", "rue Champlain",
        "chemin du Lac", "rue Sainte-Catherine Est", "montée des Bouleaux", "rue de la Gare"]
CA = [("Toronto", "ON", "M"), ("Ottawa", "ON", "K"), ("Hamilton", "ON", "L"), ("Vancouver", "BC", "V"),
      ("Victoria", "BC", "V"), ("Calgary", "AB", "T"), ("Edmonton", "AB", "T"), ("Halifax", "NS", "B"),
      ("Winnipeg", "MB", "R"), ("Regina", "SK", "S"), ("Saskatoon", "SK", "S"), ("St. John's", "NL", "A"),
      ("Moncton", "NB", "E"), ("Charlottetown", "PE", "C")]
QC = [("Montréal", "QC", "H"), ("Québec", "QC", "G"), ("Laval", "QC", "H"), ("Sherbrooke", "QC", "J"),
      ("Gatineau", "QC", "J"), ("Trois-Rivières", "QC", "G"), ("Longueuil", "QC", "J")]
US = [("Columbus", "OH"), ("Tacoma", "WA"), ("Raleigh", "NC"), ("Boise", "ID"), ("Madison", "WI"), ("Austin", "TX"),
      ("Tucson", "AZ"), ("Albany", "NY"), ("Richmond", "VA"), ("Omaha", "NE"), ("Portland", "ME"), ("Denver", "CO")]

M_ADJ = ["Blue", "Northern", "Golden", "Maple", "Silver", "Red", "Cedar", "Harbour", "Prairie", "Summit", "Copper",
         "Little", "Grand", "Old Mill", "Urban", "Lakeside", "Green", "Pine", "Sunrise", "Iron", "Wild", "Coastal"]
M_NOUN = ["Heron", "Leaf", "Kettle", "Fox", "Lantern", "Anchor", "Bear", "Owl", "Ridge", "River", "Birch", "Loon",
          "Spoon", "Barrel", "Bridge", "Compass", "Meadow", "Falcon", "Orchard", "Thistle"]
M_TYPE = ["CAFE", "GROCERY", "MARKET", "PHARMACY", "FUEL", "HARDWARE", "BOOKS", "DINER", "BAKERY", "FITNESS",
          "OUTFITTERS", "CINEMA", "PIZZERIA", "NOODLE BAR", "PET SUPPLY", "FLORIST", "TRANSIT", "PARKING",
          "HOME GOODS", "ELECTRONICS", "SUSHI", "BREWING CO", "DELI", "AUTO SERVICE", "DENTAL", "SALON"]
FR_TYPE = ["ÉPICERIE", "CAFÉ", "PHARMACIE", "STATION-SERVICE", "QUINCAILLERIE", "LIBRAIRIE", "BOULANGERIE",
           "RESTAURANT", "FROMAGERIE", "DÉPANNEUR", "BOUCHERIE", "CINÉMA", "STATIONNEMENT"]
FR_NAME = ["DU QUARTIER", "DU COIN", "BORÉALE", "LAURIER", "DES ÎLES", "LE PHARE", "MOREAU", "SAINT-ROCH",
           "DU VIEUX-PORT", "LA SEIGNEURIE", "DES PATRIOTES", "L'ÉRABLIÈRE", "BEAUBIEN"]
PROCESSORS = ["", "", "", "", "PYX*", "QPAY *", "TKT-", "NWP*", "SP * "]
ONLINE = ["STREAMLY", "CLOUDNEST STORAGE", "PIXELFORGE GAMES", "READWELL EBOOKS", "TUNEWAVE MUSIC", "SHOPPLEX",
          "GLOBEMART ONLINE", "FASTCART", "RIDEWAY TRIP", "QUICKBITE DELIVERY"]
UTIL = ["HYDRO NORTHCOTT", "CITYGAS ENERGY", "TELENORD MOBILE", "BRIGHTLINE INTERNET", "MUNICIPAL TAX",
        "AURORA INSURANCE", "WATERWORKS UTIL", "SENTINEL HOME SECURITY"]
FX = {"CAD": [("USD", "1.3200", "1.4100"), ("EUR", "1.4300", "1.5600"), ("GBP", "1.6800", "1.8200"),
              ("MXN", "0.0700", "0.0820")],
      "USD": [("CAD", "0.7000", "0.7600"), ("EUR", "1.0500", "1.1500"), ("GBP", "1.2200", "1.3400"),
              ("JPY", "0.0062", "0.0072")]}
MINOR_UNITS = {"USD": 2, "CAD": 2, "EUR": 2, "GBP": 2, "MXN": 2, "JPY": 0}

INST_A = ["Northern Crown", "Boréal", "Meridian", "Granite Shore", "Tidewater", "Laurentide", "Prairie Rose",
          "Cobalt", "Evergreen Trust", "Pinnacle", "Harbourline", "Kestrel", "Bluestone", "Riverbend", "Aurora",
          "Silverleaf", "Fjord", "Ironwood", "Sable", "Citadel", "Beacon", "Larch", "Chinook", "Saguenay", "Sterling Pine",
          "Summit Valley", "Ashgrove", "Westmount", "Halcyon", "Redcliff", "Old Harbour", "Maplecrest", "Norland"]
INST_B = ["Bank", "Financial", "Trust", "Credit Union", "Savings Bank", "Bancorp", "Federal Credit Union"]


NAME_A1 = ["Silver", "Maple", "Granite", "Harbour", "Cedar", "Pine", "Iron", "Blue", "Red", "Stone", "River", "Lake",
           "North", "West", "East", "High", "Fair", "Glen", "Brook", "Oak", "Elm", "Ash", "Hollow", "Frost"]
NAME_A2 = ["field", "wood", "gate", "ridge", "haven", "crest", "view", "mont", "ford", "bay", "vale", "port", "dale",
           "mark", "holm", "brook"]


def name_pool(language: str) -> list[tuple[str, str]]:
    """(distinctive word, type word) pairs; callers keep the distinctive word unique."""
    bs = ["Banque", "Caisse", "Financière", "Trust"] if language == "fr" else INST_B
    firsts = INST_A + [x + y for x in NAME_A1 for y in NAME_A2 if not x.lower().endswith(y[0])]
    return [(a, b) for a in firsts for b in bs]


def institution(rng: random.Random, region: str, language: str, parts: tuple[str, str] | None = None) -> dict:
    a, b = parts or (rng.choice(INST_A), rng.choice(["Banque", "Caisse", "Financière", "Trust"]) if language == "fr"
                     else rng.choice(INST_B))
    name = f"{b} {a}" if b in ("Banque", "Caisse", "Financière") else f"{a} {b}"
    short = "".join(w[0] for w in name.replace("-", " ").split() if w[0].isalpha()).upper()[:4]
    city, prov, *_ = rng.choice(QC if language == "fr" else (US if region == "us" else CA))
    return {"name": name, "short": short, "city": city, "region_code": prov,
            "phone": f"1-8{rng.choice('0458')}{rng.choice('0458')}-555-{rng.randint(100, 199):04d}",
            "web": "www." + "".join(ch for ch in name.lower().replace("é", "e").replace("è", "e") if ch.isalnum()) + ".example",
            "po_box": f"{rng.randint(1000, 9999)}"}


def _postal(rng: random.Random, first: str) -> str:
    L = "ABCEGHJKLMNPRSTVWXYZ"
    return f"{first}{rng.randint(1, 9)}{rng.choice(L)} {rng.randint(1, 9)}{rng.choice(L)}{rng.randint(1, 9)}"


def person(rng: random.Random, region: str, language: str) -> tuple[str, list[str]]:
    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    if rng.random() < 0.08:
        name = rng.choice(["Dr. ", "Mr. ", "Ms. ", "Mx. "]) + name
    num = rng.randint(1, 9999)
    unit = f"Unit {rng.randint(1, 2400)}, " if rng.random() < 0.15 else ""
    if region == "us":
        city, st = rng.choice(US)
        return name, [f"{unit}{num} {rng.choice(STREET_N)} {rng.choice(STREET_T)}", f"{city} {st} {rng.randint(10000, 99999)}"]
    if language == "fr":
        city, prov, p = rng.choice(QC)
        return name, [f"{num}, {rng.choice(RUES)}" + (f", app. {rng.randint(1, 900)}" if unit else ""),
                      f"{city} ({prov})  {_postal(rng, p)}"]
    city, prov, p = rng.choice(CA)
    return name, [f"{unit}{num} {rng.choice(STREET_N)} {rng.choice(STREET_T)}", f"{city} {prov}  {_postal(rng, p)}"]


def merchant(rng: random.Random, language: str, region: str) -> str:
    r = rng.random()
    if r < 0.12:
        return rng.choice(ONLINE) + (f" {rng.choice(['ONLINE', 'MEMBERSHIP', '*ORDER'])}" if rng.random() < .4 else "")
    if language == "fr" and rng.random() < 0.75:
        base = f"{rng.choice(FR_TYPE)} {rng.choice(FR_NAME)}"
        city, prov = rng.choice(QC)[:2]
    else:
        base = f"{rng.choice(M_ADJ).upper()} {rng.choice(M_NOUN).upper()} {rng.choice(M_TYPE)}"
        city, prov = (rng.choice(US) if region == "us" else rng.choice(CA + QC))[:2]
    store = f" #{rng.randint(10, 9999)}" if rng.random() < 0.35 else ""
    loc = f" {city.upper()[:13]} {prov}" if rng.random() < 0.6 else ""
    return f"{rng.choice(PROCESSORS)}{base}{store}{loc}"


# ---------------------------------------------------------------- generation helpers
def _period(rng: random.Random) -> tuple[date, date]:
    if rng.random() < .15:  # crosses the year end
        start = date(rng.choice([2022, 2023, 2024, 2025]), 12, rng.randint(2, 28))
    else:
        start = date(2023, 1, 1) + timedelta(days=rng.randint(0, 1000))
    return start, start + timedelta(days=rng.choice([27, 28, 29, 30, 30, 30, 31]))


def _amount(rng: random.Random, lo: int, hi: int) -> int:
    """Log-uniform cents in [lo, hi], with some round-number amounts."""
    x = int(round(lo * (hi / lo) ** rng.random()))
    if rng.random() < 0.12:
        x = max(lo, x // 500 * 500)
    return x


def _luhn_check_digit(body: str) -> int:
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return (10 - total % 10) % 10


def _acct_number(rng: random.Random, product: str) -> str:
    if product in ("credit_card",):
        body = f"{rng.choice('3456')}" + "".join(str(rng.randint(0, 9)) for _ in range(14))
        last = (_luhn_check_digit(body) + 1 + rng.randint(0, 8)) % 10  # deliberately Luhn-invalid
        n = body + str(last)
        return " ".join(n[i:i + 4] for i in range(0, 16, 4))
    return f"{rng.randint(1000, 99999)}-{rng.randint(1000000, 9999999)}"


def _daily_interest(rng_unused, balances: list[tuple[date, int]], start: date, end: date, apr: Decimal,
                    positive_only: bool) -> int:
    """Sum of end-of-day balance * apr/365 over [start, end], rounded once half-up."""
    total = Decimal(0)
    bal, i = 0, 0
    day = start
    events = balances  # already in posting order; same-day order must be preserved
    # balances: (date, balance-after) in posting order; carry the last one of each day
    current = None
    while day <= end:
        while i < len(events) and events[i][0] <= day:
            current = events[i][1]
            i += 1
        bal = current if current is not None else 0
        if (bal > 0 if positive_only else bal < 0):
            total += abs(Decimal(bal)) * apr / 100 / 365
        day += timedelta(days=1)
    return to_minor(total / 100)


def _base(rng, product, language, region, inst, currency: str | None = None, share: dict | None = None) -> dict:
    start, end = _period(rng)
    nh = 2 if rng.random() < 0.18 else 1
    holders, addr = [], []
    for k in range(nh):
        n, a = person(rng, region, "fr" if language == "fr" else "en")
        holders.append(n)
        if k == 0:
            addr = a
    return {"schema": SCHEMA, "product": product, "language": language, "region": region,
            "currency": currency or ("USD" if region == "us" else "CAD"), "institution": inst, "holders": holders,
            "address": addr, "account_number": _acct_number(rng, product),
            "transit": f"{rng.randint(10000, 99999)}" if region != "us" else None,
            "period_start": start.isoformat(), "period_end": end.isoformat(),
            "statement_date": (end + timedelta(days=rng.choice([0, 0, 1, 2]))).isoformat(),
            **({k: share[k] for k in ("holders", "address", "period_start", "period_end", "statement_date")}
               if share else {})}


def _fx_row(rng, currency: str, region: str):
    cur, lo, hi = rng.choice(FX[currency])
    rate = Decimal(lo) + (Decimal(hi) - Decimal(lo)) * Decimal(rng.randint(0, 10000)) / 10000
    rate = rate.quantize(Decimal("0.000001"))
    places = MINOR_UNITS[cur]
    if places == 0:
        orig = Decimal(_amount(rng, 500, 4_000_000) // 100)  # whole units, e.g. JPY
    else:
        orig = (Decimal(_amount(rng, 300, 60_000)) / 100).quantize(CENT)
    posted = to_minor(orig * rate)
    return posted, {"amount": str(orig), "currency": cur, "rate": str(rate), "rate_basis": "posted_per_original"}


# ---------------------------------------------------------------- deposit accounts
DEP_EN = {"payroll": "Payroll deposit {emp}", "etin": "e-Transfer received {who}", "etout": "e-Transfer sent {who}",
          "pos": "Interac purchase - {n} - {m}", "atm": "ATM withdrawal - {loc}", "cheque": "Cheque #{n}",
          "bill": "Online bill payment - {util}", "xfer_out": "Transfer to {acct}", "xfer_in": "Transfer from {acct}",
          "fee": "Monthly account fee", "od_fee": "Overdraft handling fee", "od_int": "Overdraft interest",
          "interest": "Interest paid", "deposit": "Branch deposit", "preauth": "Pre-authorized debit {util}",
          "refund": "Refund - {m}", "nsf": "NSF fee"}
DEP_FR = {"payroll": "Dépôt de paie {emp}", "etin": "Virement Interac reçu {who}", "etout": "Virement Interac envoyé {who}",
          "pos": "Achat Interac - {n} - {m}", "atm": "Retrait GAB - {loc}", "cheque": "Chèque nº {n}",
          "bill": "Paiement de facture - {util}", "xfer_out": "Virement vers {acct}", "xfer_in": "Virement de {acct}",
          "fee": "Frais mensuels du compte", "od_fee": "Frais de découvert", "od_int": "Intérêts sur découvert",
          "interest": "Intérêts créditeurs", "deposit": "Dépôt au comptoir", "preauth": "Prélèvement autorisé {util}",
          "refund": "Remboursement - {m}", "nsf": "Frais pour provision insuffisante"}
DEP_DIALECTS = {
    "en_plain": DEP_EN, "fr_plain": DEP_FR,
    "en_code": {"payroll": "PAY {emp}", "etin": "E-TFR RCVD {who}", "etout": "E-TFR SENT {who}", "pos": "IDP PURCHASE {m}",
                "atm": "ABM W/D {loc}", "cheque": "CHQ#00{n}", "bill": "BILL PMT {util}", "xfer_out": "TFR-TO {acct}",
                "xfer_in": "TFR-FR {acct}", "fee": "SVC CHG", "od_fee": "OD HANDLING FEE", "od_int": "OD INT",
                "interest": "INT CREDIT", "deposit": "BR DEPOSIT", "preauth": "PAP {util}", "refund": "IDP REFUND {m}",
                "nsf": "NSF CHG"},
    "en_long": {"payroll": "Direct deposit - payroll {emp}", "etin": "Interac e-Transfer from {who}",
                "etout": "Interac e-Transfer to {who}", "pos": "Point of sale purchase {m}",
                "atm": "Automated banking machine withdrawal {loc}", "cheque": "Cheque cashed no. {n}",
                "bill": "Bill payment to {util}", "xfer_out": "Funds transfer to account {acct}",
                "xfer_in": "Funds transfer from account {acct}", "fee": "Monthly plan fee", "od_fee": "Overdraft protection fee",
                "od_int": "Interest on overdraft", "interest": "Interest earned", "deposit": "Deposit at branch",
                "preauth": "Pre-authorized payment {util}", "refund": "Merchandise return {m}", "nsf": "Returned item fee"},
    "fr_code": {"payroll": "PAIE {emp}", "etin": "VIR INTERAC RECU {who}", "etout": "VIR INTERAC ENV {who}", "pos": "ACHAT PDV {m}",
                "atm": "RETRAIT GA {loc}", "cheque": "CHQ NO {n}", "bill": "PMT FACT {util}", "xfer_out": "VIR A {acct}",
                "xfer_in": "VIR DE {acct}", "fee": "FRAIS SERV", "od_fee": "FRAIS DECOUV", "od_int": "INT DECOUV",
                "interest": "INTERETS", "deposit": "DEPOT", "preauth": "DPA {util}", "refund": "REMB {m}",
                "nsf": "FRAIS PROV INSUF"},
    "us_plain": {"payroll": "Direct Dep {emp} PAYROLL", "etin": "Online Transfer From {who}", "etout": "Online Transfer To {who}",
                 "pos": "Debit Card Purchase {m}", "atm": "ATM Withdrawal {loc}", "cheque": "Check {n}",
                 "bill": "Online Payment {util}", "xfer_out": "Transfer To Savings {acct}", "xfer_in": "Transfer From Savings {acct}",
                 "fee": "Monthly Maintenance Fee", "od_fee": "Overdraft Fee", "od_int": "Overdraft Interest",
                 "interest": "Interest Earned", "deposit": "Deposit", "preauth": "ACH Debit {util}",
                 "refund": "Purchase Return {m}", "nsf": "Insufficient Funds Fee"},
    "us_code": {"payroll": "ACH CREDIT {emp} PAYROLL", "etin": "ONLINE TRANSFER FROM {who}", "etout": "ONLINE TRANSFER TO {who}",
                "pos": "POS DEBIT {m}", "atm": "ATM W/D {loc}", "cheque": "CHECK #{n}", "bill": "ACH DEBIT {util}",
                "xfer_out": "TRANSFER TO {acct}", "xfer_in": "TRANSFER FROM {acct}", "fee": "SERVICE FEE",
                "od_fee": "OD FEE", "od_int": "OD INTEREST", "interest": "INTEREST PAYMENT", "deposit": "DEPOSIT",
                "preauth": "ACH DEBIT {util}", "refund": "POS RETURN {m}", "nsf": "NSF FEE"},
}
DIALECTS_FOR = {"us": ["us_plain", "us_code"], "fr": ["fr_plain", "fr_code"], "en": ["en_plain", "en_code", "en_long"]}
BIZ_SUFFIX = ["Inc.", "Ltd.", "LLC", "Corp.", "Ltée", "& Sons", "Co.", "Group"]
BIZ_EN = {"merchant_dep": "MERCHANT DEPOSIT {proc}", "eft_in": "EFT CREDIT {payer}", "eft_out": "EFT DEBIT {vendor}",
          "payroll_out": "PAYROLL {provider}", "txn_fee": "TRANSACTION FEES", "cash_dep": "CASH DEPOSIT",
          "tax": "GOVT REMITTANCE {agency}"}
BIZ_FR = {"merchant_dep": "DÉPÔT MARCHAND {proc}", "eft_in": "TEF CRÉDIT {payer}", "eft_out": "TEF DÉBIT {vendor}",
          "payroll_out": "PAIE {provider}", "txn_fee": "FRAIS D'OPÉRATIONS", "cash_dep": "DÉPÔT ESPÈCES",
          "tax": "VERSEMENT GOUV {agency}"}
PROCS = ["PYX SETTLE", "QPAY BATCH", "NWP MERCH SVCS", "TKT SETTLEMENT"]
AGENCIES = ["REVENUE AGENCY", "PAYROLL TAX", "SALES TAX"]


def business_name(rng: random.Random) -> str:
    return f"{rng.choice(M_ADJ)} {rng.choice(M_NOUN)} {rng.choice(['Consulting', 'Builders', 'Bakery', 'Logistics', 'Design', 'Dental', 'Motors', 'Studio', 'Farms', 'Supply'])} {rng.choice(BIZ_SUFFIX)}"


EMPLOYERS = ["FICTIVA CORP", "NORTHWIND LOGISTICS", "BRIGHTPATH HEALTH", "CEDARLINE SCHOOLS", "ORBITAL LABS INC",
             "GREYSTONE CONSTRUCTION", "MUNICIPALITY OF LARCH", "HALCYON SOFTWARE"]


def deposit(seed: int, *, product: str, language: str, region: str, inst: dict, activity: float = 1.0,
            currency: str | None = None, dialect: str | None = None, max_len: int | None = None,
            share: dict | None = None) -> dict:
    rng = random.Random(seed)
    t = _base(rng, product, language, region, inst, currency, share)
    start, end = date.fromisoformat(t["period_start"]), date.fromisoformat(t["period_end"])
    days = (end - start).days
    if dialect is None:
        dialect = "fr_plain" if language == "fr" else ("us_plain" if region == "us" else "en_plain")
    L = DEP_DIALECTS[dialect]
    t["description_dialect"] = dialect
    business = product == "business_chequing"
    if business:
        t["holders"] = [business_name(rng)] + (t["holders"][:1] if rng.random() < .3 else [])
    B = BIZ_FR if language == "fr" else BIZ_EN

    def d(lo=0, hi=None):
        return start + timedelta(days=rng.randint(lo, days if hi is None else hi))

    ev: list[tuple[date, str, str, int]] = []  # (date, kind, description, signed minor)
    if business:
        opening = _amount(rng, 50_000, 20_000_000)
        od_limit = rng.choice([0, 500_000, 1_000_000, 2_500_000])
        cheque_no = rng.randint(1000, 8000)
        for _ in range(int(rng.randint(40, 150) * activity)):
            r = rng.random()
            if r < .22:
                ev.append((d(), "merchant_dep", B["merchant_dep"].format(proc=rng.choice(PROCS)), _amount(rng, 5_000, 900_000)))
            elif r < .34:
                ev.append((d(), "eft_in", B["eft_in"].format(payer=business_name(rng).upper()[:22]), _amount(rng, 10_000, 2_500_000)))
            elif r < .40:
                ev.append((d(), "cash_dep", B["cash_dep"], _amount(rng, 2_000, 400_000)))
            elif r < .62:
                cheque_no += rng.randint(1, 3)
                ev.append((d(), "cheque", L["cheque"].format(n=cheque_no), -_amount(rng, 2_000, 1_500_000)))
            elif r < .80:
                ev.append((d(), "eft_out", B["eft_out"].format(vendor=business_name(rng).upper()[:22]), -_amount(rng, 5_000, 1_200_000)))
            elif r < .86:
                ev.append((d(), "payroll_out", B["payroll_out"].format(provider=rng.choice(["PAYWISE", "NORTHPAY", "CLEARROLL"])),
                           -_amount(rng, 100_000, 3_000_000)))
            elif r < .90:
                ev.append((d(), "tax", B["tax"].format(agency=rng.choice(AGENCIES)), -_amount(rng, 20_000, 1_500_000)))
            else:
                ev.append((d(), "pos", L["pos"].format(n=rng.randint(1000, 9999), m=merchant(rng, language, region)),
                           -_amount(rng, 500, 150_000)))
        ev.append((end, "fee", L["fee"], -rng.choice([2_500, 4_500, 7_500])))
        ev.append((end, "txn_fee", B["txn_fee"], -rng.randint(300, 9_000)))
    elif product == "chequing":
        opening = _amount(rng, 1_000, 2_500_000) if rng.random() > .06 else -_amount(rng, 500, 60_000)
        od_limit = rng.choice([0, 50_000, 100_000, 250_000, 500_000])
        if opening < 0:
            od_limit = max(od_limit, (-opening // 50_000 + 1) * 50_000)
        pay = _amount(rng, 90_000, 650_000)
        emp = rng.choice(EMPLOYERS)
        sched = rng.choice(["biweekly", "semimonthly", "monthly", "none"])
        if sched == "biweekly":
            first = rng.randint(0, 13)
            for k in range(first, days + 1, 14):
                ev.append((start + timedelta(days=k), "payroll", L["payroll"].format(emp=emp), pay))
        elif sched == "semimonthly":
            for k in (rng.randint(0, 4), rng.randint(14, min(18, days))):
                ev.append((start + timedelta(days=k), "payroll", L["payroll"].format(emp=emp), pay))
        elif sched == "monthly":
            ev.append((d(), "payroll", L["payroll"].format(emp=emp), pay * 2))
        tier = rng.choices([(3, 15), (15, 45), (45, 110)], [25, 50, 25])[0]  # light / normal / heavy use
        n = int(rng.randint(*tier) * activity)
        for _ in range(n):
            r = rng.random()
            if r < .40:
                ev.append((d(), "pos", L["pos"].format(n=rng.randint(1000, 9999), m=merchant(rng, language, region)),
                           -_amount(rng, 199, 40_000)))
            elif r < .50:
                loc = rng.choice(CA + QC)[0] if region != "us" else rng.choice(US)[0]
                ev.append((d(), "atm", L["atm"].format(loc=loc.upper()), -rng.choice([2000, 4000, 6000, 8000, 10000, 20000])))
            elif r < .58:
                ev.append((d(), "cheque", L["cheque"].format(n=rng.randint(100, 999)), -_amount(rng, 2_000, 250_000)))
            elif r < .68:
                ev.append((d(), "bill", L["bill"].format(util=rng.choice(UTIL)), -_amount(rng, 2_500, 60_000)))
            elif r < .74:
                ev.append((d(), "preauth", L["preauth"].format(util=rng.choice(UTIL)), -_amount(rng, 1_500, 30_000)))
            elif r < .82:
                ev.append((d(), "etout", L["etout"].format(who=rng.choice(FIRST).upper()), -_amount(rng, 1_000, 120_000)))
            elif r < .90:
                ev.append((d(), "etin", L["etin"].format(who=rng.choice(FIRST).upper()), _amount(rng, 1_000, 120_000)))
            elif r < .94:
                ev.append((d(), "xfer_out", L["xfer_out"].format(acct=f"{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"),
                           -_amount(rng, 5_000, 200_000)))
            elif r < .97:
                ev.append((d(), "deposit", L["deposit"], _amount(rng, 2_000, 300_000)))
            else:
                ev.append((d(), "refund", L["refund"].format(m=merchant(rng, language, region)), _amount(rng, 500, 20_000)))
        if rng.random() < .7:
            ev.append((end, "fee", L["fee"], -rng.choice([395, 495, 1095, 1395, 1695, 2995])))
    else:  # savings
        opening = _amount(rng, 0 + 100, 8_000_000)
        od_limit = 0
        for _ in range(int(rng.choice([0, 0, 1, 2, 3, 5, 8]) * activity)):
            acct = f"{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"
            if rng.random() < .6:
                ev.append((d(), "xfer_in", L["xfer_in"].format(acct=acct), _amount(rng, 2_000, 300_000)))
            else:
                ev.append((d(), "xfer_out", L["xfer_out"].format(acct=acct), -_amount(rng, 2_000, 200_000)))
    ev.sort(key=lambda e: (e[0], -e[3]))  # credits before debits on the same day
    # overdraft guard: drop debits that would exceed the overdraft limit
    bal, kept, nsf = opening, [], 0
    for e in ev:
        if bal + e[3] < -od_limit and e[3] < 0 and e[1] not in ("fee", "txn_fee"):
            if product in ("chequing", "business_chequing") and nsf < 2 and rng.random() < .25:
                fee = rng.choice([4500, 4800])
                kept.append((e[0], "nsf", L["nsf"], -fee))
                bal -= fee
                nsf += 1
            continue
        kept.append(e)
        bal += e[3]
    ev = kept
    # running balances (pre-interest) to compute overdraft / savings interest exactly
    bal, track = opening, [(start, opening)]
    for e in ev:
        bal += e[3]
        track.append((e[0], bal))
    if product == "savings":
        apr = Decimal(rng.choice(["0.05", "0.25", "1.10", "2.25", "3.40", "4.00"]))
        intr = _daily_interest(None, track, start, end, apr, positive_only=True)
        t["interest_rate"] = str(apr)
        if intr > 0:
            ev.append((end, "interest", L["interest"], intr))
    elif any(b < 0 for _, b in track):
        apr = Decimal(rng.choice(["19.00", "21.00", "22.99"]))
        intr = _daily_interest(None, track, start, end, apr, positive_only=False)
        t["overdraft_rate"] = str(apr)
        if intr > 0:
            ev.append((end, "od_int", L["od_int"], -intr))
        if rng.random() < .5:
            ev.append((end, "od_fee", L["od_fee"], -500))
    rows, bal = [], opening
    for k, (dt, kind, desc, amt) in enumerate(ev):
        bal += amt
        if max_len:
            desc = desc[:max_len].rstrip()
        rows.append({"id": k, "post_date": dt.isoformat(), "trans_date": dt.isoformat(), "kind": kind,
                     "description": desc, "direction": "credit" if amt > 0 else "debit", "amount": m(abs(amt)),
                     "balance": m(bal), "fx": None})
    credits = sum(e[3] for e in ev if e[3] > 0)
    debits = -sum(e[3] for e in ev if e[3] < 0)
    t.update({"opening": m(opening), "closing": m(bal), "total_credits": m(credits), "total_debits": m(debits),
              "credit_count": sum(1 for e in ev if e[3] > 0), "debit_count": sum(1 for e in ev if e[3] < 0),
              "overdraft_limit": m(od_limit), "rows": rows})
    return t


# ---------------------------------------------------------------- credit card / line of credit
CARD_EN = {"payment": "PAYMENT - THANK YOU", "refund": "REFUND {m}", "interest": "PURCHASE INTEREST",
           "cash_int": "CASH ADVANCE INTEREST", "fee_fx": "FOREIGN TRANSACTION FEE", "fee_annual": "ANNUAL FEE",
           "fee_late": "LATE PAYMENT FEE", "cash": "CASH ADVANCE {loc}", "fee_cash": "CASH ADVANCE FEE",
           "advance": "ADVANCE TO ACCOUNT {acct}", "loc_int": "INTEREST CHARGED", "loc_pay": "PAYMENT RECEIVED"}
CARD_FR = {"payment": "PAIEMENT REÇU - MERCI", "refund": "REMBOURSEMENT {m}", "interest": "INTÉRÊTS SUR ACHATS",
           "cash_int": "INTÉRÊTS SUR AVANCES", "fee_fx": "FRAIS DE CONVERSION", "fee_annual": "FRAIS ANNUELS",
           "fee_late": "FRAIS DE RETARD", "cash": "AVANCE DE FONDS {loc}", "fee_cash": "FRAIS D'AVANCE DE FONDS",
           "advance": "AVANCE AU COMPTE {acct}", "loc_int": "INTÉRÊTS DÉBITEURS", "loc_pay": "PAIEMENT REÇU"}


def card(seed: int, *, language: str, region: str, inst: dict, activity: float = 1.0,
         fx_fee_separate: bool = True, currency: str | None = None, max_len: int | None = None,
         share: dict | None = None) -> dict:
    rng = random.Random(seed)
    t = _base(rng, "credit_card", language, region, inst, currency, share)
    n_cards = 1 if rng.random() < .72 else rng.choice([2, 2, 3])
    digits = t["account_number"].replace(" ", "")
    cards = [{"holder": t["holders"][0], "last4": digits[-4:]}]
    for k in range(1, n_cards):
        nm = t["holders"][k] if k < len(t["holders"]) else person(rng, region, "fr" if language == "fr" else "en")[0]
        cards.append({"holder": nm, "last4": f"{rng.randint(0, 9999):04d}"})
    t["cards"] = cards
    start, end = date.fromisoformat(t["period_start"]), date.fromisoformat(t["period_end"])
    days = (end - start).days
    L = CARD_FR if language == "fr" else CARD_EN
    limit = rng.choice([50_000, 100_000, 200_000, 300_000, 500_000, 800_000, 1_000_000, 1_500_000, 2_500_000])
    previous = 0 if rng.random() < .12 else _amount(rng, 1_000, max(2_000, int(limit * .7)))
    if rng.random() < .03:
        previous = -_amount(rng, 500, 5_000)  # credit balance carried in
    apr = Decimal(rng.choice(["12.99", "19.99", "20.99", "21.99", "24.99", "29.99"]))
    rows: list[dict] = []

    def add(dt: date, kind: str, desc: str, minor: int, direction: str, fx=None, td: date | None = None, card=None):
        if max_len:
            desc = desc[:max_len].rstrip()
        rows.append({"post_date": dt.isoformat(), "trans_date": (td or dt).isoformat(), "kind": kind,
                     "description": desc, "direction": direction, "amount": m(minor), "fx": fx, "card": card})

    paid = 0
    if previous > 0:
        r = rng.random()
        if r < .5:
            paid = previous
        elif r < .88:
            paid = rng.randint(min(previous, 1_000), previous)
        if paid:
            pd = start + timedelta(days=rng.randint(1, min(days, 24)))
            add(pd, "payment", L["payment"], paid, "credit")
    carried = previous - paid
    # conservative: payment may post after purchases; leave room for fees and interest
    headroom = limit - max(previous, 0) - 20_000 - limit * 3 // 100
    purch_total, fees_total, cash_total, refunds = 0, 0, 0, 0
    merchants = []
    n = int(rng.choice([0, 2, 4, 6, 8, 10, 14, 18, 25, 35, 50]) * activity)
    for _ in range(n):
        td = start + timedelta(days=rng.randint(0, days))
        pdt = min(end, td + timedelta(days=rng.choice([0, 1, 1, 2, 3])))
        if rng.random() < .09:
            amt, fx = _fx_row(rng, t["currency"], region)
            desc = merchant(rng, "en", region)
        else:
            amt, fx = _amount(rng, 150, 90_000), None
            desc = merchant(rng, language, region)
        if purch_total + fees_total + cash_total + amt > headroom:
            break
        purch_total += amt
        ci = 0 if n_cards == 1 else rng.choices(range(n_cards), [3] + [1] * (n_cards - 1))[0]
        merchants.append((desc, amt, td, ci))
        add(pdt, "purchase", desc, amt, "debit", fx, td, card=ci)
        if fx and fx_fee_separate:
            fee = to_minor(Decimal(amt) / 100 * Decimal("0.025"))
            if fee:
                fees_total += fee
                add(pdt, "fee_fx", L["fee_fx"], fee, "debit", card=ci)
    if merchants and rng.random() < .15:
        desc, amt, td, ci = rng.choice(merchants)
        ramt = rng.randint(max(1, amt // 5), amt)
        refunds += ramt
        rdt = min(end, td + timedelta(days=rng.randint(1, 10)))
        add(rdt, "refund", L["refund"].format(m=desc)[:44], ramt, "credit", card=ci)
    camt = rng.choice([10_000, 20_000, 40_000])
    if rng.random() < .05 and headroom - purch_total - fees_total - cash_total > camt + 1_000:
        cdt = start + timedelta(days=rng.randint(0, days))
        cash_total += camt
        add(cdt, "cash", L["cash"].format(loc=rng.choice(CA)[0].upper()), camt, "debit", card=0)
        cf = max(350, to_minor(Decimal(camt) / 100 * Decimal("0.01")))
        fees_total += cf
        add(cdt, "fee_cash", L["fee_cash"], cf, "debit", card=0)
    if rng.random() < .05:
        af = rng.choice([3_900, 9_900, 12_000, 15_000])
        fees_total += af
        add(start + timedelta(days=rng.randint(0, days)), "fee_annual", L["fee_annual"], af, "debit")
    if previous > 0 and paid == 0 and rng.random() < .4:
        lf = rng.choice([2_500, 2_900, 4_000])
        fees_total += lf
        add(start + timedelta(days=min(days, 22)), "fee_late", L["fee_late"], lf, "debit")
    interest = 0
    if carried > 0:
        interest = to_minor(Decimal(carried) / 100 * apr / 100 * (days + 1) / 365)
        if interest:
            add(end, "interest", L["interest"], interest, "debit")
    rows.sort(key=lambda r: (r["post_date"], r["direction"] != "credit"))
    for k, r in enumerate(rows):
        r["id"] = k
    new = previous - paid - refunds + purch_total + cash_total + fees_total + interest
    min_floor = rng.choice([1_000, 1_000, 2_500, 3_500])
    pct = Decimal(rng.choice(["0.01", "0.02", "0.03"]))
    if new <= 0:
        minimum = 0
    else:
        minimum = max(min(new, min_floor), to_minor(Decimal(new) / 100 * pct) + interest + fees_total)
        minimum = min(minimum, new)
    grace = rng.randint(21, 25)
    t.update({"previous": m(previous), "payments": m(paid), "credits": m(refunds), "purchases": m(purch_total),
              "cash_advances": m(cash_total), "fees": m(fees_total), "interest": m(interest), "new_balance": m(new),
              "credit_limit": m(limit), "available": m(max(limit - new, 0)),
              "cash_limit": m(limit // 4), "available_cash": m(min(limit // 4, max(limit - new, 0))),
              "minimum": m(minimum), "due_date": (end + timedelta(days=grace)).isoformat(),
              "billing_days": days + 1, "apr_purchase": str(apr),
              "points_previous": rng.randint(0, 90_000) if rng.random() < .5 else None,
              "points_earned": purch_total // 100, "rows": rows})
    if n_cards > 1:  # per-card net activity (debits - credits) for card-tagged rows
        t["card_totals"] = [m(sum((to_minor(Decimal(r["amount"])) * (1 if r["direction"] == "debit" else -1))
                                  for r in rows if r["card"] == k)) for k in range(n_cards)]
    return t


def line_of_credit(seed: int, *, language: str, region: str, inst: dict, activity: float = 1.0,
                   share: dict | None = None, currency: str | None = None) -> dict:
    rng = random.Random(seed)
    t = _base(rng, "line_of_credit", language, region, inst, currency, share)
    start, end = date.fromisoformat(t["period_start"]), date.fromisoformat(t["period_end"])
    days = (end - start).days
    L = CARD_FR if language == "fr" else CARD_EN
    limit = rng.choice([500_000, 1_000_000, 2_500_000, 5_000_000, 10_000_000])
    previous = _amount(rng, 10_000, int(limit * .9)) if rng.random() > .1 else 0
    apr = Decimal(rng.choice(["7.45", "8.20", "9.95", "11.50", "13.75"]))
    ev: list[tuple[date, str, str, int]] = []  # signed: + increases amount owed
    paid_so_far, adv_so_far = 0, 0  # bounds hold for any date order of the events
    for _ in range(int(rng.choice([0, 1, 1, 2, 3, 4]) * activity)):
        dt = start + timedelta(days=rng.randint(0, days))
        can_pay = previous - paid_so_far
        if rng.random() < .55 and can_pay > 0:
            amt = rng.randint(min(can_pay, 5_000), min(can_pay, max(5_000, can_pay // 2)))
            paid_so_far += amt
            ev.append((dt, "payment", L["loc_pay"], -amt))
        else:
            room = limit - previous - adv_so_far - 50_000
            if room > 10_000:
                amt = _amount(rng, 10_000, min(room, 1_500_000))
                adv_so_far += amt
                ev.append((dt, "advance", L["advance"].format(acct=f"{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"), amt))
    ev.sort(key=lambda e: e[0])
    track, b = [(start, previous)], previous
    for e in ev:
        b += e[3]
        track.append((e[0], b))
    intr = _daily_interest(None, track, start, end, apr, positive_only=True)
    if intr:
        ev.append((end, "interest", L["loc_int"], intr))
    rows, b = [], previous
    for k, (dt, kind, desc, amt) in enumerate(ev):
        b += amt
        rows.append({"id": k, "post_date": dt.isoformat(), "trans_date": dt.isoformat(), "kind": kind,
                     "description": desc, "direction": "debit" if amt > 0 else "credit", "amount": m(abs(amt)),
                     "balance": m(b), "fx": None})
    pays = -sum(e[3] for e in ev if e[3] < 0)
    adv = sum(e[3] for e in ev if e[3] > 0 and e[1] == "advance")
    minimum = 0 if b <= 0 else min(b, max(intr, to_minor(Decimal(b) / 100 * Decimal("0.03")), 5_000))
    t.update({"previous": m(previous), "payments": m(pays), "advances": m(adv), "interest": m(intr),
              "new_balance": m(b), "credit_limit": m(limit), "available": m(max(limit - b, 0)),
              "apr": str(apr), "minimum": m(minimum),
              "due_date": (end + timedelta(days=rng.randint(15, 25))).isoformat(), "rows": rows})
    return t


# ---------------------------------------------------------------- verification
class TruthError(ValueError):
    pass


def _c(ok: bool, msg: str) -> None:
    if not ok:
        raise TruthError(msg)


def verify(t: dict) -> None:
    D = Decimal
    start, end = date.fromisoformat(t["period_start"]), date.fromisoformat(t["period_end"])
    rows = t["rows"]
    for r in rows:
        td, pd = date.fromisoformat(r["trans_date"]), date.fromisoformat(r["post_date"])
        _c(start <= td <= pd <= end, f"row {r['id']} dates")
        _c(D(r["amount"]) > 0, f"row {r['id']} non-positive amount")
        _c(r["direction"] in ("credit", "debit"), "direction")
        if r["fx"]:
            fx = r["fx"]
            _c(to_minor(D(fx["amount"]) * D(fx["rate"])) == to_minor(D(r["amount"])), "fx conversion")
    sgn = lambda r: D(r["amount"]) * (1 if r["direction"] == "credit" else -1)  # noqa: E731
    if t["product"] == "combined":
        for sub in t["accounts"]:
            for k in ("period_start", "period_end", "holders", "currency"):
                _c(sub[k] == t[k], f"combined sub-account {k}")
            verify(sub)
        return
    if t["product"] in ("chequing", "savings", "business_chequing"):
        bal = D(t["opening"])
        for r in rows:
            bal += sgn(r)
            _c(D(r["balance"]) == bal, f"running balance row {r['id']}")
        cr = sum((D(r["amount"]) for r in rows if r["direction"] == "credit"), D(0))
        db = sum((D(r["amount"]) for r in rows if r["direction"] == "debit"), D(0))
        _c(cr == D(t["total_credits"]) and db == D(t["total_debits"]), "deposit totals")
        _c(bal == D(t["closing"]) == D(t["opening"]) + cr - db, "closing")
        _c(bal >= -D(t["overdraft_limit"]) * D("1.03") - D("400.00"), "overdraft beyond limit")  # 2 NSF + fee + ~1 month interest
    elif t["product"] == "credit_card":
        by = lambda *k: sum((D(r["amount"]) for r in rows if r["kind"] in k), D(0))  # noqa: E731
        _c(by("payment") == D(t["payments"]), "payments")
        _c(by("refund") == D(t["credits"]), "credits")
        _c(by("purchase") == D(t["purchases"]), "purchases")
        _c(by("cash") == D(t["cash_advances"]), "cash")
        _c(by("fee_fx", "fee_annual", "fee_late", "fee_cash") == D(t["fees"]), "fees")
        _c(by("interest") == D(t["interest"]), "interest")
        new = D(t["previous"]) - sum((sgn(r) for r in rows), D(0))
        _c(new == D(t["new_balance"]), "card new balance")
        _c(new <= D(t["credit_limit"]), "over limit")
        _c(D(t["available"]) == max(D(t["credit_limit"]) - new, D(0)), "available")
        _c(D(0) <= D(t["minimum"]) <= max(new, D(0)), "minimum")
        _c(date.fromisoformat(t["due_date"]) > end, "due date")
        _c(t["billing_days"] == (end - start).days + 1, "billing days")
        if "card_totals" in t:
            for k, tot in enumerate(t["card_totals"]):
                net = sum((D(r["amount"]) * (1 if r["direction"] == "debit" else -1) for r in rows if r.get("card") == k), D(0))
                _c(net == D(tot), f"card {k} total")
    else:
        bal = D(t["previous"])
        for r in rows:
            bal -= sgn(r)
            _c(D(r["balance"]) == bal, f"loc running balance row {r['id']}")
        _c(bal == D(t["new_balance"]), "loc new balance")
        _c(bal <= D(t["credit_limit"]), "loc over limit")
        _c(D(0) <= D(t["minimum"]) <= max(bal, D(0)), "loc minimum")


def combined(seed: int, *, language: str, region: str, inst: dict, activity: float, currency: str | None,
             dialect: str | None, max_len: int | None) -> dict:
    """One statement covering several accounts of the same customer and period."""
    rng = random.Random(seed)
    base = _base(rng, "combined", language, region, inst, currency)
    subs = ["chequing", "savings"] + (["line_of_credit"] if rng.random() < .35 else [])
    if rng.random() < .25:
        subs.append("savings")
    accounts = []
    for k, sp in enumerate(subs):
        sseed = seed * 31 + k + 1
        if sp == "line_of_credit":
            a = line_of_credit(sseed, language=language, region=region, inst=inst, activity=activity, share=base,
                               currency=base["currency"])
        else:
            a = deposit(sseed, product=sp, language=language, region=region, inst=inst, activity=activity,
                        currency=base["currency"], dialect=dialect, max_len=max_len, share=base)
        accounts.append(a)
    base["accounts"] = accounts
    base["rows"] = []  # rows live in accounts
    return base


def generate(seed: int, *, product: str, language: str, region: str, inst: dict, activity: float = 1.0,
             fx_fee_separate: bool = True, currency: str | None = None, dialect: str | None = None,
             max_len: int | None = None) -> dict:
    if product == "combined":
        t = combined(seed, language=language, region=region, inst=inst, activity=activity, currency=currency,
                     dialect=dialect, max_len=max_len)
    elif product in ("chequing", "savings", "business_chequing"):
        t = deposit(seed, product=product, language=language, region=region, inst=inst, activity=activity,
                    currency=currency, dialect=dialect, max_len=max_len)
    elif product == "credit_card":
        t = card(seed, language=language, region=region, inst=inst, activity=activity, fx_fee_separate=fx_fee_separate,
                 currency=currency, max_len=max_len)
    else:
        t = line_of_credit(seed, language=language, region=region, inst=inst, activity=activity)
    verify(t)
    return t
