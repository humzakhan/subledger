"""Deterministic raster scan variants of a rendered fictional PDF; runs in a worker.

`scan_pdf` re-rasterizes every page with pypdfium2, applies fixed-preset
transforms with Pillow, and writes a new image-only PDF. Only one page bitmap is
alive at a time; encoded JPEG pages are kept (bounded by the byte cap) so the
output PDF is written by a small streaming writer instead of Pillow's
multipage save. Metadata holds parameters and hashes, never document text.
pypdfium2 and Pillow are imported lazily; nothing is fetched or executed.
"""

from __future__ import annotations

import hashlib
import io
import random
from dataclasses import dataclass
from importlib.metadata import version as _dist_version
from pathlib import Path
from typing import TYPE_CHECKING, Any

from finlab.config import Limits
from finlab.errors import FinlabError
from finlab.util import hash_file

if TYPE_CHECKING:  # defined by the recipe module; only used for annotations here
    from finlab.synth.recipe import ScanVariant

TRANSFORMS_VERSION = "scan-variants-1"
MAX_TOTAL_PIXELS = 120_000_000  # across all pages of one variant
MAX_ROTATION_DEGREES = 3.0
MAX_CROP_FRACTION = 0.06  # per edge, of the page extent


@dataclass(frozen=True)
class _Preset:
    dpi: int
    quality: int
    noise: int  # peak subtractive grey level, 0 disables
    max_angle: float
    crop: float


_PRESETS: dict[str, _Preset] = {
    "clean-scan": _Preset(150, 90, 0, 0.0, 0.0),
    "compressed-scan": _Preset(100, 30, 10, 0.0, 0.0),
    "rotated-scan": _Preset(150, 80, 4, MAX_ROTATION_DEGREES, 0.0),
    "cropped-scan": _Preset(150, 85, 3, 0.0, MAX_CROP_FRACTION),
}


def _fail(code: str, message: str, exit_code: int = 4) -> FinlabError:
    return FinlabError(code, message, exit_code=exit_code)


def _page_rng(seed: int, page: int) -> random.Random:
    digest = hashlib.sha256(f"{TRANSFORMS_VERSION}:{seed}:{page}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _noise_layer(size: tuple[int, int], amplitude: int, rng: random.Random) -> Any:
    """Tile one seeded 128x128 noise block over the page (cheap, deterministic)."""
    from PIL import Image

    raw = rng.randbytes(128 * 128)
    block = Image.frombytes("L", (128, 128), raw).point(
        [round(i * amplitude / 255) for i in range(256)])
    layer = Image.new("L", size)
    for top in range(0, size[1], 128):
        for left in range(0, size[0], 128):
            layer.paste(block, (left, top))
    block.close()
    return layer


def _transform(image: Any, preset: _Preset, rng: random.Random) -> tuple[Any, float]:
    from PIL import Image, ImageChops

    angle = 0.0
    if preset.max_angle:
        angle = round(rng.uniform(0.8, preset.max_angle) * rng.choice((-1, 1)), 3)
        rotated = image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True,
                               fillcolor=(255, 255, 255))
        image.close()
        image = rotated
    if preset.noise:
        layer = _noise_layer(image.size, preset.noise, rng)
        grey = Image.merge("RGB", (layer, layer, layer))
        layer.close()
        darker = ImageChops.subtract(image, grey)
        image.close()
        grey.close()
        image = darker
    return image, angle


