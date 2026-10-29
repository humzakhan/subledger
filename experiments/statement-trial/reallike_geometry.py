"""Compare content-free real/synthetic geometry; read only allowed real skeletons.

Synthetic skeleton generation calls the SAME functions and grouping/threshold
logic as real-extract/skeleton.py. No source real PDF, extraction, ledger, label
or profile is opened. Reports contain shape statistics only, in PDF points.
"""
from __future__ import annotations

import argparse
import json
import re
import runpy
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SKELETON_SOURCE = HERE.parent / "real-extract" / "skeleton.py"
API = runpy.run_path(str(SKELETON_SOURCE))
RENDER = runpy.run_path(str(HERE / "reallike_render.py"))
REAL_SKELETONS = Path("/mnt/f/projects/finance-models-data/private/real-v1/skeletons")
SYNTHETIC = Path("/mnt/f/projects/finance-models-data/synthetic/reallike-trial")


def read_skeleton(path: Path, root: Path) -> dict[str, Any]:
    if not path.resolve().is_relative_to(root.resolve()) or path.name == "_vocab.json" or path.suffix != ".json":
        raise ValueError("skeleton read boundary")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != "content-free-layout-skeleton-v1":
        raise ValueError("skeleton schema")
    return payload


def synthetic_skeletons(root: Path) -> None:
    manifest = [json.loads(line) for line in (root / "manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    groups: dict[tuple[str, str], list[tuple[str, Any]]] = defaultdict(list)
    for record in manifest:
        path = (root / record["raw_path"]).resolve()
        if not path.is_relative_to((root / "raw").resolve()):
            raise ValueError("synthetic input boundary")
        groups[(record["bank"], record["account"])].append((record["id"], API["read_words"](path, record["id"])))
    common = API["common_words"]()
    for (bank, account), documents in groups.items():
        private_tokens = API["account_tokens"](documents)
        frequencies: Counter = Counter()
        for _, pages in documents:
            tokens = {API["normalize_token"](str(w["text"])) for pg in pages for w in pg if not any(c.isdigit() for c in str(w["text"]))}
            frequencies.update(t for t in tokens if t in common and t not in private_tokens)
        kept = {token for token, count in frequencies.items() if count >= 0.8 * len(documents)}
        aggregate: Counter = Counter()
        for file_id, pages in documents:
            payload, vocab, _, _ = API["render_document"](pages, common, kept, private_tokens)
            RENDER["dump"](root / "skeletons" / bank / account / (file_id + ".json"), payload)
            aggregate.update(vocab)
        RENDER["dump"](root / "skeletons" / bank / account / "_vocab.json", {"schema": "kept-vocabulary-v1", "frequencies": dict(aggregate)})


def word_lines(words: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    lines: list[list[dict[str, Any]]] = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        near = next((line for line in reversed(lines[-5:]) if abs(line[0]["top"] - word["top"]) <= 2.2), None)
        if near is None:
            lines.append([word])
        else:
            near.append(word)
    return lines


def table_header(family: str, page: dict[str, Any]) -> float | None:
    candidates = [w["top"] for w in page["words"] if w["text"] == "Transaction" and
                  (w["x0"] < 55 if family != "tangerine_cc" else 38 <= w["x0"] < 88)]
    # Amex legal prose also contains Transaction at y309; only the table band.
    if family == "amex_cc":
        candidates = [y for y in candidates if y < 195]
    return min(candidates) if candidates else None


def measure(family: str, documents: list[dict[str, Any]]) -> dict[str, Any]:
    anchors: dict[str, list[tuple[float, float]]] = defaultdict(list)
    bands: dict[str, list[tuple[float, float]]] = defaultdict(list)
    row_steps = []
    names = {"amex_cc": ("Transaction", "Posting", "Details"),
             "tangerine_cc": ("Transaction", "Posted", "Description", "Category", "Amount", "Reward"),
             "tangerine_chq": ("Transaction", "Date", "Description")}[family]
    limits = {"amex_cc": ((0, 55), (55, 94), (94, 460), (460, 550)),
              "tangerine_cc": ((38, 88), (88, 138), (138, 258), (282, 333), (333, 375)),
              "tangerine_chq": ((0, 150), (200, 425), (425, 500), (510, 580))}[family]
    columns = {"amex_cc": ("transaction_date", "posting_date", "description_first_line", "amount"),
               "tangerine_cc": ("transaction_date", "posting_date", "description_first_line", "amount", "reward"),
               "tangerine_chq": ("transaction_date", "description_first_line", "amount", "running_balance")}[family]
    for doc in documents:
        table_index = 0
        for page in doc["pages"]:
            header_y = table_header(family, page)
            if header_y is None:
                continue
            role = "first_table" if table_index == 0 else "continued_table"
            table_index += 1
            heading_y = [w["top"] for w in page["words"] if w["text"] == "Details" and w["x0"] < 100 and w["top"] < header_y]
            # A new account may start a new page with its own interest box.
            # Compare that header relative to its section heading, rather than
            # confounding it with a bare table continuation at y54.562.
            relative = bool(heading_y) and family == "tangerine_chq" and role != "first_table"
            if relative:
                role = "account_start_relative"
            for word in page["words"]:
                anchor_x = {"amex_cc": {"Transaction": (18,), "Posting": (57.6,), "Details": (97.2,)},
                    "tangerine_cc": {"Transaction": (42,), "Posted": (91.08,), "Description": (139.68,),
                        "Category": (258.6,), "Amount": (300.4,), "Reward": (333.5,)},
                    "tangerine_chq": {"Transaction": (43.2, 202.7), "Date": (96,), "Description": (255.494,)}}[family]
                label = next((label for label in names if word["text"] in {label, API["shape"](label)} and
                    min(abs(word["x0"] - x) for x in anchor_x[label]) < 2), None)
                if label and abs(word["top"] - header_y) < 2.2:
                    # The two chequing Transaction header words have distinct bands.
                    band = "left" if word["x0"] < 150 else "right"
                    anchors[role + ":" + label + ":" + band].append((word["x0"], word["top"] - max(heading_y) if relative else word["top"]))
            previous_y = None
            for line in word_lines(page["words"]):
                if line[0]["top"] <= header_y + 9:
                    continue
                date_words = [w for w in line if limits[0][0] <= w["x0"] < limits[0][1]]
                date_shape = " ".join(w["text"] for w in sorted(date_words, key=lambda w: w["x0"]))
                expected_shape = {"amex_cc": r"Aaa9{1,2}", "tangerine_cc": r"99-Aaa-9999", "tangerine_chq": r"99 Aaa 9999"}[family]
                amount_limit = limits[-2] if family == "tangerine_cc" else limits[2] if family == "tangerine_chq" else limits[-1]
                amount_words = [w for w in line if amount_limit[0] <= w["x0"] < amount_limit[1] and re.fullmatch(r"[-–]?\$?9[9,.]*[.,]99", w["text"])]
                if not re.fullmatch(expected_shape, date_shape) or not amount_words:
                    continue
                y = min(w["top"] for w in date_words)
                if previous_y is not None and 5 < y - previous_y < 60:
                    row_steps.append(y - previous_y)
                previous_y = y
                for column, (lo, hi) in zip(columns, limits):
                    cells = [w for w in line if lo <= w["x0"] < hi]
                    # Wrapped descriptions have different baselines. Include both
                    # +/- offsets exactly as the fixed-band parser does.
                    if "description" in column and family != "amex_cc":
                        radius = 5.8 if family == "tangerine_cc" else 6.1
                        cells = [w for w in page["words"] if lo <= w["x0"] < hi and abs(w["top"] - y) <= radius]
                    if cells:
                        bands[column].append((min(w["x0"] for w in cells), max(w["x1"] for w in cells)))
    return {"anchors": anchors, "bands": bands, "row_step_median": statistics.median(row_steps) if row_steps else None}


def geometry(root: Path = SYNTHETIC, real_root: Path = REAL_SKELETONS) -> dict[str, Any]:
    if root.resolve() != SYNTHETIC.resolve() or real_root.resolve() != REAL_SKELETONS.resolve():
        raise ValueError("geometry root boundary")
    synthetic_skeletons(root)
    report: dict[str, Any] = {"schema": "reallike-geometry-report-1", "units": "pt",
        "skeleton_source_sha256": RENDER["digest"](SKELETON_SOURCE),
        "method": "table-header anchor centroid deltas by first/continued table; new account headers compared relative to section heading; shape-masked labels matched only in their fixed x-band; mean occupied column edge deltas across dated rows; no content similarity",
        "templates": {}}
    for family, (_, _, _, bank, account) in RENDER["FAMILIES"].items():
        real = [read_skeleton(p, real_root) for p in sorted((real_root / bank / account).glob("*.json")) if p.name != "_vocab.json"]
        synth = [read_skeleton(p, root / "skeletons") for p in sorted((root / "skeletons" / bank / account).glob("*.json")) if p.name != "_vocab.json"]
        a, b = measure(family, real), measure(family, synth)
        anchor_details = []
        for key in sorted(a["anchors"].keys() & b["anchors"].keys()):
            ref = a["anchors"][key]
            generated = b["anchors"][key]
            dx, dy = [abs(statistics.mean(v[i] for v in ref) - statistics.mean(v[i] for v in generated)) for i in (0, 1)]
            anchor_details.append({"anchor": key, "real_count": len(ref), "synthetic_count": len(generated), "x_delta_pt": round(dx, 4), "y_delta_pt": round(dy, 4)})
        column_details = []
        for key in sorted(a["bands"].keys() & b["bands"].keys()):
            ref, generated = a["bands"][key], b["bands"][key]
            deltas = [abs(statistics.mean(v[i] for v in ref) - statistics.mean(v[i] for v in generated)) for i in (0, 1)]
            column_details.append({"column": key, "real_rows": len(ref), "synthetic_rows": len(generated),
                "left_edge_delta_pt": round(deltas[0], 4), "right_edge_delta_pt": round(deltas[1], 4)})
        report["templates"][family] = {
            "reference_skeletons": len(real), "synthetic_skeletons": len(synth),
            "anchor_label_position_mae_pt": round(statistics.mean(v for d in anchor_details for v in (d["x_delta_pt"], d["y_delta_pt"])), 4),
            "anchor_x_mae_pt": round(statistics.mean(d["x_delta_pt"] for d in anchor_details), 4),
            "anchor_y_mae_pt": round(statistics.mean(d["y_delta_pt"] for d in anchor_details), 4),
            "column_band_mae_pt": round(statistics.mean(v for d in column_details for v in (d["left_edge_delta_pt"], d["right_edge_delta_pt"])), 4),
            "real_row_step_median_pt": a["row_step_median"], "synthetic_row_step_median_pt": b["row_step_median"],
            "anchors": anchor_details, "columns": column_details,
            "unmatched_reference_anchor_groups": sorted(a["anchors"].keys() - b["anchors"].keys())}
    RENDER["dump"](root / "geometry-report.json", report)
    return report


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = geometry()
    # Shape stats only; no real text, document IDs or financial values.
    for family, metrics in result["templates"].items():
        print(f"geometry\t{family}\t{metrics['anchor_label_position_mae_pt']}\t{metrics['column_band_mae_pt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
