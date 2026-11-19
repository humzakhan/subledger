"""Frozen, loss-aware rows-v1 to bench-json-1 extraction adapter."""
from __future__ import annotations

import argparse
import re
import unicodedata
from decimal import Decimal
from pathlib import Path
from statistics import mean

from finlab.bench.score import metrics

from .io import REPO, digest, jsonl, loads, read, sha, write

VERSION = "rows-v1-to-bench-json-1-v1"
ACCOUNT_FIELDS = {
    "account": ("account_id", "account_id"), "currency": ("currency", "currency"),
    "product": ("product", "product"), "opening_balance": ("opening", "raw_opening"),
    "closing_balance": ("closing", "raw_closing"),
}
ROW_FIELDS = {
    "date": ("transaction_date", "raw_date"), "posting_date": ("posting_date", "raw_posting_date"),
    "description": ("description", "description"), "amount": ("amount", "raw_amount"),
    "sign": ("amount", "raw_sign"),
}
ACCOUNT_METADATA = ("account", "currency", "product", "overdraft_enabled", "period_start",
                    "period_end", "opening_balance", "closing_balance", "annual_rate", "daily_rate",
                    "interest_charged", "fees", "credit_limit", "minimum_payment", "due_date")


def norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def fingerprint(rows: list[tuple[str, str, str]]) -> str:
    """Content fingerprint stable across account IDs, order, case and whitespace."""
    return digest(sorted([date, norm(description), format(Decimal(amount).normalize(), "f")]
                         for date, description, amount in rows))


def _cell(record: dict, name: str, raw_name: str, field: str) -> dict:
    value = record[name]
    raw = record[raw_name]
    if value is None:
        reason = record["unknown"].get(name)
        return {"value": None, "raw": None, "reason": reason}
    if field == "amount":
        value = format(Decimal(value).copy_abs(), "f")
    elif field == "sign":
        value = "-" if Decimal(value) < 0 else "+"
    return {"value": value, "raw": raw, "reason": None}


def adapt(document: dict, task: str = "full_extraction") -> dict:
    """Project extraction fields by account and output order. Scalar QA is unavailable."""
    if document.get("version") != "rows-v1":
        raise ValueError("rows-v1 input required")
    if task in {"qa", "reconciliation"}:
        return {"answer": None, "answer_reason": "unsupported"}
    if task not in {"full_extraction", "continuation", "summary_only"}:
        raise ValueError("unknown legacy task")
    answer: dict = {field: {"value": None, "raw": None, "reason": "not_printed"}
                    for field in ("institution", "language", "country")}
    missing = {"value": None, "raw": None, "reason": "not_printed"}
    ordered_ids = dict.fromkeys(a["account_id"] for a in document["accounts"])
    ordered_ids.update(dict.fromkeys(r["account_id"] for r in document["rows"]))
    for i, account_id in enumerate(ordered_ids):
        prefix = f"accounts.{i}."
        account = next((a for a in document["accounts"] if a["account_id"] == account_id), {})
        for field in ACCOUNT_METADATA:
            if task == "continuation" and field not in ACCOUNT_METADATA[:7]:
                continue
            source = ACCOUNT_FIELDS.get(field)
            answer[prefix + field] = (_cell(account, *source, field)
                                      if source and account else missing.copy())
        if task != "summary_only":
            rows = (r for r in document["rows"] if r["account_id"] == account_id)
            for j, row in enumerate(rows):
                for field, source in ROW_FIELDS.items():
                    answer[f"{prefix}transactions.{j}.{field}"] = _cell(row, *source, field)
    return {"answer": answer, "answer_reason": None}


