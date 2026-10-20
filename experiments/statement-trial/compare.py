"""Score a rendered synthetic page against its public reference page.

Pixel equality is meaningless (the numbers differ by design), so the score mixes:
layout (where text and ink sit), typography (font class mix, size histogram),
colour palette, anchor-label recall, printed number/date formats, and whether the
truth values are actually recoverable from the synthetic PDF's text layer.
"""
from __future__ import annotations

import base64
import html
import io
from decimal import Decimal
from pathlib import Path

import numpy as np
import pdfplumber
from skimage.metrics import structural_similarity

import features as F
import render as R

# Section labels / field names printed on each reference page 1 (lower-cased).
ANCHORS = {
    "rbc-chequing": ["your personal chequing", "account statement", "your account number", "how to reach us",
                     "summary of your account for this period", "your opening balance on",
                     "total deposits into your account", "total withdrawals from your account",
                     "your closing balance on", "details of your account activity", "withdrawals ($)",
                     "deposits ($)", "balance ($)", "opening balance", "interac purchase", "atm withdrawal"],
    "rbc-visa": ["previous statement balance", "new balance", "activity description", "amount ($)",
                 "important information", "contact us", "payments & interest rates", "minimum payment",
                 "payment due date", "credit limit", "available credit", "annual interest rates",
                 "calculating your balance", "interest rate chart", "payment options", "amount paid"],
    "amex-ca-fr": ["relevé de compte", "numéro de compte", "date de clôture", "solde précédent",
                   "paiements et crédits", "nouveau solde", "minimum dû", "date d'exigibilité du paiement",
                   "jours de facturation", "sommaire de crédit", "limite de crédit", "crédit disponible",
                   "frais financiers", "renseignements", "total des paiements", "paiement reçu - merci"],
    "chase-card": ["new balance", "minimum payment due", "payment due date", "rewards summary",
                   "late payment warning", "minimum payment warning", "account summary", "previous balance",
                   "payment, credits", "purchases", "cash advances", "balance transfers", "fees charged",
                   "interest charged", "credit limit", "available credit", "past due amount",
                   "your account messages", "amount enclosed"],
}

WEIGHTS = {"layout_text": 0.15, "layout_ink": 0.15, "ssim": 0.10, "fonts": 0.10, "sizes": 0.10,
           "palette": 0.10, "labels": 0.20, "formats": 0.10}


def _norm(s: str) -> str:
    return " ".join(s.lower().replace("’", "'").split())


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a > 0, b > 0
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(max(0.0, np.corrcoef(a.ravel(), b.ravel())[0, 1]))


def _dist_sim(p: dict[str, float], q: dict[str, float]) -> float:
    keys = set(p) | set(q)
    return 1 - 0.5 * sum(abs(p.get(k, 0) - q.get(k, 0)) for k in keys)


def _palette_cover(ref, syn) -> float:
    if not ref:
        return 1.0
    total = 0.0
    for colour, w in ref:
        d = min((np.linalg.norm(np.subtract(colour, c)) for c, _ in syn), default=442)
        total += w * max(0.0, 1 - d / 120)
    return total / sum(w for _, w in ref)


def _palette_sim(ref, syn) -> float:
    """Symmetric: reference colours must appear in synthetic and vice versa."""
    return 0.5 * (_palette_cover(ref, syn) + _palette_cover(syn, ref))


def _fmt_sim(r: dict, s: dict) -> float:
    sims = []
    for kind in ("amount", "date"):
        rt, st = sum(r[kind].values()), sum(s[kind].values())
        if rt == 0 and st == 0:
            continue
        p = {k: v / rt for k, v in r[kind].items()} if rt else {}
        q = {k: v / st for k, v in s[kind].items()} if st else {}
        sims.append(_dist_sim(p, q))
    return float(np.mean(sims)) if sims else 1.0


def _size_sim(rw: list[dict], sw: list[dict]) -> float:
    """1 - (char-weighted 1-D Wasserstein distance between font sizes) / 3pt."""
    qs = np.linspace(0.02, 0.98, 49)
    ra = np.array([w["size"] for w in rw for _ in w["text"]] or [0.0])
    sa = np.array([w["size"] for w in sw for _ in w["text"]] or [0.0])
    return float(max(0.0, 1 - np.mean(np.abs(np.quantile(ra, qs) - np.quantile(sa, qs))) / 3))


