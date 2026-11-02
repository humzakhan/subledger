"""Independent fictional Canadian small-business ledger author (12 ledgers).

Writes ledgers.jsonl + meta.json under F:/projects/finance-models-data/v7/indep_biz/.
Sign convention: chequing/savings negative = money out; credit_card and loc
negative = charge/draw, positive = payment/refund/repayment. All data fictional.
Own-account legs (card payments, savings moves, LOC draw/repay) share pair_group_id;
their biz_class is operating_expense (no dedicated transfer class in the spec).
"""
from __future__ import annotations

import calendar
import json
import random
import sys
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

OUT = Path("F:/projects/finance-models-data/v7/indep_biz")
SEED = 20261102

FIRST = ["Marc", "Julie", "Sandeep", "Priya", "Liam", "Chloe", "Mohamed", "Sarah", "Jean-Philippe", "Isabelle",
         "Tyler", "Brandon", "Amanda", "Wei", "Hassan", "Nicole", "Gabriel", "Mélanie", "Kevin", "Ravi",
         "Stéphane", "Karen", "Dave", "Olga", "Luc", "Fatima", "Josh", "Annie", "Curtis", "Manon", "Tuan", "Emily"]
LAST = ["Tremblay", "Gagnon", "Roy", "Singh", "Patel", "MacDonald", "Wong", "Nguyen", "Bouchard", "Lavoie",
        "Campbell", "Murphy", "Kowalski", "Fraser", "Ahmed", "Pelletier", "Gauthier", "Thompson", "Chen",
        "Cormier", "Leblanc", "Boucher", "Johal", "Friesen", "Morin", "Dhillon", "Park", "Cyr", "Hebert"]

D = lambda s: Decimal(s)


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(rng.gauss(lam, lam ** 0.5) + 0.5))
    import math
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


class Ledger:
    def __init__(self, spec, rng):
        self.s, self.rng = spec, rng
        self.id = spec["id"]
        self.rows = []
        self.months = []
        y, m = spec["start"]
        for _ in range(spec["months"]):
            self.months.append((y, m))
            m += 1
            if m > 12:
                y, m = y + 1, 1
        self.lang = spec["lang"]
        self.pid = 0
        self.rev = Counter()       # monthly revenue base for sales tax
        self.gross = Counter()     # monthly gross wages (for remits)
        self.cardbuf = {}          # acct -> {ym: charges}

    # ---------- helpers
    def name(self):
        return f"{self.rng.choice(FIRST)} {self.rng.choice(LAST)}"

    def money(self, lo, hi, skew=1.7):
        r = self.rng
        v = lo + (hi - lo) * (r.random() ** skew)
        x = r.random()
        if x < 0.2:
            v = round(v)
        elif x < 0.3:
            v = int(v) + 0.99
        return D(f"{max(v, 0.01):.2f}")

    def day(self, ym, weekday=False, lo=1, hi=None):
        y, m = ym
        hi = min(hi or 31, calendar.monthrange(y, m)[1])
        d = date(y, m, self.rng.randint(lo, hi))
        return self.bd(d) if weekday else d

    @staticmethod
    def bd(d):
        while d.weekday() >= 5:
            d += timedelta(days=1)
        return d

    def trunc(self, s, wide=None):
        w = wide or self.rng.choice([22, 25, 27, 30, 32, 38, 40, 40])
        return s[:w].rstrip()

    def pairid(self):
        self.pid += 1
        return f"{self.id}_pg{self.pid:03d}"

    def acct(self, typ, idx=1):
        for a in self.s["accounts"]:
            if a[0] == typ and a[1] == idx:
                return f"{self.id}_{typ[:3]}{idx}"
        return None

    def add(self, typ, d, amount, desc, cat, cls, mappable=True, pair=None, idx=1, upper=True):
        a = self.acct(typ, idx)
        if a is None:
            return
        ym = (d.year, d.month)
        if (typ, idx, ym) in self.s.get("skip", ()):
            return
        if ym not in self.months:
            return
        if not isinstance(amount, Decimal):
            amount = D(f"{amount:.2f}")
        if typ in ("credit_card",) and amount < 0:
            self.cardbuf.setdefault(a, Counter())[ym] += -amount
        self.rows.append(dict(
            ledger_id=self.id, account_id=a, account_type=typ, currency="CAD",
            posted_date=d.isoformat(), amount=str(amount),
            raw_description=(desc.upper() if upper else desc),
            category=cat, guide_mappable=mappable if cat != "Other" or not mappable else True,
            biz_class=cls, pair_group_id=pair, business_type=self.s["btype"]))

    # ---------- descriptor styles
    def etr_in(self, who):
        fr = self.lang == "fr" or (self.lang == "mix" and self.rng.random() < 0.5)
        ref = "".join(self.rng.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(self.rng.choice([6, 8])))
        t = self.rng.choice(["fr1", "fr2", "x"]) if fr else self.rng.choice(["a", "b", "c", "d"])
        return {
            "a": f"INTERAC e-Transfer received - {who}", "b": f"E-TRANSFER ***{ref} {who}",
            "c": f"e-Transfer - Autodeposit {who}", "d": f"INTERAC E-TRF FROM {who}",
            "fr1": f"Virement Interac recu {who}", "fr2": f"DEPOT INTERAC {who} {ref}", "x": f"VIREMENT INTERAC ***{ref}",
        }[t]

    def etr_out(self, who):
        fr = self.lang == "fr" or (self.lang == "mix" and self.rng.random() < 0.5)
        t = self.rng.choice(["fr1", "fr2"]) if fr else self.rng.choice(["a", "b", "c"])
        return {"a": f"e-Transfer sent {who}", "b": f"INTERAC E-TRF SENT {who}", "c": f"E-TRANSFER TO {who}",
                "fr1": f"Virement Interac envoye {who}", "fr2": f"TRANSFERT INTERAC A {who}"}[t]

    def pos(self, merchant, chain=False, card=False):
        r = self.rng
        city = self.s["city"].upper()
        base = merchant
        x = r.random()
        if chain or x < 0.3:
            base = f"{merchant} #{r.randint(100, 9999)}"
        if card:
            if r.random() < 0.5:
                base = f"{base} {city[:r.randint(5, 12)]}"
            elif r.random() < 0.3:
                base = f"{base} {self.s['prov']}"
            return self.trunc(base.upper(), r.choice([22, 25, 28, 32, 40]))
        fr = self.lang == "fr" or (self.lang == "mix" and r.random() < 0.5)
        pre = r.choice(["ACHAT - ", "ACHAT INTERAC ", "ACHAT PAR CARTE "]) if fr else \
            r.choice(["POS PURCHASE - ", "Visa Debit purchase - ", "INTERAC PURCHASE - ", "Debit Memo ", ""])
        return self.trunc((pre + base).upper(), r.choice([30, 34, 38, 44, 60]))


# ======================================================================== vendor pools
def pool_events(L, typ, pool, ym, f, weekday=False, idx=1):
    """pool entries: (merchant, category, biz_class, per_month, lo, hi[, mappable, chain])"""
    r = L.rng
    for e in pool:
        name, cat, cls, n, lo, hi = e[:6]
        mappable = e[6] if len(e) > 6 else True
        chain = e[7] if len(e) > 7 else False
        for _ in range(poisson(r, n * f * L.s.get("vol", 1))):
            d = L.day(ym, weekday)
            a = L.money(lo, hi)
            desc = L.pos(name, chain, card=(typ == "credit_card"))
            if typ == "credit_card":
                L.add(typ, d, -a, desc, cat, cls, mappable, idx=idx)
                if r.random() < 0.03:        # reversal / refund later
                    d2 = d + timedelta(days=r.randint(2, 9))
                    L.add(typ, d2, a if r.random() < 0.6 else a / 2 if False else a, desc, cat, cls, mappable, idx=idx)
                elif r.random() < 0.01:      # duplicate charge
                    L.add(typ, d, -a, desc, cat, cls, mappable, idx=idx)
            else:
                L.add(typ, d, -a, desc, cat, cls, mappable, idx=idx)


def subscriptions(L, typ, subs, ym, idx=1):
    """recurring monthly: (descriptor, cat, cls, amount, day, start_month_idx)"""
    for desc, cat, cls, amt, day, _ in subs:
        if L.rng.random() < 0.04:
            continue  # failed / skipped billing
        y, m = ym
        d = date(y, m, min(day + L.rng.choice([0, 0, 0, 1, 2]), calendar.monthrange(y, m)[1]))
        a = D(f"{float(amt) * (1 + L.rng.choice([0, 0, 0, 0.02])):.2f}")
        L.add(typ, d, -a, desc if typ == "credit_card" else L.pos(desc), cat, cls, idx=idx)


# ======================================================================== receipts
def receipts(L, ym, f):
    c = L.s.get("cust")
    if not c:
        return
    r = L.rng
    n = poisson(r, c["n"] * f)
    for _ in range(n):
        kind = r.choices(["etr", "chq", "eft", "cashdep"], weights=c.get("kinds", [5, 2, 2, 0]))[0]
        a = L.money(c["lo"], c["hi"], c.get("skew", 2.2))
        d = L.day(ym, True)
        who = L.name() if r.random() < c.get("person", 0.7) else r.choice(c["cos"] or ["SALON REGULIER"])
        if kind == "etr":
            L.add("chequing", d, a, L.etr_in(who), "Income", "customer_receipt")
        elif kind == "chq":
            L.add("chequing", d, a, r.choice(["DEPOSIT", "DEPOT", "CHEQUE DEPOSIT", "BRANCH DEPOSIT 0" + str(r.randint(100, 999)), "ABM DEPOSIT"]),
                  "Income", "customer_receipt")
        elif kind == "eft":
            L.add("chequing", d, a, f"{r.choice(['EFT CREDIT', 'ACH DEPOSIT', 'DIRECT DEP', 'DEPOT DIRECT'])} {r.choice(c['cos'])}",
                  "Income", "customer_receipt")
        else:
            L.add("chequing", d, a, r.choice(["CASH DEPOSIT", "DEPOT ESPECES", "ABM CASH DEPOSIT"]), "Cash & ATM", "customer_receipt")
        L.rev[ym] += a
    if c.get("refund") and r.random() < c["refund"]:
        L.add("chequing", L.day(ym, True), -L.money(40, 400), L.etr_out(L.name()), "Income", "customer_receipt")


