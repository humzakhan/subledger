"""One-use owner-local counts-only scoring, with no network execution path."""
from __future__ import annotations

import os
import re
import sys
from collections import Counter
from pathlib import Path

from .io import REPO, member, read, read_pin, sha, write
from .score import bootstrap, cluster, score_document

FREEZE_ID = re.compile(r"[a-f0-9]{32,64}")
RUNTIME_PINS = ("align.py", "history.py", "intake.py", "io.py", "legacy.py",
                "local.py", "score.py", "wire.py")


def runtime_pins() -> dict:
    package = Path(__file__).parent
    files = [package / name for name in RUNTIME_PINS]
    files += [REPO / "schemas" / "reader" / f"{name}-v1.json" for name in ("intake", "rows", "tools")]
    return {path.relative_to(REPO).as_posix(): sha(path) for path in files}


def _deny_io(event: str, _args: tuple) -> None:
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.posix_spawn"}:
        raise PermissionError("network and subprocesses are disabled for local-score")


def _counts(root: Path, payload: dict) -> dict:
    items = read_pin(root, payload["statements"])
    arms = sorted(payload["predictions"])
    if not arms or any(a not in {"stock", "parser", "candidate"} for a in arms):
        raise ValueError("invalid arm inventory")
    predictions = {arm: read_pin(root, payload["predictions"][arm]) for arm in arms}
    seen = set()
    clusters: dict[str, list] = {arm: [] for arm in arms}
    supported: dict[str, list] = {arm: [] for arm in arms}
    coverage: Counter = Counter()
    for i, item in enumerate(items):
        ident = item["id"]
        if ident in seen:
            raise ValueError("duplicate local statement")
        seen.add(ident)
        gold, intake = (read_pin(root, item[k]) for k in ("targets", "intake"))
        k = str(i)
        coverage["statements"] += 1
        coverage["rows"] += len(gold["rows"])
        applicable = item["parser_supported"] is True
        coverage["supported_statements"] += applicable
        coverage["supported_rows"] += len(gold["rows"]) if applicable else 0
        for arm in arms:
            if arm == "parser" and not applicable:
                continue
            score = score_document(gold, intake, predictions[arm].get(ident, {}))
            stat = cluster(k, "real", [score])
            clusters[arm].append(stat)
            if applicable:
                supported[arm].append(stat)
    output = {a: bootstrap(values) for a, values in clusters.items()}
    paired = {}
    if "parser" in output:
        for a in ("stock", "candidate"):
            if a in output:
                paired[f"{a}_vs_parser_supported"] = bootstrap(supported[a], supported["parser"])
    if "candidate" in output and "stock" in output:
        paired["candidate_vs_stock"] = bootstrap(clusters["candidate"], clusters["stock"])
    return {"version": "reading-v1-local-counts", "freeze_id": payload["freeze_id"],
            "coverage": dict(coverage), "fresh_coverage_gate": coverage["statements"] >= 30 and coverage["rows"] >= 1000,
            "counts_only": True, "arms": output, "paired": paired}


def local_score(receipt: Path, *, counts_only: bool, offline: bool) -> dict:
    # An OS-owned local account and network policy are independent of this process guard.
    if not counts_only or not offline:
        raise ValueError("local-score requires both --counts-only and --offline")
    sys.addaudithook(_deny_io)
    receipt = receipt.resolve()
    owner = receipt.parent
    payload = read(receipt)
    if (payload["version"] != "reading-v1-local-receipt" or not FREEZE_ID.fullmatch(payload["freeze_id"])
            or payload["reviewed_gold"] is not True or payload["owner_offline"] is not True
            or payload["runtime_sha256"] != runtime_pins()
            or set(payload["model_sha256"]) != set(payload["predictions"])
            or not all(re.fullmatch(r"[a-f0-9]{64}", x) for x in payload["model_sha256"].values())):
        raise ValueError("invalid or unreviewed local freeze receipt")
    for relative, expected in payload.get("pinned_imports", {}).items():
        if sha(member(owner, relative)) != expected:
            raise ValueError("local code pin mismatch")
    started = owner / (payload["freeze_id"] + ".started")
    spent = owner / (payload["freeze_id"] + ".spent")
    with started.open("x", encoding="ascii") as stream:
        stream.write(sha(receipt) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    success = False
    try:
        result = _counts(owner, payload)
        success = True
        return result
    finally:
        write(spent, {"freeze_id": payload["freeze_id"], "completed": success})
