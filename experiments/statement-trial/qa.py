"""Per-statement automatic checks on a rendered clean PDF.

1. bounds:   no word outside the page box.
2. overlap:  no two words on a page overlapping by > 25% of the smaller box.
3. recovery: every printed amount / date lexeme recorded in the view is present in the
   text layer at least as many times as it was printed (boundary-aware match), and every
   row description's leading words are present. This checks label/render consistency;
   it is not an extraction benchmark.
"""
from __future__ import annotations

import re
from collections import Counter

import pdfplumber

WS = re.compile(r"[\s  ]+")


def _norm(s: str) -> str:
    return WS.sub(" ", s).strip()


def _count(text: str, lex: str) -> int:
    """Occurrences of lex not embedded in a longer number or a differently-signed form.

    Known limit: the text layer renders French NBSP grouping as a plain space, so a
    sub-1000 French lexeme like "234,56" can still match inside "1 234,56".
    """
    pat = r"(?<![\w.,\-(\$])" + re.escape(_norm(lex)) + r"(?![\w\-)])(?! (?:CR|DR|DT|CT)\b)"
    return len(re.findall(pat, text))


NON_AMOUNT = {"account_number", "period_start", "period_end", "due_date", "statement_date", "apr", "transit",
              "currency_evidence", "date_format_hint"}


def check(pdf_path, view: dict) -> dict:
    problems: list[str] = []
    texts = []
    with pdfplumber.open(pdf_path) as doc:
        n_pages = len(doc.pages)
        for pno, page in enumerate(doc.pages):
            W, H = float(page.width), float(page.height)
            words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
            for w in words:
                if w["x0"] < -1 or w["x1"] > W + 1 or w["top"] < -1 or w["bottom"] > H + 1:
                    problems.append(f"p{pno + 1} out of bounds: {w['text'][:20]!r}")
                    break
            buckets: dict[int, list[dict]] = {}
            for w in words:
                buckets.setdefault(int(w["top"] // 4), []).append(w)
            seen = 0
            for b, ws in buckets.items():
                cand = ws + buckets.get(b + 1, [])
                cand.sort(key=lambda w: w["x0"])
                for i, a in enumerate(cand):
                    for c in cand[i + 1:]:
                        if c["x0"] >= a["x1"]:
                            break
                        ix = min(a["x1"], c["x1"]) - max(a["x0"], c["x0"])
                        iy = min(a["bottom"], c["bottom"]) - max(a["top"], c["top"])
                        if ix > 0 and iy > 0:
                            area = min((a["x1"] - a["x0"]) * (a["bottom"] - a["top"]),
                                       (c["x1"] - c["x0"]) * (c["bottom"] - c["top"]))
                            if area > 0 and ix * iy > .25 * area:
                                seen += 1
            if seen:
                problems.append(f"p{pno + 1} overlapping words: {seen}")
            texts.append(page.extract_text() or "")
    text = _norm(" ".join(texts))
    need_amt: Counter[str] = Counter()
    need_date: Counter[str] = Counter()
    descs: list[str] = []
    for r in view["rows"]:
        p = r["printed"]
        for k in ("amount", "balance"):
            if p.get(k):
                need_amt[p[k]] += 1
        for k in ("date_date", "trans_date", "post_date", "group_date"):
            if p.get(k):
                need_date[p[k]] += 1
        if p.get("description"):
            descs.append(" ".join(_norm(p["description"]).split()[:3]))
    need_other: Counter[str] = Counter()
    for key, val in view["fields"].items():
        if key.split(".")[-1] in NON_AMOUNT:
            need_other[val] += 1
        else:
            need_amt[val] += 1
    def score(need: Counter[str]) -> tuple[int, int, list[str]]:
        hit, miss = 0, []
        for lex, k in need.items():
            got = min(k, _count(text, lex))
            hit += got
            if got < k:
                miss.append(lex)
        return hit, sum(need.values()), miss
    ah, an, am = score(need_amt)
    dh, dn, dm = score(need_date)
    need_desc = Counter(d for d in descs if d)
    desc_hit = sum(min(k, text.count(d)) for d, k in need_desc.items())
    oth_miss = [v for v in need_other if _norm(v) not in text]
    if oth_miss:
        problems.append(f"missing header fields: {oth_miss[:4]}")
    if am:
        problems.append(f"missing amounts: {am[:4]}")
    if dm:
        problems.append(f"missing dates: {dm[:4]}")
    if desc_hit < len(descs):
        problems.append(f"missing descriptions: {len(descs) - desc_hit}")
    if n_pages > 12:
        problems.append(f"too many pages: {n_pages}")
    return {"ok": not problems, "pages": n_pages, "problems": problems,
            "recovery": {"amounts": [ah, an], "dates": [dh, dn], "descriptions": [desc_hit, len(descs)]}}