def processors(L, ym, f):
    r = L.rng
    for p in L.s.get("proc", []):
        y, m = ym
        gross_m = D("0")
        for dd in range(1, calendar.monthrange(y, m)[1] + 1):
            d = date(y, m, dd)
            if d.weekday() >= 5 and not p.get("weekend"):
                continue
            if r.random() > p["p"] * min(f, 1.3):
                continue
            g = L.money(p["lo"], p["hi"], 1.6)
            net = g if p.get("billed") else g * (1 - D(str(p["fee"]))) - D(str(p.get("fixed", 0))) * 0
            net = D(f"{net:.2f}")
            L.add("chequing", L.bd(d + timedelta(days=p.get("lag", 1))), net, p["desc"](L), "Income", "processor_payout")
            gross_m += g
            L.rev[ym] += g
        if p.get("billed") and gross_m > 0:
            fee = D(f"{float(gross_m) * p['fee'] + 10:.2f}")
            L.add("chequing", L.day(ym, True, 1, 5), -fee, p["feedesc"], "Fees & interest", "merchant_fees")
        if p.get("chargeback") and r.random() < p["chargeback"]:
            L.add("chequing", L.day(ym, True), -L.money(25, 300), p["desc"](L).replace("PAYOUT", "CHARGEBACK"), "Income", "processor_payout")


# ======================================================================== payroll
def payroll(L, f):
    p = L.s.get("payroll")
    if not p:
        return
    r = L.rng
    kind, step = p["kind"], p.get("step", 14)
    d = L.bd(date(*L.months[0], 1) + timedelta(days=p.get("anchor", 3)))
    end = date(L.months[-1][0], L.months[-1][1], calendar.monthrange(*L.months[-1])[1])
    while d <= end:
        ym = (d.year, d.month)
        season = L.s.get("season", [1] * 12)[d.month - 1]
        emps = [e for e in p["emps"] if season >= 0.35 or e[2]]
        tot = D("0")
        for nm, net, core in emps:
            if r.random() > min(1, season + 0.3) and not core:
                continue
            n = D(f"{float(net) * r.uniform(0.82, 1.15):.2f}")
            if p.get("skip_one") and r.random() < 0.03:
                continue
            tot += n
            if kind == "direct":
                L.add("chequing", d, -n, r.choice([f"PAYROLL DEP {nm.split()[-1]} {nm[0]}", f"PAIE {nm.upper()}", f"BUSINESS PAYROLL - {nm}"]),
                      "Other", "wages_net", False)
            elif kind == "etransfer":
                L.add("chequing", d + timedelta(days=r.choice([0, 0, 1])), -n, L.etr_out(nm), "Other", "wages_net", False)
            elif kind == "cheque":
                L.add("chequing", d + timedelta(days=r.randint(0, 4)), -n, f"CHEQUE #{p.setdefault('chq', 2000) + 1}", "Other", "wages_net", False)
                p["chq"] += 1
        L.gross[ym] += tot / D("0.79")
        if kind in ("provider", "provider_full") and tot > 0:
            amt = tot if kind == "provider" else D(f"{float(tot) * 1.36:.2f}")
            L.add("chequing", d, -amt, p["pdesc"], "Other", "payroll_provider", False)
            if r.random() < 0.9:
                L.add("chequing", d + timedelta(days=1), -D(f"{r.uniform(18, 62):.2f}"), p["feedesc"], "Professional services", "payroll_provider")
        d = L.bd(d + timedelta(days=step))


def payroll_remits(L, ym, st):
    p = L.s.get("payroll")
    if not p or p["kind"] == "provider_full":
        return
    r = L.rng
    prev = (ym[0], ym[1] - 1) if ym[1] > 1 else (ym[0] - 1, 12)
    st["pend"] = st.get("pend", D("0")) + L.gross[prev] * D("0.28") * D(str(r.uniform(0.94, 1.06)))
    if L.gross[prev] == 0 and st["pend"] == 0:
        return
    if r.random() < 0.1:   # late or skipped, caught up later
        if r.random() < 0.5:
            return
        d = L.day(ym, True, 22, 28)
    else:
        d = L.day(ym, True, 13, 17)
    if st["pend"] <= 0:
        return
    cra = L.s["remit_desc"]
    if L.s["prov"] == "QC" and not p.get("fed_only"):
        qc = D(f"{float(st['pend']) * 0.45:.2f}")
        L.add("chequing", d, -qc, L.rng.choice(["REVENU QUEBEC DAS", "PAIEMENT FACT. REVENU QUEBEC RETENUES", "RQ - RETENUES ET COTISATIONS"]),
              "Government & taxes", "payroll_remit")
        L.add("chequing", d, -(st["pend"] - qc), r.choice(["GOUV DU CANADA ARC DAS", "CRA-ARC REMISE SOURCE", "BPY REVENU CANADA RETENUES"]),
              "Government & taxes", "payroll_remit")
    else:
        L.add("chequing", d, -D(f"{st['pend']:.2f}"), r.choice(cra), "Government & taxes", "payroll_remit")
    st["pend"] = D("0")


def workers_comp(L, ym):
    w = L.s.get("wcb")
    if not w or L.rng.random() < 0.05:
        return
    if w["freq"] == "q" and ym[1] not in (1, 4, 7, 10):
        return
    L.add("chequing", L.day(ym, True, 8, 25), -D(f"{w['amt'] * L.rng.uniform(0.85, 1.2):.2f}"), w["desc"],
          "Government & taxes", "workers_comp")


# ======================================================================== taxes
def sales_tax(L, ym, st):
    t = L.s.get("gst")
    if not t:
        return
    r = L.rng
    y, m = ym
    if t["freq"] == "m":
        prev = (y, m - 1) if m > 1 else (y - 1, 12)
        base = L.rev[prev]
        if base <= 0 or (r.random() < 0.06):
            return
        amt = base * D(str(t["rate"])) * D(str(r.uniform(0.9, 1.1)))
        d = L.day(ym, True, 26, 31)
        if t.get("split"):
            a1 = D(f"{float(amt) * 0.5:.2f}")
            L.add("chequing", d, -a1, t["desc"][0], "Government & taxes", "sales_tax_remit")
            L.add("chequing", d, -D(f"{float(amt) - float(a1):.2f}"), t["desc"][1], "Government & taxes", "sales_tax_remit")
        else:
            L.add("chequing", d, -D(f"{amt:.2f}"), t["desc"][0], "Government & taxes", "sales_tax_remit")
    elif m in (1, 4, 7, 10):
        qs = [(y, m - k) if m - k > 0 else (y - 1, m - k + 12) for k in (1, 2, 3)]
        base = sum((L.rev[q] for q in qs), D("0"))
        if base <= 0:
            return
        amt = base * D(str(t["rate"])) * D(str(r.uniform(0.85, 1.12)))
        d = L.day(ym, True, 24, 31) if r.random() > 0.15 else L.day(ym, True, 2, 9)  # sometimes late
        if r.random() < t.get("refund", 0) and base > 0:
            L.add("chequing", L.day(ym, True, 10, 28), D(f"{float(amt) * 0.4:.2f}"), "RECEIVER GENERAL GST REFUND" if L.lang == "en" else "REMB TPS TVQ GOUV", "Government & taxes", "tax_refund")
        else:
            L.add("chequing", d, -D(f"{amt:.2f}"), t["desc"][0], "Government & taxes", "sales_tax_remit")


def instalments(L, ym):
    i = L.s.get("instal")
    if not i:
        return
    r = L.rng
    if i["freq"] == "q" and ym[1] not in (3, 6, 9, 12):
        return
    if r.random() < 0.08:
        return
    d = L.bd(date(ym[0], ym[1], 15 if i["freq"] == "q" else min(28, r.randint(24, 28))))
    L.add("chequing", d, -D(f"{i['amt'] * r.uniform(0.95, 1.05):.2f}"), r.choice(i["desc"]), "Government & taxes", "income_tax_instalment")


# ======================================================================== loans, owner, bank
def loans(L, ym):
    for ln in L.s.get("loans", []):
        if L.rng.random() < 0.04:
            continue
        d = L.bd(date(ym[0], ym[1], ln["day"]))
        L.add("chequing", d, -D(f"{ln['amt']:.2f}"), ln["desc"], "Other", ln["cls"], False)
        if L.rng.random() < ln.get("nsf", 0):
            L.add("chequing", d, -D("45.00"), "NSF FEE" if L.lang == "en" else "FRAIS FONDS INSUFFISANTS", "Fees & interest", "merchant_fees")


