"""Seeded capture variants of a clean PDF (image-only output, no text layer).

kinds:
  scan    flatbed: 110-200 dpi, small rotation, blur, contrast/brightness jitter, noise, JPEG.
  photo   phone photo: perspective warp, uneven lighting/shadow gradient, warm tint, blur, JPEG.
  fax     ~200x100 dpi, 1-bit threshold, speckle noise, vertical stretch back to square pixels.
  rotated flatbed scan with whole pages turned 90/180/270 degrees (page orientation errors).
Parameters are returned for the manifest; labels are unchanged (same truth).
"""
from __future__ import annotations

import io
import random
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageEnhance, ImageFilter

MAX_PIXELS_PAGE = 2200 * 2900
KINDS = (("scan", 50), ("photo", 22), ("fax", 16), ("rotated", 12))


def _noise(img: Image.Image, amp: int, seed: int) -> Image.Image:
    if not amp:
        return img
    arr = np.asarray(img, dtype=np.int16)
    arr = np.clip(arr + np.random.default_rng(seed).integers(-amp, amp + 1, arr.shape), 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def _perspective(img: Image.Image, rng: random.Random, strength: float) -> Image.Image:
    w, h = img.size
    d = lambda: rng.uniform(0, strength)  # noqa: E731
    inset = [(w * d(), h * d()), (w * (1 - d()), h * d()), (w * (1 - d()), h * (1 - d())), (w * d(), h * (1 - d()))]
    full = [(0, 0), (w, 0), (w, h), (0, h)]
    # PIL PERSPECTIVE maps output -> input: output inset quad <- full input page, so the whole
    # page lands inside the frame and the table surface shows around it (no edge cropping).
    A, B = [], []
    for (x, y), (u, v) in zip(inset, full):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        B += [u, v]
    coeffs = np.linalg.solve(np.array(A, dtype=float), np.array(B, dtype=float))
    bg = (96, 90, 84) if img.mode == "RGB" else 90  # table surface around the page
    return img.transform((w, h), Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC, fillcolor=bg)


def _lighting(img: Image.Image, rng: random.Random) -> Image.Image:
    w, h = img.size
    gx = np.linspace(rng.uniform(.75, 1.0), rng.uniform(.9, 1.08), w)[None, :]
    gy = np.linspace(rng.uniform(.8, 1.05), rng.uniform(.7, 1.0), h)[:, None]
    g = np.clip(gx * gy, .45, 1.1)
    arr = np.asarray(img, dtype=float)
    arr = arr * (g[..., None] if arr.ndim == 3 else g)
    if arr.ndim == 3:
        arr *= np.array([1.0, rng.uniform(.95, 1.0), rng.uniform(.84, .95)])  # warm cast
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def scan_pdf(src: Path, dst: Path, seed: int, kind: str | None = None, *,
             max_pages: int = 32, max_pixels_page: int = MAX_PIXELS_PAGE,
             max_pixels_total: int = 48_000_000) -> dict:
    base = Path('/mnt/f/projects/finance-models-data/synthetic') if __import__('os').name != 'nt' else Path('F:/projects/finance-models-data/synthetic')
    destination = dst.resolve()
    if not destination.is_relative_to(base.resolve()) or not destination.relative_to(base.resolve()).parts[0].startswith('v3.3'):
        raise ValueError('v32_capture_output_only')
    rng = random.Random(seed)
    kind = kind or rng.choices([k for k, _ in KINDS], [w for _, w in KINDS])[0]
    if kind not in {k for k, _ in KINDS}:
        raise ValueError('unsupported capture kind')
    params: dict = {"kind": kind, "dpi": rng.choice([220, 240, 260]), "quality": rng.choice([65, 75, 85])}
    if kind in ("scan", "rotated"):
        params.update({"angle": round(rng.uniform(-1.4, 1.4), 2), "blur": rng.choice([0, 0, .3, .5, .7]),
                       "contrast": round(rng.uniform(.8, 1.15), 2), "brightness": round(rng.uniform(.92, 1.06), 2),
                       "noise": rng.choice([0, 3, 6, 10]), "grey": rng.random() < .6})
        if kind == "rotated":
            params["turn"] = rng.choice([90, 180, 270])
    elif kind == "photo":
        params.update({"dpi": rng.choice([220, 240, 260]), "warp": round(rng.uniform(.01, .04), 3),
                       "blur": rng.choice([0, .3, .5, .7]), "noise": rng.choice([3, 6, 8]), "grey": False,
                       "quality": rng.choice([55, 70, 85])})
    else:  # fax
        params.update({"dpi": 300, "threshold": rng.randint(155, 185), "speckle": round(rng.uniform(.0002, .001), 4),
                       "grey": True})
    doc = pdfium.PdfDocument(str(src))
    pages = []
    eff_dpi = float(params["dpi"])
    try:
        if not 1 <= len(doc) <= max_pages:
            raise ValueError('capture page bound')
        pixel_budget = min(max_pixels_page, max_pixels_total // len(doc))
        params['pages'] = []
        for i in range(len(doc)):
            page = doc[i]
            w, h = page.get_size()
            scale = params["dpi"] / 72
            if w * h * scale * scale > pixel_budget:
                # Leave room for PDFium rounding each raster dimension upward.
                scale = ((pixel_budget - 10_000) / (w * h)) ** .5
            eff_dpi = min(eff_dpi, scale * 72)
            bitmap = page.render(scale=scale)
            try:
                img = bitmap.to_pil().convert("RGB")
            finally:
                bitmap.close()
                page.close()
            if img.width * img.height > pixel_budget:
                raise ValueError('capture pixel bound')
            if params.get("grey"):
                img = img.convert("L")
            fill = 255 if img.mode == "L" else (255, 255, 255)
            if kind in ("scan", "rotated"):
                img = img.rotate(params["angle"] + rng.uniform(-.2, .2), resample=Image.BICUBIC, fillcolor=fill)
                if params["blur"]:
                    img = img.filter(ImageFilter.GaussianBlur(params["blur"]))
                img = ImageEnhance.Contrast(img).enhance(params["contrast"])
                img = ImageEnhance.Brightness(img).enhance(params["brightness"])
                img = _noise(img, params["noise"], seed * 1000 + i)
                if kind == "rotated":
                    img = img.rotate(params["turn"], expand=True)
            elif kind == "photo":
                img = _perspective(img, rng, params["warp"])
                img = _lighting(img, rng)
                if params["blur"]:
                    img = img.filter(ImageFilter.GaussianBlur(params["blur"]))
                img = _noise(img, params["noise"], seed * 1000 + i)
            else:
                small = img.resize((img.width, img.height // 2), Image.BILINEAR)  # 200 x 100 dpi
                bw = small.point(lambda v, t=params["threshold"]: 255 if v > t else 0, "L")
                arr = np.asarray(bw).copy()
                mask = np.random.default_rng(seed * 1000 + i).random(arr.shape) < params["speckle"]
                arr[mask] = 255 - arr[mask]
                img = Image.fromarray(arr).resize((img.width, img.height), Image.NEAREST)
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=params["quality"]) if kind != "fax" else img.convert("1").save(buf, "PNG")
            with Image.open(io.BytesIO(buf.getvalue())) as encoded:
                pages.append(encoded.copy())
            params['pages'].append({'width': img.width, 'height': img.height,
                                    'effective_dpi': scale * 72})
            img.close()
            buf.close()
    finally:
        doc.close()
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        pages[0].save(dst, "PDF", save_all=True, append_images=pages[1:], resolution=eff_dpi)
    finally:
        for image in pages:
            image.close()
    params.update(seed=seed, effective_dpi=eff_dpi, max_pixels_page=pixel_budget,
                  max_pixels_total=max_pixels_total)
    return params
