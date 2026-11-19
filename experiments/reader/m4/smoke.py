"""One small fictional PDF per Phase A training layout. No corpus export."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from random import Random

from finlab.readerdata.layouts import (
    TRAIN_LAYOUTS,
    Account,
    Currency,
    FxOriginal,
    Language,
    Product,
    Statement,
    Transaction,
    seed_key,
)
from finlab.readerdata.render import render_pdf

_DESCRIPTIONS = {
    "en": ("Copper Reed Workshop", "Mallow Lamp Bicycle Repair", "Dayglass Printing",
           "North Mosaic Greenhouse", "Fable Spruce Books", "Apricot Fold Textile Studio"),
    "fr": ("Atelier du Sureau Cuivré", "Vélos Lanterne Mauve", "Imprimerie Verre du Jour",
           "Serre Mosaïque du Nord", "Librairie Épinette de Fable", "Textiles Pli d’Abricot"),
}
_EFFECTS = ("-4.20", "-81.01", "254.83", "-12.75", "-6.50", "-1324.18")
_SMOKE_DATES = (date(2032, 2, 1), date(2032, 2, 29))


def _account(index: int, product: Product, currency: Currency, language: Language,
             count: int, rng: Random) -> Account:
    start, _ = _SMOKE_DATES
    rows = []
    for slot in range(count):
        day = start + timedelta(days=min(slot // 2, 27))
        description = _DESCRIPTIONS[language][rng.randrange(len(_DESCRIPTIONS[language]))]
        value = Decimal(_EFFECTS[slot % len(_EFFECTS)])
        if product == "credit_card":
            value = -value
        original_currency: Currency = "USD" if currency == "CAD" else "CAD"
        original = FxOriginal(original_currency, Decimal("3.15")) if slot == 0 else None
        rows.append(Transaction(day, day + timedelta(days=1) if slot % 2 else None,
                                description, value, original))
    return Account(f"•••• {index:04}", product, currency, Decimal("18750.01"), tuple(rows))


def _sample(family_id: str, index: int) -> Statement:
    rng = Random(seed_key(family_id, index, smoke=True))
    language: Language = "fr" if index & 1 else "en"
    currency: Currency = "USD" if index & 2 else "CAD"
    product: Product = "chequing" if index & 4 else "credit_card"
    count = 29 if family_id == "f01" else 6
    accounts = [_account(6600 + index, product, currency, language, count, rng)]
    if family_id in ("f13", "f16"):
        accounts.append(_account(6680 + index, "chequing", "USD", language, 4, rng))
    return Statement(language, *_SMOKE_DATES, tuple(accounts))


def _render_one(output: Path, family_id: str) -> None:
    import pdfplumber

    index = tuple(TRAIN_LAYOUTS).index(family_id)
    sample = _sample(family_id, index)
    pdf = output / f"{family_id}.pdf"
    receipt = render_pdf(sample, pdf, family_id=family_id)
    with pdfplumber.open(pdf) as document:
        text = [page.extract_text() for page in document.pages]
    title = "Relevé mensuel" if sample.language == "fr" else "Monthly statement"
    if len(text) != receipt.pages or any(title not in page for page in text):
        raise ValueError("a rendered page lacks its extractable header")
    combined = "\n".join(text)
    if any(account.masked_number[-4:] not in combined for account in sample.accounts):
        raise ValueError("a rendered account lacks its extractable suffix")
    print(json.dumps({**asdict(receipt), "seed_key": seed_key(family_id, index, smoke=True),
                      "language": sample.language, "accounts": len(sample.accounts),
                      "text_pages": len(text), "pdfplumber_version": pdfplumber.__version__,
                      "python_version": platform.python_version()}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New scratch directory")
    parser.add_argument("--worker", choices=tuple(TRAIN_LAYOUTS), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        _render_one(args.out, args.worker)
        return

    args.out.mkdir()
    with (args.out / "receipts.jsonl").open("x", encoding="utf-8") as receipts:
        for family_id in TRAIN_LAYOUTS:
            try:
                result = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve()), "--out", str(args.out),
                     "--worker", family_id],
                    capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
                )
            except subprocess.TimeoutExpired:
                receipts.write(json.dumps({"family_id": family_id, "failure": "timeout"}) + "\n")
                raise
            if result.returncode != 0:
                receipts.write(json.dumps({"family_id": family_id, "failure": "render_or_read"}) + "\n")
                raise RuntimeError(result.stderr.rstrip())
            receipts.write(json.dumps(json.loads(result.stdout), sort_keys=True) + "\n")
    print(f"Rendered and reopened {len(TRAIN_LAYOUTS)} smoke PDFs in {args.out}")


if __name__ == "__main__":
    main()