def owner(L, ym, f):
    o = L.s.get("owner")
    if not o:
        return
    r = L.rng
    for _ in range(poisson(r, o["draws"])):
        a = L.money(o["lo"], o["hi"])
        d = L.day(ym, True)
        desc = r.choice([L.etr_out(o["name"]), f"TRANSFER TO {o['name'].upper()} ****{r.randint(1000, 9999)}", f"CHEQUE #{r.randint(1001, 1400)}", "ABM WITHDRAWAL"]) \
            if not o.get("etr_only") else L.etr_out(o["name"])
        if desc == "ABM WITHDRAWAL":
            L.add("chequing", d, -a, "ABM WITHDRAWAL", "Cash & ATM", "owner_draw", True)
        else:
            L.add("chequing", d, -a, desc, "Other", "owner_draw", False)
    if r.random() < o.get("contrib", 0):
        L.add("chequing", L.day(ym, True), L.money(500, 4000), L.etr_in(o["name"]), "Other", "owner_contribution", False)
    if r.random() < o.get("shl", 0):
        a = L.money(1000, 8000)
        L.add("chequing", L.day(ym, True), a if r.random() < 0.6 else -a, L.etr_in(o["name"]) if True else "", "Other", "shareholder_loan", False)


def bank_fees(L, ym):
    b = L.s["bankfee"]
    L.add("chequing", date(ym[0], ym[1], calendar.monthrange(*ym)[1]) - timedelta(days=L.rng.choice([0, 0, 1])),
          -D(f"{b:.2f}"), L.rng.choice(["MONTHLY ACCOUNT FEE", "PLAN FEE", "FRAIS MENSUELS FORFAIT", "MONTHLY FEE-BUSINESS"]), "Fees & interest", "merchant_fees")
    n = sum(1 for x in L.rows if x["account_type"] == "chequing" and x["posted_date"].startswith(f"{ym[0]}-{ym[1]:02d}"))
    if n > 28:
        L.add("chequing", date(ym[0], ym[1], 28), -D(f"{(n - 25) * 1.25:.2f}"), "EXCESS TRANSACTION FEES" if L.lang != "fr" else "FRAIS TRANSACTIONS EN SUS", "Fees & interest", "merchant_fees")
    if L.rng.random() < 0.12:
        L.add("chequing", L.day(ym, True), -D(f"{L.rng.choice([1.5, 3.0, 4.5, 6.0, 9.0]):.2f}"), "INTERAC E-TRANSFER FEE", "Fees & interest", "merchant_fees")
    if L.rng.random() < L.s.get("nsfp", 0.03):
        L.add("chequing", L.day(ym, True), -D("48.00"), "NSF ITEM FEE", "Fees & interest", "merchant_fees")


def cash_atm(L, ym, n):
    for _ in range(poisson(L.rng, n)):
        L.add("chequing", L.day(ym), -D(L.rng.choice(["40.00", "60.00", "100.00", "200.00", "300.00", "500.00"])),
              L.rng.choice(["ABM WITHDRAWAL", "RETRAIT GAB", "ATM W/D BRANCH", "ABM WITHDRAWAL ***" + str(L.rng.randint(100, 999))]), "Cash & ATM", "personal" if n < 2 else "operating_expense")


# ======================================================================== cards, savings, LOC
def card_cycle(L, idx, st):
    """Payments from chequing to card for each month, decided from prior charges."""
    r = L.rng
    a = L.acct("credit_card", idx)
    if a is None:
        return
    spec = [x for x in L.s["accounts"] if x[0] == "credit_card" and x[1] == idx][0]
    mode = spec[2] if len(spec) > 2 else {}
    owed = D(f"{mode.get('opening', 800):.2f}")
    buf = L.cardbuf.get(a, Counter())
    # refunds/reversals are already positive rows on the card; track net through rows
    net_by_m = Counter()
    for x in L.rows:
        if x["account_id"] == a:
            y, m = int(x["posted_date"][:4]), int(x["posted_date"][5:7])
            net_by_m[(y, m)] += -D(x["amount"])
    first = True
    for ym in L.months:
        prev = (ym[0], ym[1] - 1) if ym[1] > 1 else (ym[0] - 1, 12)
        # interest on carried balance
        if owed > 0 and not first and st.get("carry", 0) > 0:
            intr = D(f"{float(st['carry']) * 0.2099 / 12:.2f}")
            L.add("credit_card", date(ym[0], ym[1], calendar.monthrange(*ym)[1]), -intr,
                  "PURCHASE INTEREST" if L.lang != "fr" else "INTERETS ACHATS", "Fees & interest", "merchant_fees", idx=idx)
            owed += intr
            net_by_m[ym] += intr
        if first:
            due = D(f"{mode.get('first', 900) * r.uniform(0.7, 1.3):.2f}")
        else:
            due = max(owed, D("0"))
        first = False
        r0 = r.random()
        pays = []
        if due > 5:
            if r0 < mode.get("full", 0.55):
                pays = [due]
            elif r0 < mode.get("full", 0.55) + 0.2:
                pays = [D(f"{float(due) * r.uniform(0.3, 0.7):.2f}")]
            elif r0 < mode.get("full", 0.55) + 0.32:
                x1 = D(f"{float(due) * r.uniform(0.3, 0.6):.2f}")
                pays = [x1, due - x1]
            else:
                pays = []
        paid = D("0")
        for k, pa in enumerate(pays):
            d = L.bd(date(ym[0], ym[1], r.randint(5, 12) if k == 0 and len(pays) == 2 else r.randint(17, 27)))
            pg = L.pairid()
            if (("chequing", 1, ym) in L.s.get("skip", ())) or ("credit_card", idx, ym) in L.s.get("skip", ()):
                continue
            L.add("chequing", d, -pa, r.choice([f"CREDIT CARD PAYMENT ****{spec[3] if len(spec) > 3 else '4417'}", "PAYMENT - VISA", "BILL PMT VISA BUSINESS",
                                                   "PAIEMENT CARTE DE CREDIT", "PRE-AUTH PMT MASTERCARD", "TRSF TO CC ACCT"]), "Credit card payment", "operating_expense", pair=pg)
            L.add("credit_card", d + timedelta(days=r.choice([0, 0, 1])), pa,
                  r.choice(["PAYMENT - THANK YOU", "PAIEMENT - MERCI", "PAYMENT RECEIVED", "AUTOMATIC PAYMENT"]) if L.lang != "fr" else "PAIEMENT - MERCI",
                  "Credit card payment", "operating_expense", pair=pg, idx=idx)
            paid += pa
        owed = owed - paid + net_by_m[ym]
        st["carry"] = max(D("0"), due - paid) if due > 0 else D("0")
        if mode.get("annual_fee") and ym[1] == mode["annual_fee"]:
            L.add("credit_card", date(ym[0], ym[1], 14), -D("120.00"), "ANNUAL FEE", "Fees & interest", "merchant_fees", idx=idx)


def savings_flow(L, ym, f):
    sv = [x for x in L.s["accounts"] if x[0] == "savings"]
    if not sv:
        return
    r = L.rng
    cfg = sv[0][2] if len(sv[0]) > 2 else {}
    if r.random() < cfg.get("p", 0.7):
        a = L.money(cfg.get("lo", 300), cfg.get("hi", 2500))
        d = L.day(ym, True)
        pg = L.pairid()
        L.add("chequing", d, -a, r.choice(["TRANSFER TO SAVINGS ****" + str(r.randint(1000, 9999)), "TFR-TO 0" + str(r.randint(1000000, 9999999)), "VIREMENT VERS EPARGNE", "ONLINE TRANSFER TO SAV"]),
              "Internal transfer", "operating_expense", pair=pg)
        L.add("savings", d, a, "TRANSFER FROM CHEQUING" if L.lang != "fr" else "VIREMENT DE COMPTE CHEQUES", "Internal transfer", "operating_expense", pair=pg)
    if r.random() < cfg.get("wd", 0.25):
        a = L.money(cfg.get("lo", 300), cfg.get("hi", 2500) * 1.5)
        d = L.day(ym, True)
        pg = L.pairid()
        L.add("savings", d, -a, "TRANSFER TO CHEQUING" if L.lang != "fr" else "VIREMENT VERS CHEQUES", "Internal transfer", "operating_expense", pair=pg)
        L.add("chequing", d, a, "TRANSFER FROM SAVINGS ****" + str(r.randint(1000, 9999)), "Internal transfer", "operating_expense", pair=pg)
    if sv and r.random() < 0.9:
        L.add("savings", date(ym[0], ym[1], calendar.monthrange(*ym)[1]), D(f"{r.uniform(0.4, 9):.2f}"), "INTEREST" if L.lang != "fr" else "INTERETS", "Income", "operating_expense")


def loc_flow(L, ym, st):
    cfg = [x for x in L.s["accounts"] if x[0] == "loc"]
    if not cfg:
        return
    r = L.rng
    c = cfg[0][2] if len(cfg[0]) > 2 else {}
    bal = st.setdefault("bal", D(str(c.get("open", 5000))))
    if r.random() < c.get("draw_p", 0.4):
        a = L.money(1500, 9000)
        d = L.day(ym, True)
        pg = L.pairid()
        L.add("loc", d, -a, "ADVANCE" if L.lang != "fr" else "AVANCE", "Internal transfer", "loc_draw_repay", pair=pg)
        L.add("chequing", d, a, r.choice(["LOC ADVANCE", "LINE OF CREDIT ADVANCE ****" + str(r.randint(1000, 9999)), "MARGE DE CREDIT AVANCE"]), "Internal transfer", "loc_draw_repay", pair=pg)
        bal += a
    if bal > 500 and r.random() < c.get("rep_p", 0.5):
        a = min(bal, L.money(1000, 8000))
        d = L.day(ym, True)
        pg = L.pairid()
        L.add("chequing", d, -a, r.choice(["LOC PAYMENT", "LINE OF CREDIT REPAYMENT", "PAIEMENT MARGE CREDIT"]), "Internal transfer", "loc_draw_repay", pair=pg)
        L.add("loc", d, a, "PAYMENT" if L.lang != "fr" else "PAIEMENT", "Internal transfer", "loc_draw_repay", pair=pg)
        bal -= a
    if bal > 0:
        intr = D(f"{float(bal) * c.get('apr', 0.0995) / 12 * r.uniform(0.97, 1.03):.2f}")
        d = date(ym[0], ym[1], calendar.monthrange(*ym)[1])
        L.add("chequing", d, -intr, r.choice(["LOC INTEREST", "INTEREST - LINE OF CREDIT", "INTERETS MARGE"]), "Fees & interest", "loc_interest", idx=1)
        # loc account sees the interest as a charge
        L.add("loc", d, -intr, "INTEREST", "Fees & interest", "loc_interest")
        # chequing leg and loc leg are separate payments of interest: pair them
        pg = L.pairid()
        L.rows[-1]["pair_group_id"] = pg
        L.rows[-2]["pair_group_id"] = pg
        L.rows[-1]["amount"] = str(intr)  # interest paid from chequing is a repayment on the LOC side
    st["bal"] = bal


