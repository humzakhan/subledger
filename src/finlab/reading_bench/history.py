"""Fictional ledger histories, independent code gold and bounded tool execution."""
from __future__ import annotations

import operator
import random
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path

from .design import DESIGN_PATH, decimal_string
from .io import REPO, digest, pin, read, schema, sha, write

TEMPLATES = REPO / "configs/reader/m3-history-questions-v1.json"
OPS = {"eq": operator.eq, "ne": operator.ne, "lt": operator.lt, "lte": operator.le,
       "gt": operator.gt, "gte": operator.ge}
SIGNED = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")


@lru_cache(maxsize=16)
def validator(definition: str):
    from jsonschema import Draft202012Validator

    contract = schema("tools")
    return Draft202012Validator({"$defs": contract["$defs"], "$ref": f"#/$defs/{definition}"})


def select(ledger: list[dict], scope: dict) -> list[dict]:
    low = date.fromisoformat(scope["date_from"]) if "date_from" in scope else date.min
    high = date.fromisoformat(scope["date_to"]) if "date_to" in scope else date.max
    if low > high:
        raise ValueError("reversed date scope")
    return [row for row in ledger if low <= date.fromisoformat(row["date"]) <= high
            and all(row[name] == scope[name] for name in ("account_id", "currency", "category") if name in scope)]


def compute(rows: list[dict], operation: str, currency: str) -> dict:
    chosen = [r for r in rows if r["currency"] == currency]
    ids = [r["row_id"] for r in chosen]
    amounts = [Decimal(r["amount"]) for r in chosen]
    status, reason = "ok", "none"
    with localcontext() as ctx:
        ctx.prec = 64
        if operation == "count":
            value = len(chosen)
        elif operation == "list":
            value = ids.copy()
        elif operation == "sum":
            value = format(sum(amounts, Decimal("0")), "f")
        elif not chosen:
            value, status, reason = None, "unknown", "empty_result"
        else:
            extremum = (max if operation == "max" else min)(amounts)
            value = format(extremum, "f")
            ids = [ident for ident, number in zip(ids, amounts, strict=True) if number == extremum]
    return {"status": status, "reason": reason, "value": value, "currency": currency, "row_ids": ids}


@dataclass
class Result:
    tool: str
    rows: list[dict]
    value: dict


