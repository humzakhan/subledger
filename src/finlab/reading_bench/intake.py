"""Pin the local native and OCR text exposed to the reader."""
from __future__ import annotations

import io
import os
import re
from contextlib import closing
from importlib.metadata import version
from pathlib import Path
from statistics import median

from .io import schema, sha

MODEL_HASHES = {
    "Det": ("ch_PP-OCRv5_det_mobile.onnx", "4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae"),
    "Rec": ("latin_PP-OCRv5_rec_mobile.onnx", "b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a"),
    "Cls": ("ch_ppocr_mobile_v2.0_cls_mobile.onnx", "e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c"),
}
POLICY = schema("intake")["$defs"]["policy"]["const"]
MAX_PAGES = 10
MAX_PIXELS = 12_000_000
MAX_BYTES = 24 * 1024 * 1024


def native(path: Path) -> dict:
    import pdfplumber

    config = POLICY["native"]
    if version("pdfplumber") != config["version"] or path.stat().st_size > MAX_BYTES:
        raise ValueError("native backend version or PDF byte bound")
    with pdfplumber.open(path) as pdf:
        if not 1 <= len(pdf.pages) <= MAX_PAGES:
            raise ValueError("native PDF page bound")
        pages = []
        for number, page in enumerate(pdf.pages, 1):
            text = page.extract_text(**config["options"])
            if text is None or len(text) > 500_000:
                raise ValueError("native text page bound or absent text")
            pages.append({"page": number, "text": text})
            page.close()
    return {"version": "intake-v1", "source_sha256": sha(path), "backend": "pdfplumber", "pages": pages}


def ocr_engine(weights: Path):
    pins = POLICY["ocr"]
    if version("rapidocr") != pins["version"] or version("onnxruntime-gpu") != pins["onnxruntime"]:
        raise ValueError("OCR backend version mismatch")
    paths = {}
    for part, (name, expected) in MODEL_HASHES.items():
        path = weights / name
        if not path.is_file() or sha(path) != expected:
            raise ValueError("missing or unpinned offline OCR weights")
        paths[f"{part}.model_path"] = str(path.resolve())
    # The engine receives all three verified local files and uses the CPU provider.
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return RapidOCR(params=dict(pins["options"]) | paths | {
        "Global.log_level": "error", "Global.model_root_dir": str(weights),
        "Det.ocr_version": OCRVersion("PP-OCRv5"), "Det.model_type": ModelType("mobile"),
        "Rec.ocr_version": OCRVersion("PP-OCRv5"), "Rec.model_type": ModelType("mobile"),
        "Rec.lang_type": LangRec.LATIN,
        "EngineConfig.onnxruntime.use_cuda": False, "EngineConfig.onnxruntime.use_dml": False,
    })


def _ocr_lines(output) -> list[str]:
    if output.boxes is None:
        return []
    cells = []
    for quad, text, score in zip(output.boxes, output.txts, output.scores, strict=True):
        if not text.strip() or score < POLICY["ocr"]["options"]["Global.text_score"]:
            continue
        x0, y0 = min(p[0] for p in quad), min(p[1] for p in quad)
        y1 = max(p[1] for p in quad)
        cells.append((x0, y0, y1, re.sub(r"[\r\n]", " ", text)))
    lines: list[list[tuple]] = []
    for cell in sorted(cells, key=lambda c: (c[1] + c[2], c[0])):
        if lines:
            prior = lines[-1]
            y0 = median(x[1] for x in prior)
            y1 = median(x[2] for x in prior)
            overlap = min(y1, cell[2]) - max(y0, cell[1])
            if overlap >= 0.5 * min(y1 - y0, cell[2] - cell[1]):
                prior.append(cell)
                continue
        lines.append([cell])
    return [" ".join(cell[3] for cell in sorted(line)) for line in lines]


def degraded(path: Path, out: Path, preset: dict, seed: int, engine) -> tuple[dict, list[Path]]:
    import numpy
    import pypdfium2
    from PIL import Image, ImageEnhance, ImageFilter

    files, pages = [], []
    with pypdfium2.PdfDocument(path) as pdf:
        if not 1 <= len(pdf) <= MAX_PAGES:
            raise ValueError("raster page bound")
        total_pixels = 0
        for number in range(1, len(pdf) + 1):
            with closing(pdf[number - 1]) as page:
                scale = preset["dpi"] / 72
                width, height = page.get_size()
                pixels = (int(width * scale) + 1) * (int(height * scale) + 1)
                total_pixels += pixels
                if pixels > MAX_PIXELS or total_pixels > 60_000_000:
                    raise ValueError("raster pixel bound")
                with closing(page.render(scale=scale)) as bitmap:
                    gray = bitmap.to_pil().convert("L")
            rotated = gray.rotate(preset["rotation"], resample=Image.Resampling.BICUBIC, fillcolor=245)
            degraded_image = ImageEnhance.Contrast(rotated).enhance(preset["contrast"])
            degraded_image = degraded_image.filter(ImageFilter.GaussianBlur(preset["blur"]))
            rng = numpy.random.default_rng(seed + number)
            pixels = numpy.asarray(degraded_image, dtype=numpy.int16)
            grain = rng.integers(-preset["grain"], preset["grain"] + 1, size=pixels.shape, dtype=numpy.int16)
            jpeg = io.BytesIO()
            Image.fromarray(numpy.clip(pixels + grain, 0, 255).astype(numpy.uint8)).save(
                jpeg, format="JPEG", quality=preset["jpeg_quality"], optimize=False)
            image = out / f"scan-{number:02}.jpg"
            image.write_bytes(jpeg.getvalue())
            files.append(image)
            text = "\n".join(_ocr_lines(engine(str(image))))
            if len(text) > 500_000:
                raise ValueError("OCR text page bound")
            pages.append({"page": number, "text": text})
    # OCR source is the ordered image envelope, kept and pinned separately in the parent manifest.
    from .io import digest

    source = digest([sha(file) for file in files])
    return {"version": "intake-v1", "source_sha256": source, "backend": "rapidocr", "pages": pages}, files


def page_text(pages: list[dict]) -> str:
    separator = POLICY["page_separator"]
    return "".join(separator.format(page=page["page"]) + page["text"] for page in pages)
