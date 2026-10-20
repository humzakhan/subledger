"""Page features shared by the comparison step: words, fonts, sizes, colours, occupancy."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pdfplumber
import pypdfium2 as pdfium
from PIL import Image

GRID_W, GRID_H = 34, 44  # occupancy grid cells (~18pt on Letter)


@dataclass
class PageFeatures:
    width: float
    height: float
    words: list[dict]
    text: str
    image: Image.Image  # RGB, 100 dpi


def load_page(pdf: Path, page_no: int = 0) -> PageFeatures:
    with pdfplumber.open(pdf) as doc:
        page = doc.pages[page_no]
        words = page.extract_words(extra_attrs=["fontname", "size"], keep_blank_chars=False)
        text = page.extract_text() or ""
        w, h = float(page.width), float(page.height)
    pdoc = pdfium.PdfDocument(str(pdf))
    try:
        img = pdoc[page_no].render(scale=100 / 72).to_pil().convert("RGB")
    finally:
        pdoc.close()
    return PageFeatures(w, h, words, text, img)


def font_class(name: str) -> str:
    n = name.split("+")[-1].lower()
    serif = any(k in n for k in ("serif", "times", "utopia", "georgia", "garamond", "p052", "palatino", "minion", "tinos")) and "sans" not in n
    bold = any(k in n for k in ("bold", "black", "heavy", "semibold", "demi", ",b"))
    return f"{'serif' if serif else 'sans'}-{'bold' if bold else 'regular'}"


def font_mix(words: list[dict]) -> dict[str, float]:
    c: Counter[str] = Counter()
    for wd in words:
        c[font_class(wd["fontname"])] += len(wd["text"])
    total = sum(c.values()) or 1
    return {k: v / total for k, v in sorted(c.items())}


def size_histogram(words: list[dict], bins=(0, 7, 8, 9, 10, 11, 13, 16, 22, 99)) -> np.ndarray:
    sizes = np.array([wd["size"] for wd in words for _ in wd["text"]] or [0.0])
    hist, _ = np.histogram(sizes, bins=bins)
    return hist / max(hist.sum(), 1)


def occupancy(words: list[dict], width: float, height: float) -> np.ndarray:
    grid = np.zeros((GRID_H, GRID_W))
    for wd in words:
        x0, x1 = wd["x0"] / width, wd["x1"] / width
        y0, y1 = wd["top"] / height, wd["bottom"] / height
        c0, c1 = int(x0 * GRID_W), min(GRID_W - 1, int(x1 * GRID_W))
        r0, r1 = int(y0 * GRID_H), min(GRID_H - 1, int(y1 * GRID_H))
        grid[max(r0, 0):r1 + 1, max(c0, 0):c1 + 1] += 1
    return grid


def ink_grid(img: Image.Image) -> np.ndarray:
    """Fraction of non-white pixels per grid cell (captures rules, boxes, fills, logos)."""
    g = np.asarray(img.convert("L").resize((GRID_W * 8, GRID_H * 8)), dtype=float)
    ink = (g < 235).astype(float)
    return ink.reshape(GRID_H, 8, GRID_W, 8).mean(axis=(1, 3))


def palette(img: Image.Image, k: int = 6) -> list[tuple[tuple[int, int, int], float]]:
    """Dominant saturated/dark colours, ignoring near-white background."""
    small = img.resize((200, int(200 * img.height / img.width)))
    arr = np.asarray(small).reshape(-1, 3)
    keep = arr[(arr.min(axis=1) < 225)]
    if len(keep) == 0:
        return []
    q = (keep // 32) * 32 + 16
    counts = Counter(map(tuple, q))
    total = sum(counts.values())
    return [((int(r), int(g), int(b)), n / total) for (r, g, b), n in counts.most_common(k)]


AMOUNT_PATTERNS = {
    "dollar_comma_dot": re.compile(r"^-?\$\d{1,3}(,\d{3})*\.\d{2}$"),
    "comma_dot": re.compile(r"^-?\d{1,3}(,\d{3})*\.\d{2}$"),
    "space_comma": re.compile(r"^\d{1,3}( \d{3})*,\d{2}$|^\d+,\d{2}$"),
    "leading_dot": re.compile(r"^\.\d{2}$"),
}
DATE_PATTERNS = {
    "dd_Mon": re.compile(r"^\d{1,2} ?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)$"),
    "dd-Mon": re.compile(r"^\d{1,2}-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)$"),
    "mm/dd": re.compile(r"^\d{2}/\d{2}$"),
    "mm/dd/yy": re.compile(r"^\d{2}/\d{2}/\d{2,4}$"),
    "fr_month": re.compile(r"^(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)$"),
}


def lexeme_profile(words: list[dict]) -> dict[str, Counter]:
    amt: Counter[str] = Counter()
    dat: Counter[str] = Counter()
    toks = [w["text"] for w in words]
    for i, t in enumerate(toks):
        for k, rx in AMOUNT_PATTERNS.items():
            if rx.match(t):
                amt[k] += 1
                break
        pair = t + (" " + toks[i + 1] if i + 1 < len(toks) else "")
        for k, rx in DATE_PATTERNS.items():
            if rx.match(t) or rx.match(pair):
                dat[k] += 1
                break
    return {"amount": amt, "date": dat}
