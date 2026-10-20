"""Dataset-level judging after build.py: integrity, leakage, diversity, distribution.

  .venv/bin/python -I judge.py OUT_DIR

1. integrity: every sidecar's truth re-verifies (gen2.verify); PDF/scan files exist and
   their sha256 is recorded in judge.json.
2. leakage:   no institution or family appears in more than one split.
3. diversity: page-1 ink fingerprints (24x32 grid); reports nearest-neighbour correlation
   between statements of *different* institutions and the near-duplicate rate (> 0.97).
4. distribution: products, languages, regions, pages, rows, column layouts, date/amount
   styles, scan share, per split.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen2  # noqa: E402


def fingerprint(pdf: Path) -> np.ndarray:
    doc = pdfium.PdfDocument(str(pdf))
    try:
        img = doc[0].render(scale=0.25).to_pil().convert("L").resize((96, 128))
    finally:
        doc.close()
    g = (np.asarray(img, dtype=float) < 230).astype(float).reshape(32, 4, 24, 4).mean(axis=(1, 3))
    v = g.ravel() - g.mean()
    n = np.linalg.norm(v)
    return v / n if n else v


def main(out: Path) -> None:
    recs = [json.loads(line) for line in (out / "manifest.jsonl").open(encoding="utf-8")]
    problems, hashes, ambiguous_rows = [], {}, {}
    split_of_inst, split_of_fam = defaultdict(set), defaultdict(set)
    dist = defaultdict(Counter)
    fps, owners = [], []
    for r in recs:
        side = json.loads((out / r["split"] / f"{r['id']}.json").read_text(encoding="utf-8"))
        try:
            gen2.verify(side["truth"])
        except gen2.TruthError as e:
            problems.append(f"{r['id']}: truth {e}")
        hashes[r["pdf"]] = hashlib.sha256((out / r["pdf"]).read_bytes()).hexdigest()
        if hashes[r["pdf"]] != r.get("pdf_sha256"):
            problems.append(f"{r['id']}: pdf sha256 differs from write-time hash")
        if r["scan"]:
            hashes[r["scan"]["pdf"]] = hashlib.sha256((out / r["scan"]["pdf"]).read_bytes()).hexdigest()
            if hashes[r["scan"]["pdf"]] != r["scan"].get("sha256"):
                problems.append(f"{r['id']}: scan sha256 differs from write-time hash")
        if side["record"]["split"] != r["split"]:
            problems.append(f"{r['id']}: sidecar split differs from manifest")
        pf = side["printed"]
        if pf["date_style"] in ("dd/mm", "mm/dd", "mm/dd/yy") and "date_format_hint" not in pf["fields"]:
            amb = 0
            for row in side["truth"]["rows"]:
                for k in ("trans_date", "post_date"):
                    d = row[k]
                    day, mon = int(d[8:10]), int(d[5:7])
                    if day <= 12 and day != mon:
                        amb += 1
            ambiguous_rows[r["id"]] = amb
        split_of_inst[r["institution"]].add(r["split"])
        split_of_fam[r["family"]].add(r["split"])
        fam = side["layout"]["family"]
        for k, v in (("product", r["product"]), ("language", r["language"]), ("region", r["region"]),
                     ("pages", r["pages"]), ("split", r["split"]), ("columns", "|".join(fam["columns"])),
                     ("date_style", fam["date_style"]), ("amount_style", fam["amount_style"]),
                     ("neg_style", fam["neg_style"]), ("summary", fam["summary"]),
                     ("page", side["layout"]["institution_style"]["page"]),
                     ("rows_bucket", min(r["rows"] // 10 * 10, 80)), ("scan", bool(r["scan"])),
                     ("qa_ok", r["qa_ok"])):
            dist[k][str(v)] += 1
        fps.append(fingerprint(out / r["pdf"]))
        owners.append(r["institution"])
    leaks = {k: sorted(v) for k, v in split_of_inst.items() if len(v) > 1}
    leaks.update({k: sorted(v) for k, v in split_of_fam.items() if len(v) > 1})
    plan = json.loads((out / "splits.json").read_text(encoding="utf-8"))
    planned = {i["id"]: i["split"] for i in plan["institutions"]}
    for r in recs:
        if planned.get(r["institution"]) != r["split"]:
            leaks[r["id"]] = ["record split differs from frozen splits.json"]
    names = defaultdict(set)
    for i in plan["institutions"]:
        names[i["info"]["name"]].add(i["split"])
        names[i["info"]["name"].split()[0] if not i["info"]["name"].startswith(("Banque", "Caisse", "Financière"))
              else i["info"]["name"].split()[1]].add(i["split"])
    name_leaks = {n: sorted(s) for n, s in names.items() if len(s) > 1}
    F = np.stack(fps)
    C = F @ F.T
    own = np.array(owners)
    same = own[:, None] == own[None, :]
    C_cross = np.where(same, -1, C)
    nn_cross = C_cross.max(axis=1)
    C_within = np.where(same & ~np.eye(len(own), dtype=bool), C, -1)
    nn_within = C_within.max(axis=1)
    has_within = nn_within > -1
    splits = np.array([r["split"] for r in recs])
    tr, te = splits == "train", splits == "test"
    tt = {}
    if tr.any() and te.any():
        nn_tt = (F[te] @ F[tr].T).max(axis=1)
        tt = {"nn_corr_test_to_train_mean": round(float(nn_tt.mean()), 3),
              "nn_corr_test_to_train_p95": round(float(np.quantile(nn_tt, .95)), 3),
              "near_duplicates_test_to_train(>0.97)": int((nn_tt > .97).sum())}
    report = {
        "statements": len(recs), "truth_failures": problems[:20], "n_truth_failures": len(problems),
        "split_leaks": leaks,
        "date_ambiguity": {"statements_numeric_dates_without_hint": len(ambiguous_rows),
                           "rows_with_day_month_ambiguity": sum(ambiguous_rows.values()),
                           "note": "labels resolve via printed.date_style; page alone is ambiguous for these rows",
                           "statement_ids": sorted(k for k, v in ambiguous_rows.items() if v)}, "institution_name_reuse_across_splits": name_leaks, "test_vs_train": tt,
        "diversity": {"nn_corr_cross_institution_mean": round(float(nn_cross.mean()), 3),
                      "nn_corr_cross_institution_p95": round(float(np.quantile(nn_cross, .95)), 3),
                      "near_duplicates_cross_institution(>0.97)": int((nn_cross > .97).sum()),
                      "nn_corr_within_institution_mean": round(float(nn_within[has_within].mean()), 3) if has_within.any() else None},
        "distribution": {k: dict(sorted(v.items())) for k, v in dist.items()},
    }
    (out / "judge.json").write_text(json.dumps({**report, "sha256": hashes}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
