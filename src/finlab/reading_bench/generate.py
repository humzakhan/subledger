"""Build the two public fictional cohorts from locally rendered PDFs and OCR."""
from __future__ import annotations

import argparse
import multiprocessing
import os
import signal
import sys
import time
from collections import Counter
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from urllib.parse import unquote, urlparse

from .align import targets
from .design import DESIGN_PATH, FAMILIES, FONTS, VOCAB_PATH, Parent, parents, render_source, truth_for
from .intake import MODEL_HASHES, degraded, native, ocr_engine
from .io import REPO, digest, pin, read, schema, sha, write
from .legacy import fingerprint

PUBLIC_UNIX = Path("/mnt/f/projects/finance-models-data/bench/reading-v1/public")
PUBLIC_WINDOWS = Path("F:/projects/finance-models-data/bench/reading-v1/public")
RENDER_SECONDS = 120
OCR_SECONDS = 180


def public_root() -> Path:
    expected = PUBLIC_WINDOWS if os.name == "nt" else PUBLIC_UNIX
    if expected.resolve() != expected:
        raise ValueError("public build path is redirected")
    return expected


def render_pdf(source: str, pdf: Path) -> None:
    from weasyprint import HTML, default_url_fetcher
    from weasyprint.text.fonts import FontConfiguration

    allow = set(FONTS.values())

    def fetch(url: str, *args, **kwargs):
        uri = urlparse(url)
        if uri.scheme != "file" or uri.netloc or Path(unquote(uri.path)).resolve() not in allow:
            raise ValueError("non-allowlisted renderer asset")
        return default_url_fetcher(url, *args, **kwargs)

    HTML(string=source, url_fetcher=fetch).write_pdf(pdf, font_config=FontConfiguration())


def _timeout(_signum: int, _frame) -> None:
    raise TimeoutError("document worker phase exceeded deadline")


def _build(parent: Parent, root: Path, engine, design: dict) -> dict:
    directory = root / "documents" / parent.id
    if directory.is_symlink() or directory.resolve() != directory:
        raise ValueError("parent directory is redirected")
    directory.mkdir(parents=True, exist_ok=True)
    commit = directory / "record.json"
    if commit.exists():
        record = read(commit)
        if record["parent"] != asdict(parent) or record["design_build"] != revision_pins():
            raise ValueError("existing parent uses a different build identity")
        for artifact in [*record["files"].values(),
                         *(ref for variant in record["variants"] for ref in (variant["intake"], variant["targets"]))]:
            if sha(root / artifact["path"]) != artifact["sha256"]:
                raise ValueError("existing artifact hash mismatch")
        return record
    started = time.monotonic()
    signal.alarm(RENDER_SECONDS)
    truth = truth_for(parent)
    source, mapping = render_source(parent, truth)
    pdf_path = directory / "native.pdf"
    render_pdf(source, pdf_path)
    native_doc = native(pdf_path)
    if len(native_doc["pages"]) != len(mapping):
        raise ValueError("renderer overflow")
    render_elapsed = time.monotonic() - started
    signal.alarm(OCR_SECONDS)
    preset = design["noise"][(parent.seed ^ design["noise_seed"]) % len(design["noise"])]
    ocr_doc, images = degraded(pdf_path, directory, preset, parent.seed ^ design["noise_seed"], engine)
    signal.alarm(0)
    truth_path = directory / "truth.json"
    write(truth_path, truth)
    variants = []
    for label, doc in (("native", native_doc), ("noise", ocr_doc)):
        gold, coverage = targets(doc, mapping, truth)
        ip = directory / f"{label}.intake.json"
        gp = directory / f"{label}.rows.json"
        write(ip, doc)
        write(gp, gold)
        pages = {r["page"]: r["text"] for r in doc["pages"]}
        for row in gold["rows"] + gold["accounts"]:
            for spans in row["evidence"].values():
                for span in spans:
                    if not 0 <= span["start"] < span["end"] <= len(pages[span["page"]]):
                        raise ValueError("invalid target evidence span")
        non_null = {field: sum(r[field] is not None for r in gold["rows"])
                    for field in ("transaction_date", "description", "amount", "original_amount")}
        variants.append({"id": f"{parent.id}:{label}", "input_type": label, "intake": pin(root, ip),
                         "targets": pin(root, gp), "visible": non_null, "coverage": coverage})
    fingerprint_rows = [(row["transaction_date"], row["description"], row["amount"]) for row in truth["rows"]]
    r = {"parent": asdict(parent), "group_id": parent.id, "stratum": "seen", "pages": truth["pages"],
         "account_count": len(truth["accounts"]), "rows": len(truth["rows"]),
         "fx_count": sum(row["original_amount"] is not None for row in truth["rows"]),
         "structural_fingerprint": fingerprint(fingerprint_rows),
         "layout_fingerprint": digest(FAMILIES[parent.family]),
         "preset": preset["id"], "variants": variants,
         "design_build": revision_pins(),
         "files": {path.name: pin(root, path) for path in (pdf_path, truth_path, *images)},
         "timing": {"render_native_seconds": round(render_elapsed, 3),
                    "ocr_alignment_seconds": round(time.monotonic() - started - render_elapsed, 3)}}
    write(commit, r)
    return r


