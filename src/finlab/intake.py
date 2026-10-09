"""Bounded native PDF evidence; decoding belongs inside the confined worker.

Importing this module does not import a PDF backend. No rasterization or OCR is
performed. Geometry is the rotated media page, translated to a top-left origin.
"""

from __future__ import annotations

import hashlib
import math
import os
import stat
from bisect import bisect_left
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path
from typing import Any

from finlab.config import Limits
from finlab.contracts import (
    BBox, EvidenceCell, EvidenceDocument, EvidenceLine, EvidencePage, EvidenceWord,
)
from finlab.errors import FinlabError
from finlab.util import canonical_json

BACKEND = "pdfplumber"
LINE_TOLERANCE = 3.0
# Table intersection work is quadratic in backend edges, independently of cells.
MAX_TABLE_EDGES = 1000


def inspect_pdf_bounds(stream: Any, *, limits: Limits, raster_scale: float) -> list[int]:
    """Bound page/image dimensions before OCR; caller owns the verified stream.

    This decoder runs only in the confined worker. It does not produce evidence
    or rasterize pages. Returned rotations are indexed by zero-based PDF page.
    Native allocations and malicious decoder work still require OS limits.
    """
    import pdfplumber
    from pdfminer.pdfpage import PDFPage
    from pdfplumber.page import Page

    pdf: Any = None
    rotations = []
    try:
        stream.seek(0)
        pdf = pdfplumber.PDF(stream, stream_is_external=True, strict_metadata=True)
        if pdf.doc.encryption is not None:
            raise FinlabError("ocr_encrypted_pdf", "Encrypted PDF OCR is unsupported.")
        for index, page_object in enumerate(PDFPage.create_pages(pdf.doc)):
            if index >= limits.max_pages:
                raise FinlabError("page_limit", "PDF exceeds page limit.")
            page = Page(pdf, page_object, page_number=index + 1)
            try:
                width, height = float(page.width), float(page.height)
                if not all(math.isfinite(v) and v > 0 for v in (width, height)):
                    raise FinlabError("invalid_geometry", "PDF page dimensions are invalid.")
                offset = float(page.bbox[0]), float(page.bbox[1])
                crop = _box(page.cropbox or page.mediabox, offset)
                if offset != (0.0, 0.0) or crop != (0.0, 0.0, width, height):
                    raise FinlabError("ocr_crop_geometry_unsupported", "OCR requires a default page crop and origin.")
                if math.ceil(width * raster_scale) * math.ceil(height * raster_scale) > limits.max_page_pixels:
                    raise FinlabError("pixel_limit", "OCR raster exceeds the page pixel limit.")
                embedded_pixels = 0
                for image in page.images:
                    size = image.get("srcsize")
                    if not size or len(size) != 2:
                        raise FinlabError("ocr_image_dimensions_unknown", "Cannot bound an embedded PDF image.")
                    iw, ih = (int(v) for v in size)
                    if iw <= 0 or ih <= 0:
                        raise FinlabError("invalid_geometry", "Embedded image dimensions are invalid.")
                    embedded_pixels += iw * ih
                    if embedded_pixels > limits.max_page_pixels:
                        raise FinlabError("pixel_limit", "PDF embedded images exceed the page pixel limit.")
                rotations.append(int(page.rotation))
            finally:
                page.close()
        if not rotations:
            raise FinlabError("ocr_no_pages", "OCR requires at least one PDF page.")
        return rotations
    except FinlabError:
        raise
    except Exception:
        raise FinlabError("ocr_preflight_failed", "PDF geometry preflight failed.") from None
    finally:
        if pdf is not None:
            pdf.flush_cache()
        stream.seek(0)


def _box(raw: Any, offset: tuple[float, float]) -> BBox:
    values = tuple(float(value) for value in raw)
    if len(values) != 4 or not all(math.isfinite(value) for value in values):
        raise FinlabError("invalid_geometry", "PDF geometry is invalid.")
    x0, top, x1, bottom = values
    if x0 > x1 or top > bottom:
        raise FinlabError("invalid_geometry", "PDF geometry is invalid.")
    return x0 - offset[0], top - offset[1], x1 - offset[0], bottom - offset[1]