def overlay(a, b) -> "Image.Image":
    """Reference ink in red, synthetic ink in blue, overlap dark."""
    from PIL import Image
    b = b.resize(a.size)
    ga = np.asarray(a.convert("L"), dtype=float) / 255
    gb = np.asarray(b.convert("L"), dtype=float) / 255
    rgb = np.stack([gb, np.minimum(ga, gb), ga], axis=-1)
    return Image.fromarray((rgb * 255).astype("uint8"))


def _ssim(a, b) -> float:
    size = (170, int(170 * a.height / a.width))
    ga = np.asarray(a.convert("L").resize(size), dtype=float)
    gb = np.asarray(b.convert("L").resize(size), dtype=float)
    return float(structural_similarity(ga, gb, data_range=255))


def truth_recovery(pdf: Path, truth: dict) -> tuple[float, int]:
    """Share of truth amounts present as whole printed tokens in the PDF text layer.

    Tokens are whitespace-split with leading $+-= stripped, and counted: a value that
    occurs k times in the truth needs k printed tokens. This is a label/render
    consistency check on amounts only (not dates, descriptions or row alignment).
    """
    from collections import Counter
    with pdfplumber.open(pdf) as doc:
        text = " ".join((p.extract_text() or "") for p in doc.pages)
    tokens = Counter(tok.lstrip("$+-=") for tok in text.split())
    style = "fr_plain" if truth["language"] == "fr" else ("rbc" if truth["product"] == "chequing" else "en")
    values = [r.get("amount") or r.get("withdrawal") or r.get("deposit") for r in truth["rows"]]
    if truth["product"] == "chequing":
        values += [r["balance"] for r in truth["rows"] if r["balance_printed"]]
    keys = ["opening", "closing", "previous", "new_balance", "minimum", "credit_limit", "available"]
    values += [truth[k] for k in keys if k in truth]
    need = Counter(R.amt(v, style).lstrip("-") for v in values if v and Decimal(v) != 0)
    hit = sum(min(c, tokens[lex]) for lex, c in need.items())
    n = sum(need.values())
    return (hit / n if n else 1.0), n


def score_pair(name: str, ref_pdf: Path, syn_pdf: Path) -> dict[str, float]:
    r, s = F.load_page(ref_pdf), F.load_page(syn_pdf)
    rt, st = _norm(r.text), _norm(s.text)
    anchors = [a for a in ANCHORS[name] if a in rt]
    m = {
        "layout_text": 0.5 * _iou(F.occupancy(r.words, r.width, r.height), F.occupancy(s.words, s.width, s.height))
        + 0.5 * _corr(F.occupancy(r.words, r.width, r.height), F.occupancy(s.words, s.width, s.height)),
        "layout_ink": _corr(F.ink_grid(r.image), F.ink_grid(s.image)),
        "ssim": _ssim(r.image, s.image),
        "fonts": _dist_sim(F.font_mix(r.words), F.font_mix(s.words)),
        "sizes": _size_sim(r.words, s.words),
        "palette": _palette_sim(F.palette(r.image), F.palette(s.image)),
        "labels": sum(a in st for a in anchors) / len(anchors) if anchors else 1.0,
        "formats": _fmt_sim(F.lexeme_profile(r.words), F.lexeme_profile(s.words)),
    }
    m["overall"] = sum(WEIGHTS[k] * m[k] for k in WEIGHTS)
    m["_missing_labels"] = [a for a in anchors if a not in st]
    return m


