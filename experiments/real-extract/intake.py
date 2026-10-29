"""Filename-led local statement intake with content-free diagnostics."""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

TOOL = "real-statement-intake"
VERSION = "2.1.0"
MAX_BYTES = 100_000_000
MAX_PAGES = 500
EXPECTED = {("amex", "credit-card"): 26, ("tangerine", "credit-card"): 10,
            ("tangerine", "chequing"): 9}
EXPECTED_HOLDOUT = {("amex", "credit-card"): 6,
                    ("tangerine", "credit-card"): 3, ("tangerine", "chequing"): 3}
MONTHS = {name.casefold(): n for n in range(1, 13)
          for name in (calendar.month_name[n], calendar.month_abbr[n])}
MONTHS.update({"fevrier": 2, "février": 2, "aout": 8, "août": 8,
               "decembre": 12, "décembre": 12})
MONTH_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÿ]+", re.UNICODE)
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%m-%d-%Y",
                "%d/%m/%Y", "%d-%m-%Y", "%b %d, %Y", "%B %d, %Y",
                "%b. %d, %Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y",
                "%d-%B-%Y", "%m/%d/%y", "%m-%d-%y")

AMEX_NAME = re.compile(r"^(20\d{2}-\d{2}-\d{2})(?: \(\d+\))?$", re.I)
TANG_CC_NAME = re.compile(
    r"^CreditCardStatement_([A-Za-z]{3})(\d{1,2})_(20\d{2})-"
    r"([A-Za-z]{3})(\d{1,2})_(20\d{2})$", re.I)
TANG_CC_COMPACT = re.compile(
    r"^CreditCardStatement_([A-Za-z]{3})(\d{1,2})-"
    r"([A-Za-z]{3})(\d{1,2})_(20\d{2})$", re.I)
TANG_CHEQ_NAME = re.compile(r"^Tangerine-Chequing_([A-Za-z]{3})(\d{2})$", re.I)


@dataclass
class Record:
    path: Path
    digest: str
    file_id: str
    originals: list[str]
    bank: str
    account: str
    kind: str
    start: str | None
    end: str | None
    statement_date: str | None
    pages: int | None
    has_text: bool | None
    size: int
    split: str = "work"
    csv_dates: list[date] | None = None
    csv_shapes: Counter[str] | None = None
    csv_months: Counter[str] | None = None
    content_bank: str = "unknown"
    content_account: str = "unknown"
    cycle_close: str | None = None
    has_pdf: bool | None = None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def token_shape(value: str) -> str:
    out = []
    for char in value:
        category = unicodedata.category(char)
        out.append("9" if char.isdigit() else "A" if char.isupper() else
                   "a" if char.islower() or category[0] in {"L", "M"} else char)
    return "".join(out)


def parse_csv_date(value: str) -> date | None:
    value = value.strip()
    if not value:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    # Handle ordinal-free month names with or without a comma/period.
    match = re.fullmatch(r"\s*([A-Za-zÀ-ÿ]+)\.?\s+(\d{1,2}),?\s+(\d{4})\s*", value)
    if match:
        month = MONTHS.get(match.group(1).casefold())
        if month:
            try:
                return date(int(match.group(3)), month, int(match.group(2)))
            except ValueError:
                return None
    return None


def parse_filename(path: Path) -> tuple[str, str, date, date, date] | None:
    stem = re.sub(r" \(\d+\)$", "", path.stem)
    match = AMEX_NAME.fullmatch(stem)
    if match:
        closing = date.fromisoformat(match.group(1))
        if closing.day != 3:
            return None
        prev_month = date(closing.year, closing.month, 1) - timedelta(days=1)
        start = date(prev_month.year, prev_month.month, 4)
        return "amex", "credit-card", start, closing, closing
    match = TANG_CC_NAME.fullmatch(stem)
    if match:
        sm, sd, sy, em, ed, ey = match.groups()
        start = date(int(sy), MONTHS[sm.casefold()], int(sd))
        end = date(int(ey), MONTHS[em.casefold()], int(ed))
        if end <= start:
            return None
        return "tangerine", "credit-card", start, end, end
    match = TANG_CC_COMPACT.fullmatch(stem)
    if match:
        sm, sd, em, ed, year = match.groups()
        start = date(int(year), MONTHS[sm.casefold()], int(sd))
        end_year = int(year) + (1 if MONTHS[em.casefold()] < MONTHS[sm.casefold()] else 0)
        end = date(end_year, MONTHS[em.casefold()], int(ed))
        if end <= start:
            return None
        return "tangerine", "credit-card", start, end, end
    match = TANG_CHEQ_NAME.fullmatch(stem)
    if match:
        month, yy = match.groups()
        year = 2000 + int(yy)
        number = MONTHS[month.casefold()]
        start = date(year, number, 1)
        end = date(year, number, calendar.monthrange(year, number)[1])
        return "tangerine", "chequing", start, end, end
    return None


