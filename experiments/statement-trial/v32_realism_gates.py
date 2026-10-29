#!/usr/bin/env python3
"""Independent arithmetic gates for published synthetic household worlds.

This module intentionally consumes only the published artifact formats. It has
no imports from the statement-trial generator or verifier.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import re
import statistics
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Callable

import yaml


def _no_float(_: str) -> Any:
    raise ValueError("JSON floating-point numbers are forbidden")


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f, parse_float=_no_float, parse_constant=_no_float)


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    yield json.loads(line, parse_float=_no_float, parse_constant=_no_float)
                except (ValueError, json.JSONDecodeError) as e:
                    raise ValueError(f"{path.name}:{n}: invalid published JSON") from e


def dec(x: Any) -> Decimal:
    if not isinstance(x, str):
        raise ValueError("money/rates must be JSON strings")
    try:
        return Decimal(x)
    except InvalidOperation as e:
        raise ValueError("invalid decimal string") from e


MINOR_UNITS = {"CAD": 2, "USD": 2, "MXN": 2, "EUR": 2, "GBP": 2, "JPY": 0, "KWD": 3}
CATEGORY_BANDS = {
    "groceries": (1, 600), "restaurants": (2, 400), "coffee": (1, 40), "fuel": (10, 200),
    "transit": (2, 200), "utilities": (15, 600), "telecom": (15, 300), "subscriptions": (1, 100),
    "housing": (400, 6000), "insurance": (15, 900), "pharmacy": (2, 400), "retail": (1, 2500),
    "travel": (10, 6000), "fees": (Decimal("0.50"), 150),
}
CATEGORY_ALIASES = {"health_pharmacy": "pharmacy", "shopping_retail": "retail", "subscriptions_software": "subscriptions"}
PERSONA_BANDS = {"quiet": (0, 25), "typical": (5, 60), "ordinary": (5, 60), "busy": (20, 120), "very_busy": (40, 220)}


def _observed_holidays(year: int) -> set[dt.date]:
    """Canadian federal statutory holidays, including observed fixed-date days."""
    def nth_weekday(month: int, weekday: int, n: int) -> dt.date:
        days = [d for d in range(1, calendar.monthrange(year, month)[1] + 1) if dt.date(year, month, d).weekday() == weekday]
        return dt.date(year, month, days[n - 1])
    def last_weekday(month: int, weekday: int) -> dt.date:
        days = [d for d in range(1, calendar.monthrange(year, month)[1] + 1) if dt.date(year, month, d).weekday() == weekday]
        return dt.date(year, month, days[-1])
    def observed(d: dt.date, occupied: set[dt.date]) -> dt.date:
        if d.weekday() == 5: d += dt.timedelta(days=2)
        elif d.weekday() == 6: d += dt.timedelta(days=1)
        while d.weekday() >= 5 or d in occupied:
            d += dt.timedelta(days=1)
        return d
    easter = _easter(year)
    victoria = max(dt.date(year, 5, d) for d in range(18, 25) if dt.date(year, 5, d).weekday() == 0)
    fixed = [dt.date(year, 1, 1), dt.date(year, 7, 1), dt.date(year, 9, 30),
             dt.date(year, 11, 11), dt.date(year, 12, 25), dt.date(year, 12, 26)]
    days={easter-dt.timedelta(days=2),victoria,nth_weekday(9,0,1),nth_weekday(10,0,2)}
    for holiday in fixed:
        if holiday.weekday()>=5 or holiday in days:
            days.add(observed(holiday,days))
        else:
            days.add(holiday)
    return days


def _easter(y: int) -> dt.date:
    a=y%19; b=y//100; c=y%100; d=b//4; e=b%4; f=(b+8)//25; g=(b-f+1)//3
    h=(19*a+b-d-g+15)%30; i=c//4; k=c%4; l=(32+2*e+2*i-h-k)%7; m=(a+11*h+22*l)//451
    month=(h+l-7*m+114)//31; day=(h+l-7*m+114)%31+1
    return dt.date(y, month, day)


def business_day(d: dt.date) -> bool:
    return d.weekday() < 5 and d not in _observed_holidays(d.year)


def business_lag(a: dt.date, b: dt.date) -> int:
    if b < a: return -business_lag(b, a)
    n=0; cur=a
    while cur < b:
        cur += dt.timedelta(days=1)
        if business_day(cur): n += 1
    return n


class Context:
    def __init__(self, root: Path, profiles: Path | None):
        self.root=root; self.profiles=profiles
        self.plan=read_json(root/"plan.json")
        self.summary=read_json(root/"build_summary.json")
        self.receipt=read_json(root/"build_receipt.json")
        self.households=sorted((root/"households").iterdir())
        self.edge_catalog=yaml.safe_load((root/"edge_cases.yaml").read_text(encoding="utf-8"))
        self.edge_ids={e.get("id"):e for e in self.edge_catalog.get("entries", []) if isinstance(e,dict)}
        self.rows=0; self.cuts=[]; self.accounts={}; self.worlds={}; self.household_paths={}; self.exempt_scopes={}
        self.recompute_mismatches={"account_months":[],"daily_balances":[],"cycles":[]}
        self._balance_audits={}
        self._load()

    def _load(self) -> None:
        # Process each household as the streaming boundary; only one ledger is resident at once.
        for hp in self.households:
            if not hp.is_dir(): continue
            wid=hp.name; w=read_json(hp/"world.json"); self.worlds[wid]=w; self.household_paths[wid]=hp
            acc={a["id"]:a for a in w.get("accounts",[])}
            self.accounts.update(acc)
            self.rows += sum(1 for _ in read_jsonl(hp/"ledger.jsonl"))
            self.cuts.extend(read_jsonl(hp/"cuts.jsonl"))

    def iter_house_rows(self):
        """Yield rows from one household at a time; callers must release each list."""
        for hid, hp in self.household_paths.items():
            rows=[]
            for row in read_jsonl(hp/"ledger.jsonl"):
                row["_account"] = self.accounts.get(row.get("account"), {})
                rows.append(row)
            yield hid, rows

    def iter_rows(self):
        for _, rows in self.iter_house_rows():
            yield from rows

    def iter_house_file(self, hid: str, name: str):
        path = self.household_paths[hid] / name
        if path.is_file():
            yield from read_jsonl(path)

    def derived(self, hid: str, name: str) -> list[dict]:
        return list(self.iter_house_file(hid, name))

    def split(self, hid: str) -> str:
        world = self.worlds[hid]
        return str(world.get("split", world.get("base_split", "unknown")))

    def balance_audit(self, hid: str) -> dict:
        if hid in self._balance_audits:
            return self._balance_audits[hid]
        rows = list(read_jsonl(self.household_paths[hid] / "ledger.jsonl"))
        by_account: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            by_account[row["account"]].append(row)
        daily: dict[tuple[str, str], Decimal] = {}
        month_end: dict[tuple[str, str], Decimal] = {}
        declared = {account['id'] for account in self.worlds[hid]['accounts']}
        if set(by_account) - declared:
            raise ValueError('undeclared_ledger_account')
        # Explicit openings carry through the active life of empty accounts too.
        # Never require a fabricated posting to make a zero-row account auditable.
        for account in self.worlds[hid]['accounts']:
            aid = account['id']
            account_rows = by_account.get(aid, [])
            account_rows.sort(key=lambda r: (r["post_date"], str(r.get("posting_sequence", r["id"]))))
            first = account_rows[0] if account_rows else None
            account=self.accounts.get(aid,{})
            product=_product(account)
            balance_sign=Decimal(-1) if product in {"credit_card","loc","heloc"} else Decimal(1)
            if first is None and (not isinstance(account.get('opening'), str) or not account.get('open_date')):
                raise ValueError('empty_account_requires_explicit_opening_and_date')
            opening = dec(account["opening"]) if isinstance(account.get("opening"),str) else dec(first["balance"])-balance_sign*dec(first["amount"])
            running = opening
            row_by_date=defaultdict(list)
            for row in account_rows:
                running += balance_sign*dec(row["amount"])
                if running != dec(row["balance"]):
                    self.recompute_mismatches["daily_balances"].append(row["id"])
                date = dt.date.fromisoformat(row["post_date"])
                row_by_date[date].append(row)
            start=dt.date.fromisoformat(account.get("open_date") or first["post_date"])
            end=dt.date.fromisoformat(account.get("close_date") or self.worlds[hid]["end"])
            running=opening
            date=start
            while date<=end:
                for row in row_by_date.get(date,[]): running+=balance_sign*dec(row["amount"])
                daily[(aid,date.isoformat())]=running
                month_end[(aid,date.strftime("%Y-%m"))]=running
                date+=dt.timedelta(days=1)
        for record in self.derived(hid, "daily_balances.jsonl"):
            key = (record["account"], record["date"])
            expected = daily.get(key)
            if expected is None or expected != dec(record["closing_balance"]):
                self.recompute_mismatches["daily_balances"].append(f"{record['account']}:{record['date']}")
        published_daily={(r["account"],r["date"]) for r in self.derived(hid,"daily_balances.jsonl")}
        for key in daily:
            if key not in published_daily:
                self.recompute_mismatches["daily_balances"].append(f"{key[0]}:{key[1]}")
        for record in self.derived(hid, "account_months.jsonl"):
            key = (record["account"], record["month"])
            expected = month_end.get(key)
            if expected is not None and expected != dec(record["closing_balance"]):
                self.recompute_mismatches["account_months"].append(record["id"])
            row_lookup={r["id"]:r for r in by_account.get(record["account"],[])}
            for row_id in record.get("txn_ids", []):
                row = row_lookup.get(row_id)
                if row is not None and row["post_date"][:7] != record["month"]:
                    self.recompute_mismatches["account_months"].append(record["id"])
                    break
        for cycle in self.derived(hid, "cycles.jsonl"):
            end = dt.date.fromisoformat(cycle["period_end"])
            expected = daily.get((cycle["account"],end.isoformat()))
            if expected is not None:
                if expected != dec(cycle["closing_owed_balance"]):
                    self.recompute_mismatches["cycles"].append(cycle["id"])
        # Retain only aggregates; ledger rows from each household are released
        # before the next household is processed.
        result = {"daily": daily, "month_end": month_end}
        self._balance_audits[hid] = result
        return result


def _record(ctx: Context, gate: dict, evaluated: int, bad: list[str], exempt: int=0, missing: str|None=None) -> dict:
    n=max(0,evaluated); rate=(len(bad)/n) if n else 0.0
    examples=list(dict.fromkeys(bad))[:5]
    out={"id":gate["id"],"severity":gate["severity"],"units_evaluated":n,"violations":len(bad),"exemptions_used":exempt,"violation_rate":rate,"status":"not_evaluable" if missing else "pass","example_unit_ids":examples}
    if missing: out["missing_field"]=missing
    else:
        limit=gate.get("max_violation_rate",0)
        failed=(len(bad)>0 if gate["severity"]=="hard" else rate>limit)
        out["status"]="fail" if failed else "pass"
    return out


# Each rule owns its independent computation. Shared context is published data only.
def spend_to_income(c,g):
    bad=[]; n=0
    for hid,rs in c.iter_house_rows():
        spend=sum((max(Decimal(0),-dec(r["amount"])) for r in rs if r["kind"] not in {"transfer","fx_transfer","card_payment","balance_transfer"}),Decimal(0))
        income=sum((max(Decimal(0),dec(r["amount"])) for r in rs if r.get("category_seed") in {"payroll","benefit","tax_refund","income"}),Decimal(0))
        n+=1
        if income and not Decimal("0.55")<=spend/income<=Decimal("1.15"): bad.append(hid)
    return _record(c,g,n,bad)
def monthly_spend_swing(c,g):
    bad=[]; n=0
    for hid,rs in c.iter_house_rows():
        ms=Counter()
        for r in rs:
            if r["kind"] not in {"transfer","fx_transfer","card_payment","balance_transfer"} and dec(r["amount"])<0: ms[r["post_date"][:7]]+=-dec(r["amount"])
        vals=list(ms.values()); n+=1
        if vals and max(vals)>Decimal("2.5")*Decimal(str(statistics.median(vals))): bad.append(hid)
    return _record(c,g,n,bad)
def income_regular(c,g):
    payroll=defaultdict(lambda: defaultdict(Decimal)); n=0; bad=[]
    for r in c.iter_rows():
        if r.get("kind")=="payroll" and dec(r["amount"])>0:
            payroll[r["account"]][r["post_date"][:7]]+=dec(r["amount"])
    for aid, months in payroll.items():
        a=c.accounts.get(aid,{})
        if a.get("role",a.get("product")) not in {"chequing","business_chequing"}: continue
        n+=1
        start=dt.date.fromisoformat(a["open_date"]); end=dt.date.fromisoformat(a.get("close_date") or c.worlds[a["household"]]["end"])
        active=[]; cur=dt.date(start.year,start.month,1)
        while cur<=end:
            active.append(cur.strftime("%Y-%m")); cur=dt.date(cur.year+(cur.month==12),1 if cur.month==12 else cur.month+1,1)
        vals=list(months.values()); mean=sum(vals,Decimal(0))/Decimal(len(vals))
        variance=sum(((x-mean)**2 for x in vals),Decimal(0))/Decimal(len(vals))
        cv=variance.sqrt()/mean if mean else Decimal(0)
        if len(months)/max(1,len(active))<.90 or cv>Decimal("0.25"): bad.append(aid)
    return _record(c,g,n,bad)
def _product(account: dict) -> str:
    product = account.get("product", account.get("role", ""))
    return "loc" if product == "line_of_credit" else product


def _exempt(unit: dict, gate: dict) -> bool:
    aliases={"CARD-LIMIT-BREACH":"LIMIT-BREACH"}
    tags={aliases.get(x,x) for x in unit.get("edge_ids",[])}
    return bool(tags & set(gate.get("exempt_tags", [])))


def income_only_chequing(c,g):
    bad=[]; n=0
    allowed={"chequing","business_chequing","savings"}
    income_types={"payroll","benefit","tax_refund"}
    for row in c.iter_rows():
        if row.get("income_type") in income_types or row.get("kind") in income_types:
            n+=1
            if _product(row["_account"]) not in allowed: bad.append(row["id"])
    return _record(c,g,n,bad)


def chq_balance_bound(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid)
        for unit in c.derived(hid,"account_months.jsonl"):
            account=c.accounts.get(unit["account"],{})
            if _product(account) not in {"chequing","savings"}: continue
            if _exempt(unit,g): continue
            n+=1
            recomputed=audit["month_end"].get((unit["account"],unit["month"]))
            income=dec(unit["monthly_income_equivalent"])
            if recomputed is None or recomputed!=dec(unit["closing_balance"]):
                bad.append(unit["id"]); continue
            if not -Decimal("0.5")*income<=recomputed<=Decimal(12)*income: bad.append(unit["id"])
    return _record(c,g,n,bad)


def chq_negative_rate(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid); grouped=defaultdict(list)
        for unit in c.derived(hid,"daily_balances.jsonl"):
            aid=unit["account"]
            if _product(c.accounts.get(aid,{}))!="chequing": continue
            balance=audit["daily"].get((aid,unit["date"]))
            if balance is None: balance=dec(unit["closing_balance"])
            grouped[aid].append((unit,balance))
        for aid,days in grouped.items():
            n+=1
            negatives=sum(balance<0 for _,balance in days)
            if days and Decimal(negatives)/Decimal(len(days))>Decimal("0.05"):
                bad.append(aid)
    return _record(c,g,n,bad)


def card_limit(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid)
        for unit in c.derived(hid,"account_months.jsonl"):
            aid=unit["account"]; product=_product(c.accounts.get(aid,{}))
            if product not in {"credit_card","loc","heloc"}: continue
            if _exempt(unit,g): continue
            n+=1; owed=audit["month_end"].get((aid,unit["month"]))
            limit=dec(unit["credit_limit"]); available=max(Decimal(0),limit-(owed if owed is not None else Decimal(0)))
            published=dec(unit.get("closing_owed_balance",unit["closing_balance"]))
            if owed is None or owed!=published or dec(unit.get("available_credit",str(available)))!=available or not Decimal(0)<=published<=limit:
                bad.append(unit["id"])
    return _record(c,g,n,bad)


def card_utilization(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid); by_account=defaultdict(list)
        for cycle in c.derived(hid,"cycles.jsonl"):
            aid=cycle["account"]
            if _product(c.accounts.get(aid,{}))!="credit_card": continue
            owed=dec(cycle["closing_owed_balance"]); limit=dec(cycle["credit_limit"])
            if limit<=0: by_account[aid].append(Decimal("Infinity")); continue
            date=dt.date.fromisoformat(cycle["period_end"])
            replayed=audit["daily"].get((aid,date.isoformat()))
            if replayed is None or replayed!=owed: by_account[aid].append(Decimal("Infinity"))
            else: by_account[aid].append(owed/limit)
        for aid,values in by_account.items():
            n+=1
            if values and statistics.median(values)>Decimal("0.60"): bad.append(aid)
    return _record(c,g,n,bad)


def credit_balance_on_card(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid)
        for unit in c.derived(hid,"cycles.jsonl"):
            if _product(c.accounts.get(unit["account"],{}))!="credit_card": continue
            if _exempt(unit,g): continue
            n+=1; owed=dec(unit["closing_owed_balance"]); limit=dec(unit["credit_limit"])
            date=dt.date.fromisoformat(unit["period_end"])
            replayed=audit["daily"].get((unit["account"],date.isoformat()))
            mismatch=replayed is None or replayed!=owed
            if mismatch or owed < Decimal("-0.10")*limit: bad.append(unit["id"])
    return _record(c,g,n,bad)
def card_payment_funded(c,g):
    n=0; bad=[]
    for hid, rows in c.iter_house_rows():
        by_id={r["id"]:r for r in rows}; links={x["id"]:x for x in read_jsonl(c.household_paths[hid]/"links.jsonl")}
        for r in rows:
            if r.get("kind")!="card_payment" or dec(r["amount"])>=0: continue
            n+=1; candidates=[]
            for lid in r.get("link_ids",[]):
                for tid in links.get(lid,{}).get("txn_ids",[]):
                    other=by_id.get(tid)
                    if other and other["account"]!=r["account"]: candidates.append(other)
            acct=r["_account"]; limit=dec(acct.get("overdraft_limit") or "0")
            if dec(r["balance"]) < -limit or not candidates: bad.append(r["id"])
    return _record(c,g,n,bad)
def card_payment_mix(c,g):
    observed=full=minimum=missed=0
    for hid in c.household_paths:
        rows=list(read_jsonl(c.household_paths[hid]/"ledger.jsonl"))
        audit=c.balance_audit(hid)
        for cycle in c.derived(hid,"cycles.jsonl"):
            due=dt.date.fromisoformat(cycle["due_date"]); end=dt.date.fromisoformat(cycle["period_end"])
            account=c.accounts.get(cycle["account"],{})
            active_end=dt.date.fromisoformat(account.get("close_date") or c.worlds[hid]["end"])
            if due>active_end: continue
            if bool(cycle.get("outcome_observed"))!=(due<=active_end):
                # A published censor flag inconsistent with the due window is
                # itself a cycle-data violation.
                observed+=1; missed+=1
                continue
            owed=audit["daily"].get((cycle["account"],end.isoformat()))
            if owed is None: continue
            if owed<=0: continue
            paid=Decimal(0)
            for row in rows:
                if row["account"]!=cycle["account"] or row.get("kind")!="card_payment" or dec(row["amount"])<=0: continue
                date=dt.date.fromisoformat(row["post_date"])
                if end<date<=due: paid+=dec(row["amount"])
            minimum_due=dec(cycle["minimum_due"])
            if paid>=owed: outcome="full"
            elif paid>=minimum_due and minimum_due>0: outcome="minimum_only" if abs(paid-minimum_due)<=Decimal(1).scaleb(-MINOR_UNITS.get(cycle["currency"],2)) else "partial"
            elif paid>0: outcome="partial"
            else: outcome="missed"
            observed+=1; full+=outcome=="full"; minimum+=outcome=="minimum_only"; missed+=outcome=="missed"
    bad=[]
    if observed:
        if not Decimal("0.35")<=Decimal(full)/observed<=Decimal("0.85"): bad.append("dataset:full")
        if not Decimal("0.03")<=Decimal(minimum)/observed<=Decimal("0.25"): bad.append("dataset:minimum_only")
        if Decimal(missed)/observed>Decimal("0.05"): bad.append("dataset:missed")
    return _record(c,g,3 if observed else 0,bad)


def _minor_unit(currency: str) -> Decimal:
    return Decimal(1).scaleb(-MINOR_UNITS.get(currency,2))


def min_payment(c,g):
    bad=[]; n=0
    for hid in c.household_paths:
        audit=c.balance_audit(hid)
        for unit in c.derived(hid,"cycles.jsonl"):
            if _product(c.accounts.get(unit["account"],{}))!="credit_card": continue
            n+=1; balance=audit["daily"].get((unit["account"],unit["period_end"]))
            owed=max(Decimal(0),balance if balance is not None else Decimal(0))
            floor=dec(unit["minimum_floor"]); pct=dec(unit["minimum_percent"])
            expected=min(owed,max(floor,pct*owed)).quantize(_minor_unit(unit["currency"]),rounding=ROUND_HALF_UP)
            if balance is None or balance!=dec(unit["closing_owed_balance"]) or unit.get("minimum_rule")!="max_floor_percent_capped_at_nonnegative_owed" or dec(unit["minimum_due"])!=expected: bad.append(unit["id"])
    return _record(c,g,n,bad)


def interest_from_balance(c,g):
    bad=[]; n=0
    for hid,rows in c.iter_house_rows():
        for row in rows:
            if row.get("kind")!="interest": continue
            n+=1; aid=row["account"]; product=_product(c.accounts.get(aid,{}))
            waived=product=="credit_card" and bool(row.get("previous_cycle_paid_in_full"))
            basis=dec(row["interest_basis"]); apr=dec(row["interest_apr_fraction"])
            days=int(row["interest_days"]); year_days=int(row["interest_year_days"])
            expected=Decimal(0) if waived else basis*apr*Decimal(days)/Decimal(year_days)
            actual=abs(dec(row["amount"]))
            if waived and actual!=0 or abs(actual-expected)>Decimal("0.01")*max(Decimal(1),actual): bad.append(row["id"])
    return _record(c,g,n,bad)
def rows_per_account_month(c,g):
    counts=Counter(); bad=[]
    for r in c.iter_rows(): counts[(r["account"],r["post_date"][:7])]+=1
    for (aid,mo),count in counts.items():
        a=c.accounts.get(aid,{}); role=a.get("role",a.get("product","")); w=c.worlds.get(a.get("household"),{})
        persona=w.get("assignment",{}).get("persona",w.get("assignment",{}).get("activity",""))
        band=(0,8) if role=="savings" else (0,10) if role in {"loc","heloc"} else PERSONA_BANDS.get(persona)
        if band and not band[0]<=count<=band[1]: bad.append(f"{aid}:{mo}")
    return _record(c,g,len(counts),bad)
def dataset_volume(c,g):
    target=c.plan.get("target_transactions") or c.plan.get("quotas",{}).get("target_transactions")
    if target is None: return _record(c,g,0,[],missing="target_transactions_in_plan")
    bad=[] if Decimal("0.7")*int(target)<=c.rows<=Decimal("1.3")*int(target) else ["dataset"]
    return _record(c,g,1,bad)
def account_type_activity(c,g):
    bad=[]; n=0
    merchant_kinds={"purchase","subscription","housing","utilities"}
    savings_ok={"transfer","fx_transfer","interest","fee","fee_fx"}
    credit_only={"draw","payment","card_payment","balance_transfer","interest","fee","fee_fx","nsf","transfer"}
    for row in c.iter_rows():
        product=_product(row["_account"]); kind=row.get("kind"); invalid=False
        if kind in merchant_kinds and product not in {"credit_card","chequing","business_chequing"}: invalid=True
        elif product=="savings" and kind not in savings_ok: invalid=True
        elif product in {"loc","heloc"} and kind not in credit_only: invalid=True
        n+=1
        if invalid: bad.append(row["id"])
    return _record(c,g,n,bad)
def category_amount_band(c,g):
    n=0; bad=[]
    for r in c.iter_rows():
        category=str(r.get("category_seed","")).lower()
        band=CATEGORY_BANDS.get(category) or CATEGORY_BANDS.get(CATEGORY_ALIASES.get(category,""))
        if band is None: continue
        n+=1; amount=abs(dec(r["amount"]))
        if not Decimal(str(band[0]))<=amount<=Decimal(str(band[1])): bad.append(r["id"])
    return _record(c,g,n,bad)
def _gamma_q(a: float, x: float) -> float:
    """Regularized upper incomplete gamma for the Benford chi-square tail."""
    if x <= 0: return 1.0
    gln=math.lgamma(a)
    if x < a+1:
        term=total=1.0/a; ap=a
        for _ in range(1000):
            ap+=1; term*=x/ap; total+=term
            if abs(term)<abs(total)*1e-15: break
        return max(0.0,min(1.0,1.0-total*math.exp(-x+a*math.log(x)-gln)))
    b=x+1-a; c0=1e300; d=1/b; h=d
    for i in range(1,1000):
        an=-i*(i-a); b+=2; d=an*d+b
        if abs(d)<1e-300: d=1e-300
        c0=b+an/c0
        if abs(c0)<1e-300: c0=1e-300
        d=1/d; delta=d*c0; h*=delta
        if abs(delta-1)<1e-15: break
    return max(0.0,min(1.0,math.exp(-x+a*math.log(x)-gln)*h))


def amount_digit_realism(c,g):
    amounts=[]; exact_cents=0
    for row in c.iter_rows():
        if row.get("purchase_type")!="merchant" or row.get("amount_sample_scope")!="ordinary_merchant_purchase": continue
        amount=abs(dec(row["amount"]))
        if amount==0: continue
        first=int(str(amount.normalize()).replace(".","").lstrip("0")[0])
        if 1<=first<=9: amounts.append(first)
        if amount==amount.quantize(Decimal("0.01")) and amount%Decimal(1)==0: exact_cents+=1
    n=len(amounts); bad=[]; chi=pvalue=mad=None; round_share=Decimal(0)
    if n:
        counts=Counter(amounts)
        chi=sum((counts[d]-n*math.log10(1+1/d))**2/(n*math.log10(1+1/d)) for d in range(1,10))
        pvalue=_gamma_q(4.0,chi/2)
        mad=sum(abs(counts[d]/n-math.log10(1+1/d)) for d in range(1,10))/9
        round_share=Decimal(exact_cents)/Decimal(n)
        if not Decimal("0.03")<=round_share<=Decimal("0.30"): bad.append("dataset:round_share")
    out=_record(c,g,1 if n else 0,bad,missing='no ordinary purchases' if not n else None)
    mad_warning=mad is not None and mad>0.015
    if mad_warning and out['status']=='pass': out['status']='warning'
    out.update(purchase_rows=n,first_digit_mad=mad,mad_limit=0.015,mad_warning=mad_warning,
               chi_square=chi,chi_square_p_value=pvalue,
               chi_square_p_display=('<1e-300' if pvalue==0 else format(pvalue,'.6g')) if pvalue is not None else None,
               round_amount_share=str(round_share),round_share_pass=not bad,
               warnings=['first_digit_mad_above_0_015'] if mad_warning else [])
    return out


def recurring_stability(c,g):
    bad=[]; n=0
    for hid,house_rows in c.iter_house_rows():
        by_account=defaultdict(lambda:defaultdict(list))
        for row in house_rows:
            sid=row.get("recurring_series_id")
            if sid: by_account[row["account"]][sid].append(row)
        for aid,series in by_account.items():
            n+=1; invalid=False
            for rows in series.values():
                rows.sort(key=lambda r:r.get("scheduled_date",r["post_date"]))
                amounts=[abs(dec(r["amount"])) for r in rows]
                if len(amounts)>1:
                    mean=sum(amounts,Decimal(0))/len(amounts)
                    variance=sum((x-mean)**2 for x in amounts)/len(amounts)
                    if mean and variance.sqrt()/mean>Decimal("0.10"): invalid=True
                anchors=[int(r.get("recurring_anchor_day") or dt.date.fromisoformat(r.get("scheduled_date",r["post_date"])).day) for r in rows]
                dates=[dt.date.fromisoformat(r.get("scheduled_date",r["post_date"])) for r in rows]
                if any(abs(d.day-a)>4 for d,a in zip(dates,anchors)): invalid=True
                month_indexes=[d.year*12+d.month for d in dates]
                if any(b-a!=1 for a,b in zip(month_indexes,month_indexes[1:])): invalid=True
                if any(r.get("recurring_expected_period")!="calendar_month" for r in rows): invalid=True
            if invalid: bad.append(aid)
    return _record(c,g,n,bad)


def refund_share(c,g):
    counts=defaultdict(lambda:[0,0,0]); bad=[]
    for hid in c.household_paths:
        split=c.split(hid); rows=list(read_jsonl(c.household_paths[hid]/"ledger.jsonl")); by_id={r["id"]:r for r in rows}
        for row in rows:
            if row.get("purchase_type")=="merchant": counts[split][1]+=1
        linked_refunds=set()
        for link in c.iter_house_file(hid,"links.jsonl"):
            if link.get("kind") not in {"refund","chargeback"}: continue
            peers=[by_id[x] for x in link.get("txn_ids",[]) if x in by_id]
            refund_rows=[r for r in peers if r.get("kind") in {"refund","chargeback"}]
            originals=[r for r in peers if r.get("purchase_type")=="merchant" and r.get("kind") not in {"refund","chargeback"}]
            for refund in refund_rows:
                if not originals or refund["id"] in linked_refunds: continue
                original=originals[0]
                linked_refunds.add(refund["id"])
                counts[split][0]+=1
                if abs(dec(refund["amount"]))<abs(dec(original["amount"])): counts[split][2]+=1
    for split,(refunds,purchases,partials) in counts.items():
        if not purchases or not Decimal("0.005")<=Decimal(refunds)/purchases<=Decimal("0.03") or not refunds or not Decimal("0.15")<=Decimal(partials)/refunds<=Decimal("0.40"):
            bad.append(split)
    return _record(c,g,len(counts),bad)
def refund_category(c,g):
    n=0; bad=[]
    prohibited={"housing","government_taxes","insurance"}
    for hid, rows in c.iter_house_rows():
        by_id={r["id"]:r for r in rows}; links={x["id"]:x for x in read_jsonl(c.household_paths[hid]/"links.jsonl")}
        for r in rows:
            if r.get("kind")!="refund": continue
            n+=1; originals=[]
            for lid in r.get("link_ids",[]):
                for tid in links.get(lid,{}).get("txn_ids",[]):
                    other=by_id.get(tid)
                    if other and other.get("kind")!="refund": originals.append(other)
            if not originals:
                bad.append(r["id"]); continue
            orig=originals[0]; category=str(orig.get("category_seed",""))
            delta=(dt.date.fromisoformat(r["post_date"])-dt.date.fromisoformat(orig["post_date"])).days
            if category in prohibited or orig.get("kind")=="interest" or abs(dec(r["amount"]))>abs(dec(orig["amount"])) or not 0<=delta<=90: bad.append(r["id"])
    return _record(c,g,n,bad)
def duplicate_rate(c,g):
    relations=0; denominator=0; bad=[]; triples=defaultdict(set)
    for hid in c.household_paths:
        rows=list(read_jsonl(c.household_paths[hid]/"ledger.jsonl")); denominator+=len(rows)
        by_id={r["id"]:r for r in rows}
        for link in c.iter_house_file(hid,"links.jsonl"):
            if link.get("kind")!="duplicate": continue
            relations+=1
            original=by_id.get(link.get("duplicate_of_row_id")); duplicate=by_id.get(link.get("duplicate_row_id"))
            if original and duplicate:
                triple=(str(duplicate.get("description","" )).casefold(),abs(dec(duplicate["amount"])),duplicate["post_date"])
                triples[triple].add(hid)
    for triple,households in triples.items():
        if len(households)>1: bad.extend(sorted(households))
    if denominator and Decimal(relations)/Decimal(denominator)>Decimal("0.002"): bad.append("dataset:rate")
    return _record(c,g,1 if denominator else 0,list(dict.fromkeys(bad)))
def link_completeness(c,g):
    kinds={"card_payment","transfer","fx_transfer","refund","balance_transfer"}; bad=[]; n=0
    for r in c.iter_rows():
        if r.get("kind") in kinds:
            n+=1
            if len(r.get("link_ids",[]))!=1: bad.append(r["id"])
    return _record(c,g,n,bad)
def link_lag(c,g):
    bad=[]; n=0
    for hid, rows in c.iter_house_rows():
        by_id={r["id"]:r for r in rows}
        for link in read_jsonl(c.household_paths[hid]/"links.jsonl"):
            # Duplicate relations describe intentionally repeated debits. They
            # are measured by DUPLICATE-RATE and are not money-moving pairs.
            if link.get("kind")=="duplicate": continue
            peers=[by_id[x] for x in link.get("txn_ids",[]) if x in by_id]
            if len(peers)<2: continue
            n+=1; dates=[dt.date.fromisoformat(x["post_date"]) for x in peers]
            invalid=dates[1]<dates[0] or max(business_lag(min(dates),d) for d in dates)>7
            amounts=[dec(x["amount"]) for x in peers]
            if link.get("kind")=="fx_transfer" and len(amounts)==2:
                rate=link.get("fx_rate")
                currencies=link.get("currencies",[])
                if rate is None or len(currencies)!=2: invalid=True
                else:
                    converted=abs(amounts[1]); original=abs(amounts[0])*dec(rate)
                    tolerance=Decimal(1).scaleb(-MINOR_UNITS.get(currencies[1],2))
                    if abs(converted-original)>tolerance: invalid=True
            elif link.get("kind") not in {"refund","chargeback"} and sum(amounts,Decimal(0))!=0:
                invalid=True
            if invalid: bad.append(link["id"])
    return _record(c,g,n,bad)
def hard_negatives(c,g):
    negatives=hard=0; mismatches=[]
    for hid in c.household_paths:
        rows=list(read_jsonl(c.household_paths[hid]/"ledger.jsonl")); by_id={r["id"]:r for r in rows}
        linked=set()
        for link in c.iter_house_file(hid,"links.jsonl"):
            ids=link.get("txn_ids",[])
            for i,left in enumerate(ids):
                for right in ids[i+1:]: linked.add(frozenset((left,right)))
        for pair in c.iter_house_file(hid,"matcher_pairs.jsonl"):
            if pair.get("label")!="negative": continue
            negatives+=1; left=by_id.get(pair["left"]); right=by_id.get(pair["right"])
            calculated=False
            if left and right and frozenset((left["id"],right["id"])) not in linked:
                a=abs(dec(left["amount"])); b=abs(dec(right["amount"]))
                scale=max(a,b)
                amount_close=(scale==0 or abs(a-b)/scale<=Decimal("0.05"))
                lag=abs((dt.date.fromisoformat(left["post_date"])-dt.date.fromisoformat(right["post_date"])).days)
                calculated=amount_close and lag<=10
            hard+=calculated
            if bool(pair.get("hard"))!=calculated or pair.get("negative_hardness")!=("hard" if calculated else "easy"):
                mismatches.append(f"{hid}:{pair['left']}:{pair['right']}")
    bad=[]
    if negatives and Decimal(hard)/Decimal(negatives)<Decimal("0.50"): bad.append("dataset:share")
    bad.extend(mismatches)
    return _record(c,g,1 if negatives else 0,list(dict.fromkeys(bad)))
DESCRIPTOR_CASE_ALLOWLIST = frozenset(("McDONALD'S", 'eBay'))
DESCRIPTOR_ABBREVIATIONS = frozenset(('INTERAC', 'SWIFT', 'RRSP', 'RESP', 'TFSA', 'NSF',
                                    'ATM', 'GAB', 'EFT', 'ACH', 'AMZN', 'MKTP', 'POS', 'USD', 'CAD'))


def descriptor_plausible(c,g):
    bad=[]; n=letters=upper=0
    transitions=vowelless=repeated=household_tokens=bad_bank_references=0
    for row in c.iter_rows():
        n+=1; value=row.get('description',''); invalid=not isinstance(value,str) or not value.strip()
        if not isinstance(value,str): value=''
        if re.search(r'\bH\d{5,}\b',value,re.IGNORECASE):
            household_tokens+=1; invalid=True
        boilerplate=r'(?:PAYMENT(?: THANK YOU| RECEIVED)?|PAIEMENT(?: - MERCI)?|PAYROLL|PAIE|VIREMENT(?: INTERAC)?|INTERAC|INTERNAL TRANSFER|TRANSFER TO OWN ACCOUNT|RETRAIT(?: GAB)?|ATM WITHDRAWAL)'
        if re.search(r'^'+boilerplate+r'\s*#?\s*\d+\s*$',value) or re.search(r'\bREF\s+\d{1,5}\s*$',value):
            bad_bank_references+=1; invalid=True
        for token in re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", value, flags=re.UNICODE):
            if token not in DESCRIPTOR_CASE_ALLOWLIST and any(a.islower() and b.isupper() for a,b in zip(token,token[1:])):
                transitions+=1; invalid=True
            folded=''.join(ch for ch in unicodedata.normalize('NFKD',token.upper()) if ch.isalpha())
            if len(folded)>=5 and not set(folded)&set('AEIOUY') and folded not in DESCRIPTOR_ABBREVIATIONS:
                vowelless+=1; invalid=True
        seen=set()
        for index in range(max(0,len(value)-7)):
            chunk=value[index:index+8].upper()
            if any(ch.isalnum() for ch in chunk) and chunk in seen:
                repeated+=1; invalid=True; break
            seen.add(chunk)
        if row.get('posting_date_basis','bank_posted')=='bank_posted':
            letters+=sum(ch.isalpha() for ch in value)
            upper+=sum(ch.isalpha() and ch.isupper() for ch in value)
        if invalid: bad.append(row['id'])
    share=Decimal(upper)/Decimal(letters) if letters else Decimal(0)
    if share<Decimal('.85'): bad.append('dataset:uppercase_share')
    out=_record(c,g,n,bad,missing='no ledger rows' if not n else None)
    out.update(lower_upper_transitions=transitions,vowelless_tokens=vowelless,
               repeated_substring_rows=repeated,household_id_tokens=household_tokens,
               implausible_bank_references=bad_bank_references,uppercase_letter_share=str(share.quantize(Decimal('.000001'))))
    return out


def descriptor_surface(c,g):
    """Validate processor, merchant-type, ATM, product and layout conventions."""
    processors = {'TST* ': {'restaurant'}, 'SQ *': {'cafe', 'small_shop'},
                  'PAYPAL *': {'online_seller'}}
    provinces = frozenset(('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON',
                           'PE', 'QC', 'SK', 'YT'))
    us_states = frozenset(('AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI',
                           'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI',
                           'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC',
                           'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT',
                           'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC'))
    us_locations = (('BUFFALO', 'NY'), ('BURLINGTON', 'VT'), ('BOSTON', 'MA'),
                    ('SEATTLE', 'WA'), ('PORTLAND', 'OR'), ('DETROIT', 'MI'),
                    ('CHICAGO', 'IL'), ('MINNEAPOLIS', 'MN'), ('CLEVELAND', 'OH'),
                    ('DENVER', 'CO'), ('PHOENIX', 'AZ'), ('SAN FRANCISCO', 'CA'),
                    ('LOS ANGELES', 'CA'), ('TAMPA', 'FL'), ('NEW YORK', 'NY'))
    amazon_patterns = (re.compile(r'^AMZN MKTP CA\*[0-9][A-Z][0-9][A-Z]{2}[0-9][A-Z]{2}[0-9]$'),)
    bad=[]; n=0; bad_prefix=bad_store=bad_location=bad_padding=bad_orphan=bad_type=bad_order=0
    bad_atm=bad_card_token=bad_card_boilerplate=0
    merchant_rows=amazon_rows=hyphen_rows=square_rows=square_store_rows=atm_rows=0; stems=Counter()
    store_mark = re.compile(r'(?<![A-Z])(?:STORE|LOC|#)(?![A-Z])', re.I)
    store_valid = re.compile(r'(?<![A-Z])(?:STORE|LOC)\s+\d{2,5}(?=\s|,|$)|(?<!\w)#\d{2,5}(?=\s|,|$)', re.I)
    orphan_pattern = re.compile(r'\b\d{1,5}\b.*\s+([A-Z]{1,2})$')
    processor_like = re.compile(r'^(?:TST|SQ|PAYPAL|AMZN|AMAZON|IC)\s*\*', re.I)
    for hid, rows in c.iter_house_rows():
        merchant_info = {m.get('merchant_id'): m for m in c.worlds[hid].get('merchants', [])}
        for row in rows:
            n+=1; value=row.get('description',''); invalid=False
            if not isinstance(value,str):
                bad.append(row['id']); continue
            upper=value.upper()
            if processor_like.match(upper) and not any(upper.startswith(prefix) for prefix in (*processors, 'AMZN MKTP CA*', 'AMAZON.CA*')):
                bad_prefix+=1; invalid=True
            if upper.startswith(('AMZN MKTP CA*', 'AMAZON.CA*')):
                amazon_rows+=1
                if not any(pattern.fullmatch(upper) for pattern in amazon_patterns):
                    bad_order+=1; invalid=True
            if store_mark.search(upper) or re.search(r'(?<!\w)#\d', upper):
                if not store_valid.search(upper):
                    bad_store+=1; invalid=True
            if re.search(r' {17,}', value):
                bad_padding+=1; invalid=True
            orphan=orphan_pattern.search(upper)
            if orphan and orphan.group(1) not in provinces:
                state = orphan.group(1)
                currency = row.get('_account', {}).get('currency')
                valid_us_tail = state in us_states and (
                    currency == 'USD' or any(
                        re.search(r'(?:^|\s)' + re.escape(city) + r'(?:,\s*|\s+)' + re.escape(code) + r'$', upper)
                        for city, code in us_locations if code == state))
                if not valid_us_tail:
                    bad_orphan+=1; invalid=True
            terminal = re.search(r'\b([A-Z]{2})$', upper)
            if terminal and terminal.group(1) in provinces:
                before = upper[:terminal.start()].rstrip(' ,')
                if not before:
                    bad_location+=1; invalid=True
            if row.get('category_seed') == 'cash_atm':
                atm_rows+=1
                atm_labels=('ATM WITHDRAWAL', 'CASH WITHDRAWAL', 'RETRAIT GAB', 'RETRAIT')
                if not any(upper == label or upper.startswith(label + ' ') for label in atm_labels) or store_mark.search(upper) or re.search(r'(?<!\w)#\d', upper):
                    bad_atm+=1; invalid=True
            if row.get('kind') == 'purchase' and row.get('merchant_id'):
                merchant_rows+=1
                merchant = merchant_info.get(row['merchant_id'], {})
                merchant_type=merchant.get('processor_class', 'ordinary')
                prefix=next((item for item in processors if upper.startswith(item)), '')
                if prefix and merchant_type not in processors[prefix]:
                    bad_type+=1; invalid=True
                if prefix:
                    upper=upper[len(prefix):].lstrip()
                if not upper.startswith(('AMZN MKTP CA*', 'AMAZON.CA*')):
                    stem=merchant.get('descriptor_stem')
                    if isinstance(stem, str) and stem:
                        stems[stem]+=1
                    if isinstance(stem, str) and '-' in stem:
                        hyphen_rows+=1
                if prefix == 'SQ *':
                    square_rows+=1
                    if store_mark.search(upper) or re.search(r'(?<!\w)#\d', upper):
                        square_store_rows+=1
                if re.search(r'\bCARD\b', upper):
                    bad_card_token+=1; invalid=True
            if _product(row.get('_account', {})) == 'credit_card' and (
                    row.get('kind') in {'payroll', 'invoice', 'deposit', 'transfer', 'fx_transfer', 'third_party_transfer'} or
                    row.get('category_seed') == 'income'):
                bad_card_boilerplate+=1; invalid=True
            if invalid:
                bad.append(row['id'])
    amazon_share=amazon_rows/merchant_rows if merchant_rows else 0.0
    max_stem_share=max(stems.values(), default=0)/merchant_rows if merchant_rows else 0.0
    hyphen_share=hyphen_rows/merchant_rows if merchant_rows else 0.0
    square_store_share=square_store_rows/square_rows if square_rows else 0.0
    if amazon_share>.05: bad.append('dataset:amazon_share')
    if max_stem_share>.01: bad.append('dataset:merchant_stem_share')
    if hyphen_share>.02: bad.append('dataset:hyphenated_merchant_stems')
    if square_store_share>.02: bad.append('dataset:square_store_numbers')
    out=_record(c,g,n,bad,missing='no ledger rows' if not n else None)
    out.update(unrecognized_processor_prefixes=bad_prefix,malformed_store_numbers=bad_store,
               malformed_city_province_suffixes=bad_location,excessive_descriptor_padding=bad_padding,
               orphan_fragments=bad_orphan,processor_type_mismatches=bad_type,
               malformed_amazon_order_descriptors=bad_order,amazon_rows=amazon_rows,
               amazon_share=round(amazon_share,6),merchant_rows=merchant_rows,
               distinct_merchant_stems=len(stems),max_merchant_stem_share=round(max_stem_share,6),
               hyphenated_merchant_rows=hyphen_rows,hyphenated_merchant_share=round(hyphen_share,6),
               atm_rows=atm_rows,malformed_atm_descriptors=bad_atm,merchant_card_suffixes=bad_card_token,
               card_income_or_transfer_rows=bad_card_boilerplate,square_rows=square_rows,
               square_store_rows=square_store_rows,square_store_share=round(square_store_share,6))
    return out


def descriptor_bank_conventions(c, g):
    """Gate bank boilerplate, rare LOC labels, and truncated terminal tokens."""
    provinces = frozenset(('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON',
                           'PE', 'QC', 'SK', 'YT'))
    us_states = frozenset(('AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI',
                           'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI',
                           'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC',
                           'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT',
                           'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC'))
    location_codes = provinces | us_states
    orphan_pattern = re.compile(r'\s+([A-Z]{1,2})$')
    loc_pattern = re.compile(r'(?<![A-Z])LOC\s+\d{2,5}(?=\s|,|$)')
    card_side_pattern = re.compile(
        r'^(?:PAYMENT\s+(?:THANK YOU|RECEIVED)|PAYMENT\s*-\s*MERCI|'
        r'PAIEMENT\s+(?:RE\u00c7U|[-]\s*MERCI))\b')
    card_payee_pattern = re.compile(
        r'^(?:AMEX PAYMENT|PAYMENT\s*-\s*[A-Z0-9 ]+|BILL PAYMENT(?:\s+[A-Z0-9 ]+)?|'
        r'PAIEMENT CARTE(?:\s+[A-Z0-9 ]+)?)$')
    reference_pattern = re.compile(r'\bREF\b')
    us_locations = (('BUFFALO', 'NY'), ('BURLINGTON', 'VT'), ('BOSTON', 'MA'),
                    ('SEATTLE', 'WA'), ('PORTLAND', 'OR'), ('DETROIT', 'MI'),
                    ('CHICAGO', 'IL'), ('MINNEAPOLIS', 'MN'), ('CLEVELAND', 'OH'),
                    ('DENVER', 'CO'), ('PHOENIX', 'AZ'), ('SAN FRANCISCO', 'CA'),
                    ('LOS ANGELES', 'CA'), ('TAMPA', 'FL'), ('NEW YORK', 'NY'))
    def ends_at(value: str, city: str, code: str) -> bool:
        city = ' '.join(city.upper().split())
        return bool(re.search(r'(?:^|\s)' + re.escape(city) + r'(?:,\s*|\s+)' + re.escape(code.upper()) + r'$', value))
    bad=[]; n=loc_rows=card_side_rows=fee_reference_rows=orphan_rows=0
    usd_bad_locations=usd_online_locations=0
    for hid, rows in c.iter_house_rows():
        merchant_info = {m.get('merchant_id'): m for m in c.worlds[hid].get('merchants', [])}
        atm_locations = {(m.get('city', '').upper(), m.get('province', '').upper())
                         for m in merchant_info.values() if m.get('category_seed') == 'cash_atm'}
        for row in rows:
            n += 1
            value = row.get('description', '')
            if not isinstance(value, str):
                continue
            upper = value.upper()
            orphan = orphan_pattern.search(upper)
            if orphan and orphan.group(1) not in location_codes:
                product = _product(row.get('_account', {}))
                amount = Decimal(str(row.get('amount', '0')))
                deposit_account = product in {'chequing', 'savings', 'business_chequing'}
                payee_abbreviation = orphan.group(1) in {'MC', 'VISA', 'AMEX'}
                valid_card_payee = (
                    payee_abbreviation and row.get('kind') == 'card_payment' and amount < 0
                    and deposit_account and card_payee_pattern.fullmatch(upper) is not None)
                if not valid_card_payee:
                    orphan_rows += 1; bad.append(row['id'])
            if loc_pattern.search(upper):
                loc_rows += 1
            if row.get('kind') == 'card_payment':
                amount = Decimal(str(row.get('amount', '0')))
                product = _product(row.get('_account', {}))
                if amount < 0 and product not in {'credit_card', 'line_of_credit', 'heloc'} and card_side_pattern.search(upper):
                    card_side_rows += 1; bad.append(row['id'])
            if row.get('kind') in {'interest', 'fee', 'fee_fx', 'nsf', 'reversal'} and reference_pattern.search(upper):
                fee_reference_rows += 1; bad.append(row['id'])
            account = row.get('_account', {})
            if account.get('currency') == 'USD':
                merchant = merchant_info.get(row.get('merchant_id'))
                if row.get('category_seed') == 'cash_atm':
                    if any(ends_at(upper, city, province) for city, province in atm_locations):
                        usd_bad_locations += 1; bad.append(row['id'])
                elif merchant and row.get('kind') == 'purchase':
                    local_tail = ends_at(upper, merchant.get('city', ''), merchant.get('province', ''))
                    online = merchant.get('processor_class') == 'online_seller'
                    cross_key = hashlib.sha256((str(merchant.get('merchant_id', '')) + ':cross-border-canada').encode()).digest()
                    cross_border = int.from_bytes(cross_key[:4], 'big') % 100 < 3
                    us_tail = any(ends_at(upper, city, state) for city, state in us_locations)
                    if (online and (local_tail or us_tail)) or (not online and local_tail and not cross_border) or (cross_border and us_tail):
                        usd_bad_locations += 1
                        if online and (local_tail or us_tail):
                            usd_online_locations += 1
                        bad.append(row['id'])
    loc_share = loc_rows / n if n else 0.0
    if loc_share > .005:
        bad.append('dataset:loc_store_share')
    out = _record(c, g, n, bad, missing='no ledger rows' if not n else None)
    out.update(orphan_fragments=orphan_rows, loc_store_rows=loc_rows,
               loc_store_share=round(loc_share, 6),
               card_side_payment_on_deposit_debits=card_side_rows,
               interest_fee_reference_rows=fee_reference_rows,
               usd_location_violations=usd_bad_locations,
               usd_online_location_rows=usd_online_locations)
    return out


def hard_negative_tight(c,g):
    bad=[]; n=0; maximum=0
    def check(left,right,identity):
        nonlocal n,maximum
        n+=1
        a=left.get('post_date') or left.get('posting_date') or left.get('transaction_date')
        b=right.get('post_date') or right.get('posting_date') or right.get('transaction_date')
        if not a or not b:
            bad.append(identity); return
        gap=abs((dt.date.fromisoformat(a)-dt.date.fromisoformat(b)).days)
        maximum=max(maximum,gap)
        if gap>10: bad.append(identity)
    for hid in c.household_paths:
        rows={row['id']:row for row in c.iter_house_file(hid,'ledger.jsonl')}
        for pair in c.iter_house_file(hid,'matcher_pairs.jsonl'):
            if pair.get('label')=='negative' and (pair.get('hard') or pair.get('negative_hardness')=='hard'):
                check(rows[pair['left']],rows[pair['right']],hid+':'+pair['left']+':'+pair['right'])
    for split in ('train','val','test','ood_test'):
        path=c.root/'tasks/matcher'/(split+'.jsonl')
        if path.is_file():
            for pair in read_jsonl(path):
                if pair.get('label')=='negative' and pair.get('negative_hardness')=='hard':
                    check(pair['left'],pair['right'],pair['id'])
    out=_record(c,g,n,bad,missing='no hard-negative pairs' if not n else None)
    out['maximum_calendar_day_gap']=maximum
    return out


def posting_business_day(c,g):
    bad=[]; n=0; exempt=0
    for r in c.iter_rows():
        if r.get("posting_date_basis")!="bank_posted": continue
        n+=1; d=dt.date.fromisoformat(r["post_date"])
        tagged="DATE-WEEKEND-POST" in r.get("edge_ids",[])
        if tagged: exempt+=1
        if not business_day(d) and not tagged: bad.append(r["id"])
    return _record(c,g,n,bad,exempt=exempt)
def posting_lag_shape(c,g):
    lags=[]
    for r in c.iter_rows():
        a=dt.date.fromisoformat(r["trans_date"]); b=dt.date.fromisoformat(r["post_date"]); lags.append(business_lag(a,b))
    n=len(lags); bad=[]
    if n:
        near=sum(x<=1 for x in lags)/n
        if not .50<=near<=.85 or max(lags)>7: bad=["dataset"]
    return _record(c,g,1 if n else 0,bad)
def calendar_variety(c,g):
    starts={w.get("start","")[:7] for w in c.worlds.values()}
    edges={m for _, rows in c.iter_house_rows() for r in rows if r.get("edge_ids") for m in [r["post_date"][:7]]}
    bad=[]
    if len(starts)<6: bad.append("households")
    if len(edges)<6: bad.append("edge_cases")
    examples=[next(iter(c.worlds), "")] if bad else []
    if len(bad)>1: examples.append(next(iter(c.worlds), ""))
    return _record(c,g,2,examples)
def profile_fit(c,g):
    if c.profiles is None or not c.profiles.is_dir(): return _record(c,g,0,[],missing="--profiles directory")
    # Calibration JSON may contain non-money summary floats. Convert their
    # tokens directly to Decimal and keep all profile contents out of reports.
    profile_files=sorted(c.profiles.glob("*.json"))
    if not profile_files: return _record(c,g,0,[],missing="profile JSON files")
    profiles=[]
    for path in profile_files:
        with path.open(encoding="utf-8") as stream:
            profiles.append(json.load(stream,parse_float=Decimal,parse_constant=_no_float))
    by_account={p.get("account"):p for p in profiles if isinstance(p,dict) and isinstance(p.get("account"),str)}
    bad=[]; n=0; household_results=[]
    for hid in c.household_paths:
        inp=read_json(c.household_paths[hid]/"gate_inputs.json")
        if not inp.get("profile_calibrated"): continue
        source=c.worlds[hid].get("profile_source")
        alias=source.removeprefix("real:") if isinstance(source,str) else None
        profile=by_account.get(alias)
        counts=_metrics_within_profile(profile,inp.get("profile_metrics",{})) if profile is not None else (0,0,4)
        evaluated,in_band,not_evaluable=counts
        household_status="not_evaluable" if evaluated==0 else "pass" if evaluated==in_band else "fail"
        household_results.append({"household_id":hid,"status":household_status,
                                  "metrics_evaluated":evaluated,"metrics_in_band":in_band,
                                  "metric_not_evaluable":not_evaluable})
        if evaluated:
            n+=1
            if in_band<evaluated: bad.append(hid)
    out=_record(c,g,n,bad,missing="no evaluable profile metrics" if n==0 else None)
    out["households_applicable"]=len(household_results)
    out["households_evaluated"]=n
    out["households_not_evaluable"]=sum(item["status"]=="not_evaluable" for item in household_results)
    out["metric_not_evaluable"]=sum(item["metric_not_evaluable"] for item in household_results)
    out["household_results"]=household_results
    return out


def _metrics_within_profile(profile: dict, metrics: dict) -> tuple[int,int,int]:
    """Return evaluated, in-band and prior/not-calibrated metric counts."""
    evaluated=0; in_band=0; not_evaluable=0
    for name in ("monthly_spend","rows_per_month","median_purchase_amount","payment_ratio"):
        band=profile.get(name)
        if not isinstance(band,dict) or "p05" not in band or "p95" not in band:
            not_evaluable+=1
            continue
        if band.get("source")=="prior" or band["p05"] is None or band["p95"] is None:
            not_evaluable+=1
            continue
        if name not in metrics or metrics[name] is None:
            not_evaluable+=1
            continue
        value=dec(metrics[name]); lo=dec(band["p05"]); hi=dec(band["p95"])
        width=hi-lo
        evaluated+=1
        if lo-Decimal("0.25")*width<=value<=hi+Decimal("0.25")*width:
            in_band+=1
    return evaluated,in_band,not_evaluable
def exempt_budget(c,g):
    # Only tags explicitly used as exemptions in the gate specification count.
    bad=[]; n=0; tags=defaultdict(set)
    for r in c.iter_rows():
        for raw_tag in r.get("edge_ids",[]):
            tag="LIMIT-BREACH" if raw_tag=="CARD-LIMIT-BREACH" else raw_tag
            if tag not in c.exempt_scopes: continue
            scope=c.exempt_scopes[tag]
            hid=r["household"]
            unit=(r["id"] if scope=="row" else (r["account"],r["post_date"][:7]) if scope=="acct_mo" else r["account"] if scope=="account" else hid)
            tags[(tag,c.split(hid))].add(unit)
    for (tag,split),count in tags.items():
        n+=1; edge=c.edge_ids.get("CARD-LIMIT-BREACH" if tag=="LIMIT-BREACH" else tag,{})
        quota=edge.get("min_pilot",0)
        if len(count)>3*quota:
            sample=sorted(count)[0] if count else ""
            bad.append(sample[0] if isinstance(sample,tuple) else str(sample))
    return _record(c,g,n,bad)


GATES: dict[str,Callable[[Context,dict],dict]]={
 "SPEND-TO-INCOME":spend_to_income,"MONTHLY-SPEND-SWING":monthly_spend_swing,"INCOME-REGULAR":income_regular,
 "INCOME-ONLY-CHEQUING":income_only_chequing,"CHQ-BALANCE-BOUND":chq_balance_bound,"CHQ-NEGATIVE-RATE":chq_negative_rate,
 "CARD-LIMIT":card_limit,"CARD-UTILIZATION":card_utilization,"CREDIT-BALANCE-ON-CARD":credit_balance_on_card,
 "CARD-PAYMENT-FUNDED":card_payment_funded,"CARD-PAYMENT-MIX":card_payment_mix,"MIN-PAYMENT":min_payment,
 "INTEREST-FROM-BALANCE":interest_from_balance,"ROWS-PER-ACCOUNT-MONTH":rows_per_account_month,"DATASET-VOLUME":dataset_volume,
 "ACCOUNT-TYPE-ACTIVITY":account_type_activity,"CATEGORY-AMOUNT-BAND":category_amount_band,"AMOUNT-DIGIT-REALISM":amount_digit_realism,
 "RECURRING-STABILITY":recurring_stability,"REFUND-SHARE":refund_share,"REFUND-CATEGORY":refund_category,
 "DUPLICATE-RATE":duplicate_rate,"LINK-COMPLETENESS":link_completeness,"LINK-LAG":link_lag,"HARD-NEGATIVES":hard_negatives,
 "POSTING-BUSINESS-DAY":posting_business_day,"POSTING-LAG-SHAPE":posting_lag_shape,"CALENDAR-VARIETY":calendar_variety,
 "PROFILE-FIT":profile_fit,"EXEMPT-BUDGET":exempt_budget,
 "DESCRIPTOR-PLAUSIBLE":descriptor_plausible,"DESCRIPTOR-SURFACE":descriptor_surface,
 "DESCRIPTOR-BANK-CONVENTIONS":descriptor_bank_conventions,
 "HARD-NEGATIVE-TIGHT":hard_negative_tight,
}


def main(argv: list[str] | None=None) -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True); p.add_argument("--gates",type=Path,default=Path(__file__).with_name("realism_gates.yaml"))
    p.add_argument("--profiles",type=Path); p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return _locked_report(a)


def _locked_report(a) -> int:
    started=time.monotonic()
    paths=[a.root/'plan.json',a.root/'build_receipt.json',a.gates,Path(__file__)]
    if a.profiles is not None: paths.extend(sorted(a.profiles.glob('*.json')))
    paths.extend(sorted((a.root/'tasks/matcher').glob('*.jsonl')))
    digest=hashlib.sha256()
    for path in paths:
        digest.update(str(path).encode('utf-8'))
        with path.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''): digest.update(block)
    identity=digest.hexdigest()
    if a.out.is_symlink(): raise ValueError('report_symlink_guard')
    if a.out.is_file() and a.out.stat().st_size<=32*1024*1024:
        cached=json.loads(a.out.read_text(encoding='utf-8'))
        if cached.get('input_identity')==identity:
            return int(any(r['status'] not in ('pass','warning') for r in cached['gates']))
    cfg=yaml.safe_load(a.gates.read_text(encoding="utf-8")); gates=cfg.get("gates",[])
    unknown=[g["id"] for g in gates if g["id"] not in GATES]
    if unknown: raise ValueError('unknown_gate_ids')
    c=Context(a.root,a.profiles)
    c.exempt_scopes={tag:gate["scope"] for gate in gates for tag in gate.get("exempt_tags",[])}
    results=[GATES[g["id"]](c,g) for g in gates]
    missing=sorted({r["missing_field"] for r in results if r["status"]=="not_evaluable"})
    report={"schema":"realism-gates-report-1","root":str(a.root),"gates":results,
            "summary":{"gates":len(results),"pass":sum(x["status"]=="pass" for x in results),"warning":sum(x['status']=='warning' for x in results),"fail":sum(x["status"]=="fail" for x in results),"not_evaluable":sum(x["status"]=="not_evaluable" for x in results),"not_evaluable_gates":[x["id"] for x in results if x["status"]=="not_evaluable"],"missing_fields":missing}}
    report["recomputed_mismatches"]={name:{"count":len(set(ids)),"unit_ids":sorted(set(ids))}
                                      for name,ids in c.recompute_mismatches.items()}
    report.update(input_identity=identity,wall_seconds=time.monotonic()-started,
                  checker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    temporary=a.out.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    os.replace(temporary,a.out)
    return int(any(r["status"] not in ('pass','warning') for r in results))


if __name__=="__main__":
    try: raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(type(e).__name__,file=sys.stderr); raise SystemExit(2)