def _fits(box: BBox, width: float, height: float) -> bool:
    return 0 <= box[0] <= box[2] <= width and 0 <= box[1] <= box[3] <= height


def _union(boxes: list[BBox]) -> BBox:
    return (min(box[0] for box in boxes), min(box[1] for box in boxes),
            max(box[2] for box in boxes), max(box[3] for box in boxes))


def _words_and_lines(
    page: Any, index: int, limits: Limits, offset: tuple[float, float],
    width: float, height: float,
) -> tuple[list[EvidenceWord], list[EvidenceLine], list[str]]:
    from pdfplumber.utils.text import WordExtractor

    # Backend layout/characters materialize first; worker owns RSS/wall time.
    chars = page.chars
    if len(chars) > min(limits.max_worker_output_bytes, limits.max_words_per_page * 128):
        raise FinlabError("character_limit", "PDF page exceeds native character limit.")
    extractor = WordExtractor(x_tolerance=2, y_tolerance=LINE_TOLERANCE,
                              keep_blank_chars=True, use_text_flow=False)
    candidates: list[tuple[str, BBox]] = []
    issues: list[str] = []
    text_bytes = 0
    encountered = 0
    for word, _ in extractor.iter_extract_tuples(chars):
        encountered += 1
        if encountered > limits.max_words_per_page:
            raise FinlabError("word_limit", "PDF page exceeds native word limit.")
        text = str(word["text"])
        text_bytes += len(text.encode("utf-8"))
        if text_bytes > limits.max_worker_output_bytes:
            raise FinlabError("output_limit", "PDF evidence exceeds output limit.")
        box = _box((word["x0"], word["top"], word["x1"], word["bottom"]), offset)
        if not _fits(box, width, height):
            issues.append("word_outside_media_box")
            continue
        if not word.get("upright", True):
            issues.append("non_horizontal_text")
        candidates.append((text, box))
    candidates.sort(key=lambda item: (item[1][1], item[1][0]))
    groups: list[list[tuple[str, BBox]]] = []
    for candidate in candidates:
        if not groups or abs(candidate[1][1] - groups[-1][0][1][1]) > LINE_TOLERANCE:
            groups.append([])
        groups[-1].append(candidate)
    words: list[EvidenceWord] = []
    lines: list[EvidenceLine] = []
    for line_number, group in enumerate(groups):
        group.sort(key=lambda item: item[1][0])
        line_id = f"p{index}:l{line_number}"
        line_words: list[EvidenceWord] = []
        for text, box in group:
            word = EvidenceWord(word_id=f"p{index}:w{len(words)}", line_id=line_id,
                                text=text, bbox=box, order=len(words))
            words.append(word)
            line_words.append(word)
        lines.append(EvidenceLine(line_id=line_id,
                                  word_ids=[word.word_id for word in line_words],
                                  text=" ".join(word.text for word in line_words),
                                  bbox=_union([word.bbox for word in line_words])))
    return words, lines, sorted(set(issues))


