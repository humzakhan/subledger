"""Optional pinned local Docling OCR, imported only by an explicit worker task.

No adapter establishes OS isolation. The caller must deny network access, mount
the verified model bundle read-only, and terminate the entire confined job on
RSS, wall-time or cancellation limits. No subprocess OCR engine is used.
"""

from __future__ import annotations

import hashlib
import math
import os
import stat
from bisect import bisect_left
from importlib.metadata import PackageNotFoundError, version
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from pydantic import Field, ValidationError

from finlab.config import Limits
from finlab.contracts import (BBox, ContractModel, EvidenceCell, EvidenceDocument,
                             EvidenceLine, EvidencePage, EvidenceWord)
from finlab.errors import FinlabError
from finlab.platforms.filesystem import (FILE_FLAGS, child_directory, component,
    decode_json, digest_name, directory, hash_fd, read_fd, regular, unchanged)
from finlab.util import canonical_json

BACKEND = "docling"
BACKEND_VERSION = "2.135.0"
MANIFEST_NAME = "manifest.json"
MAX_MODEL_FILES = 4096
MAX_MODEL_BYTES = 20 * 1024**3
OCR_OPTIONS: dict[str, str | int | bool] = {
    "adapter_version": "docling-evidence-v1", "ocr_engine": "easyocr",
    "language": "en,fr", "device": "cpu", "ocr_mode": "full_page",
    "ocr_scale": 3, "confidence_threshold": "0.0", "table_mode": "accurate",
    "cell_matching": True, "remote_services": False, "downloads": False,
    "queue_max_size": 1, "batch_size": 1, "token_unit": "backend_text_region",
    "layout_engine": "transformers", "compile_model": False,
    "parser_threads": 1, "parser_render_scale": 3,
}


class ModelFile(ContractModel):
    path: str = Field(min_length=1, max_length=512)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(gt=0, le=MAX_MODEL_BYTES)
    license: str = Field(min_length=1, max_length=512)


class ModelManifest(ContractModel):
    contract_version: Literal["docling-models-v1"]
    backend: Literal["docling"]
    backend_version: Literal["2.135.0"]
    files: list[ModelFile] = Field(min_length=1, max_length=MAX_MODEL_FILES)


def _parts(value: str) -> tuple[str, ...]:
    path = PurePosixPath(value)
    parts = path.parts
    if path.is_absolute() or not parts or len(parts) > 12 or str(path) != value:
        raise FinlabError("invalid_model_path", "Model manifest path is invalid.")
    for part in parts:
        component(part)
    if parts == (MANIFEST_NAME,):
        raise FinlabError("invalid_model_path", "Manifest cannot declare itself as a model file.")
    return parts