# ======================================================================== orchestrator
def build(spec, rng):
    L = Ledger(spec, rng)
    st = {"remit": {}, "card": {}, "loc": {}}
    season = spec.get("season", [1] * 12)
    for ym in L.months:
        f = season[ym[1] - 1]
        receipts(L, ym, f)
        processors(L, ym, f)
        pool_events(L, "chequing", spec.get("chq_pool", []), ym, f, True)
        pool_events(L, "chequing", spec.get("personal_chq", []), ym, 1, False)
        subscriptions(L, "chequing", spec.get("chq_subs", []), ym)
        loans(L, ym)
        owner(L, ym, f)
        workers_comp(L, ym)
        sales_tax(L, ym, st["remit"].setdefault("gst", {}))
        instalments(L, ym)
        payroll_remits(L, ym, st["remit"])
        for ci in (1, 2):
            if L.acct("credit_card", ci):
                pool_events(L, "credit_card", spec.get(f"card_pool{ci}", spec.get("card_pool", [])), ym, f, False, idx=ci)
                pool_events(L, "credit_card", spec.get(f"personal_card{ci}", spec.get("personal_card", [])), ym, 1, False, idx=ci)
                subscriptions(L, "credit_card", spec.get("card_subs", []) if ci == 1 else [], ym, idx=ci)
        cash_atm(L, ym, spec.get("atm", 1.0))
        savings_flow(L, ym, f)
        loc_flow(L, ym, st["loc"])
        if spec.get("extra"):
            spec["extra"](L, ym, f)
    payroll(L, 1)
    # payroll built after loop, so gross known -> redo remits using gross; simplest: second pass for remits
    st2 = {}
    for ym in L.months:
        payroll_remits(L, ym, st2)
    for ci in (1, 2):
        if L.acct("credit_card", ci):
            card_cycle(L, ci, st["card"].setdefault(ci, {}))
    for ym in L.months:
        bank_fees(L, ym)
    return L


# ======================================================================== specs
def etr_proc(name):
    return lambda L: name