def _write_pdf(handle: Any, pages: list[tuple[int, int, bytes, float, float]]) -> None:
    """Minimal deterministic PDF: one DCT image per page, no metadata or timestamps."""
    offsets: list[int] = []
    position = 0

    def emit(data: bytes) -> None:
        nonlocal position
        handle.write(data)
        position += len(data)

    def obj(number: int, body: bytes) -> None:
        offsets.append(position)
        emit(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")

    emit(b"%PDF-1.4\n")
    count = len(pages)
    kids = " ".join(f"{3 + 3 * i} 0 R" for i in range(count))
    obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
    obj(2, f"<< /Type /Pages /Kids [{kids}] /Count {count} >>".encode())
    for i, (width, height, jpeg, w_pt, h_pt) in enumerate(pages):
        page_no = 3 + 3 * i
        content = f"q {w_pt:.2f} 0 0 {h_pt:.2f} 0 0 cm /Im0 Do Q".encode()
        obj(page_no, (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] "
                      f"/Resources << /XObject << /Im0 {page_no + 1} 0 R >> >> "
                      f"/Contents {page_no + 2} 0 R >>").encode())
        obj(page_no + 1, (f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                          f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode "
                          f"/Length {len(jpeg)} >>\nstream\n").encode() + jpeg + b"\nendstream")
        obj(page_no + 2, f"<< /Length {len(content)} >>\nstream\n".encode() + content
            + b"\nendstream")
    start = position
    emit(f"xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        emit(f"{offset:010d} 00000 n \n".encode())
    emit(f"trailer\n<< /Size {len(offsets) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())


def scan_pdf(source: Path, target: Path, *, preset: ScanVariant, seed: int,
             limits: Limits) -> dict[str, Any]:
    """Write `target` as a re-rasterized scan of `source`; returns small metadata."""
    spec = _PRESETS.get(preset) if isinstance(preset, str) else None
    if spec is None:
        raise _fail("unknown_scan_variant", "Scan preset is not reviewed.", 2)
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2**63:
        raise _fail("invalid_seed", "Seed must be a non-negative 63-bit integer.", 2)
    if target.exists() or not target.parent.is_dir():
        raise _fail("invalid_output", "Output must be a new file in an existing directory.", 2)
    if source.is_symlink() or not source.is_file():
        raise _fail("invalid_input", "Source must be a regular file.", 2)
    source_sha, source_bytes = hash_file(source, max_bytes=limits.max_pdf_bytes)

    try:
        import pypdfium2
        from PIL import __version__ as pillow_version
    except ImportError as exc:
        raise _fail("scan_unavailable", "pypdfium2 and Pillow are required.", 3) from exc

    byte_cap = min(limits.max_pdf_bytes, limits.max_worker_output_bytes)
    scale = spec.dpi / 72.0
    pages: list[tuple[int, int, bytes, float, float]] = []
    params: list[dict[str, Any]] = []
    total_pixels = total_bytes = 0
    document = None
    try:
        document = pypdfium2.PdfDocument(str(source))
        page_count = len(document)
        if not 0 < page_count <= limits.max_pages:
            raise _fail("scan_too_many_pages", "Source page count is outside its bound.")
        for index in range(page_count):
            rng = _page_rng(seed, index)
            page = document[index]
            try:
                width_pt, height_pt = page.get_size()
                crop = (0.0, 0.0, 0.0, 0.0)
                if spec.crop:
                    crop = tuple(round(rng.uniform(0.0, spec.crop) * extent, 2)  # type: ignore[assignment]
                                 for extent in (width_pt, height_pt, width_pt, height_pt))
                kept_w = width_pt - crop[0] - crop[2]
                kept_h = height_pt - crop[1] - crop[3]
                # Rotation expands the canvas; bound the worst case before allocating.
                grow = 1.0 + 0.06 * (spec.max_angle > 0)
                est = int(kept_w * scale * grow) * int(kept_h * scale * grow)
                if kept_w < 36 or kept_h < 36 or est > limits.max_page_pixels:
                    raise _fail("scan_page_too_large", "Page pixels exceed their bound.")
                if total_pixels + est > MAX_TOTAL_PIXELS:
                    raise _fail("scan_too_many_pixels", "Total pixels exceed their bound.")
                bitmap = page.render(scale=scale, crop=crop)
                try:
                    image = bitmap.to_pil().convert("RGB")
                finally:
                    bitmap.close()
            finally:
                page.close()
            image, angle = _transform(image, spec, rng)
            try:
                width, height = image.size
                if width * height > limits.max_page_pixels:
                    raise _fail("scan_page_too_large", "Page pixels exceed their bound.")
                total_pixels += width * height
                buffer = io.BytesIO()
                image.save(buffer, "JPEG", quality=spec.quality, optimize=False,
                           progressive=False, subsampling=0 if spec.quality >= 80 else 2)
            finally:
                image.close()
            jpeg = buffer.getvalue()
            total_bytes += len(jpeg)
            if total_bytes > byte_cap:
                raise _fail("scan_too_large", "Encoded pages exceed the byte bound.")
            pages.append((width, height, jpeg, width * 72.0 / spec.dpi, height * 72.0 / spec.dpi))
            params.append({"page": index, "angle_deg": angle, "crop_pt": list(crop),
                           "pixels": [width, height]})
        with open(target, "xb") as handle:
            _write_pdf(handle, pages)
        out_sha, out_bytes = hash_file(target, max_bytes=byte_cap + 65_536)
        if out_bytes > byte_cap:
            raise _fail("scan_too_large", "Output PDF exceeds the byte bound.")
    except BaseException as exc:
        target.unlink(missing_ok=True)
        if isinstance(exc, FinlabError | KeyboardInterrupt | SystemExit):
            raise
        raise _fail("scan_failed", "Scan variant failed; no output was accepted.") from exc
    finally:
        if document is not None:
            document.close()
        pages.clear()
    return {
        "preset": preset, "seed": seed, "transforms_version": TRANSFORMS_VERSION,
        "source_sha256": source_sha, "source_bytes": source_bytes,
        "output_sha256": out_sha, "output_bytes": out_bytes, "pages": page_count,
        "dpi": spec.dpi, "jpeg_quality": spec.quality, "noise": spec.noise,
        "total_pixels": total_pixels, "page_params": params,
        "pillow_version": pillow_version, "pypdfium2_version": _dist_version("pypdfium2"),
    }