def inspect_model_bundle(artifacts_path: Path, *, expected_manifest_sha256: str | None = None,
                         check_owner: bool = True) -> dict[str, Any]:
    """Verify manifest and every file without importing OCR or trusting symlinks.

    The model tree is exact: undeclared files, symlinks, special files, duplicate
    paths and nested mount points fail. Hashing setup artifacts is not OCR.
    The caller pins the returned manifest digest in runtime configuration.
    """
    if expected_manifest_sha256 is not None:
        digest_name(expected_manifest_sha256)
    try:
        with directory(artifacts_path) as root:
            def trusted_mode(info: os.stat_result) -> None:
                if info.st_mode & 0o022 or (check_owner and info.st_uid not in {0, os.getuid()}):
                    raise FinlabError("ocr_unsafe_model", "OCR bundle ownership or writable permissions are unsafe.")

            trusted_mode(os.fstat(root))
            fd = os.open(MANIFEST_NAME, FILE_FLAGS, dir_fd=root)
            try:
                trusted_mode(os.fstat(fd))
                payload = read_fd(fd, 1_048_576)
            finally:
                os.close(fd)
            manifest_sha = hashlib.sha256(payload).hexdigest()
            if expected_manifest_sha256 is not None and manifest_sha != expected_manifest_sha256:
                raise FinlabError("ocr_manifest_mismatch", "OCR model manifest differs from its pinned digest.")
            manifest = ModelManifest.model_validate(decode_json(payload))
            declared = {f.path: f for f in manifest.files}
            if len(declared) != len(manifest.files) or sum(f.size_bytes for f in manifest.files) > MAX_MODEL_BYTES:
                raise FinlabError("ocr_model_limit", "OCR model manifest exceeds bundle bounds.")
            for name, item in declared.items():
                parts = _parts(name)
                with child_directory(root, parts[:-1]) as parent:
                    trusted_mode(os.fstat(parent))
                    fd = os.open(parts[-1], FILE_FLAGS, dir_fd=parent)
                    try:
                        trusted_mode(os.fstat(fd))
                        actual_sha, size = hash_fd(fd, item.size_bytes)
                    finally:
                        os.close(fd)
                if (actual_sha, size) != (item.sha256, item.size_bytes):
                    raise FinlabError("ocr_model_mismatch", "A local OCR model file differs from its manifest.")
            # Never permit an unpinned file to be discovered by a backend loader.
            visited = 0

            def inventory(parts: tuple[str, ...]) -> None:
                nonlocal visited
                with child_directory(root, parts) as folder:
                    trusted_mode(os.fstat(folder))
                    names = os.listdir(folder)
                    visited += len(names)
                    if visited > MAX_MODEL_FILES * 2 or len(parts) > 12:
                        raise FinlabError("ocr_model_limit", "OCR model tree exceeds inventory bounds.")
                    for name in names:
                        component(name)
                        child_parts = parts + (name,)
                        info = os.stat(name, dir_fd=folder, follow_symlinks=False)
                        trusted_mode(info)
                        if stat.S_ISDIR(info.st_mode):
                            inventory(child_parts)
                        elif stat.S_ISREG(info.st_mode):
                            relative = "/".join(child_parts)
                            if relative != MANIFEST_NAME and relative not in declared:
                                raise FinlabError("ocr_unlisted_model", "OCR bundle contains an undeclared file.")
                        else:
                            raise FinlabError("ocr_unsafe_model", "OCR bundle contains an unsafe filesystem object.")

            inventory(())
            required = {"EasyOcr/craft_mlt_25k.pth", "EasyOcr/latin_g2.pth",
                "docling-project--docling-layout-heron/config.json",
                "docling-project--docling-layout-heron/preprocessor_config.json",
                "docling-project--docling-models/model_artifacts/tableformer/accurate/tm_config.json"}
            layout_prefix = "docling-project--docling-layout-heron/"
            table_prefix = "docling-project--docling-models/model_artifacts/tableformer/accurate/"
            if (not required <= declared.keys()
                    or not any(p.startswith(layout_prefix) and p.endswith((".safetensors", ".bin")) for p in declared)
                    or not any(p.startswith(table_prefix) and p.endswith((".safetensors", ".pt", ".pth")) for p in declared)):
                raise FinlabError("ocr_models_missing", "Required prefetched OCR models are missing.")
    except FinlabError:
        raise
    except (OSError, ValidationError, UnicodeError, ValueError):
        raise FinlabError("ocr_models_unavailable", "Cannot read a complete valid local OCR model bundle.") from None
    return {"backend": BACKEND, "backend_version": BACKEND_VERSION,
        "manifest_sha256": manifest_sha, "file_count": len(declared),
        "size_bytes": sum(f.size_bytes for f in manifest.files),
        "backend_options": {**OCR_OPTIONS, "manifest_sha256": manifest_sha}}


def _bbox(box: Any, width: float, height: float) -> BBox | None:
    converted = box.to_top_left_origin(page_height=height)
    result = tuple(float(v) for v in (converted.l, converted.t, converted.r, converted.b))
    if not all(math.isfinite(v) for v in result):
        raise FinlabError("invalid_geometry", "OCR geometry contains nonfinite coordinates.")
    if not (0 <= result[0] <= result[2] <= width and 0 <= result[1] <= result[3] <= height):
        return None
    return result


