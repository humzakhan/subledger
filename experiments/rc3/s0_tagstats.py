"""S0 pilot: ceiling-tag and blind second-pass agreement stats. Prints counts only."""
import json
from collections import Counter
from pathlib import Path

RC3 = Path("F:/projects/finance-models-data/private/lab/rc3")
P = RC3 / "pilot"


def jl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


gold = {r["id"]: r["gold"] for r in jl(RC3 / "pool.jsonl")}
stratum = {r["id"]: ("silent" if r["action"] == "silent" else "unfiled")
           for r in json.load(open(RC3 / "replay-recs-tune-rc2.json", encoding="utf-8"))}
second = jl(P / "second_pass.jsonl")
tags = Counter(r["tag"] for r in jl(P / "ceiling_tags.jsonl"))

out = {"tags": {}, "agreement": {}}
nt = sum(tags.values())
for t in "ABCD":
    out["tags"][t] = {"n": tags[t], "pct": round(100 * tags[t] / nt, 1)}
out["tags"]["C+D_share_pct"] = round(100 * (tags["C"] + tags["D"]) / nt, 1)
out["tags"]["total"] = nt

for name in ("overall", "silent", "unfiled"):
    rows = [r for r in second if name == "overall" or stratum.get(r["id"]) == name]
    unsure = sum(r["category"] == "unsure" for r in rows)
    lab = [r for r in rows if r["category"] != "unsure"]
    dis = sum(r["category"] != gold[r["id"]] for r in lab)
    out["agreement"][name] = {
        "n_rows": len(rows), "unsure": unsure, "n_labelled": len(lab),
        "disagree": dis, "disagree_pct": round(100 * dis / len(lab), 1) if lab else None,
        "gold_unsure_rows": sum(gold[r["id"]] == "unsure" for r in rows),
    }

(P / "tagstats.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
