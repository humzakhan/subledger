"""Hash-pin the public benchmark and populate the M4 exclusion inventory."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from .design import DESIGN_PATH, VOCAB_PATH
from .generate import public_root
from .history import TEMPLATES
from .io import REPO, digest, member, pin, read, read_pin, sha, write

EXCLUSIONS = REPO / "configs/reader/m3-exclusions-v1.json"


def make_manifest(root: Path, split: str) -> Path:
    e = root / f"{split}.extraction.json"
    extraction = read(e)
    if extraction["failures"] or len(extraction["records"]) != 120:
        raise ValueError("extraction cohort incomplete")
    groups = extraction["records"]
    if len({r["group_id"] for r in groups}) != len(groups):
        raise ValueError("extraction grouping collision")
    counts = extraction["summary"]["counts"]
    if counts["multi_page"] < 60 or counts["multi_account"] < 30 or counts["fx_parents"] < 30:
        raise ValueError("extraction coverage quota")
    cells: dict[str, list[int]] = {}
    for k, v in counts.items():
        if "/" in k:
            cells.setdefault(k.split("/")[0], []).append(v)
    if len(cells) != 4 or any(len(v) != 4 or len(set(v)) != 1 for v in cells.values()):
        raise ValueError("unbalanced family language/currency cells")
    for record in groups:
        if {v["input_type"] for v in record["variants"]} != {"native", "noise"}:
            raise ValueError("missing native/noise pair")
        for ref in record["files"].values():
            artifact = member(root, ref["path"])
            if artifact.stat().st_size != ref["bytes"] or sha(artifact) != ref["sha256"]:
                raise ValueError("public original or derivative hash mismatch")
        for variant in record["variants"]:
            read_pin(root, variant["targets"])
            intake = read_pin(root, variant["intake"])
            files = record["files"]
            source = (files["native.pdf"]["sha256"] if variant["input_type"] == "native"
                      else digest([files[k]["sha256"] for k in sorted(files) if k.endswith(".jpg")]))
            if intake["source_sha256"] != source or len(intake["pages"]) != record["pages"]:
                raise ValueError("intake source or page count mismatch")
    history_path = root / "dev.history.json"
    h = None
    history_counts = {}
    if split == "dev":
        h = pin(root, history_path)
        history = read_pin(root, h)["histories"]
        q_count = Counter((q["language"], q["currency"]) for s in history for q in s["questions"])
        if len(history) != 40 or list(q_count.values()) != [50] * 4 or any(len(s["questions"]) != 5 for s in history):
            raise ValueError("history quota")
        if len({s["group_id"] for s in history}) != 40 or len({s["fingerprint"] for s in history}) != 40:
            raise ValueError("history group or ledger fingerprint collision")
        for ledger in history:
            read_pin(root, ledger["ledger"])
        history_counts = {"ledgers": len(history), "questions": sum(q_count.values()),
                          "cells": {"/".join(k): n for k, n in q_count.items()}}
    report = {"version": "reading-v1-manifest", "split": split, "data_class": "fictional",
              "review_status": extraction["review_status"], "extraction": pin(root, e),
              "history": h, "extraction_summary": extraction["summary"], "history_summary": history_counts,
              "audit_and_permissions": {name: sha(REPO / "reports" / name)
                                        for name in ("m3/public-protocol.md", "m4/generator-audit.md",
                                                     "m4/generator-inventory.json", "m4/licence-ledger.md")},
              "contracts": {f"{name}-v1": sha(REPO / "schemas/reader" / f"{name}-v1.json")
                            for name in ("intake", "rows", "tools")}}
    target = root / f"{split}.manifest.json"
    if target.exists() and read(target) != report:
        raise ValueError("manifest is immutable")
    write(target, report)
    return target


def publish_inventory(root: Path) -> None:
    config = read(EXCLUSIONS)
    content = set()
    structures = set()
    seen_groups = set()
    seen_accounts = set()
    inherited = Path(__file__).parent
    reserved = config["reserved"]
    receipts = {}
    for split in ("dev", "seen-family-public"):
        path = make_manifest(root, split)
        receipts[split] = sha(path)
        manifest = read(path)
        content.update([receipts[split], manifest["extraction"]["sha256"]])
        records = read_pin(root, manifest["extraction"])["records"]
        for record in records:
            if record["group_id"] in seen_groups or record["structural_fingerprint"] in structures:
                raise ValueError("duplicate public statement")
            seen_groups.add(record["group_id"])
            truth = read_pin(root, record["files"]["truth.json"])
            ids = {a["account_id"] for a in truth["accounts"]}
            if ids & seen_accounts:
                raise ValueError("account groups intersect")
            seen_accounts.update(ids)
            structures.add(record["structural_fingerprint"])
            refs = list(record["files"].values()) + [v[name] for v in record["variants"] for name in ("intake", "targets")]
            content.update(ref["sha256"] for ref in refs)
    history = read(root / "dev.history.json")
    content.add(sha(root / "dev.history.json"))
    for record in history["histories"]:
        structures.add(record["fingerprint"])
        content.add(record["ledger"]["sha256"])
        content.update(digest(q) for q in record["questions"])
    from .design import FAMILIES

    config["state"] = "public_inventory_pinned_review_and_sealed_custody_pending"
    config["public_manifest_sha256"] = receipts
    config["reusable_design_hashes"] = {family: digest(design) for family, design in FAMILIES.items()}
    config["shared_design_source_sha256"] = sha(inherited / "design.py")
    reserved["generator_hashes"] = [sha(inherited / n) for n in ("generate.py", "history.py", "align.py")]
    reserved["template_hashes"] = [sha(DESIGN_PATH)]
    reserved["vocabulary_pool_hashes"] = [sha(VOCAB_PATH), digest(read(VOCAB_PATH)["reserved"])]
    reserved["noise_preset_hashes"] = [digest(p) for p in read(DESIGN_PATH)["noise"]]
    reserved["question_template_hashes"] = [sha(TEMPLATES)]
    reserved["seed_namespaces"] = sorted(set(reserved["seed_namespaces"]) |
                                         {"m3-reading-v1/inference", "m3-reading-v1/bootstrap"})
    reserved["content_hashes"] = sorted(content)
    reserved["structural_fingerprints"] = sorted(structures)
    write(EXCLUSIONS, config, pretty=True)


def load_manifest(path: Path, expected: str, split: str) -> tuple[list[dict], list[dict]]:
    if sha(path) != expected:
        raise ValueError("manifest SHA-256 mismatch")
    value = read(path)
    if value["version"] != "reading-v1-manifest" or value["split"] != split or value["data_class"] != "fictional":
        raise ValueError("scorer requires a pinned fictional manifest for this split")
    for name in ("intake", "rows", "tools"):
        actual = sha(REPO / "schemas/reader" / f"{name}-v1.json")
        if value["contracts"][f"{name}-v1"] != actual:
            raise ValueError("contract pin mismatch")
    extraction = read_pin(path.parent, value["extraction"])
    if extraction["failures"] or extraction["split"] != split:
        raise ValueError("invalid extraction records")
    histories = read_pin(path.parent, value["history"])["histories"] if value["history"] else []
    return extraction["records"], histories


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split", choices=("dev", "seen-family-public", "inventory"), required=True)
    args = cli.parse_args()
    root = public_root()
    if args.split == "inventory":
        publish_inventory(root)
    else:
        path = make_manifest(root, args.split)
        print(f"{path} {sha(path)}")


if __name__ == "__main__":
    main()