def _page(page: Any, tables: list[Any], index: int, rotation: int, limits: Limits) -> EvidencePage:
    if page.size is None or page.parsed_page is None:
        raise FinlabError("ocr_page_geometry_missing", "OCR backend did not retain page geometry.")
    width, height = float(page.size.width), float(page.size.height)
    if not all(math.isfinite(v) and v > 0 for v in (width, height)):
        raise FinlabError("invalid_geometry", "OCR page dimensions are invalid.")
    if math.ceil(width * 3) * math.ceil(height * 3) > limits.max_page_pixels:
        raise FinlabError("pixel_limit", "OCR page exceeds raster pixel limit.")
    regions = page.cells
    if len(regions) > limits.max_words_per_page:
        raise FinlabError("word_limit", "OCR page exceeds token limit.")
    words, lines, cells = [], [], []
    issues = {"ocr_unreviewed", "ocr_region_tokens", "reading_order_unverified"}
    text_bytes = 0
    # Preserve real backend regions as indivisible tokens. Splitting a line
    # string into word boxes would fabricate geometry.
    for order, region in enumerate(regions):
        text = region.orig
        text_bytes += len(text.encode("utf-8"))
        if text_bytes > limits.max_worker_output_bytes:
            raise FinlabError("output_limit", "OCR evidence exceeds text byte limit.")
        box = _bbox(region.to_bounding_box(), width, height)
        if box is None:
            issues.add("ocr_token_outside_page")
            continue
        if region.text != region.orig:
            issues.add("backend_text_transformation_preserved_raw")
        if region.from_ocr and region.confidence < 0.5:
            issues.add("ocr_low_confidence")
        line_id, word_id = f"p{index}:l{order}", f"p{index}:w{order}"
        words.append(EvidenceWord(word_id=word_id, line_id=line_id, text=text, bbox=box,
            order=order, origin="ocr" if region.from_ocr else "native"))
        lines.append(EvidenceLine(line_id=line_id, word_ids=[word_id], text=text, bbox=box))
    centers = sorted(((w.bbox[1] + w.bbox[3]) / 2, i, w) for i, w in enumerate(words))
    ys = [v[0] for v in centers]
    encountered = 0
    for table_index, table in enumerate(tables):
        if table.data.num_rows > limits.max_cells_per_page or table.data.num_cols > limits.max_cells_per_page:
            raise FinlabError("cell_limit", "OCR table dimensions exceed limits.")
        table_id = f"p{index}:t{table_index}"
        for cell_index, cell in enumerate(table.data.table_cells):
            encountered += 1
            if encountered > limits.max_cells_per_page:
                raise FinlabError("cell_limit", "OCR page exceeds cell limit.")
            if cell.bbox is None:
                issues.add("ocr_cell_geometry_missing")
                continue
            box = _bbox(cell.bbox, width, height)
            if box is None:
                issues.add("ocr_cell_outside_page")
                continue
            if cell.row_span != 1 or cell.col_span != 1:
                issues.add("ocr_spanning_cell")
            lower, upper = bisect_left(ys, box[1]), bisect_left(ys, box[3])
            # Only genuinely contained tokens support a cell, never a guessed
            # partition of a region spanning multiple amount columns.
            contained = [w for _, _, w in centers[lower:upper]
                         if box[0] <= w.bbox[0] <= w.bbox[2] <= box[2]
                         and box[1] <= w.bbox[1] <= w.bbox[3] <= box[3]]
            contained.sort(key=lambda w: w.order)
            raw_text = "\n".join(w.text for w in contained) or None
            if raw_text is None and cell.text:
                issues.add("ocr_cell_text_without_token_support")
            cells.append(EvidenceCell(cell_id=f"{table_id}:c{cell_index}", table_id=table_id,
                row=cell.start_row_offset_idx, column=cell.start_col_offset_idx, bbox=box,
                text=raw_text, word_ids=[w.word_id for w in contained]))
    if not words:
        issues.add("ocr_no_tokens")
    return EvidencePage(page_index=index, width=width, height=height, rotation=rotation,
        classification="ocr", cropbox=(0, 0, width, height), words=words, lines=lines,
        cells=cells, issues=sorted(issues))


