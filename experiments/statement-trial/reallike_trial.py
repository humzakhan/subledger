"""Sequential fictional extractor-transfer trial. Never opens private real artifacts.

Runs the UNMODIFIED extract.py and validate.py with a synthetic-only --root
equivalent. Their console channels are captured; only pass/fail and counts escape.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import runpy
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RENDER = runpy.run_path(str(HERE / "reallike_render.py"))
ROW_COUNTS = (0, 1, 5, 12, 25, 40, 65, 90, 120, 150)
DEFAULT_ROOT = Path("/mnt/f/projects/finance-models-data/synthetic/reallike-trial")


def fictional_truth(family: str, case: int) -> dict[str, Any]:
    """A fixed development design, independent of any real profile/content."""
    n = ROW_COUNTS[case]
    # Deliberate two-month gaps: independent cases, no invented continuity link.
    start = date(2030 + case // 6, 1 + case % 6 * 2, 1)
    end = start + timedelta(days=27)
    t: dict[str, Any] = {"schema": "statement-truth-2", "fictional": True, "language": "en", "currency": "CAD",
        "product": "chequing" if family == "tangerine_chq" else "credit_card",
        "period_start": start.isoformat(), "period_end": end.isoformat(),
        "account_number": "7777 xxxx xxxx 4242" if family == "tangerine_cc" else "FICT 00000 42424",
        "cards": [{"holder": "AVERY FICTIVA", "last4": "4242"}, {"holder": "ROWAN FICTIVA", "last4": "4343"}],
        "due_date": (end + timedelta(days=21)).isoformat(),
        "previous": "5000.00", "minimum": "25.00", "credit_limit": "50000.00", "available": "40000.00",
        "cash_limit": "5000.00", "available_cash": "5000.00", "rows": []}
    if family == "tangerine_chq":
        t["accounts"] = []
        for account_index, count in enumerate((n, n // 3)):
            balance = Decimal("5000.00")
            rows = []
            for i in range(count):
                d = start + timedelta(days=i * 27 // max(count, 1))
                direction = "credit" if i % 4 == 0 else "debit"
                fx = None
                amount = f"{Decimal(1000 + (i * 37 + case * 19) % 5000) / 100:.2f}"
                kind = "deposit" if direction == "credit" else "withdrawal"
                desc = "EFT Deposit from FICTIVA INDUSTRIES" if direction == "credit" else "EFT Withdrawal FICTIVA INDUSTRIES"
                if i % 11 == 2:
                    desc = "Visa Debit - Purchase\nFICTIVA EXAMPLE CITY"
                    direction, kind = "debit", "withdrawal"
                if i % 13 == 0:
                    desc = "Visa Debit - Purchase"
                    direction, kind, amount = "debit", "withdrawal", "7.00"
                    fx = {"currency": "USD", "amount": "5.00", "rate": "1.4000"}
                if count > 4 and i == count - 1:
                    kind, direction, amount, desc, fx = "interest", "credit", "0.25", "Interest Paid", None
                balance += Decimal(amount) * (1 if direction == "credit" else -1)
                rows.append({"trans_date": d.isoformat(), "post_date": d.isoformat(), "description": desc,
                    "direction": direction, "kind": kind, "amount": amount, "balance": f"{balance:.2f}", "fx": fx})
            t["accounts"].append({"product": "chequing", "account_number": f"777000000{account_index}",
                                  "opening": "5000.00", "closing": f"{balance:.2f}", "rows": rows})
    else:
        balance = Decimal(t["previous"])
        for i in range(n):
            d = start + timedelta(days=i * 26 // max(n, 1))
            kind, direction, desc, fx = "purchase", "debit", "FICTIVA MARKET EXAMPLETON", None
            amount = f"{Decimal(1000 + (i * 37 + case * 19) % 5000) / 100:.2f}"
            if i % 2 == 1:
                desc = "FICTIVA MARKET\nEXAMPLE CITY QC"
            if i % 13 == 0:
                desc = "FICTIVA MARKET"
                amount, fx = "7.00", {"currency": "USD", "amount": "5.00", "rate": "1.4000"}
            if n > 4 and i == 1:
                kind, direction, desc, amount, fx = "payment", "credit", "PAYMENT - THANK YOU", "125.00", None
            if n > 10 and i == 3:
                desc = "Pay Balance with Points" if family == "amex_cc" else "MONEY-BACK REWARD"
                kind, direction, amount, fx = "reward", "credit", "1.50", None
            if n > 4 and i == n - 1:
                kind, desc, amount, fx = "interest", "PURCHASE INTEREST", "5.00", None
            if n > 10 and i == n - 2:
                kind, desc, amount, fx = "fee", "ANNUAL FEE", "3.00", None
            if n > 10 and i == 4:
                kind, direction, desc, amount, fx = "refund", "credit", "FICTIVA RETURN", "2.25", None
            balance += Decimal(amount) * (1 if direction == "debit" else -1)
            reward = "$0.12" if kind == "purchase" and i % 3 == 0 else "$0.00"
            t["rows"].append({"trans_date": d.isoformat(), "post_date": min(d + timedelta(days=1), end).isoformat(),
                "description": desc, "amount": amount, "direction": direction, "kind": kind, "fx": fx, "card": i % 2,
                "reward": reward, "reward_category": "1" if kind == "purchase" else "–"})
        t["new_balance"] = f"{balance:.2f}"
        t["available"] = f"{Decimal(t['credit_limit']) - balance:.2f}"
    return t


def normalize_number(value: Any) -> Any:
    # Decimal equivalence preserves monetary exactness; never compare as floats.
    return str(Decimal(value).normalize()) if isinstance(value, str) else value


def matches(expected: Any, actual: Any, counts: Counter, prefix: str) -> None:
    """Compare a declared truth projection; count absent/extra rows independently."""
    if isinstance(expected, dict):
        for key, value in expected.items():
            if not isinstance(actual, dict) or key not in actual:
                counts["fields"] += 1
                counts["mismatch:" + prefix + "." + key + ".missing"] += 1
            else:
                matches(value, actual[key], counts, prefix + "." + key)
    elif isinstance(expected, list):
        counts["fields"] += 1
        if isinstance(actual, list) and len(expected) == len(actual):
            counts["matched"] += 1
        else:
            counts["mismatch:" + prefix + ".count"] += 1
        for i, value in enumerate(expected):
            matches(value, actual[i] if isinstance(actual, list) and i < len(actual) else None, counts, prefix + "[]")
    else:
        counts["fields"] += 1
        if prefix.rsplit(".", 1)[-1] in {"amount", "value", "running_balance", "rate"}:
            equal = normalize_number(expected) == normalize_number(actual)
        else:
            equal = expected == actual
        if equal:
            counts["matched"] += 1
        else:
            counts["mismatch:" + prefix] += 1


def compare(expected: dict[str, Any], extracted: dict[str, Any]) -> Counter:
    counts: Counter = Counter()
    actual = {"statement": extracted["statement"], "transactions": [],
              "account_sections": extracted["account_sections"], "summary": []}
    for row in extracted["transactions"]:
        actual["transactions"].append({**row, "lines": [line["text"] for line in row["lines"]]})
    # Summary extraction traverses page lines, independent left/right columns,
    # then interest tables. Match duplicate-preserving semantic keys, not order.
    unused = list(extracted["summary"])
    for item in expected["summary"]:
        exact = next((i for i, candidate in enumerate(unused) if all(
            normalize_number(candidate.get(k)) == normalize_number(v) if k == "value" else candidate.get(k) == v
            for k, v in item.items())), None)
        if exact is None:
            exact = next((i for i, c in enumerate(unused) if c["field"] == item["field"]), None)
        actual["summary"].append(unused.pop(exact) if exact is not None else {})
    if unused:
        counts["fields"] += len(unused)
        counts["mismatch:summary.extra"] += len(unused)
    matches(expected, actual, counts, "truth")
    return counts


def trial(root: Path, render_inputs: bool = True) -> dict[str, Any]:
    if not root.resolve().is_relative_to(DEFAULT_ROOT.resolve()):
        raise ValueError("trial outputs must stay in synthetic/reallike-trial")
    manifest = []
    receipts = []
    for family, (_, _, _, bank, account) in RENDER["FAMILIES"].items():
        for case in range(10):
            file_id = hashlib.sha256(f"reallike-1:{family}:{case}".encode()).hexdigest()[:12]
            path = root / "raw" / bank / account / (file_id + ".pdf")
            if render_inputs:
                receipt = RENDER["render"](family, fictional_truth(family, case), path)
            else:
                receipt = json.loads(path.with_suffix(".truth.json").read_text(encoding="utf-8"))
            t = receipt["truth"]
            manifest.append({"id": file_id, "split": "work", "kind": "pdf", "bank": bank, "account": account,
                "raw_path": path.relative_to(root).as_posix(), "sha256": RENDER["digest"](path),
                "period_start": t["period_start"], "period_end": t["period_end"], "statement_date": t["period_end"],
                "pages": receipt["expected_extraction"]["statement"]["page_count"]})
            receipts.append((family, file_id, receipt))
        print("pass\t" + ("rendered" if render_inputs else "reused") + "\t10", flush=True)
    manifest_path = root / "manifest.jsonl"
    manifest_path.write_text("".join(json.dumps(r) + "\n" for r in manifest), encoding="utf-8")
    extractor = HERE.parent / "real-extract" / "extract.py"
    validator = extractor.with_name("validate.py")
    hashes = {p.name: RENDER["digest"](p) for p in (extractor, validator)}
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture), contextlib.redirect_stderr(capture):
        extract_rc = runpy.run_path(str(extractor))["run"](root, "work")
        validate_rc = runpy.run_path(str(validator))["run"](root, "work")
    if hashes != {p.name: RENDER["digest"](p) for p in (extractor, validator)}:
        raise ValueError("extractor sources changed during trial")
    # Do not print captured diagnostics, IDs, text or exception messages.
    print(("pass" if extract_rc == 0 else "fail") + "\textraction\t30", flush=True)
    print(("pass" if validate_rc == 0 else "fail") + "\tvalidation\t30", flush=True)
    reports: dict[str, Any] = {}
    for family in RENDER["FAMILIES"]:
        counts: Counter = Counter()
        checks: Counter = Counter()
        mismatch: Counter = Counter()
        statements_exact = 0
        for fam, file_id, receipt in receipts:
            if fam != family:
                continue
            bank, account = RENDER["FAMILIES"][family][3:]
            extracted = json.loads((root / "extracted" / bank / account / (file_id + ".json")).read_text(encoding="utf-8"))
            validation = json.loads((root / "validation" / (file_id + ".json")).read_text(encoding="utf-8"))
            comp = compare(receipt["expected_extraction"], extracted)
            counts.update({k: v for k, v in comp.items() if not k.startswith("mismatch:")})
            mismatch.update({k: v for k, v in comp.items() if k.startswith("mismatch:")})
            counts["rows"] += len(extracted["transactions"])
            counts["pages"] += extracted["statement"]["page_count"]
            counts["words"] += len(extracted["evidence"]["words"])
            counts["unassigned_words"] += validation["coverage"]["counts"]["unassigned_words"]
            counts["fx_rows"] += sum(bool(r["foreign_currency"]) for r in extracted["transactions"])
            counts["wrapped_rows"] += sum(len(r["lines"]) > 1 for r in extracted["transactions"])
            sections = {r["section"] for r in extracted["transactions"]}
            counts["page_spanning_statements"] += any(len({r["page"] for r in extracted["transactions"] if r["section"] == section}) > 1 for section in sections)
            counts["account_sections"] += len(extracted["account_sections"])
            for name, result in validation.items():
                if isinstance(result, dict) and "pass" in result:
                    checks[name + ("_pass" if result["pass"] is True else "_fail" if result["pass"] is False else "_na")] += 1
            statements_exact += not mismatch_for(comp)
        gate = statements_exact == 10 and counts["unassigned_words"] == 0 and checks["reconcile_pass"] == 10 and not any(k.endswith("_fail") and v for k, v in checks.items())
        reports[family] = {"gate5_pass": gate, "statements": 10, "exact_statements": statements_exact,
            **dict(counts), "field_match_rate": counts["matched"] / counts["fields"], "checks": dict(checks), "mismatches": dict(mismatch)}
        print(("pass" if gate else "fail") + f"\tgate5\t{statements_exact}\t10\t{counts['matched']}\t{counts['fields']}", flush=True)
    report = {"schema": "reallike-transfer-report-1", "extractor_sources": hashes,
              "trial_source_sha256": RENDER["digest"](Path(__file__)), "templates": reports,
              "process_limit": 1, "projection": "all declared printed semantic truth fields; evidence checked by unchanged validator"}
    RENDER["dump"](root / "gate5-report.json", report)
    return report


def mismatch_for(counts: Counter) -> bool:
    return any(k.startswith("mismatch:") and v for k, v in counts.items())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--reuse-renders", action="store_true")
    args = parser.parse_args()
    result = trial(args.root, not args.reuse_renders)
    return int(not all(r["gate5_pass"] for r in result["templates"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