def specs():
    S = []
    TEL = [("ROGERS WIRELESS", "Utilities & telecom", "operating_expense", 0.9, 85, 190)]
    # 1 plumber
    S.append(dict(
        id="ibiz01_plumber", btype="plumbing_sole_prop", prov="ON", city="Hamilton", lang="en", start=(2025, 11), months=10,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=1400, full=0.45, annual_fee=3)), ("savings", 1, dict(p=0.5, lo=400, hi=2000, wd=0.3))],
        cust=dict(n=15, lo=120, hi=2600, cos=["DUFFERIN CONSTRUCTION", "HAMILTON PROPERTY MGMT", "CITY OF HAMILTON", "MAPLEVIEW CONDOS"], kinds=[6, 3, 1, 0], person=0.8, refund=0.1),
        chq_pool=[("WOLSELEY #" + "0112", "Shopping & retail", "cogs_inventory", 4, 60, 1800), ("EMCO HAMILTON", "Shopping & retail", "cogs_inventory", 2, 80, 900),
                  ("HOME DEPOT", "Shopping & retail", "cogs_inventory", 3, 20, 400, True, True), ("PETRO-CANADA", "Fuel", "operating_expense", 5, 55, 160, True, True)],
        card_pool=[("HOME DEPOT", "Shopping & retail", "cogs_inventory", 6, 15, 520, True, True), ("CANADIAN TIRE", "Shopping & retail", "operating_expense", 1.5, 20, 300, True, True),
                   ("SHELL", "Fuel", "operating_expense", 3, 60, 130, True, True), ("TIM HORTONS", "Dining & coffee", "operating_expense", 8, 3, 22, True, True),
                   ("UBER* TRIP", "Transportation", "operating_expense", 0.3, 12, 40), ("ESSO", "Fuel", "operating_expense", 3, 50, 120, True, True)],
        personal_card=[("NETFLIX.COM", "Entertainment", "personal", 1, 16.49, 16.49), ("LCBO/RAO", "Shopping & retail", "personal", 1.5, 18, 90, True, True),
                       ("LONGOS", "Groceries", "personal", 2, 40, 180, True, True), ("SHOPPERS DRUG MART", "Health & pharmacy", "personal", 1, 8, 70, True, True)],
        chq_subs=[("ROGERS WIRELESS", "Utilities & telecom", "operating_expense", 112.4, 12, 0), ("INTACT INSURANCE", "Insurance", "operating_expense", 238.0, 5, 0)],
        card_subs=[("INTUIT *QUICKBOOKS", "Subscriptions & software", "operating_expense", 42.4, 9, 0), ("ADOBE *ACROBAT", "Subscriptions & software", "operating_expense", 16.94, 22, 0)],
        loans=[dict(desc="LEASE PMT FORD CREDIT CANADA", amt=612.35, day=1, cls="lease", nsf=0.05)],
        owner=dict(name="Dave Kowalski", draws=3, lo=500, hi=2800, contrib=0.15),
        gst=dict(freq="q", rate=0.07, desc=["CRA HST PAYMENT", ], refund=0.1),
        instal=dict(freq="q", amt=1850, desc=["CRA INSTALMENT PAYMENT", "BILL PMT CRA-ARC INSTALMENT"]),
        payroll=dict(kind="etransfer", step=7, anchor=4, emps=[("Tyler Murphy", D("540.00"), True)]),
        wcb=dict(freq="q", amt=410, desc="WSIB ONTARIO PAYMENT"), remit_desc=["CRA PAYROLL REMITTANCE"], bankfee=19.95, atm=1.5, vol=1,
        skip={("credit_card", 1, (2026, 1))}))
    # 2 bakery
    S.append(dict(
        id="ibiz02_boulangerie", btype="bakery_corp", prov="QC", city="Laval", lang="fr", start=(2025, 10), months=12,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=2100, full=0.7)), ("loc", 1, dict(open=8000, draw_p=0.35, rep_p=0.5))],
        cust=dict(n=4, lo=80, hi=1500, cos=["TRAITEUR LE FESTIN", "CPE LES PETITS LOUPS", "HOTEL BONAVENTURE"], kinds=[2, 2, 3, 3], person=0.4),
        proc=[dict(desc=lambda L: "MONERIS SOLUTIONS DEPOT" if L.rng.random() < .8 else "MONERIS DEP", p=0.85, lo=600, hi=2300, fee=0.0185, lag=1, billed=False, feedesc="", weekend=False),
              dict(desc=lambda L: "SQUARE INC PAYOUT", p=0.35, lo=120, hi=600, fee=0.026, lag=2, weekend=True)],
        chq_pool=[("GORDON FOOD SERVICE", "Groceries", "cogs_inventory", 5, 150, 2100), ("LALLEMAND INC", "Groceries", "cogs_inventory", 1.5, 300, 1900),
                  ("SYSCO MONTREAL", "Groceries", "cogs_inventory", 2, 120, 1400), ("MOULIN DE LA PERRIERE", "Groceries", "cogs_inventory", 2, 400, 1800),
                  ("EMBALLAGES MAURICE", "Shopping & retail", "operating_expense", 2, 90, 600), ("COUCHE-TARD", "Fuel", "operating_expense", 3, 45, 90, True, True)],
        card_pool=[("COSTCO WHOLESALE", "Shopping & retail", "cogs_inventory", 3, 80, 700, True, True), ("CANADIAN TIRE", "Shopping & retail", "operating_expense", 1, 20, 200, True, True),
                   ("STAPLES", "Shopping & retail", "operating_expense", 1, 15, 180, True, True), ("PETRO-CANADA", "Fuel", "operating_expense", 2, 60, 110, True, True)],
        personal_card=[("IGA EXTRA", "Groceries", "personal", 2, 30, 150, True, True), ("SAQ", "Shopping & retail", "personal", 1, 20, 90, True, True)],
        chq_subs=[("HYDRO-QUEBEC", "Utilities & telecom", "operating_expense", 640.0, 14, 0), ("GAZ METRO ENERGIR", "Utilities & telecom", "operating_expense", 205.0, 18, 0),
                  ("LOYER IMMEUBLES NORDIK", "Housing", "operating_expense", 3350.0, 1, 0), ("LA CAPITALE ASSURANCE", "Insurance", "operating_expense", 265.0, 6, 0),
                  ("VIDEOTRON AFFAIRES", "Utilities & telecom", "operating_expense", 139.9, 10, 0)],
        card_subs=[("GOOGLE *GSUITE", "Subscriptions & software", "operating_expense", 24.0, 3, 0), ("FACEBK *ADS", "Professional services", "operating_expense", 60.0, 20, 0)],
        loans=[dict(desc="PRET BDC DEBIT PREAUTORISE", amt=1180.0, day=15, cls="loan_payment", nsf=0.05), dict(desc="DESJARDINS CREDIT-BAIL EQUIPEMENT", amt=486.0, day=3, cls="lease")],
        owner=dict(name="Isabelle Bouchard", draws=2, lo=1200, hi=3800, contrib=0.1, shl=0.1),
        gst=dict(freq="q", rate=0.07, desc=["REVENU QUEBEC TPS/TVQ"], refund=0.0),
        payroll=dict(kind="direct", step=14, anchor=5, emps=[("Julie Roy", D("780.00"), True), ("Marc Gagnon", D("920.00"), True), ("Chloe Lavoie", D("430.00"), False), ("Anna Cormier", D("510.00"), False), ("Luc Pelletier", D("860.00"), True)]),
        wcb=dict(freq="q", amt=520, desc="CNESST COTISATION"), remit_desc=["CRA PAYROLL"], bankfee=29.0, atm=0.6, vol=1.1, nsfp=0.08))
    # 3 cafe
    S.append(dict(
        id="ibiz03_cafe", btype="coffee_shop_corp", prov="BC", city="Vancouver", lang="en", start=(2026, 1), months=9,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=1600, full=0.8))],
        cust=dict(n=1, lo=60, hi=500, cos=["WEWORK CATERING", "UBC FACULTY CLUB"], kinds=[3, 1, 3, 0], person=0.3),
        proc=[dict(desc=lambda L: f"SQUARE INC SQ *PAYOUT {L.rng.randint(1000000, 9999999)}", p=0.97, lo=380, hi=1500, fee=0.026, lag=1, weekend=True),
              dict(desc=lambda L: "DOORDASH INC", p=0.14, lo=120, hi=520, fee=0.25, lag=3)],
        chq_pool=[("49TH PARALLEL ROASTERS", "Groceries", "cogs_inventory", 3, 240, 900), ("SAPUTO DAIRY", "Groceries", "cogs_inventory", 4, 140, 420),
                  ("GFS CANADA", "Groceries", "cogs_inventory", 3, 100, 800), ("SUMMER FRESH BAKERY", "Groceries", "cogs_inventory", 5, 120, 380),
                  ("WESTERN PAPER", "Shopping & retail", "operating_expense", 1.5, 70, 400)],
        card_pool=[("COSTCO WHOLESALE", "Shopping & retail", "cogs_inventory", 3, 60, 500, True, True), ("SAVE ON FOODS", "Groceries", "cogs_inventory", 4, 30, 300, True, True),
                   ("AMZN MKTP CA", "Shopping & retail", "operating_expense", 2.5, 14, 160)],
        personal_card=[("STARBUCKS", "Dining & coffee", "personal", 2, 5, 14, True, True)],
        chq_subs=[("LANDLORD KITSILANO PROP", "Housing", "operating_expense", 4850.0, 1, 0), ("BC HYDRO", "Utilities & telecom", "operating_expense", 310.0, 11, 0),
                  ("TELUS BUSINESS", "Utilities & telecom", "operating_expense", 149.5, 20, 0), ("ICBC AUTOPLAN", "Insurance", "operating_expense", 180.0, 25, 0)],
        card_subs=[("SQUARE *SQ SOFTWARE", "Subscriptions & software", "operating_expense", 29.0, 6, 0), ("SPOTIFY", "Entertainment", "operating_expense", 17.99, 12, 0)],
        payroll=dict(kind="provider_full", step=14, anchor=10, emps=[("Emily Park", D("1050.00"), True), ("Josh Dhillon", D("890.00"), True), ("Annie Fraser", D("600.00"), False), ("Tuan Nguyen", D("640.00"), False)],
                     pdesc="WAGEPOINT PAYROLL", feedesc="WAGEPOINT FEE"),
        wcb=dict(freq="q", amt=290, desc="WORKSAFEBC"), gst=dict(freq="q", rate=0.04, desc=["CRA GST/PST BC"], refund=0.0), remit_desc=["CRA"],
        owner=dict(name="Emily Park", draws=1.5, lo=1500, hi=3500, etr_only=True), bankfee=24.0, atm=0.3, vol=1, nsfp=0.05))
    # 4 designer
    S.append(dict(
        id="ibiz04_designer", btype="freelance_graphic_designer_sole_prop", prov="ON", city="Toronto", lang="en", start=(2026, 2), months=8,
        accounts=[("chequing", 1), ("savings", 1, dict(p=0.8, lo=500, hi=3000, wd=0.2)), ("credit_card", 1, dict(first=500, full=0.5, annual_fee=6))],
        cust=dict(n=5, lo=400, hi=4800, cos=["BLUE HORIZON MEDIA INC", "CINEPLEX DIGITAL", "SICKKIDS FOUNDATION", "OXFORD GROUP"], kinds=[4, 0, 5, 0], person=0.3),
        chq_pool=[("PRESTO LOAD", "Transportation", "personal", 1.5, 20, 60), ("TD CANADA TRUST", "Fees & interest", "merchant_fees", 0.2, 5, 20)],
        card_pool=[("ADOBE *CREATIVE CLOUD", "Subscriptions & software", "operating_expense", 1, 79, 79), ("STAPLES", "Shopping & retail", "operating_expense", 0.8, 15, 150, True, True),
                   ("PAYPAL *FIGMA", "Subscriptions & software", "operating_expense", 1, 15, 15), ("STARBUCKS", "Dining & coffee", "operating_expense", 5, 5, 18, True, True),
                   ("UBER* TRIP", "Transportation", "personal", 2, 9, 35), ("UBER* EATS", "Dining & coffee", "personal", 2, 18, 55), ("COSTCO WHOLESALE", "Shopping & retail", "personal", 1, 40, 280, True, True),
                   ("LOBLAWS", "Groceries", "personal", 2, 30, 160, True, True), ("PAYPAL *SHUTTERSTOCK", "Subscriptions & software", "operating_expense", 0.4, 29, 99)],
        chq_subs=[("BELL MOBILITY", "Utilities & telecom", "personal", 85.0, 8, 0), ("ROGERS HOME INTERNET", "Utilities & telecom", "operating_expense", 94.0, 17, 0), ("LANDLORD E-TRF RENT", "Housing", "personal", 2150.0, 1, 0)],
        card_subs=[("DROPBOX*", "Subscriptions & software", "operating_expense", 14.99, 14, 0), ("GOOGLE *WORKSPACE", "Subscriptions & software", "operating_expense", 8.4, 3, 0), ("APPLE.COM/BILL", "Subscriptions & software", "operating_expense", 12.99, 22, 0)],
        gst=dict(freq="q", rate=0.10, desc=["CRA HST QUICK METHOD"], refund=0.0),
        instal=dict(freq="q", amt=1200, desc=["CRA INSTALMENT"]), owner=dict(name="Sarah MacDonald", draws=0.5, lo=400, hi=1500, etr_only=True),
        bankfee=6.0, atm=1.2, vol=1, skip={("savings", 1, (2026, 4))}))
    # 5 restaurant
    S.append(dict(
        id="ibiz05_restaurant", btype="restaurant_corp", prov="QC", city="Montreal", lang="mix", start=(2025, 12), months=8,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=3900, full=0.6)), ("credit_card", 2, dict(first=900, full=0.4, opening=300)), ("savings", 1, dict(p=0.3))],
        cust=dict(n=3, lo=250, hi=3000, cos=["BANQUET CORP EVENTS", "CABINET JUSTICE"], kinds=[2, 2, 4, 1], person=0.4),
        proc=[dict(desc=lambda L: "MONERIS DEPOT", p=0.99, lo=900, hi=3800, fee=0.0165, lag=1, weekend=True),
              dict(desc=lambda L: "UBER CANADA/UBEREATS", p=0.25, lo=180, hi=900, fee=0.26, lag=3, weekend=True),
              dict(desc=lambda L: "SKIPTHEDISHES PAYOUT", p=0.18, lo=130, hi=700, fee=0.24, lag=4, weekend=True),
              dict(desc=lambda L: "AMEX BANK OF CANADA MERCH", p=0.12, lo=200, hi=1100, fee=0.026, lag=2)],
        chq_pool=[("SYSCO MONTREAL", "Groceries", "cogs_inventory", 8, 220, 2900), ("GORDON FOOD SERVICE", "Groceries", "cogs_inventory", 4, 150, 1500),
                  ("POISSONNERIE NOUVEAU PALAIS", "Groceries", "cogs_inventory", 6, 140, 1600), ("BOUCHERIE JEAN TALON", "Groceries", "cogs_inventory", 5, 90, 1200),
                  ("LES FRUITS ET LEGUMES MARCHE", "Groceries", "cogs_inventory", 8, 70, 600), ("LABATT/MOLSON DISTRIB", "Groceries", "cogs_inventory", 3, 300, 1400),
                  ("SAQ INDUSTRIE", "Groceries", "cogs_inventory", 2, 400, 2200), ("BUANDERIE ECONO NET", "Other", "operating_expense", 3, 80, 280),
                  ("EXTERMINATION ABC", "Professional services", "operating_expense", 0.5, 120, 260)],
        card_pool1=[("COSTCO WHOLESALE", "Shopping & retail", "cogs_inventory", 4, 80, 800, True, True), ("ULINE CANADA", "Shopping & retail", "operating_expense", 1, 80, 600),
                    ("STAPLES", "Shopping & retail", "operating_expense", 1, 15, 220, True, True), ("PETRO-CANADA", "Fuel", "operating_expense", 2, 50, 100, True, True),
                    ("AMZN MKTP CA", "Shopping & retail", "operating_expense", 3, 12, 200), ("IGA EXTRA", "Groceries", "cogs_inventory", 5, 25, 250, True, True),
                    ("TIM HORTONS", "Dining & coffee", "operating_expense", 5, 4, 30, True, True), ("PAYPAL *MENUSOFT", "Subscriptions & software", "operating_expense", 1, 25, 25)],
        card_pool2=[("RESTAURANT DEPOT", "Groceries", "cogs_inventory", 3, 60, 500), ("METRO PLUS", "Groceries", "personal", 3, 30, 190, True, True), ("PHARMAPRIX", "Health & pharmacy", "personal", 1, 8, 60, True, True),
                    ("BILLETTERIE EVENTS", "Entertainment", "personal", 0.5, 40, 200)],
        chq_subs=[("LOYER 5000 ST-LAURENT", "Housing", "operating_expense", 6900.0, 1, 0), ("HYDRO-QUEBEC", "Utilities & telecom", "operating_expense", 1210.0, 16, 0), ("ENERGIR", "Utilities & telecom", "operating_expense", 410.0, 20, 0),
                  ("SOCAN LICENCE", "Subscriptions & software", "operating_expense", 88.0, 25, 0), ("INTACT ASSURANCE", "Insurance", "operating_expense", 920.0, 4, 0), ("LIGHTSPEED POS", "Subscriptions & software", "operating_expense", 189.0, 7, 0)],
        card_subs=[("MICROSOFT 365", "Subscriptions & software", "operating_expense", 16.4, 9, 0), ("OPENTABLE", "Subscriptions & software", "operating_expense", 249.0, 15, 0)],
        payroll=dict(kind="provider", step=14, anchor=6, emps=[(f"{a} {b}", D(str(w)), c) for (a, b, w, c) in
                     [("Gabriel", "Morin", 1180, True), ("Stephane", "Cyr", 960, True), ("Manon", "Hebert", 700, False), ("Luc", "Lavoie", 540, False), ("Fatima", "Ahmed", 610, False), ("Hassan", "Ahmed", 480, False), ("Kevin", "Chen", 420, False), ("Olga", "Kowalski", 380, False)]],
                     pdesc="CERIDIAN CANADA PAYROLL", feedesc="CERIDIAN SERVICE FEE"),
        wcb=dict(freq="m", amt=680, desc="CNESST QUEBEC"), gst=dict(freq="m", rate=0.10, desc=["REVENU QUEBEC TPS", "REVENU QUEBEC TVQ"], split=True),
        loans=[dict(desc="BDC PAD LOAN PAYMENT", amt=1420.0, day=14, cls="loan_payment", nsf=0.1), dict(desc="CREDIT-BAIL RESTO EQUIP", amt=845.0, day=7, cls="lease")],
        owner=dict(name="Mélanie Pelletier", draws=2, lo=1000, hi=5500, contrib=0.2, shl=0.2), instal=dict(freq="m", amt=1700, desc=["CRA PAYMENT CORP TAX", "RQ ACOMPTE PROVISIONNEL"]),
        remit_desc=["CRA PAYROLL SOURCE DEDUCTIONS"], bankfee=39.0, atm=3.0, vol=1.1, nsfp=0.1))
    # 6 trucker
    S.append(dict(
        id="ibiz06_trucking", btype="owner_operator_trucking_corp", prov="AB", city="Calgary", lang="en", start=(2025, 9), months=10,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=3100, full=0.4, annual_fee=9))],
        cust=dict(n=7, lo=1100, hi=6800, cos=["TFORCE FREIGHT", "CH ROBINSON CANADA", "TRANSX LTD", "DAY AND ROSS BROKERAGE", "MANITOULIN"], kinds=[0, 1, 9, 0], person=0.0),
        chq_pool=[("HUSKY", "Fuel", "operating_expense", 9, 220, 780, True, True), ("FLYING J", "Fuel", "operating_expense", 5, 200, 700), ("CO-OP CARDLOCK", "Fuel", "operating_expense", 5, 180, 640),
                  ("PETRO-CANADA FLEET", "Fuel", "operating_expense", 3, 150, 600), ("KENWORTH CALGARY", "Shopping & retail", "operating_expense", 1.5, 120, 4800),
                  ("FOUNTAIN TIRE", "Shopping & retail", "operating_expense", 0.7, 400, 2600), ("BRIDGE TOLL AUTH", "Transportation", "operating_expense", 1, 20, 90)],
        card_pool=[("TA TRAVEL CENTRE", "Dining & coffee", "operating_expense", 6, 12, 45), ("TIM HORTONS", "Dining & coffee", "operating_expense", 8, 3, 18, True, True), ("PILOT TRAVEL", "Fuel", "operating_expense", 3, 80, 400),
                   ("UNIVERSAL HOTEL", "Travel", "operating_expense", 1, 120, 220), ("CAT SCALE", "Transportation", "operating_expense", 6, 11, 16), ("INTERSTATE DIESEL EXHAUST", "Fuel", "operating_expense", 1, 40, 120),
                   ("MCDONALD'S", "Dining & coffee", "operating_expense", 4, 8, 22, True, True)],
        personal_card=[("SOBEYS", "Groceries", "personal", 2, 40, 190, True, True), ("WALMART", "Shopping & retail", "personal", 1.5, 20, 220, True, True)],
        chq_subs=[("INTACT COMMERCIAL TRUCK INS", "Insurance", "operating_expense", 1360.0, 3, 0), ("TELUS MOBILITY", "Utilities & telecom", "operating_expense", 128.0, 10, 0), ("DAT LOAD BOARD", "Subscriptions & software", "operating_expense", 149.0, 18, 0)],
        card_subs=[("MOTIVE ELD", "Subscriptions & software", "operating_expense", 39.0, 4, 0)],
        loans=[dict(desc="PACCAR FINANCIAL TRUCK LEASE", amt=2845.5, day=1, cls="lease", nsf=0.1), dict(desc="TRAILER LOAN BMO PAD", amt=910.0, day=20, cls="loan_payment")],
        gst=dict(freq="q", rate=0.03, desc=["CRA GST34 PAYMENT"], refund=0.2), payroll=dict(kind="cheque", step=14, anchor=7, emps=[("Curtis Johal", D("1320.00"), True)]),
        wcb=dict(freq="q", amt=395, desc="WCB ALBERTA"), remit_desc=["CRA PAYROLL REMIT"], owner=dict(name="Curtis Johal", draws=2, lo=1500, hi=4000, contrib=0.05),
        instal=dict(freq="q", amt=2200, desc=["CRA CORPORATE INSTALMENT"]), bankfee=32.0, atm=0.5, vol=1, nsfp=0.1))
    # 7 contractor
    S.append(dict(
        id="ibiz07_contractor", btype="renovation_contractor_corp", prov="ON", city="Ottawa", lang="en", start=(2025, 11), months=11,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=4200, full=0.5)), ("loc", 1, dict(open=15000, draw_p=0.5, rep_p=0.45, apr=0.0845))],
        cust=dict(n=5, lo=1800, hi=24000, skew=2.5, cos=["MINTO COMMUNITIES", "ORLEANS HOMEOWNER", "ROYAL LEPAGE RENO", "CITY OF OTTAWA"], kinds=[3, 3, 4, 0], person=0.7),
        chq_pool=[("TAIGA BUILDING PRODUCTS", "Shopping & retail", "cogs_inventory", 3, 300, 5200), ("ROCKWOOL / DOMTAR LUMBER", "Shopping & retail", "cogs_inventory", 2, 250, 3100), ("EMCO OTTAWA", "Shopping & retail", "cogs_inventory", 2, 150, 2400),
                  ("EQUIPMENT RENTAL SUNBELT", "Shopping & retail", "operating_expense", 1.5, 120, 900), ("CITY OF OTTAWA PERMITS", "Government & taxes", "operating_expense", 0.8, 180, 1400), ("PETRO-CANADA", "Fuel", "operating_expense", 6, 80, 190, True, True)],
        card_pool=[("HOME DEPOT", "Shopping & retail", "cogs_inventory", 14, 18, 1100, True, True), ("RONA", "Shopping & retail", "cogs_inventory", 5, 25, 700, True, True), ("LOWES", "Shopping & retail", "cogs_inventory", 3, 25, 500, True, True),
                   ("TIM HORTONS", "Dining & coffee", "operating_expense", 12, 4, 30, True, True), ("ULTRAMAR", "Fuel", "operating_expense", 4, 70, 160, True, True), ("DISCOUNT CAR RENTAL", "Transportation", "operating_expense", 0.3, 120, 300)],
        personal_card=[("GALAXY CINEMAS", "Entertainment", "personal", 0.5, 20, 60), ("LOBLAWS", "Groceries", "personal", 2, 40, 210, True, True)],
        chq_subs=[("INTACT COMMERCIAL GL", "Insurance", "operating_expense", 790.0, 5, 0), ("BELL BUSINESS", "Utilities & telecom", "operating_expense", 210.0, 9, 0), ("PROCORE / BUILDERTREND", "Subscriptions & software", "operating_expense", 135.0, 13, 0)],
        card_subs=[("MICROSOFT 365 BUS", "Subscriptions & software", "operating_expense", 15.6, 3, 0)],
        loans=[dict(desc="LEASE - TORONTO DOMINION AUTO", amt=1021.0, day=15, cls="lease"), dict(desc="BDC TERM LOAN PRE-AUTH", amt=2200.0, day=1, cls="loan_payment", nsf=0.08)],
        payroll=dict(kind="provider", step=7, anchor=2, emps=[("Josh Campbell", D("880.00"), True), ("Sandeep Singh", D("930.00"), True), ("Ravi Patel", D("760.00"), False), ("Brandon Fraser", D("690.00"), False)], pdesc="ADP CANADA PAYROLL", feedesc="ADP SERVICE CHG"),
        extra=lambda L, ym, f: [L.add("chequing", L.day(ym, True), -L.money(900, 7500), r_, "Other", "subcontractor", True) for r_ in
                                [L.etr_out(L.name()) for _ in range(poisson(L.rng, 4))]] and None,
        wcb=dict(freq="q", amt=1290, desc="WSIB PREMIUM PAYMENT"), gst=dict(freq="q", rate=0.07, desc=["CRA HST REMITTANCE"], refund=0.05), remit_desc=["CRA PAYROLL DEDUCTIONS", "BILL PMT CRA"],
        owner=dict(name="Kevin Thompson", draws=1.5, lo=2000, hi=6000, contrib=0.1, shl=0.3), instal=dict(freq="m", amt=1900, desc=["CRA CORP TAX INSTALMENT"]), bankfee=45.0, atm=0.7, vol=1, nsfp=0.1))
    # 8 salon
    S.append(dict(
        id="ibiz08_salon", btype="hair_salon_sole_prop", prov="QC", city="Quebec", lang="fr", start=(2026, 2), months=7,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=650, full=0.55))],
        cust=dict(n=14, lo=25, hi=180, skew=1.2, cos=[], kinds=[9, 0, 0, 2], person=0.97),
        proc=[dict(desc=lambda L: "SQUARE INC PAYOUT", p=0.65, lo=150, hi=700, fee=0.0265, lag=1)],
        chq_pool=[("DISTRIBUTION LOREAL PRO", "Shopping & retail", "cogs_inventory", 1.5, 140, 800), ("BEAUTY SYSTEMS GROUP", "Shopping & retail", "cogs_inventory", 1.2, 60, 400)],
        card_pool=[("SALLY BEAUTY", "Shopping & retail", "cogs_inventory", 1.5, 20, 180, True, True), ("DOLLARAMA", "Shopping & retail", "operating_expense", 1.5, 5, 40, True, True), ("PHARMAPRIX", "Health & pharmacy", "personal", 1, 6, 55, True, True),
                   ("TIM HORTONS", "Dining & coffee", "operating_expense", 4, 3, 14, True, True), ("IGA", "Groceries", "personal", 3, 25, 130, True, True)],
        chq_subs=[("LOYER PLACE SAINTE-FOY", "Housing", "operating_expense", 1480.0, 1, 0), ("HYDRO-QUEBEC", "Utilities & telecom", "operating_expense", 118.0, 15, 0), ("VIDEOTRON", "Utilities & telecom", "operating_expense", 94.0, 21, 0), ("DESJARDINS ASSURANCE GEN", "Insurance", "operating_expense", 95.0, 8, 0)],
        card_subs=[("FRESHA / SQUARE APPT", "Subscriptions & software", "operating_expense", 39.0, 11, 0)],
        extra=lambda L, ym, f: [L.add("chequing", L.day(ym, True, 1, 5), L.money(300, 450), L.etr_in(L.name()), "Income", "customer_receipt") for _ in range(2 if True else 0)] and None,
        gst=dict(freq="q", rate=0.10, desc=["REVENU QUEBEC TPS/TVQ"], refund=0.0), instal=dict(freq="q", amt=640, desc=["REVENU QUEBEC ACOMPTE PROV.", "CRA-ARC ACOMPTE"]),
        owner=dict(name="Annie Lavoie", draws=3, lo=300, hi=1100, etr_only=True), bankfee=11.95, atm=2.0, vol=1, skip={("credit_card", 1, (2026, 3))}))
    # 9 physio clinic
    S.append(dict(
        id="ibiz09_physio", btype="physiotherapy_clinic_corp", prov="MB", city="Winnipeg", lang="en", start=(2025, 12), months=9,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=1100, full=0.85)), ("savings", 1, dict(p=0.6, lo=1000, hi=6000))],
        cust=dict(n=18, lo=60, hi=240, skew=1.3, cos=["MANITOBA PUBLIC INSURANCE", "WCB OF MANITOBA"], kinds=[8, 1, 1, 0], person=0.9),
        proc=[dict(desc=lambda L: "MONERIS DEPOSIT", p=0.9, lo=300, hi=1700, fee=0.0165, lag=1, billed=True, feedesc="MONERIS MERCH FEE"),
              dict(desc=lambda L: "SUN LIFE ASSURANCE CLM", p=0.18, lo=300, hi=2600, fee=0.0, lag=0),
              dict(desc=lambda L: "MANULIFE FINANCIAL HEALTH", p=0.15, lo=200, hi=1900, fee=0.0, lag=0),
              dict(desc=lambda L: "GREAT-WEST LIFE CLAIMS", p=0.1, lo=200, hi=1500, fee=0.0, lag=0)],
        chq_pool=[("CANADIAN PHYSIO SUPPLY", "Shopping & retail", "cogs_inventory", 1, 80, 900), ("PREMIER MEDICAL EQUIP", "Shopping & retail", "operating_expense", 0.6, 90, 1200), ("LAUNDRY PURE LINENS", "Other", "operating_expense", 2, 50, 140)],
        card_pool=[("STAPLES", "Shopping & retail", "operating_expense", 1.5, 15, 200, True, True), ("COSTCO WHOLESALE", "Shopping & retail", "operating_expense", 1, 40, 350, True, True), ("CPA MANITOBA", "Education", "operating_expense", 0.3, 150, 700),
                   ("PHYSIOTHERAPY ASSOC CONF", "Education", "operating_expense", 0.2, 300, 900), ("SAFEWAY", "Groceries", "personal", 2, 30, 170, True, True)],
        chq_subs=[("ST JAMES MEDICAL REALTY", "Housing", "operating_expense", 5200.0, 1, 0), ("MANITOBA HYDRO", "Utilities & telecom", "operating_expense", 340.0, 17, 0), ("BELL MTS", "Utilities & telecom", "operating_expense", 198.0, 12, 0),
                  ("CMPA PROFESSIONAL LIABILITY", "Insurance", "operating_expense", 210.0, 22, 0), ("JANE APP", "Subscriptions & software", "operating_expense", 219.0, 3, 0)],
        card_subs=[("GOOGLE *WORKSPACE", "Subscriptions & software", "operating_expense", 28.8, 5, 0)],
        payroll=dict(kind="direct", step=14, anchor=8, emps=[("Nicole Friesen", D("1310.00"), True), ("Amanda Wong", D("1090.00"), True), ("Priya Singh", D("760.00"), True), ("Mohamed Ahmed", D("530.00"), False)]),
        wcb=dict(freq="q", amt=240, desc="WORKERS COMP BOARD MB"), gst=dict(freq="q", rate=0.003, desc=["CRA GST/HST RETURN"], refund=0.0), remit_desc=["CRA PAYROLL", "RECEIVER GEN PAYROLL REMIT"],
        loans=[dict(desc="SHAREHOLDER LOAN REPAYMENT", amt=2000.0, day=28, cls="shareholder_loan"), dict(desc="RBC EQUIPMENT FINANCING", amt=1175.0, day=10, cls="loan_payment")],
        owner=dict(name="Nicole Friesen", draws=1.5, lo=2500, hi=7000, contrib=0.05, shl=0.15), instal=dict(freq="m", amt=1450, desc=["CRA CORP INSTALMENT"]), bankfee=28.0, atm=0.2, vol=1))
    # 10 ecommerce
    S.append(dict(
        id="ibiz10_ecommerce", btype="shopify_retailer_corp", prov="NS", city="Halifax", lang="en", start=(2025, 12), months=8,
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=5200, full=0.35, annual_fee=11)), ("credit_card", 2, dict(first=1200, full=0.6, opening=400))],
        proc=[dict(desc=lambda L: "SHOPIFY PAYMENTS", p=0.8, lo=180, hi=2100, fee=0.0295, lag=2, weekend=False, chargeback=0.3),
              dict(desc=lambda L: "PAYPAL TRANSFER", p=0.3, lo=60, hi=520, fee=0.036, lag=1, weekend=False),
              dict(desc=lambda L: "AMAZON.CA SELLER PAYMENT", p=0.12, lo=700, hi=3900, fee=0.15, lag=0)],
        chq_pool=[("CANADA POST", "Transportation", "operating_expense", 6, 12, 190), ("PUROLATOR", "Transportation", "operating_expense", 2, 40, 420), ("ALIBABA.COM SUPPLIER WIRE", "Shopping & retail", "cogs_inventory", 1.5, 800, 5600)],
        card_pool1=[("FACEBK *ADS", "Professional services", "operating_expense", 14, 20, 330), ("GOOGLE *ADS", "Professional services", "operating_expense", 8, 15, 230), ("UPS*", "Transportation", "operating_expense", 3, 18, 120),
                    ("UNIPAK / ULINE", "Shopping & retail", "operating_expense", 1.5, 40, 600), ("SHOPIFY*", "Subscriptions & software", "operating_expense", 1, 105, 105), ("APPS *KLAVIYO", "Subscriptions & software", "operating_expense", 1, 120, 245),
                    ("ALIEXPRESS", "Shopping & retail", "cogs_inventory", 2, 20, 380), ("AMZN MKTP CA", "Shopping & retail", "cogs_inventory", 4, 12, 220)],
        card_pool2=[("SOBEYS", "Groceries", "personal", 3, 25, 160, True, True), ("NSLC", "Shopping & retail", "personal", 1, 15, 80, True, True), ("SPOTIFY", "Entertainment", "personal", 1, 11.99, 11.99), ("CANADIAN TIRE", "Shopping & retail", "personal", 1, 15, 160, True, True)],
        chq_subs=[("NS POWER", "Utilities & telecom", "operating_expense", 188.0, 19, 0), ("EASTLINK BUSINESS", "Utilities & telecom", "operating_expense", 109.0, 8, 0), ("WAREHOUSE RENT QUINPOOL", "Housing", "operating_expense", 1950.0, 1, 0), ("ECONOMICAL INS", "Insurance", "operating_expense", 133.0, 6, 0)],
        card_subs=[("GSUITE_EASTCOAST", "Subscriptions & software", "operating_expense", 14.4, 7, 0), ("ZOOM.US", "Subscriptions & software", "operating_expense", 19.99, 15, 0)],
        payroll=dict(kind="etransfer", step=14, anchor=9, emps=[("Karen MacDonald", D("620.00"), True), ("Liam Murphy", D("480.00"), False)]),
        gst=dict(freq="q", rate=0.08, desc=["CRA HST NS REMITTANCE"], refund=0.2), remit_desc=["CRA PAYROLL"], wcb=dict(freq="q", amt=95, desc="WCB NOVA SCOTIA"),
        owner=dict(name="Olga Kowalski", draws=1.5, lo=800, hi=3500, etr_only=True, contrib=0.2, shl=0.15), bankfee=19.0, atm=0.2, vol=1, nsfp=0.05))
    # 11 landscaping
    S.append(dict(
        id="ibiz11_landscaping", btype="landscaping_snow_removal_sole_prop", prov="AB", city="Edmonton", lang="en", start=(2025, 9), months=12,
        season=[1.0, 0.8, 0.4, 0.7, 1.1, 1.3, 1.3, 1.3, 1.1, 0.8, 0.5, 1.0],
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=900, full=0.5))],
        cust=dict(n=11, lo=90, hi=2800, cos=["GREENVIEW HOA", "EDMONTON CONDO CORP 3321", "STRATHCONA COUNTY"], kinds=[6, 2, 1, 2], person=0.85, refund=0.1),
        chq_pool=[("CO-OP GAS BAR", "Fuel", "operating_expense", 5, 60, 190, True, True), ("SHELL", "Fuel", "operating_expense", 3, 60, 170, True, True), ("SUNBELT RENTALS", "Shopping & retail", "operating_expense", 0.8, 100, 1200),
                  ("PLANT WORLD NURSERY", "Shopping & retail", "cogs_inventory", 1.5, 100, 2100), ("WESTERN SALT & SAND", "Shopping & retail", "cogs_inventory", 1, 200, 1600), ("KUBOTA CENTRE", "Shopping & retail", "capital_purchase", 0.2, 3500, 26000)],
        card_pool=[("HOME DEPOT", "Shopping & retail", "cogs_inventory", 4, 15, 520, True, True), ("CANADIAN TIRE", "Shopping & retail", "operating_expense", 1.5, 15, 330, True, True), ("TIM HORTONS", "Dining & coffee", "operating_expense", 8, 3, 20, True, True),
                   ("PETRO-CANADA", "Fuel", "operating_expense", 4, 60, 160, True, True), ("MCDONALD'S", "Dining & coffee", "personal", 2, 7, 21, True, True), ("SAFEWAY", "Groceries", "personal", 2, 30, 150, True, True)],
        chq_subs=[("TELUS MOBILITY", "Utilities & telecom", "operating_expense", 156.0, 13, 0), ("INTACT INSURANCE TRUCK", "Insurance", "operating_expense", 290.0, 2, 0), ("STORAGE YARD RENT", "Housing", "operating_expense", 450.0, 1, 0)],
        card_subs=[("JOBBER SOFTWARE", "Subscriptions & software", "operating_expense", 49.0, 17, 0)],
        payroll=dict(kind="etransfer", step=7, anchor=6, emps=[("Tuan Nguyen", D("480.00"), False), ("Brandon Cormier", D("520.00"), False), ("Hassan Ahmed", D("450.00"), False)]),
        gst=dict(freq="q", rate=0.06, desc=["CRA GST REMITTANCE"], refund=0.0), instal=dict(freq="q", amt=900, desc=["CRA INSTALMENT"]), remit_desc=["CRA PAYROLL"],
        loans=[dict(desc="TRUCK LOAN SCOTIABANK", amt=765.0, day=22, cls="loan_payment", nsf=0.08)], wcb=dict(freq="q", amt=205, desc="WCB-ALBERTA"),
        owner=dict(name="Ryan Fraser", draws=2.5, lo=600, hi=3000), bankfee=17.0, atm=1.5, vol=1, skip={("chequing", 1, (2026, 4))}))
    # 12 farm
    S.append(dict(
        id="ibiz12_farm", btype="grain_farm_corp", prov="SK", city="Saskatoon", lang="en", start=(2025, 8), months=12,
        season=[0.5, 0.5, 0.7, 1.2, 1.5, 1.2, 1.0, 1.4, 1.6, 1.2, 0.6, 0.5],
        accounts=[("chequing", 1), ("credit_card", 1, dict(first=1900, full=0.5)), ("loc", 1, dict(open=60000, draw_p=0.6, rep_p=0.3, apr=0.0795))],
        cust=dict(n=1.3, lo=3000, hi=62000, skew=3, cos=["VITERRA INC", "RICHARDSON PIONEER", "PARRISH & HEIMBECKER", "CARGILL LIMITED"], kinds=[0, 2, 7, 0], person=0.0),
        chq_pool=[("FARM CREDIT CANADA", "Fees & interest", "operating_expense", 0.0, 1, 1), ("NUTRIEN AG SOLUTIONS", "Shopping & retail", "cogs_inventory", 2, 800, 28000), ("CO-OP AGRO CENTRE", "Shopping & retail", "cogs_inventory", 2, 300, 12000),
                  ("BAYER CROPSCIENCE", "Shopping & retail", "cogs_inventory", 0.7, 2500, 18000), ("CO-OP CARDLOCK DIESEL", "Fuel", "operating_expense", 4, 400, 3600, True, True), ("JOHN DEERE FINANCIAL PARTS", "Shopping & retail", "operating_expense", 1, 120, 5200),
                  ("SASKPOWER", "Utilities & telecom", "operating_expense", 1, 160, 920), ("SASKENERGY", "Utilities & telecom", "operating_expense", 0.8, 60, 480)],
        card_pool=[("CANADIAN TIRE", "Shopping & retail", "operating_expense", 2, 20, 420, True, True), ("SOBEYS", "Groceries", "personal", 3, 40, 260, True, True), ("TIM HORTONS", "Dining & coffee", "operating_expense", 4, 5, 35, True, True),
                   ("PETRO-CANADA", "Fuel", "operating_expense", 3, 70, 220, True, True), ("PLAINS FEED & SEED", "Shopping & retail", "operating_expense", 1.5, 40, 600)],
        chq_subs=[("SASKTEL BUSINESS", "Utilities & telecom", "operating_expense", 176.0, 11, 0), ("SGI CROP INSURANCE", "Insurance", "operating_expense", 1450.0, 28, 0)],
        loans=[dict(desc="FCC LOAN PAYMENT", amt=6850.0, day=25, cls="loan_payment", nsf=0.04), dict(desc="CASE IH FINANCIAL LEASE", amt=2315.0, day=5, cls="lease"), dict(desc="LAND PAYMENT TO K. FRIESEN", amt=3000.0, day=1, cls="shareholder_loan")],
        payroll=dict(kind="cheque", step=14, anchor=4, emps=[("Curtis Friesen", D("1450.00"), False), ("Josh Dhillon", D("900.00"), False)]),
        gst=dict(freq="q", rate=0.02, desc=["CRA GST RETURN PAYMENT"], refund=0.5), wcb=dict(freq="q", amt=330, desc="WCB SASK"), remit_desc=["CRA PAYROLL"],
        owner=dict(name="Gabriel Friesen", draws=1.5, lo=3000, hi=9000, contrib=0.1, shl=0.3), instal=dict(freq="q", amt=3800, desc=["CRA CORP TAX INSTALMENT"]), bankfee=35.0, atm=0.5, vol=1, nsfp=0.02,
        extra=lambda L, ym, f: ([L.add("chequing", L.day(ym, True), L.money(3000, 18000), "AGRICULTURE CANADA AGRISTABILITY", "Government & taxes", "tax_refund")] if L.rng.random() < 0.08 else None) and None))
    return S