def extract_ocr(path: Path, *, document_id: str, original_sha256: str,
                limits: Limits, artifacts_path: Path, check_model_owner: bool = True) -> EvidenceDocument:
    """Convert a verified PDF with prefetched CPU models inside a confined task.

    The original stream is passed to Docling without a source filename/path.
    Low-confidence text, unsupported table alignment and conversion omissions
    remain explicit issues; OCR never produces reviewed gold.
    """
    # Host-side ownership checks precede launch. A user namespace maps host root
    # to overflow uid, so its confined worker repeats mode/hash checks only.
    bundle = inspect_model_bundle(artifacts_path, check_owner=check_model_owner)
    try:
        if version("docling") != BACKEND_VERSION:
            raise FinlabError("ocr_backend_version_mismatch", "OCR backend differs from the pinned adapter version.")
    except PackageNotFoundError:
        raise FinlabError("ocr_backend_missing", "Optional local OCR dependency is unavailable.") from None
    # Set offline guards before loading Transformers/HuggingFace dependencies.
    # The worker is a disposable process; these variables are not reset.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    result: Any = None
    try:
        from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
        from docling.datamodel.base_models import ConversionStatus, DocumentStream, InputFormat
        from docling.datamodel.backend_options import ThreadedDoclingParseBackendOptions
        from docling.datamodel.object_detection_engine_options import TransformersObjectDetectionEngineOptions
        from docling.datamodel.pipeline_options import (EasyOcrOptions, LayoutObjectDetectionOptions,
                                                       OcrMode, PdfPipelineOptions)
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from finlab.intake import inspect_pdf_bounds

        with directory(path.parent) as parent:
            fd = os.open(path.name, FILE_FLAGS, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            before = regular(stream.fileno())
            actual_sha, _ = hash_fd(stream.fileno(), limits.max_pdf_bytes)
            if actual_sha != original_sha256:
                raise FinlabError("input_hash_mismatch", "OCR input differs from the selected original.")
            rotations = inspect_pdf_bounds(stream, limits=limits, raster_scale=3.0)
            options = PdfPipelineOptions(artifacts_path=artifacts_path, enable_remote_services=False,
                allow_external_plugins=False, do_ocr=True, do_table_structure=True,
                generate_parsed_pages=True, generate_page_images=False, generate_picture_images=False,
                do_picture_classification=False, do_picture_description=False,
                do_code_enrichment=False, do_formula_enrichment=False,
                accelerator_options=AcceleratorOptions(device=AcceleratorDevice.CPU,
                    num_threads=limits.native_threads), document_timeout=limits.max_worker_seconds,
                layout_options=LayoutObjectDetectionOptions(
                    engine_options=TransformersObjectDetectionEngineOptions(compile_model=False)),
                queue_max_size=1, ocr_batch_size=1, layout_batch_size=1, table_batch_size=1,
                ocr_options=EasyOcrOptions(lang=["en", "fr"], use_gpu=False,
                    mode=OcrMode.FULL_PAGE, scale=3.0, confidence_threshold=0.0,
                    model_storage_directory=str(artifacts_path / "EasyOcr"), download_enabled=False))
            converter = DocumentConverter(allowed_formats=[InputFormat.PDF],
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options,
                    backend_options=ThreadedDoclingParseBackendOptions(parser_threads=1,
                        render_scale=3.0, release_native_memory_every_n_pages=1))})
            stream.seek(0)
            # Docling's public DocumentStream requires BytesIO, not a file object.
            # The bounded immutable snapshot prevents a path reopen and TOCTOU.
            payload = stream.read(limits.max_pdf_bytes + 1)
            if len(payload) > limits.max_pdf_bytes or hashlib.sha256(payload).hexdigest() != original_sha256:
                raise FinlabError("input_changed", "OCR input changed before conversion.")
            with BytesIO(payload) as buffer:
                result = converter.convert(DocumentStream(name="input.pdf", stream=buffer),
                    raises_on_error=False, max_num_pages=limits.max_pages, max_file_size=limits.max_pdf_bytes)
            unchanged(before, os.fstat(stream.fileno()))
            pages = []
            table_groups: dict[int, list[Any]] = {}
            for table in result.document.tables:
                if len(table.prov) != 1:
                    continue  # A multipage table cannot provide per-cell page provenance.
                table_groups.setdefault(table.prov[0].page_no, []).append(table)
            if len(result.pages) > limits.max_pages:
                raise FinlabError("page_limit", "OCR result exceeds page limit.")
            output_bytes = 0
            seen = set()
            for page in result.pages:
                index = page.page_no - 1
                if index in seen or not 0 <= index < len(rotations):
                    raise FinlabError("ocr_page_mismatch", "OCR page identities differ from the original.")
                seen.add(index)
                evidence = _page(page, table_groups.get(page.page_no, []), index, rotations[index], limits)
                output_bytes += len(canonical_json(evidence))
                if output_bytes > limits.max_worker_output_bytes:
                    raise FinlabError("output_limit", "OCR evidence exceeds output byte limit.")
                pages.append(evidence)
            issues = ["ocr_unreviewed"]
            if result.status != ConversionStatus.SUCCESS:
                issues.append("ocr_conversion_incomplete")
            if len(seen) != len(rotations):
                issues.append("ocr_pages_missing")
            if any(len(t.prov) != 1 for t in result.document.tables):
                issues.append("ocr_multipage_table_geometry_unsupported")
            evidence_doc = EvidenceDocument(document_id=document_id, original_sha256=original_sha256,
                backend=BACKEND, backend_version=BACKEND_VERSION, backend_options=bundle["backend_options"],
                status="partial" if pages else "failed", pages=sorted(pages, key=lambda p: p.page_index), issues=issues)
            if len(canonical_json(evidence_doc)) > limits.max_worker_output_bytes:
                raise FinlabError("output_limit", "OCR evidence exceeds output byte limit.")
            return evidence_doc
    except FinlabError:
        raise
    except ImportError:
        raise FinlabError("ocr_backend_missing", "Optional OCR dependencies are incomplete.") from None
    except Exception:
        # Vendor exceptions can contain OCR text and source/model paths.
        raise FinlabError("ocr_conversion_failed", "Local OCR conversion failed.") from None
    finally:
        if result is not None:
            for page in result.pages:
                if page._backend is not None:
                    page._backend.unload()
                    page._backend = None
                for image in page._image_cache.values():
                    image.close()
                page._image_cache.clear()
                page.parsed_page = None