def _cells(
    page: Any, index: int, words: list[EvidenceWord], limits: Limits,
    offset: tuple[float, float], width: float, height: float,
) -> tuple[list[EvidenceCell], list[str]]:
    if len(page.edges) > MAX_TABLE_EDGES:
        return [], ["table_edge_limit"]
    cells: list[EvidenceCell] = []
    issues: list[str] = []
    encountered = 0
    centers = sorted(((word.bbox[1] + word.bbox[3]) / 2, index, word)
                     for index, word in enumerate(words))
    vertical_centers = [item[0] for item in centers]
    for table_number, table in enumerate(page.find_tables()):
        if len(table.cells) > limits.max_cells_per_page - len(cells):
            raise FinlabError("cell_limit", "PDF page exceeds native cell limit.")
        table_id = f"p{index}:t{table_number}"
        for row_number, row in enumerate(table.rows):
            for column_number, raw_box in enumerate(row.cells):
                if raw_box is None:
                    continue
                encountered += 1
                if encountered > limits.max_cells_per_page:
                    raise FinlabError("cell_limit", "PDF page exceeds native cell limit.")
                box = _box(raw_box, offset)
                if not _fits(box, width, height):
                    issues.append("cell_outside_media_box")
                    continue
                lower = bisect_left(vertical_centers, box[1])
                upper = bisect_left(vertical_centers, box[3])
                contained = [word for _, _, word in centers[lower:upper]
                             if box[0] <= (word.bbox[0] + word.bbox[2]) / 2 < box[2]]
                contained.sort(key=lambda word: word.order)
                by_line: dict[str, list[EvidenceWord]] = defaultdict(list)
                for word in contained:
                    by_line[word.line_id].append(word)
                text = "\n".join(" ".join(word.text for word in group)
                                  for group in by_line.values()) or None
                cells.append(EvidenceCell(cell_id=f"{table_id}:r{row_number}:c{column_number}",
                                          table_id=table_id, row=row_number,
                                          column=column_number, text=text, bbox=box,
                                          word_ids=[word.word_id for word in contained]))
    return cells, sorted(set(issues))


def _page_evidence(page: Any, index: int, limits: Limits) -> EvidencePage:
    width, height = float(page.width), float(page.height)
    if not all(math.isfinite(value) and value > 0 for value in (width, height)):
        raise FinlabError("invalid_geometry", "PDF page dimensions are invalid.")
    if page.rotation not in (0, 90, 180, 270):
        raise FinlabError("invalid_rotation", "PDF page rotation is unsupported.")
    offset = float(page.bbox[0]), float(page.bbox[1])
    cropbox = _box(page.cropbox, offset)
    issues: list[str] = []
    if not _fits(cropbox, width, height):
        issues.append("crop_box_outside_media_box")
    words, lines, word_issues = _words_and_lines(page, index, limits, offset, width, height)
    issues.extend(word_issues)
    cells, cell_issues = _cells(page, index, words, limits, offset, width, height)
    issues.extend(cell_issues)
    images = page.images
    pixels = 0
    for image in images:
        size = image.get("srcsize")
        if not size or len(size) != 2:
            issues.append("image_dimensions_unavailable")
            continue
        image_width, image_height = (int(value) for value in size)
        if image_width <= 0 or image_height <= 0:
            issues.append("image_dimensions_invalid")
            continue
        pixels += image_width * image_height
        if pixels > limits.max_page_pixels:
            raise FinlabError("pixel_limit", "PDF page exceeds embedded image pixel limit.")
    if not words:
        classification = "image_only" if images else "blank_or_no_native_text"
    elif images:
        classification = "mixed"
    else:
        classification = "rotated_native" if page.rotation else "native"
    if cropbox != (0.0, 0.0, width, height):
        issues.append("non_default_crop_box")
        if any(not (cropbox[0] <= word.bbox[0] <= word.bbox[2] <= cropbox[2]
                    and cropbox[1] <= word.bbox[1] <= word.bbox[3] <= cropbox[3])
               for word in words):
            issues.append("native_text_outside_crop_box")
    return EvidencePage(page_index=index, width=width, height=height,
                        rotation=int(page.rotation), classification=classification,
                        backend_mediabox=_box(page.mediabox, (0.0, 0.0)),
                        backend_to_canonical_offset=(-offset[0], -offset[1]),
                        cropbox=cropbox, words=words, lines=lines, cells=cells,
                        issues=sorted(set(issues)))


