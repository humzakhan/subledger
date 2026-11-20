"""Render and fingerprint the bounded M4 admission smoke in fresh staging."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from random import Random

from finlab.reading_bench.intake import MODEL_HASHES, POLICY, native, page_text
from finlab.reading_bench.io import REPO, canonical, digest, pin, read, schema, sha, write
from finlab.reading_bench.legacy import fingerprint, norm
from finlab.readerdata.layouts import (
    LAYOUTS,
    SHARED_DESIGNS,
    Account,
    Currency,
    FxOriginal,
    Language,
    Product,
    Statement,
    Transaction,
    seed_key,
)
from finlab.readerdata.render import (
    PDF_CREATED,
    TEMPLATE,
    WEASYPRINT_VERSION,
    layout_sha256,
    render_pdf,
    render_source_pins,
)

RECIPE = REPO / "configs/reader/m4-data-v1.yaml"
EXCLUSIONS = REPO / "configs/reader/m3-exclusions-v1.json"
EXCLUSIONS_SHA256 = "32506ac701417ed3a1c7188a66e088a5cad656712d3d46ebb4a9afb6d77c7493"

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
    count = {"f01": 29, "f17": 28, "f19": 18, "f20": 13}.get(family_id, 6)
    accounts = [_account(6600 + index, product, currency, language, count, rng)]
    if family_id in ("f13", "f16", "f21"):
        accounts.append(_account(6680 + index, "chequing", "USD", language, 4, rng))
    return Statement(language, *_SMOKE_DATES, tuple(accounts))


def _render_one(output: Path, family_id: str, index: int) -> None:
    import pdfplumber

    sample = _sample(family_id, index)
    pdf = output / f"{family_id}.pdf"
    receipt = render_pdf(sample, pdf, family_id=family_id)
    intake = native(pdf)
    text = [page["text"] for page in intake["pages"]]
    title = "Relevé mensuel" if sample.language == "fr" else "Monthly statement"
    if len(text) != receipt.pages or any(title not in page for page in text):
        raise ValueError("a rendered page lacks its extractable header")
    combined = "\n".join(text)
    if any(account.masked_number[-4:] not in combined for account in sample.accounts):
        raise ValueError("a rendered account lacks its extractable suffix")
    with pdfplumber.open(pdf) as document:
        metadata = {key: document.metadata.get(key) for key in ("Producer", "CreationDate")}
    expected = {
        "Producer": f"WeasyPrint {WEASYPRINT_VERSION}",
        "CreationDate": "D:" + "".join(c for c in PDF_CREATED if c.isdigit()) + "Z",
    }
    if metadata != expected:
        raise ValueError(f"PDF metadata mismatch: {metadata}")

    truth = output / f"{family_id}.truth.json"
    truth.write_bytes(canonical(json.loads(json.dumps(asdict(sample), default=str))))
    intake_path = output / f"{family_id}.intake.json"
    intake_path.write_bytes(canonical(intake))
    raw_text = output / f"{family_id}.txt"
    raw_text.write_bytes(page_text(intake["pages"]).encode("utf-8"))
    rows = [(tx.transaction_date.isoformat(), tx.description, str(tx.effect))
            for account in sample.accounts for tx in account.transactions]
    print(json.dumps({
        **asdict(receipt), "seed_key": seed_key(family_id, index, smoke=True),
        "language": sample.language, "accounts": len(sample.accounts), "pdf_metadata": metadata,
        "structural_fingerprint": fingerprint(rows),
        "normalized_intake_fingerprint": digest([norm(page) for page in text]),
        "normalized_intake_text_fingerprint": digest(norm("\n".join(text))),
        "files": [pin(output, path) for path in (pdf, truth, intake_path, raw_text)],
    }))


def _load_recipe(exclusion_path: Path) -> tuple[dict, dict]:
    import yaml

    if sha(exclusion_path) != EXCLUSIONS_SHA256:
        raise ValueError("frozen M3 exclusions hash mismatch")
    exclusions = read(exclusion_path)
    recipe = yaml.safe_load(RECIPE.read_bytes())
    if recipe["exclusions"]["sha256"] != EXCLUSIONS_SHA256:
        raise ValueError("recipe does not pin the frozen M3 exclusions")
    if set(recipe["layouts"]) != LAYOUTS.keys():
        raise ValueError("recipe layout inventory differs from renderer")
    if any(recipe["layouts"][name]["role"] != layout.role for name, layout in LAYOUTS.items()):
        raise ValueError("recipe layout roles differ from renderer")
    for item in ("source_pins", "contracts"):
        for entry in recipe[item].values():
            raw = (REPO / entry["path"]).read_bytes()
            if entry.get("bytes") == "lf_normalized":
                raw = raw.replace(b"\r\n", b"\n")
            if sha256(raw).hexdigest() != entry["sha256"]:
                raise ValueError(f"recipe pin mismatch: {entry['path']}")
    if recipe["intake_policy"] != POLICY or recipe["tools_limits"] != schema("tools")["$defs"]["limits"]["const"]:
        raise ValueError("recipe policy differs from shared contracts")
    if recipe["contracts"]["legacy_adapter"]["sha256"] != exclusions["bench_v1"]["adapter_sha256"]:
        raise ValueError("legacy adapter differs from frozen M3 exclusions")
    degradation = recipe["degradation"]
    if any(degradation["ocr_artifact_pins"].get(name) != expected
           for name, expected in MODEL_HASHES.values()):
        raise ValueError("planned OCR weights differ from the shared intake pins")
    preset_hashes = {digest(values) for values in degradation["presets"].values()}
    namespaces = {recipe["namespaces"][key] for key in ("train_statement", "dev_statement", "scan", "smoke")}
    for paired in ("pilot_statement", "history", "routing", "pilot_history", "pilot_routing"):
        namespaces.update(recipe["namespaces"][paired].values())
    if (preset_hashes.intersection(exclusions["reserved"]["noise_preset_hashes"])
            or namespaces.intersection(exclusions["reserved"]["seed_namespaces"])):
        raise ValueError("recipe overlaps a frozen M3 preset or seed namespace")
    return recipe, exclusions


def _layout_records(recipe: dict, exclusions: dict) -> dict:
    sources = render_source_pins(TEMPLATE.read_bytes())
    records = {}
    for name, layout in LAYOUTS.items():
        planned = recipe["layouts"][name]
        structure = planned["structure"]
        full = {**structure, "shape": layout.name, "date_style": layout.date_style,
                "money_style": layout.money_style, "font": layout.font}
        relative = {**structure, "fields": sorted(structure["fields"])}
        shared = digest(SHARED_DESIGNS[name]) if name in SHARED_DESIGNS else None
        if shared != planned.get("shared_design_sha256") or shared != exclusions["reusable_design_hashes"].get(name):
            raise ValueError(f"M3 shared design mismatch: {name}")
        records[name] = {
            "family_id": name, "role": layout.role, "layout_sha256": layout_sha256(name, sources),
            "shared_design_sha256": shared, "shared_design": SHARED_DESIGNS.get(name),
            "full_layout_shape": full, "full_layout_shape_sha256": digest(full),
            "relative_layout_shape": relative, "relative_layout_shape_sha256": digest(relative),
        }
    novel_shapes = [r["relative_layout_shape_sha256"] for r in records.values()
                    if r["role"] != "seen_shared"]
    shared_shapes = {r["relative_layout_shape_sha256"] for r in records.values()
                     if r["role"] == "seen_shared"}
    if len(set(novel_shapes)) != len(novel_shapes) or shared_shapes.intersection(novel_shapes):
        raise ValueError("a new M4 family duplicates a relative layout descriptor")
    return records


def _smoke_pass(output: Path, families: list[str], hash_seed: str) -> dict:
    output.mkdir()
    observed = {}
    for index, family_id in enumerate(families):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--out", str(output),
             "--worker", family_id, "--ordinal", str(index)],
            capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
            env=os.environ | {"PYTHONHASHSEED": hash_seed},
        )
        if result.returncode != 0:
            raise RuntimeError(f"{family_id}: {result.stderr.rstrip()}")
        observed[family_id] = json.loads(result.stdout)
        write(output / "receipts.json", observed)
    return observed


def _request(recipe: dict, exclusions: dict, output: Path) -> dict:
    layouts = _layout_records(recipe, exclusions)
    families = recipe["smoke"]["families"]
    if not 1 <= len(set(families)) == len(families) <= 12 or not set(families) <= layouts.keys():
        raise ValueError("invalid admission smoke family inventory")
    first = _smoke_pass(output / "first", families, "31")
    repeat = _smoke_pass(output / "repeat", families, "89")
    smoke = list(first.values())
    pdf_matches = sum(first[name]["pdf_sha256"] == repeat[name]["pdf_sha256"] for name in families)
    evidence_matches = sum(
        all(first[name][field] == repeat[name][field] for field in (
            "input_sha256", "structural_fingerprint", "normalized_intake_fingerprint"
        )) for name in families
    )
    content = {file["sha256"] for r in smoke for file in r["files"]}
    content.update(r["input_sha256"] for r in smoke)
    content.update(file["sha256"] for r in repeat.values() for file in r["files"])
    documents = {r["structural_fingerprint"] for r in smoke}
    intakes = {r["normalized_intake_fingerprint"] for r in smoke}
    full = {r["full_layout_shape_sha256"] for r in layouts.values()}
    relative = {r["relative_layout_shape_sha256"] for r in layouts.values()}
    legacy = exclusions["bench_v1"]["parents"]
    reserved_content = set(exclusions["reserved"]["content_hashes"])
    reserved_content.update(value for parent in legacy for value in parent["content_hashes"].values())
    reserved_documents = set(exclusions["reserved"]["structural_fingerprints"])
    reserved_documents.update(parent["structural_fingerprint"] for parent in legacy)
    blocked_sources = set(exclusions["reserved"]["generator_hashes"] + exclusions["reserved"]["template_hashes"])
    source_hashes = set().union(*(r["source_sha256"].values() for r in smoke)) | {
        recipe["source_pins"]["smoke"]["sha256"]
    }
    if (content & reserved_content or documents & reserved_documents or source_hashes & blocked_sources
            or len(documents) != len(families) or len(intakes) != len(families)):
        raise ValueError("smoke intersects a frozen public exclusion or contains duplicate fixtures")
    if any(r["layout_sha256"] != layouts[r["family_id"]]["layout_sha256"] for r in smoke):
        raise ValueError("smoke layout pin differs from planned inventory")
    return {
        "version": 1, "kind": "m4_admission_request", "admission_status": "awaiting_custodian",
        "canonicalization": {
            "layout_and_sets": "M3 canonical JSON (UTF-8, sorted keys, compact, one LF); SHA-256",
            "relative_layout": "grouping, account scope, topology, and order-insensitive semantic field set",
            "statement": "finlab.reading_bench.legacy.fingerprint",
            "normalized_intake": "M3 legacy.norm per raw page in page order, then canonical JSON SHA-256",
            "normalized_intake_text": "M3 legacy.norm of LF-joined raw pages, then canonical JSON SHA-256",
        },
        "frozen_exclusions_sha256": EXCLUSIONS_SHA256, "recipe_sha256": sha(RECIPE),
        "prior_receipt_sha256": recipe["custody"]["prior_receipt_sha256"],
        "overlap_checker_sha256": recipe["custody"]["overlap_checker_sha256"],
        "retired_families": recipe["retired_families"], "layouts": list(layouts.values()),
        "smoke_fixtures": smoke, "m4_smoke_fixtures": len(smoke),
        "m4_train_layouts": sum(r["role"] != "dev_only" for r in layouts.values()),
        "m4_dev_layouts": sum(r["role"] == "dev_only" for r in layouts.values()),
        "m4_expected_shared_layouts": len(SHARED_DESIGNS),
        "m4_smoke_rows": sum(r["rows"] for r in smoke), "m4_smoke_pages": sum(r["pages"] for r in smoke),
        "m4_source_sha256": sorted(source_hashes), "m4_source_set_sha256": digest(sorted(source_hashes)),
        "m4_content_sha256": sorted(content), "m4_content_set_sha256": digest(sorted(content)),
        "m4_document_set_sha256": digest(sorted(documents)),
        "m4_normalized_intake_set_sha256": digest(sorted(intakes)),
        "m4_layout_hash_set_sha256": digest(sorted(r["layout_sha256"] for r in layouts.values())),
        "m4_full_layout_set_sha256": digest(sorted(full)), "m4_relative_layout_set_sha256": digest(sorted(relative)),
        "determinism": {
            "scope": "same local WSL render stack; independent workers and PYTHONHASHSEED values 31 and 89",
            "python": platform.python_version(), "weasyprint": WEASYPRINT_VERSION, "intake": POLICY["native"],
            "pdf_matches": pdf_matches, "truth_and_normalized_intake_matches": evidence_matches,
            "comparison_pairs": len(smoke), "repeat_pdf_sha256": {name: r["pdf_sha256"] for name, r in repeat.items()},
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New scratch directory")
    parser.add_argument("--exclusions", type=Path, default=EXCLUSIONS,
                        help="Frozen exclusions file. An archived copy must match the recipe hash.")
    parser.add_argument("--worker", choices=tuple(LAYOUTS), help=argparse.SUPPRESS)
    parser.add_argument("--ordinal", type=int, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        _render_one(args.out, args.worker, args.ordinal)
        return

    if args.out.resolve().is_relative_to(REPO):
        parser.error("--out must be fresh staging outside the checkout")
    recipe, exclusions = _load_recipe(args.exclusions)
    args.out.mkdir()
    request = _request(recipe, exclusions, args.out)
    write(args.out / "admission-request.json", request, pretty=True)
    matches = request["determinism"]["pdf_matches"]
    print(f"{matches}/{request['m4_smoke_fixtures']} PDF bytes reproduced in {args.out}")


if __name__ == "__main__":
    main()
