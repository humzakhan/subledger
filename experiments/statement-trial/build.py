"""Build a randomized fictional statement dataset (sequential by default).

  .venv/bin/python -I build.py OUT_DIR --n 2000 [--institutions 120] [--seed S] [--scan-frac .3]
                               [--workers 1] [--sheets 6]

Layout: OUT_DIR/{train,val,test,ood_test}/<id>.pdf + <id>.json (+ <id>-scan.pdf), manifest.jsonl,
splits.json (frozen before any generation), qa_summary.json, sheets/*.jpg (contact sheets).
Splits are by institution: every product family, statement and scan variant of an
institution lands in the same split, so test layouts are never seen in training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen2  # noqa: E402
import layout  # noqa: E402
import qa  # noqa: E402
import fonts as FN  # noqa: E402
import render  # noqa: E402

VERSION = "synthetic-statements-v2"

MSGS = {"en": [("Go paperless", "Switch to eStatements in online banking and get up to seven years of statements at no cost."),
               ("Protect yourself from fraud", "We will never ask for your password or one-time code by email or text message."),
               ("Travelling soon?", "Let us know before you go and keep using your card worry-free."),
               ("Rate change notice", "Interest rates on some products changed this month. See the enclosed notice for details."),
               ("Save automatically", "Set up a recurring transfer to savings in three taps in the mobile app.")],
        "fr": [("Passez aux relevés électroniques", "Consultez jusqu'à sept ans de relevés sans frais dans les services bancaires en ligne."),
               ("Protégez-vous contre la fraude", "Nous ne vous demanderons jamais votre mot de passe par courriel ou par texto."),
               ("Vous partez en voyage?", "Avisez-nous avant votre départ et utilisez votre carte en toute tranquillité."),
               ("Avis de modification de taux", "Les taux d'intérêt de certains produits ont changé ce mois-ci.")]}
LEGAL = {"en": ["Please examine this statement promptly. Report any errors or omissions within 30 days of the statement date, after which the entries will be considered correct.",
                "Interest is calculated daily on the outstanding balance and charged monthly. Payments are applied first to amounts bearing the lowest rate unless otherwise required.",
                "Deposits are subject to verification. Cheques deposited may be held in accordance with our funds availability policy.",
                "Foreign currency transactions are converted at a rate set by the network on the posting date plus any applicable conversion charge.",
                "This statement is a fictional specimen produced for software testing. It does not describe a real account or institution."],
         "fr": ["Veuillez examiner ce relevé sans délai. Signalez toute erreur ou omission dans les 30 jours suivant la date du relevé.",
                "Les intérêts sont calculés quotidiennement sur le solde impayé et imputés mensuellement.",
                "Les dépôts sont sujets à vérification. Les chèques déposés peuvent faire l'objet d'une retenue de fonds.",
                "Les opérations en devises sont converties au taux fixé par le réseau à la date d'inscription.",
                "Ce relevé est un spécimen fictif produit pour des essais logiciels. Il ne décrit aucun compte ni établissement réel."]}
TPL_LABELS = {"account": ("Account", "Compte"), "period": ("Statement period", "Période du relevé"),
              "stmt_date": ("Statement date", "Date du relevé"), "no_activity": ("No activity this period", "Aucune opération pendant la période"),
              "total": ("Total", "Total")}


TEMPLATES: dict = {}


def h(*parts) -> int:
    return int.from_bytes(hashlib.sha256(":".join(map(str, parts)).encode()).digest()[:8], "big")


PRODUCT_WEIGHTS = {"chequing": 3, "credit_card": 3, "savings": 1, "line_of_credit": 1, "business_chequing": 1.5,
                   "combined": 1.5}


def plan(n_inst: int, seed: int, prefix: str = "j", ood_frac: float = 0.08) -> dict:
    """Institutions, product families and the frozen split, all from the seed.

    Institution names are drawn without replacement (no shared branding text across
    splits). Splits are stratified by (region, language): within each stratum ~10% of
    institutions go to test and ~10% to val (at least one each when the stratum has >= 5).
    """
    insts, families = [], []
    pools = {lang: gen2.name_pool(lang) for lang in ("en", "fr")}
    for lang in pools:
        random.Random(h(seed, "names", lang)).shuffle(pools[lang])
    used: set[str] = set()
    for i in range(n_inst):
        rng = random.Random(h(seed, "inst", i))
        region = "us" if rng.random() < .3 else "ca"
        language = "en" if region == "us" else rng.choices(["en", "fr", "bi"], [60, 25, 15])[0]
        iid = f"{prefix}{i:04d}"
        pool = pools["fr" if language == "fr" else "en"]
        while pool[-1][0] in used:  # also keep the distinctive first word unique
            pool.pop()
        parts = pool.pop()
        used.add(parts[0])
        info = gen2.institution(random.Random(h(seed, "info", iid)), region, language, parts)
        insts.append({"id": iid, "region": region, "language": language, "split": None,
                      "style_seed": h(seed, "style", iid), "info": info,
                      "ood": random.Random(h(seed, "ood", iid)).random() < ood_frac})
    strata: dict[tuple, list[dict]] = {}
    for inst in insts:
        strata.setdefault((inst["region"], inst["language"]), []).append(inst)
    for key, group in sorted(strata.items()):
        normal = [g for g in group if not g["ood"]]
        for g in group:
            if g["ood"]:
                g["split"] = "ood_test"  # held-out fonts: never seen in train/val/test
        normal.sort(key=lambda x: h(seed, "split", x["id"]))
        n_hold = max(1, round(len(normal) * .1)) if len(normal) >= 5 else 0
        for k, inst in enumerate(normal):
            inst["split"] = "test" if k < n_hold else ("val" if k < 2 * n_hold else "train")
    bal = layout.Balancer()
    for inst in insts:
        inst["style"] = layout.institution_style(inst["style_seed"], bal, ood=inst["ood"])
    for inst in insts:
        iid, region, language = inst["id"], inst["region"], inst["language"]
        rng = random.Random(h(seed, "products", iid))
        products = rng.sample(list(PRODUCT_WEIGHTS), rng.choice([1, 2, 2, 3, 4, 5]))
        for p in products:
            fam_lang = language if language != "bi" or rng.random() < .7 else rng.choice(["en", "fr"])
            currency = "USD" if region == "us" else "CAD"
            if region == "ca" and p in ("chequing", "savings", "credit_card", "business_chequing") and rng.random() < .08:
                currency = "USD"  # US-dollar account at a Canadian institution
            families.append({"id": f"{iid}-{p}", "institution": iid, "product": p, "language": fam_lang,
                             "currency": currency, "split": inst["split"], "family_seed": h(seed, "family", iid, p),
                             "weight": PRODUCT_WEIGHTS[p],
                             "layout": layout.family_layout(h(seed, "family", iid, p), p, fam_lang, inst["style"], bal,
                                                            region)})
    P_cov = {k: dict(v) for k, v in bal.counts.items()}
    return {"version": VERSION, "seed": seed, "institutions": insts, "families": families, "coverage": P_cov}


def provenance() -> dict:
    from importlib.metadata import version
    here = Path(__file__).resolve().parent

    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    code = {p.name: sha(p) for p in sorted(here.glob("*.py"))}
    tpl = {p.name: sha(p) for p in sorted((here / "templates").glob("*.j2"))}
    fonts = {p.name: sha(p) for p in sorted(render.FONT_DIR.iterdir()) if p.is_file()}
    pk = {n: version(n) for n in ("weasyprint", "pdfplumber", "pypdfium2", "pillow", "numpy", "jinja2")}
    rec = {"code_sha256": code, "templates_sha256": tpl, "fonts_sha256": fonts, "packages": pk,
           "python": sys.version.split()[0],
           "fonts_source": "Ubuntu 22.04 packages fonts-liberation2, fonts-open-sans, fonts-urw-base35, fonts-noto-core, "
                           "fonts-texgyre (licences not re-verified); system DejaVu and Ubuntu fonts"}
    rec["provenance_sha256"] = hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()
    return rec


def page_label_css(fam: dict) -> str:
    en, fr = layout.LABELS["page"][fam["page_fmt"]]
    pat = fr if fam["language"] == "fr" else en
    out = []
    for part in pat.replace("{p}", "\x00p\x00").replace("{n}", "\x00n\x00").split("\x00"):
        if part == "p":
            out.append("counter(page)")
        elif part == "n":
            out.append("counter(pages)")
        elif part:
            out.append('"' + part.replace('"', "") + '"')
    return " ".join(out)


def tpl_labels(fam: dict) -> dict:
    L = {k: layout.label(fam, k) for k in ("summary", "activity", "coupon", "new_balance", "minimum", "due",
                                            "amount_paid", "payments_sec", "purchases_sec", "fees_sec", "account", "period",
                                            "accounts")}
    lang = fam["language"]
    for k, (en, fr) in TPL_LABELS.items():
        if k in ("account", "period"):
            continue
        L[k] = fr if lang == "fr" else (en if lang == "en" else f"{en} / {fr}")
    L["stmt_date"] = TPL_LABELS["stmt_date"][1] if lang == "fr" else TPL_LABELS["stmt_date"][0]
    return L


def make_one(sid: str, fam_rec: dict, inst: dict, seed: int, out: Path, scan_frac: float, prov_hash: str) -> dict:
    style, fam = inst["style"], fam_rec["layout"]
    truth = gen2.generate(seed, product=fam_rec["product"], language=fam_rec["language"], region=inst["region"],
                          inst=inst["info"], activity=fam["activity"], fx_fee_separate=fam["fx_fee_separate"],
                          currency=fam_rec["currency"], dialect=fam["dialect"], max_len=fam["max_len"])
    if truth["product"] == "combined":
        view = layout.present_combined(truth, fam, style)
    elif fam["renderer"] == "ledger":
        view = layout.present_ledger(truth, fam, style)
    else:
        view = layout.present(truth, fam, style)
    rng = random.Random(seed)
    lang = view["lang"]
    msg_title, msg_body = rng.choice(MSGS[lang])
    legal = rng.sample(LEGAL[lang][:4], min(fam["legal_paras"], 4)) + [LEGAL[lang][4]]
    digits = "".join(ch for ch in truth["account_number"] if ch.isdigit())
    ocr = f"{digits} {rng.randint(10**5, 10**6 - 1)} {''.join(ch for ch in truth.get('new_balance', truth.get('closing', '0')) if ch.isdigit()):0>10}"
    used = {style["font_body"], style["font_head"], style.get("font_num") or "T Lib", style["font_mono"]}
    ctx = {"t": truth, "v": view, "f": fam, "st": style, "inst": truth["institution"], "L": tpl_labels(fam),
           "msg_title": msg_title, "msg_body": msg_body, "legal": legal, "ocr": ocr, "page_label": page_label_css(fam),
           "font_css": FN.font_css(used), "ledger_paper": rng.random() < .3}
    split_dir = out / fam_rec["split"]
    pdf = split_dir / f"{sid}.pdf"
    written = [pdf, split_dir / f"{sid}-scan.pdf", split_dir / f"{sid}.json"]
    try:
        return _write(sid, fam_rec, inst, seed, out, scan_frac, prov_hash, truth, view, fam, style, ctx, split_dir, pdf)
    except Exception:
        for p in written:  # no orphan files on failure
            p.unlink(missing_ok=True)
        raise


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _write(sid, fam_rec, inst, seed, out, scan_frac, prov_hash, truth, view, fam, style, ctx, split_dir, pdf) -> dict:
    rng = random.Random(h(seed, "write"))
    tpl = "ledger.html.j2" if view.get("ledger_pages") else "family.html.j2"
    html = TEMPLATES[tpl].render(**ctx)
    split_dir.mkdir(parents=True, exist_ok=True)
    render.HTML(string=html, base_url=(render.HERE / "templates").as_uri() + "/", url_fetcher=render.fetcher).write_pdf(pdf)
    check = qa.check(pdf, view)
    if view.get("ledger_pages") and check["pages"] != len(view["ledger_pages"]):
        check["ok"] = False
        check["problems"].append(f"ledger pagination {len(view['ledger_pages'])} != pdf pages {check['pages']}")
    rec = {"id": sid, "split": fam_rec["split"], "institution": inst["id"], "family": fam_rec["id"],
           "product": truth["product"], "language": fam_rec["language"], "region": inst["region"],
           "currency": truth["currency"], "seed": seed, "pdf": f"{fam_rec['split']}/{sid}.pdf",
           "pdf_sha256": _sha(pdf), "pages": check["pages"],
           "rows": len(truth["rows"]) if truth["product"] != "combined" else sum(len(a["rows"]) for a in truth["accounts"]),
           "renderer": "ledger" if view.get("ledger_pages") else "flow",
           "qa_ok": check["ok"], "scan": None, "provenance_sha256": prov_hash}
    if check["ok"] and rng.random() < scan_frac:
        import scan
        sp = split_dir / f"{sid}-scan.pdf"
        params = scan.scan_pdf(pdf, sp, h(seed, "scan"))
        rec["scan"] = {"pdf": f"{fam_rec['split']}/{sid}-scan.pdf", "params": params, "sha256": _sha(sp),
                       "text_layer": False}
    sidecar = {"schema": "statement-sample-1", "dataset": VERSION, "record": rec, "truth": truth,
               "currency_evidence": view["fields"].get("currency_evidence") and "printed" or "implicit",
               "label_note": "Training targets must come from printed.fields/printed.rows; truth also holds "
                             "unprinted values (points, cash_limit, overdraft_limit, rates).",
               "printed": {"fields": view["fields"], "rows": view["rows"], "columns": view.get("columns"),
                           "date_style": fam["date_style"], "long_date": fam["long_date"],
                           "amount_style": fam["amount_style"], "neg_style": fam["neg_style"]},
               "layout": {"institution_style": style, "family": fam},
               "qa": check}
    (split_dir / f"{sid}.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def contact_sheets(out: Path, recs: list[dict], n_sheets: int, seed: int) -> list[str]:
    import pypdfium2 as pdfium
    from PIL import Image
    rng = random.Random(seed)
    pool = [r for r in recs if r["qa_ok"]]
    picks = rng.sample(pool, min(len(pool), n_sheets * 12))
    paths = []
    (out / "sheets").mkdir(exist_ok=True)
    for s in range(n_sheets):
        chunk = picks[s * 12:(s + 1) * 12]
        if not chunk:
            break
        sheet = Image.new("RGB", (4 * 330, 3 * 430), "white")
        for k, r in enumerate(chunk):
            src = out / (r["scan"]["pdf"] if r["scan"] and k % 3 == 0 else r["pdf"])
            doc = pdfium.PdfDocument(str(src))
            img = doc[0].render(scale=0.55).to_pil().convert("RGB")
            doc.close()
            img.thumbnail((320, 420))
            sheet.paste(img, ((k % 4) * 330 + 5, (k // 4) * 430 + 5))
        p = out / "sheets" / f"sheet-{s:02d}.jpg"
        sheet.save(p, quality=80)
        paths.append(str(p))
    return paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--institutions", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261020)
    ap.add_argument("--scan-frac", type=float, default=0.3)
    ap.add_argument("--sheets", type=int, default=6)
    ap.add_argument("--prefix", default="j")
    ap.add_argument("--ood-frac", type=float, default=0.08)
    a = ap.parse_args()
    import logging
    logging.getLogger("weasyprint").setLevel(logging.ERROR)
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    a.out.mkdir(parents=True, exist_ok=True)
    for name in ("family.html.j2", "ledger.html.j2"):
        TEMPLATES[name] = render._env().get_template(name)  # loaded once; provenance hashes these files
    prov = provenance()
    (a.out / "provenance.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    P = plan(a.institutions, a.seed, a.prefix, a.ood_frac)
    P["provenance_sha256"] = prov["provenance_sha256"]
    (a.out / "splits.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    insts = {i["id"]: i for i in P["institutions"]}
    fams = P["families"]
    weights = [f["weight"] for f in fams]
    rng = random.Random(h(a.seed, "assign"))
    recs, fails, rejects = [], Counter(), []
    t0 = time.time()
    with (a.out / "manifest.jsonl").open("w", encoding="utf-8") as man:
        for i in range(a.n):
            fam = rng.choices(fams, weights)[0]
            sid = f"s{i:06d}"
            try:
                rec = make_one(sid, fam, insts[fam["institution"]], h(a.seed, "stmt", i), a.out, a.scan_frac,
                               prov["provenance_sha256"])
            except Exception as e:  # recorded, not hidden
                fails[f"{type(e).__name__}: {str(e)[:80]}"] += 1
                continue
            if not rec["qa_ok"]:  # set aside, never in the manifest
                rej = a.out / "rejected"
                rej.mkdir(exist_ok=True)
                for suffix in (".pdf", ".json"):
                    (a.out / rec["split"] / f"{sid}{suffix}").replace(rej / f"{sid}{suffix}")
                rejects.append(rec)
                continue
            recs.append(rec)
            man.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if (i + 1) % 100 == 0:
                print(f"{i + 1}/{a.n}  {time.time() - t0:.0f}s  rejected={len(rejects)}  exceptions={sum(fails.values())}", flush=True)
    sheets = contact_sheets(a.out, recs, a.sheets, a.seed)
    summary = {"version": VERSION, "requested": a.n, "built": len(recs), "exceptions": dict(fails),
               "qa_rejected": len(rejects), "provenance_sha256": prov["provenance_sha256"],
               "scans": sum(1 for r in recs if r["scan"]), "by_currency": Counter(r["currency"] for r in recs),
               "by_split": Counter(r["split"] for r in recs), "by_product": Counter(r["product"] for r in recs),
               "by_language": Counter(r["language"] for r in recs), "by_region": Counter(r["region"] for r in recs),
               "pages": Counter(r["pages"] for r in recs), "families_used": len({r["family"] for r in recs}),
               "by_renderer": Counter(r["renderer"] for r in recs),
               "by_scan_kind": Counter(r["scan"]["params"]["kind"] for r in recs if r["scan"]),
               "institutions_used": len({r["institution"] for r in recs}), "seconds": round(time.time() - t0),
               "sheets": sheets}
    (a.out / "qa_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