def main():
    rng_master = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    all_rows, meta = [], {"seed": SEED, "sign_convention": "chequing/savings neg=out; credit_card/loc neg=charge/draw, pos=payment/refund/repay",
                          "notes": "Own-account legs (card payments, savings, LOC) use biz_class operating_expense/loc_draw_repay; savings interest = Income+operating_expense.",
                          "ledgers": {}}
    for sp in specs():
        sp.setdefault("vol", 1)
        sp["skip"] = set(sp.get("skip", ()))
        sp["accounts"] = [tuple(a) for a in sp["accounts"]]
        rng = random.Random(rng_master.randint(0, 2 ** 31))
        L = build(sp, rng)
        cnt = Counter(x["pair_group_id"] for x in L.rows if x["pair_group_id"])
        L.rows = [x for x in L.rows if not x["pair_group_id"] or cnt[x["pair_group_id"]] == 2]
        L.rows.sort(key=lambda x: (x["account_id"], x["posted_date"]))
        all_rows += L.rows
        meta["ledgers"][sp["id"]] = dict(business_type=sp["btype"], province=sp["prov"], lang=sp["lang"], rows=len(L.rows),
                                         accounts={a: sum(1 for x in L.rows if x["account_id"] == a) for a in sorted({x["account_id"] for x in L.rows})},
                                         months=[f"{y}-{m:02d}" for y, m in L.months])
    with open(OUT / "ledgers.jsonl", "w", encoding="utf-8") as fh:
        for r in all_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta["category_counts"] = Counter(r["category"] for r in all_rows)
    meta["biz_class_counts"] = Counter(r["biz_class"] for r in all_rows)
    meta["total_rows"] = len(all_rows)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v["rows"] for k, v in meta["ledgers"].items()}))
    print(dict(meta["category_counts"]))
    print(dict(meta["biz_class_counts"]))


if __name__ == "__main__":
    main()