def score_legacy(dataset: Path, predictions: Path) -> dict:
    """Score every pinned core300 observation with the unmodified legacy rubric."""
    expected = read(REPO / "bench" / "bench-v1.manifest.json")["files"]["core300.jsonl"]
    if sha(dataset) != expected:
        raise ValueError("bench-v1 core300 pin mismatch")
    responses = {x["id"]: x["raw"] for x in jsonl(predictions)}
    values: dict = {}
    tasks: dict[str, int] = {}
    for example in jsonl(dataset):
        task = example["slice"]["task"]
        tasks[task] = tasks.get(task, 0) + 1
        prediction = {}
        try:
            prediction = adapt(loads(responses[example["id"]]), task)
        except (ValueError, KeyError, TypeError, ArithmeticError):
            pass
        for key, value in metrics(example, prediction).items():
            if value is not None:
                values.setdefault(key, []).append(value)
    return {"version": VERSION, "adapter_sha256": sha(Path(__file__)),
            "metrics": {key: {"value": mean(obs), "n": len(obs)} for key, obs in values.items()},
            "task_counts": tasks}


def exclusions(root: Path, outfile: Path) -> None:
    recorded = read(REPO / "bench" / "bench-v1.manifest.json")
    config = read(outfile)
    legacy = config["bench_v1"]
    files = ["splits.json", "export/test.jsonl", "export/test_unseen_layout.jsonl"]
    for relative in files:
        expected = next(d for p, d in recorded["sources"].items()
                        if p.replace("\\", "/").endswith("/llm-v4-full/" + relative))
        if sha(root / relative) != expected:
            raise ValueError("legacy source pin mismatch")
    split_index = read(root / "splits.json")
    legacy["unseen_families"] = [
        {"id": f"bench-v1-layout-{layout}", "language": lang, "role": "unseen_reserved"}
        for layout, lang in sorted(split_index["unseen_layouts"].items())
    ]
    batch_paths = {
        int(parts[-2]): (root / "batches" / parts[-2] / "examples.jsonl", expected)
        for p, expected in recorded["sources"].items()
        if (parts := p.replace("\\", "/").split("/"))[-3:-2] == ["batches"]
    }
    counts: dict[str, set[int]] = {split: set() for split in legacy["splits"]}
    eligible = {r["id"]: r["split"] for r in split_index["statements"]}
    for path, expected in batch_paths.values():
        if sha(path) != expected:
            raise ValueError("legacy batch pin mismatch")
        with path.open("rb") as stream:
            for line in stream:
                ident = loads(line)["statement_id"]
                if eligible[ident] in counts:
                    counts[eligible[ident]].add(ident)
    parents = []
    for record in split_index["statements"]:
        if record["id"] not in counts.get(record["split"], ()):
            continue
        directory = root / "batches" / f'{record["batch"]:03}' / "statements" / f'{record["id"]:04}'
        truth = read(directory / "truth.json")
        content = []
        for key, date in truth.items():
            if not re.fullmatch(r"accounts\.\d+\.transactions\.\d+\.date", key):
                continue
            p = key.removesuffix("date")
            magnitude = truth[p + "amount"]
            signed = ("-" if truth[p + "sign"] == "-" else "") + magnitude
            content.append((date, truth[p + "description"], signed))
        parents.append({"id": record["id"], "split": record["split"], "parent_seed": record["seed"],
                        "family": f'bench-v1-layout-{record["layout"]}',
                        "structural_fingerprint": fingerprint(content),
                        "content_hashes": {p.name: sha(p) for p in sorted(directory.iterdir()) if p.is_file()}})
    legacy["adapter_sha256"] = sha(Path(__file__))
    legacy["source_batch_ids"] = sorted(batch_paths)
    legacy["scope"] = "Parents present in the five source batches pinned by the bench-v1 manifest."
    legacy["parents"] = parents
    write(outfile, config, pretty=True)


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("exclusions")
    freeze.add_argument("root", type=Path)
    freeze.add_argument("out", type=Path)
    score = commands.add_parser("score")
    score.add_argument("dataset", type=Path)
    score.add_argument("predictions", type=Path)
    score.add_argument("out", type=Path)
    args = cli.parse_args()
    if args.command == "exclusions":
        exclusions(args.root, args.out)
    else:
        write(args.out, score_legacy(args.dataset, args.predictions))


if __name__ == "__main__":
    main()