@dataclass
class Session:
    ledger: list[dict]
    balances: list[dict] = field(default_factory=list)
    routing: dict = field(default_factory=dict)
    results: dict[str, Result] = field(default_factory=dict)
    pending: dict[str, tuple] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if len(self.ledger) > 1000 or len({r["row_id"] for r in self.ledger}) != len(self.ledger):
            raise ValueError("ledger bounds or duplicate row IDs")
        if not all(validator("ledger_row").is_valid(r) for r in self.ledger):
            raise ValueError("invalid ledger rows")

    def _complete(self, result_id: str) -> list[dict]:
        result = self.results[result_id]
        if result.tool not in {"query", "filter"} or not result.value["complete"]:
            raise ValueError("incomplete or unsupported source result")
        return result.rows

    def step(self, call: dict, attempt: int) -> dict:
        if not 1 <= attempt <= 8 or not validator("call").is_valid(call):
            raise ValueError("invalid call schema or call budget")
        name, args = call["name"], call["arguments"]
        ident = "result-" + str(attempt)
        if ident in self.results:
            raise ValueError("result already issued")
        rows: list[dict] = []
        if name == "query":
            scope, limit, cursor = args["scope"], args.get("limit", 100), args.get("cursor")
            if "account_id" in scope and not any(r["account_id"] == scope["account_id"] for r in self.ledger):
                raise ValueError("unknown account scope")
            rows = select(self.ledger, scope)
            offset = 0
            if cursor:
                saved_scope, saved_limit, offset = self.pending[cursor]
                if scope != saved_scope or limit != saved_limit:
                    raise ValueError("pagination scope changed")
                self.pending.pop(cursor)
            page = rows[offset:offset + limit]
            next_cursor = None
            if offset + limit < len(rows):
                next_cursor = "cursor-" + str(attempt)
                self.pending[next_cursor] = (scope, limit, offset + limit)
            value = {"rows": page, "next_cursor": next_cursor, "complete": next_cursor is None}
        elif name == "filter":
            source = self._complete(args["result_id"])
            field_name = args["field"]
            val: str | Decimal | date = args["value"]
            convert = {"amount": Decimal, "date": date.fromisoformat}.get(field_name, str)
            if field_name not in {"amount", "date"} and args["operator"] not in {"eq", "ne"}:
                raise ValueError("ordering is supported only for dates and amounts")
            if field_name == "amount" and not SIGNED.fullmatch(val):
                raise ValueError("amount filter must be a canonical Decimal string")
            compare = OPS[args["operator"]]
            operand = convert(val)
            rows = [r for r in source if compare(convert(r[field_name]), operand)]
            value = {"row_ids": [r["row_id"] for r in rows], "complete": True}
        elif name == "aggregate":
            rows = self._complete(args["result_id"])
            value = compute(rows, args["operation"], args["currency"]) | {
                "operation": args["operation"]}
        elif name == "money.reconcile":
            scope = {name: args[name] for name in ("account_id", "date_from", "date_to")}
            rows = select(self.ledger, scope)
            ids = [r["row_id"] for r in rows]
            if len(set(args["row_ids"])) != len(ids) or set(ids) != set(args["row_ids"]):
                raise ValueError("reconciliation evidence does not cover the scoped rows")
            balances = [r for r in self.balances if all(r[k] == v for k, v in scope.items())]
            value = {"status": "unknown", "reason": "missing_evidence", "delta": None,
                     "currency": None, "row_ids": ids}
            if len(balances) == 1 and all(r["currency"] == balances[0]["currency"] for r in rows):
                balance = balances[0]
                change = Decimal(compute(rows, "sum", balance["currency"])["value"])
                with localcontext() as ctx:
                    ctx.prec = 64
                    delta = Decimal(balance["opening"]) + change - Decimal(balance["closing"])
                value |= {"status": "ok", "reason": "none", "delta": format(delta, "f"),
                          "currency": balance["currency"]}
        elif name == "tm-cat":
            fixture = self.routing[args["transaction_id"]]
            if (args["descriptor"] != fixture["descriptor"] or args["chart_version"] != fixture["chart_version"]
                    or set(args["candidate_categories"]) != set(fixture["ranked_categories"])):
                raise ValueError("routing fixture mismatch")
            value = {"ranked_categories": fixture["ranked_categories"]}
        elif name == "tm-gate":
            fixture = self.routing[args["transaction_id"]]
            prior = self.results[args["cat_result_id"]]
            if (prior.tool != "tm-cat" or prior.rows != [{"transaction_id": args["transaction_id"]}]
                    or args["policy_version"] != fixture["policy_version"]):
                raise ValueError("invalid category result or policy")
            value = {"decision": fixture["decision"], "category": fixture["category"]}
        else:
            raise ValueError("unsupported tool")
        if name == "tm-cat":
            rows = [{"transaction_id": args["transaction_id"]}]
        value["result_id"] = ident
        if not validator("result").is_valid({"tool": name, "result": value}):
            raise ValueError("tool produced an invalid result")
        self.results[ident] = Result(name, rows, value)
        return value


def _gold(ledger: list[dict], question: dict) -> dict:
    """Calculate answers independently of Session/compute, including filters."""
    kind, scope = question["operation"], question["scope"]
    if kind == "clarify":
        return {"status": "clarify", "reason": "ambiguous_currency", "value": None,
                "currency": None, "row_ids": []}
    chosen = []
    for row in ledger:
        if (row["account_id"] == scope["account_id"] and row["currency"] == scope["currency"]
                and scope["date_from"] <= row["date"] <= scope["date_to"]
                and ("category" not in scope or scope["category"] == row["category"])):
            chosen.append((Decimal(row["amount"]), row["row_id"]))
    currency = scope["currency"]
    ids = [i for _, i in chosen]
    if kind == "count":
        value = len(chosen)
    elif kind == "sum":
        value = format(sum((v for v, _ in chosen), Decimal("0")), "f")
    elif chosen:
        ordered = sorted(chosen)
        extremum = ordered[-1 if kind == "max" else 0][0]
        ids = [i for v, i in chosen if v == extremum]
        value = format(extremum, "f")
    else:
        return {"status": "unknown", "reason": "empty_result", "value": None,
                "currency": currency, "row_ids": []}
    return {"status": "ok", "reason": "none", "value": value, "currency": currency, "row_ids": ids}