def extract_native(path: Path, *, document_id: str, original_sha256: str,
                   limits: Limits) -> EvidenceDocument:
    """Decode a verified regular input inside the caller's confined worker.

    Isolation is a caller obligation, not established by this function. Limits
    fail the attempt rather than publish truncated evidence. Backend failures
    use payload-free codes. No passwords, OCR, repair subprocesses, or network.
    """
    import pdfplumber
    from pdfminer.pdfpage import PDFPage
    from pdfminer.pdfdocument import PDFPasswordIncorrect
    from pdfplumber.page import Page

    base = EvidenceDocument(document_id=document_id, original_sha256=original_sha256,
                            backend=BACKEND, backend_version=version("pdfplumber"),
                            status="failed")
    pdf: Any = None
    pages: list[EvidencePage] = []
    issues: list[str] = []
    output_bytes = len(canonical_json(base))
    if output_bytes > limits.max_worker_output_bytes:
        raise FinlabError("output_limit", "PDF evidence exceeds output limit.")
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                             | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise FinlabError("invalid_input", "PDF input must be a regular file.")
            digest = hashlib.sha256()
            count = 0
            while chunk := stream.read(1024 * 1024):
                count += len(chunk)
                if count > limits.max_pdf_bytes:
                    raise FinlabError("size_limit", "PDF exceeds input byte limit.")
                digest.update(chunk)
            if digest.hexdigest() != original_sha256:
                raise FinlabError("input_hash_mismatch", "PDF input identity does not match.")
            stream.seek(0)
            try:
                pdf = pdfplumber.PDF(stream, stream_is_external=True, strict_metadata=True,
                                     unicode_norm=None, raise_unicode_errors=True)
                if pdf.doc.encryption is not None:
                    encrypted_result = base.model_copy(update={"issues": ["encrypted_pdf"]})
                    if len(canonical_json(encrypted_result)) > limits.max_worker_output_bytes:
                        raise FinlabError("output_limit", "PDF evidence exceeds output limit.")
                    return encrypted_result
                # PDF.pages and PDF.close eagerly enumerate every page. Iterate
                # descriptors ourselves and release each page's layout caches.
                for index, page_object in enumerate(PDFPage.create_pages(pdf.doc)):
                    if index >= limits.max_pages:
                        raise FinlabError("page_limit", "PDF exceeds page limit.")
                    page = Page(pdf, page_object, page_number=index + 1)
                    try:
                        evidence = _page_evidence(page, index, limits)
                        output_bytes += len(canonical_json(evidence)) + 1
                        if output_bytes > limits.max_worker_output_bytes:
                            raise FinlabError("output_limit", "PDF evidence exceeds output limit.")
                        pages.append(evidence)
                    finally:
                        page.close()
                after = os.fstat(stream.fileno())
                if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    after.st_size, after.st_mtime_ns, after.st_ctime_ns
                ):
                    raise FinlabError("input_changed", "PDF input changed during decoding.")
            finally:
                if pdf is not None:
                    # PDF.close would enumerate again. File context owns the FD.
                    pdf.flush_cache()
    except FinlabError:
        raise
    except Exception as exc:
        # Backend wraps several decoder types. Their text may contain private
        # metadata, so do not attach decoder exceptions or their tracebacks.
        encrypted = isinstance(exc, PDFPasswordIncorrect) or any(
            isinstance(argument, PDFPasswordIncorrect) for argument in exc.args)
        failed_status = "partial" if pages else "failed"
        failure_issues = ["encrypted_pdf" if encrypted else "native_decode_failed"]
        if any(page.classification in ("image_only", "mixed", "blank_or_no_native_text")
               for page in pages):
            failed_status = "needs_ocr"
            failure_issues.append("ocr_disabled")
        result = base.model_copy(update={"pages": pages, "status": failed_status, "issues": failure_issues})
        if len(canonical_json(result)) > limits.max_worker_output_bytes:
            raise FinlabError("output_limit", "PDF evidence exceeds output limit.") from None
        return result
    if not pages:
        issues.append("no_pages")
        status = "failed"
    elif any(page.classification in ("image_only", "mixed", "blank_or_no_native_text")
             for page in pages):
        status = "needs_ocr"
        issues.append("ocr_disabled")
    elif any(page.issues for page in pages):
        status = "partial"
    else:
        status = "complete"
    result = base.model_copy(update={"pages": pages, "status": status, "issues": issues})
    if len(canonical_json(result)) > limits.max_worker_output_bytes:
        raise FinlabError("output_limit", "PDF evidence exceeds output limit.")
    return result