def _thumb(img, width=560) -> str:
    im = img.copy()
    im.thumbnail((width, 4000))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=72)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def compare(name: str, ref_pdf: Path, syn_pdf: Path, truth: dict, out: Path, baseline_pdf: Path | None = None) -> dict:
    ref_page = F.load_page(ref_pdf).image
    res = {"name": name, "fit": score_pair(name, ref_pdf, syn_pdf)}
    if baseline_pdf:
        res["baseline"] = score_pair(name, ref_pdf, baseline_pdf)
    res["recovery"], res["n_values"] = truth_recovery(syn_pdf, truth)
    res["ref_img"] = _thumb(ref_page)
    syn_page = F.load_page(syn_pdf).image
    res["syn_img"] = _thumb(syn_page)
    ov = overlay(ref_page, syn_page)
    (out / "overlay").mkdir(parents=True, exist_ok=True)
    ov.save(out / "overlay" / f"{name}.png")
    res["ov_img"] = _thumb(ov)
    return res


LABELS = {"layout_text": "Text layout", "layout_ink": "Ink layout (rules, fills, logos)", "ssim": "Blurred SSIM",
          "fonts": "Font class mix", "sizes": "Font size histogram", "palette": "Colour palette",
          "labels": "Anchor labels present", "formats": "Number/date formats", "overall": "Overall (weighted)"}


def write_report(results: list[dict], path: Path) -> None:
    rows = []
    for r in results:
        trs = "".join(
            f"<tr{' class=tot' if k == 'overall' else ''}><td>{LABELS[k]}</td>"
            f"<td>{r['baseline'][k]:.2f}</td><td><b>{r['fit'][k]:.2f}</b></td></tr>"
            for k in [*WEIGHTS, "overall"])
        miss = ", ".join(r["fit"]["_missing_labels"]) or "none"
        rows.append(f"""<section><h2>{html.escape(r['name'])}</h2>
<div class=grid><figure><img src="{r['ref_img']}"><figcaption>Public reference (page 1)</figcaption></figure>
<figure><img src="{r['syn_img']}"><figcaption>Synthetic, fictional data (page 1)</figcaption></figure>
<figure><img src="{r['ov_img']}"><figcaption>Overlay: red = reference only, blue = synthetic only, dark = both</figcaption></figure>
<div><table><tr><th>Metric (0–1)</th><th>Generic baseline</th><th>Profile template</th></tr>{trs}</table>
<p class=small>Truth amounts present as printed tokens: <b>{r['recovery']:.0%}</b> of {r['n_values']}.<br>
Missing anchor labels: {html.escape(miss)}</p></div></div></section>""")
    avg_fit = np.mean([r["fit"]["overall"] for r in results])
    avg_base = np.mean([r["baseline"]["overall"] for r in results])
    path.write_text(f"""<!doctype html><html><head><meta charset=utf-8><title>Synthetic statement trial</title><style>
body{{font:14px/1.45 system-ui,sans-serif;margin:24px;color:#1d1d1f;background:#fafafa}}
h1{{margin:0 0 4px}} .lead{{color:#555;margin:0 0 20px}}
section{{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:16px;margin-bottom:18px}}
h2{{margin:0 0 12px;font-size:17px}} .grid{{display:grid;grid-template-columns:1fr 1fr 1fr 300px;gap:14px;align-items:start}}
figure{{margin:0}} img{{width:100%;border:1px solid #ccc}} figcaption{{font-size:12px;color:#666;text-align:center}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{padding:4px 6px;border-bottom:1px solid #eee;text-align:right}}
td:first-child,th:first-child{{text-align:left}} tr.tot td{{border-top:2px solid #333;font-weight:600}}
.small{{font-size:12px;color:#444}} .kpi{{display:flex;gap:24px;margin-bottom:18px}}
.kpi div{{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:10px 16px}} .kpi b{{font-size:22px;display:block}}
</style></head><body><h1>Synthetic statement trial</h1>
<p class=lead><b>Caveat:</b> each template was tuned against the same single reference page it is scored on (n=1 per profile), so these are same-page fit scores, not general fidelity. The label term (weight 0.20) is near 1.0 by construction. Each page pairs a public sample with a statement generated from fictional data through a matching local template, then scores structure and appearance. Pixel identity is not the goal; the numbers, names and branding are intentionally different.</p>
<div class=kpi><div>Mean overall, generic baseline<b>{avg_base:.2f}</b></div><div>Mean overall, profile templates<b>{avg_fit:.2f}</b></div></div>
{''.join(rows)}</body></html>""", encoding="utf-8")