def _fixtures(index: int, seed: int, templates: dict) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    lang = ("EN", "FR")[index % 2]
    main = ("CAD", "USD")[(index // 2) % 2]
    currencies = (main, "USD" if main == "CAD" else "CAD")
    start = date(2025, rng.randrange(1, 13), 1)
    first = "H" + str(rng.randrange(100000, 499999))
    second = "H" + str(rng.randrange(500000, 999999))
    cats = ("garden", "travel", "fees", "transfer") if lang == "EN" else ("jardin", "voyage", "frais", "transfert")
    labels = ("Cloudfern", "Larch Drum", "Pebble Crane") if lang == "EN" else ("Nuage Fougère", "Tambour Mélèze", "Grue Galet")
    ledger = []
    for day in range(20):
        for account_no, account in enumerate((first, second)):
            category = cats[day % len(cats)]
            cents = rng.randrange(400, 63000)
            cents *= -1 if (day + account_no) % 3 else 1
            ident = f"h{index:02}-{day:02}-{account_no}"
            ledger.append({"row_id": ident, "account_id": account,
                           "date": (start + timedelta(days=day)).isoformat(),
                           "category": category, "description": rng.choice(labels),
                           "currency": currencies[account_no], "amount": decimal_string(cents),
                           "original_amount": None, "original_currency": None})
    scope = {"account_id": first, "currency": main, "date_from": start.isoformat(),
             "date_to": (start + timedelta(days=15)).isoformat()}
    questions = []
    extremum = "max" if index % 4 < 2 else "min"
    for kind, extra, operation in (("sum", {"category": cats[0]}, "sum"), ("count", {}, "count"),
                                   (extremum, {"category": cats[1]}, extremum),
                                   ("empty", {"category": "printing" if lang == "EN" else "impression"}, "max"),
                                   ("ambiguous", {}, "clarify")):
        qscope = {} if kind == "ambiguous" else scope | extra
        q = {"id": f"history-dev-{index:02}:{kind}", "language": lang, "currency": main,
             "template": kind, "question": templates[lang][kind].format(**qscope), "scope": qscope,
             "operation": operation, "ordered_rows": False}
        q["gold"] = _gold(ledger, q)
        questions.append(q)
    return ledger, questions


def build(root: Path) -> Path:
    templates = read(TEMPLATES)
    seed = read(DESIGN_PATH)["history_seed"]
    rng = random.Random(seed)
    histories = []
    for index in range(40):
        ident = f"history-dev-{index:02}"
        local_seed = rng.getrandbits(63)
        ledger, questions = _fixtures(index, local_seed, templates)
        ledger_path = root / "history" / f"{ident}.json"
        write(ledger_path, ledger)
        histories.append({"id": ident, "group_id": ident, "seed": local_seed, "ledger": pin(root, ledger_path),
                          "fingerprint": digest([(r["date"], r["category"], r["currency"], r["amount"])
                                                 for r in ledger]), "questions": questions})
    path = root / "dev.history.json"
    write(path, {"version": "m3-history-v1", "split": "dev", "seed": seed, "template_sha256": sha(TEMPLATES),
                 "tools_sha256": sha(REPO / "schemas/reader/tools-v1.json"),
                 "generator_sha256": sha(Path(__file__)), "histories": histories})
    return path


def same_answer(a: dict, b: dict, ordered: bool) -> bool:
    if any(a[key] != b[key] for key in ("status", "reason", "currency")):
        return False
    x, y = a["value"], b["value"]
    if isinstance(x, str) and isinstance(y, str):
        if Decimal(x) != Decimal(y):
            return False
    elif x != y:
        return False
    lhs, rhs = a["row_ids"], b["row_ids"]
    return (lhs == rhs if ordered else len(lhs) == len(rhs) and set(lhs) == set(rhs))


def score_question(ledger: list[dict], question: dict, prediction: dict) -> dict:
    from .io import loads

    session = Session(ledger)
    calls = prediction.get("calls", [])
    if not isinstance(calls, list):
        calls = []
    attempts, valid = len(calls), 0
    elapsed = prediction.get("elapsed_seconds", 0)
    has_failure = prediction.get("error") is not None or not isinstance(elapsed, (int, float)) or elapsed > 180
    for i, raw in enumerate(calls[:8], 1):
        try:
            session.step(loads(raw), i)
        except (ValueError, KeyError, TypeError, ArithmeticError):
            continue
        valid += 1
    supported = exact = scoped = False
    try:
        answer = loads(prediction["raw"])
        if validator("answer").is_valid(answer):
            result = session.results[answer["result_id"]]
            if question["operation"] == "clarify":
                scoped = (result.tool == "query" and result.value["complete"]
                             and {r["currency"] for r in result.rows} == {r["currency"] for r in ledger}
                             and len({r["currency"] for r in result.rows}) > 1)
                supported = scoped
            elif result.tool == "aggregate" and result.value["operation"] == question["operation"]:
                scope = question["scope"]
                supporting = {r["row_id"] for r in result.rows if r["currency"] == scope["currency"]}
                correct_scope = {r["row_id"] for r in select(ledger, scope)}
                scoped = supporting == correct_scope
                supported = scoped and same_answer(answer, result.value, question["ordered_rows"])
            exact = same_answer(answer, question["gold"], question["ordered_rows"])
    except (ValueError, KeyError, TypeError, ArithmeticError):
        pass
    return {"valid_calls": valid, "attempted_calls": attempts,
            "valid_trace": int(bool(attempts and valid == attempts and scoped and not has_failure)),
            "exact_supported": int(bool(valid and valid == attempts and supported and exact and not has_failure)),
            "questions": 1}