def revision_pins() -> dict:
    return {p.name: sha(p) for p in (Path(__file__), DESIGN_PATH, VOCAB_PATH,
            Path(__file__).with_name("align.py"), Path(__file__).with_name("design.py"),
            Path(__file__).with_name("intake.py"), REPO / "schemas/reader/intake-v1.json",
            REPO / "schemas/reader/rows-v1.json")}


def _worker(root: Path, weights: Path, incoming, outgoing) -> None:
    signal.signal(signal.SIGALRM, _timeout)
    engine = ocr_engine(weights)
    config = read(DESIGN_PATH)
    root.joinpath("documents").mkdir(exist_ok=True)
    outgoing.send("ready")
    while (parent := incoming.recv()) is not None:
        try:
            outgoing.send(_build(parent, root, engine, config))
        except (ValueError, OSError, ArithmeticError, RuntimeError) as error:
            outgoing.send({"parent": asdict(parent), "error": str(error), "error_type": type(error).__name__})
        finally:
            signal.alarm(0)


def _summary(records: list[dict]) -> dict:
    count: Counter = Counter()
    visible: dict[str, Counter] = {"native": Counter(), "noise": Counter()}
    constructed: dict[str, Counter] = {"native": Counter(), "noise": Counter()}
    information: dict[str, Counter] = {"native": Counter(), "noise": Counter()}
    for r in records:
        parent = r["parent"]
        count[f'{parent["family"]}/{parent["lang"]}/{parent["currency"]}'] += 1
        count["multi_page"] += r["pages"] > 1
        count["multi_account"] += r["account_count"] > 1
        count["fx_parents"] += r["fx_count"] > 0
        count["rows"] += r["rows"]
        count["fx_rows"] += r["fx_count"]
        for variant in r["variants"]:
            key = variant["input_type"]
            visible[key].update(variant["coverage"]["visible"])
            constructed[key].update(variant["coverage"]["constructed"])
            information[key].update(variant["visible"])
    names = read(DESIGN_PATH)["phenomena"]
    return {"parents": len(records), "variants": len(records) * 2, "counts": dict(count),
            "visible_fields": {key: dict(value) for key, value in information.items()},
            "phenomena": {key: {name: {"constructed_parents": constructed[key][name],
                                      "visible_parents": visible[key][name]} for name in names}
                          for key in visible}}


def generate(root: Path, weights: Path, split: str) -> None:
    if os.name != "posix":
        raise ValueError("run the bounded generator using the installed WSL OCR/Pango environment")
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".generation.lock"
    with lock.open("x", encoding="ascii") as stream:
        stream.write(str(os.getpid()))
    started = time.monotonic()
    context = multiprocessing.get_context("spawn")
    child_in, parent_out = context.Pipe(duplex=False)
    parent_in, child_out = context.Pipe(duplex=False)
    worker = context.Process(target=_worker, args=(root, weights, child_in, child_out))
    try:
        worker.start()
        child_in.close()
        child_out.close()
        if not parent_in.poll(90) or parent_in.recv() != "ready":
            raise RuntimeError("OCR worker could not initialize within deadline")
        planned = [p for p in parents() if p.split == split]
        records, errors = [], []
        for i, parent in enumerate(planned, 1):
            if time.monotonic() - started > 6 * 3600:
                raise TimeoutError("cohort wall-clock cap")
            parent_out.send(parent)
            if not parent_in.poll(RENDER_SECONDS + OCR_SECONDS + 10):
                raise TimeoutError(f"worker deadline for {parent.id}")
            result = parent_in.recv()
            if "error" in result:
                errors.append(result)
            else:
                records.append(result)
            if i % 10 == 0 or "error" in result:
                print(f"{split} {i}/{len(planned)} complete, {len(errors)} failures", flush=True)
                if "error" in result:
                    print(result, flush=True)
        parent_out.send(None)
        summaries = _summary(records)
        write(root / f"{split}.extraction.json", {
            "version": "m3-extraction-v1", "split": split, "summary": summaries,
            "design": revision_pins(), "seed": read(DESIGN_PATH)["splits"][split],
            "noise_seed": read(DESIGN_PATH)["noise_seed"], "family_designs": FAMILIES,
            "noise_presets": read(DESIGN_PATH)["noise"], "policy": schema("intake")["$defs"]["policy"]["const"],
            "packages": {p: version(p) for p in ("weasyprint", "pdfplumber", "rapidocr",
                                                "onnxruntime-gpu", "pillow", "pypdfium2", "numpy")},
            "font_sha256": {key: sha(path) for key, path in FONTS.items()}, "ocr_sha256": MODEL_HASHES,
            "review_status": "code_evidence_alignment_human_review_pending",
            "records": records, "failures": errors,
        })
        if errors:
            raise RuntimeError("cohort has failed parents")
    finally:
        parent_out.close()
        parent_in.close()
        if worker.pid is not None:
            worker.join(4)
            if worker.is_alive():
                worker.kill()
                worker.join(5)
        lock.unlink(missing_ok=True)


def main() -> None:
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--weights", required=True, type=Path)
    command.add_argument("--split", choices=tuple(read(DESIGN_PATH)["splits"]), required=True)
    args = command.parse_args()
    generate(public_root(), args.weights, args.split)


if __name__ == "__main__":
    sys.exit(main())
