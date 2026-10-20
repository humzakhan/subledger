"""Seeded scan-like raster variant of a clean PDF (image-only output, no text layer).

Per page: render at 110-200 dpi, small rotation, optional blur, contrast/brightness
jitter, additive noise, optional greyscale, JPEG at quality 35-85. Bounded pixels.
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


def scan_pdf(src: Path, dst: Path, seed: int) -> dict:
    rng = random.Random(seed)
    params = {"dpi": rng.choice([110, 130, 150, 150, 200]), "angle": round(rng.uniform(-1.4, 1.4), 2),
              "blur": round(rng.choice([0, 0, .4, .7, 1.0]), 1), "contrast": round(rng.uniform(.8, 1.15), 2),
              "brightness": round(rng.uniform(.92, 1.06), 2), "noise": rng.choice([0, 4, 8, 14]),
              "grey": rng.random() < .6, "quality": rng.choice([35, 50, 65, 75, 85])}
    doc = pdfium.PdfDocument(str(src))
    pages = []
    eff_dpi = float(params["dpi"])
    try:
        for i in range(len(doc)):
            page = doc[i]
            w, h = page.get_size()
            scale = params["dpi"] / 72
            if w * h * scale * scale > MAX_PIXELS_PAGE:
                scale = (MAX_PIXELS_PAGE / (w * h)) ** .5
            eff_dpi = min(eff_dpi, scale * 72)
            img = page.render(scale=scale).to_pil().convert("RGB")
            if params["grey"]:
                img = img.convert("L")
            img = img.rotate(params["angle"] + rng.uniform(-.2, .2), resample=Image.BICUBIC, expand=False,
                             fillcolor=255 if params["grey"] else (255, 255, 255))
            if params["blur"]:
                img = img.filter(ImageFilter.GaussianBlur(params["blur"]))
            img = ImageEnhance.Contrast(img).enhance(params["contrast"])
            img = ImageEnhance.Brightness(img).enhance(params["brightness"])
            if params["noise"]:
                arr = np.asarray(img, dtype=np.int16)
                nrng = np.random.default_rng(seed * 1000 + i)
                arr = np.clip(arr + nrng.integers(-params["noise"], params["noise"] + 1, arr.shape), 0, 255)
                img = Image.fromarray(arr.astype(np.uint8))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=params["quality"])
            pages.append(Image.open(io.BytesIO(buf.getvalue())))
    finally:
        doc.close()
    dst.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(dst, "PDF", save_all=True, append_images=pages[1:], resolution=eff_dpi)
    return params
