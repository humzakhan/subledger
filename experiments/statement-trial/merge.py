"""Merge dataset builds into one training manifest without branding leakage.

  python merge.py DATA_ROOT v1 v2 [...] --eval v2

train = every build's train/val/test except the eval build's held-out splits;
val/test/ood_test = the eval build's splits. Institutions in training whose name (or
distinctive name word) also appears in an eval held-out split are dropped from training.
Paths in the merged manifest are relative to DATA_ROOT.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def word(name: str) -> str:
    parts = name.split()
    return parts[1] if parts[0] in ("Banque", "Caisse", "Financière") and len(parts) > 1 else parts[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("builds", nargs="+")
    ap.add_argument("--eval", required=True)
    ap.add_argument("--out", default="merged")
    a = ap.parse_args()
    plans = {b: json.loads((a.root / b / "splits.json").read_text(encoding="utf-8")) for b in a.builds}
    held = {i["info"]["name"] for i in plans[a.eval]["institutions"] if i["split"] in ("val", "test", "ood_test")}
    held_words = {word(n) for n in held}
    out = a.root / a.out
    out.mkdir(exist_ok=True)
    stats, dropped = Counter(), Counter()
    with (out / "manifest.jsonl").open("w", encoding="utf-8") as man:
        for b in a.builds:
            names = {i["id"]: i["info"]["name"] for i in plans[b]["institutions"]}
            for line in (a.root / b / "manifest.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                if b == a.eval and r["split"] != "train":
                    split = r["split"]
                else:
                    nm = names[r["institution"]]
                    if nm in held or word(nm) in held_words:
                        dropped[b] += 1
                        continue
                    split = "train"
                rec = {**r, "build": b, "split": split, "pdf": f"{b}/{r['pdf']}",
                       "sidecar": f"{b}/{r['split']}/{r['id']}.json",
                       "scan": ({**r["scan"], "pdf": f"{b}/{r['scan']['pdf']}"} if r["scan"] else None)}
                man.write(json.dumps(rec, ensure_ascii=False) + "\n")
                stats[split] += 1
    summary = {"builds": a.builds, "eval_build": a.eval, "by_split": stats, "dropped_for_name_overlap": dropped}
    (out / "merge_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