def classify_text(text: str, metadata: dict[str, Any]) -> tuple[str, str]:
    probe = (" ".join(str(value) for value in metadata.values()) + " " + text[:30000]).casefold()
    if "american express" in probe or "amex" in probe:
        return "amex", "credit-card"
    if "tangerine" in probe:
        if any(k in probe for k in ("chequing", "debit")):
            return "tangerine", "chequing"
        if any(k in probe for k in ("credit card", "mastercard", "master card")):
            return "tangerine", "credit-card"
    return "unknown", "unknown"


def inspect_pdf(path: Path) -> tuple[str, str, int, bool]:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ValueError("page-limit")
        metadata = pdf.metadata or {}
        first = pdf.pages[0].extract_text() or "" if pdf.pages else ""
        bank, account = classify_text(first, metadata)
        text_present = any(bool((p.extract_text() or "").strip()) for p in pdf.pages)
        return bank, account, len(pdf.pages), text_present


AMEX_CSV_HEADER = ("Date", "Date Processed", "Description", "Amount")


def csv_record(path: Path) -> tuple[list[date], Counter[str], Counter[str], tuple[str, ...]]:
    dates: list[date] = []
    shapes: Counter[str] = Counter()
    month_tokens: Counter[str] = Counter()
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("missing-header")
        header = tuple(reader.fieldnames)
        for row in reader:
            raw = row.get("Date", "") or ""
            if raw:
                shapes[token_shape(raw)] += 1
                for token in MONTH_TOKEN_RE.findall(raw):
                    if token.casefold() in MONTHS:
                        month_tokens[token.casefold()] += 1
                parsed = parse_csv_date(raw)
                if parsed is not None:
                    dates.append(parsed)
    return dates, shapes, month_tokens, header


def is_csv(path: Path) -> bool:
    return path.suffix.casefold() == ".csv"


def find_inputs(source: Path) -> list[Path]:
    return sorted(p for p in source.iterdir() if p.is_file() and p.suffix.casefold() in {".pdf", ".csv"})


def assign_csv_accounts(records: list[Record]) -> None:
    amex_pdf_closes = {r.statement_date for r in records
                       if r.kind == "pdf" and (r.bank, r.account) == ("amex", "credit-card")}
    cycle_csvs: dict[str, list[str]] = defaultdict(list)
    for record in records:
        if record.kind != "csv":
            continue
        values = record.csv_dates or []
        with record.path.open("r", encoding="utf-8-sig", newline="") as stream:
            header = tuple(csv.reader(stream).__next__())
        if header != AMEX_CSV_HEADER:
            continue
        if not values:
            raise ValueError("amex-csv-no-parseable-dates")
        # The inclusive opening boundary can carry transactions dated on the
        # prior cycle's 3rd; the export's latest transaction establishes its
        # closing cycle.
        latest = max(values)
        close = (date(latest.year, latest.month, 3) if latest.day <= 3 else
                 date(latest.year + (latest.month == 12), latest.month % 12 + 1, 3))
        record.bank, record.account = "amex", "credit-card"
        record.cycle_close = close.isoformat()
        record.has_pdf = record.cycle_close in amex_pdf_closes
        cycle_csvs[record.cycle_close].append(record.file_id)
        if close.isoformat() in {"2026-04-03", "2026-05-03", "2026-06-03", "2026-07-03", "2026-09-03", "2026-10-03"}:
            record.split = "holdout"
        elif not record.has_pdf and close > date(2026, 4, 3):
            record.split = "holdout"
    duplicates = {close: ids for close, ids in cycle_csvs.items() if len(ids) > 1}
    if duplicates:
        raise ValueError("duplicate-csv-cycle")


def holdouts(records: list[Record]) -> dict[tuple[str, str], list[tuple[date, date]]]:
    periods: dict[tuple[str, str], list[tuple[date, date]]] = defaultdict(list)
    pdfs = [r for r in records if r.kind == "pdf" and r.start and r.end]
    by_account: dict[tuple[str, str], list[Record]] = defaultdict(list)
    for record in pdfs:
        by_account[(record.bank, record.account)].append(record)
    for account, items in by_account.items():
        if account == ("amex", "credit-card"):
            selected = sorted(items, key=lambda r: r.end or "", reverse=True)[:6]
        else:
            selected = sorted(items, key=lambda r: r.end or "", reverse=True)[:3]
        for record in selected:
            record.split = "holdout"
            start, end = date.fromisoformat(record.start or ""), date.fromisoformat(record.end or "")
            periods[account].append((start, end))
    for record in records:
        if record.kind != "csv" or not record.csv_dates:
            continue
        matches = [d for d in periods.get((record.bank, record.account), [])
                   if any(d[0] <= value <= d[1] for value in record.csv_dates)]
        if matches:
            record.split = "holdout"
    return periods


def verify_contract(records: list[Record], filename_counts: Counter[tuple[str, str]]) -> None:
    today = date.today()
    for record in records:
        if record.end and date.fromisoformat(record.end) > today:
            raise ValueError("future-period")
    for account, expected in EXPECTED.items():
        actual = sum(r.kind == "pdf" and (r.bank, r.account) == account for r in records)
        if actual != expected or filename_counts[account] != expected:
            raise ValueError("filename-count")
    for account, expected in EXPECTED_HOLDOUT.items():
        actual = sum(r.kind == "pdf" and r.split == "holdout" and
                     (r.bank, r.account) == account for r in records)
        if actual != expected:
            raise ValueError("holdout-count")


def build(source: Path, output: Path) -> list[Record]:
    records: list[Record] = []
    filename_counts: Counter[tuple[str, str]] = Counter()
    grouped: dict[str, list[Path]] = defaultdict(list)
    for path in find_inputs(source):
        grouped[sha256_file(path)].append(path)
    for digest, paths in sorted(grouped.items()):
        path = paths[0]
        safe_id = "unknown"
        try:
            size = path.stat().st_size
            if any(p.stat().st_size > MAX_BYTES for p in paths):
                raise ValueError("byte-limit")
            file_id = digest[:12]
            safe_id = file_id
            kind = "csv" if is_csv(path) else "pdf"
            if kind == "pdf":
                parsed_names = [parse_filename(p) for p in paths]
                parsed = next((value for value in parsed_names if value is not None), None)
                if parsed is None or any(value is not None and value != parsed for value in parsed_names):
                    raise ValueError("filename-pattern")
                bank, account, start, end, statement = parsed
                filename_counts[(bank, account)] += 1
                content_bank, content_account, pages, has_text = inspect_pdf(path)
                record = Record(path, digest, file_id, [p.name for p in paths], bank, account, kind, start.isoformat(),
                                end.isoformat(), statement.isoformat(), pages, has_text, size,
                                content_bank=content_bank, content_account=content_account)
            else:
                dates, shapes, months, _header = csv_record(path)
                record = Record(path, digest, file_id, [p.name for p in paths], "unknown", "unknown", kind,
                                min(dates).isoformat() if dates else None,
                                max(dates).isoformat() if dates else None,
                                None, None, None, size, csv_dates=dates,
                                csv_shapes=shapes, csv_months=months)
            records.append(record)
        except Exception as exc:
            print(f"fail\t{type(exc).__name__}\t{safe_id}\tpage-unknown", file=sys.stderr)
            raise SafeStop from None
    assign_csv_accounts(records)
    holdout_periods = holdouts(records)
    verify_contract(records, filename_counts)
    for r in records:
        suffix = r.path.suffix.lower()
        period_name = f"{r.start or 'unknown'}_{r.end or 'unknown'}"
        target = output / "raw" / r.bank / r.account / f"{period_name}_{r.file_id}{suffix}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(r.path, target)
    manifest = output / "manifest.jsonl"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("w", encoding="utf-8", newline="\n") as stream:
        for r in records:
            relative_raw = Path("raw") / r.bank / r.account / f"{r.start or 'unknown'}_{r.end or 'unknown'}_{r.file_id}{r.path.suffix.lower()}"
            row = {"id": r.file_id, "sha256": r.digest, "original_names": sorted(r.originals),
                   "bank": r.bank, "account": r.account, "kind": r.kind,
                   "period_start": r.start, "period_end": r.end, "statement_date": r.statement_date,
                   "pages": r.pages, "has_text_layer": r.has_text, "bytes": r.size,
                   "split": r.split, "cycle_close": r.cycle_close, "has_pdf": r.has_pdf,
                   "raw_path": relative_raw.as_posix(), "tool": TOOL, "version": VERSION}
            stream.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")
    return records


class SafeStop(Exception):
    pass


def report(records: list[Record]) -> None:
    buckets: dict[tuple[str, str, str], list[Record]] = defaultdict(list)
    for record in records:
        buckets[(record.bank, record.account, record.kind)].append(record)
    print("summary\tbank\taccount\tkind\tcount\tperiod_range\twork\tholdout\tmissing_months")
    for key, items in sorted(buckets.items()):
        dated = [r for r in items if r.start and r.end]
        lo, hi = (min(r.start for r in dated), max(r.end for r in dated)) if dated else ("unknown", "unknown")
        if key[:2] == ("amex", "credit-card"):
            covered = {r.statement_date[:7] for r in dated if r.statement_date}
        else:
            covered = {r.start[:7] for r in dated if r.start}
        missing: list[str] = []
        if dated and key[2] == "pdf":
            months = sorted(covered)
            if months:
                first, last = date.fromisoformat(months[0] + "-01"), date.fromisoformat(months[-1] + "-01")
                y, m = first.year, first.month
                while (y, m) <= (last.year, last.month):
                    value = f"{y:04d}-{m:02d}"
                    if value not in covered:
                        missing.append(value)
                    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        print("\t".join(("summary", *key, str(len(items)), f"{lo}..{hi}",
                         str(sum(r.split == "work" for r in items)),
                         str(sum(r.split == "holdout" for r in items)), ",".join(missing) or "none")))
    print("holdout\tid\tfilename_period")
    for record in records:
        if record.kind == "pdf" and record.split == "holdout":
            print(f"holdout\t{record.file_id}\t{record.start}..{record.end}")
    print("csv_shapes\tshape\tcount")
    shapes: Counter[str] = Counter()
    months: Counter[str] = Counter()
    for record in records:
        if record.csv_shapes:
            shapes.update(record.csv_shapes)
        if record.csv_months:
            months.update(record.csv_months)
    for shape, count in sorted(shapes.items()):
        print(f"csv_shapes\t{shape}\t{count}")
    print("csv_month_tokens\ttoken\tcount")
    for token, count in sorted(months.items()):
        print(f"csv_month_tokens\t{token}\t{count}")
    print("csv_coverage\tid\taccount\tmin_date\tmax_date\tdays\tholdout_overlap_dates")
    for record in records:
        if record.kind != "csv":
            continue
        values = record.csv_dates or []
        ranges = holdout_ranges_for(records, record.bank, record.account)
        overlap = sum(any(start <= value <= end for start, end in ranges) for value in values)
        print(f"csv_coverage\t{record.file_id}\t{record.bank}/{record.account}\t{record.start or 'unknown'}\t{record.end or 'unknown'}\t{len(values)}\t{overlap}")
    print("identification_crosscheck\tbank\taccount\tagree\tdisagree")
    for account in sorted(EXPECTED):
        rows = [r for r in records if r.kind == "pdf" and (r.bank, r.account) == account]
        agree = sum((r.content_bank, r.content_account) == account for r in rows)
        print(f"identification_crosscheck\t{account[0]}\t{account[1]}\t{agree}\t{len(rows)-agree}")
    print("csv_assignment\tid\tcycle_close\thas_pdf\tsplit")
    for record in records:
        if record.kind == "csv" and record.bank == "amex":
            print(f"csv_assignment\t{record.file_id}\t{record.cycle_close}\t{str(record.has_pdf).lower()}\t{record.split}")
    pdf_closes = {r.statement_date for r in records if r.kind == "pdf" and
                  (r.bank, r.account) == ("amex", "credit-card")}
    csv_closes = {r.cycle_close for r in records if r.kind == "csv" and r.bank == "amex"}
    known_closes = pdf_closes | csv_closes
    all_closes: set[str] = set()
    if known_closes:
        first = min(date.fromisoformat(value) for value in known_closes)
        last = max(date.fromisoformat(value) for value in known_closes)
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            all_closes.add(date(year, month, 3).isoformat())
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    print("amex_cycle_coverage\tcycle_close\tpdf\tcsv\tcovered")
    for close in sorted(all_closes):
        has_pdf = close in pdf_closes
        has_csv = close in csv_closes
        print(f"amex_cycle_coverage\t{close}\t{str(has_pdf).lower()}\t{str(has_csv).lower()}\t{str(has_pdf or has_csv).lower()}")
    missing = sorted(close for close in all_closes if close not in pdf_closes and close not in csv_closes)
    print(f"amex_cycle_coverage\tneither\t{','.join(missing) or 'none'}")


def holdout_ranges_for(records: list[Record], bank: str, account: str) -> list[tuple[date, date]]:
    return [(date.fromisoformat(r.start), date.fromisoformat(r.end)) for r in records
            if r.kind == "pdf" and r.split == "holdout" and r.bank == bank and r.account == account
            and r.start and r.end]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        records = build(args.source, args.output)
        report(records)
        return 0
    except SafeStop:
        return 1
    except Exception as exc:
        print(f"fail\t{type(exc).__name__}\tunknown\tpage-unknown", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
