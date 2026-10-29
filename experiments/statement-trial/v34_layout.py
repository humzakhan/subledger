"""Random layout grammar and presentation for fictional statements.

`institution_style(seed)` fixes branding shared by an institution's products (fonts,
colour, header, logo, page size). `family_layout(seed, product, language, style)` fixes a
product layout family (columns, labels, number/date formats, table style, sections).
`present(truth, layout)` turns truth into exactly the strings that get printed, and keeps a
field -> printed-lexeme map so labels align with the page. Templates only print `view`.
No layout copies a particular real statement; the components are common statement idioms.
"""
from __future__ import annotations

import calendar
import colorsys
import random
from collections import Counter
from datetime import date
from decimal import Decimal

import fonts as FN

FONTS = ["T Open", "T Noto", "T Helv", "T Serif", "T Lib", "T Pal", "DejaVu Sans", "Ubuntu", "T Heros"]
MON_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MONTH_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
            "novembre", "décembre"]


def _hex(h: float, l: float, s: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return f"#{int(r * 255):02X}{int(g * 255):02X}{int(b * 255):02X}"


class Balancer:
    """Coverage-balanced choice: option weight = base / (1 + times already chosen)."""

    def __init__(self) -> None:
        self.counts: dict[str, Counter] = {}

    def pick(self, rng: random.Random, key: str, options: list, weights: list | None = None):
        c = self.counts.setdefault(key, Counter())
        base = weights or [1] * len(options)
        w = [b / (1 + c[repr(o)]) for o, b in zip(options, base)]
        choice = rng.choices(options, w)[0]
        c[repr(choice)] += 1
        return choice


def _chooser(rng: random.Random, bal: "Balancer | None"):
    def C(key, options, weights=None):
        if bal:
            return bal.pick(rng, key, options, weights)
        return rng.choices(options, weights)[0] if weights else rng.choice(options)
    return C


def institution_style(seed: int, bal: "Balancer | None" = None, ood: bool = False) -> dict:
    rng = random.Random(seed)
    C = _chooser(rng, bal)
    hue = rng.choice([rng.uniform(.55, .68), rng.uniform(.55, .68), rng.uniform(0, .03), rng.uniform(.3, .45),
                      rng.uniform(.08, .14), rng.uniform(.75, .85), rng.random()])
    sat = rng.uniform(.45, .95)
    mono = rng.random() < .12
    accent = "#1A1A1A" if mono else _hex(hue, rng.uniform(.22, .42), sat)
    page = C("page", [("letter", 612, 792), ("legal", 612, 1008), ("a4", 595, 842)], [80, 9, 11])
    landscape = rng.random() < .04
    pool = FN.families(ood=ood)
    head = C("font_head", pool)
    body = C("font_body", pool)
    return {
        "seed": seed, "page": page[0] + ("-landscape" if landscape else ""),
        "page_w": page[2] if landscape else page[1], "page_h": page[1] if landscape else page[2],
        "watermark": rng.random() < .12, "ood": ood,
        "margin_x": rng.choice([26, 30, 36, 40, 46, 54]), "margin_top": rng.choice([24, 30, 36, 44]),
        "margin_bottom": rng.choice([36, 44, 54, 64]),
        "font_body": body, "font_head": head,
        "font_num": C("font_num", [None] + FN.families("mono", ood=ood) + ([] if ood else ["T Lib"]),
                      [6] + [1] * (len(FN.families("mono", ood=ood)) + (0 if ood else 1))),
        "font_mono": C("font_mono", FN.families("mono", ood=ood) or ["DejaVu Sans Mono"]),
        "base_size": round(rng.uniform(7.0, 9.6), 1), "head_scale": round(rng.uniform(1.5, 2.6), 2),
        "accent": accent, "tint": "#F2F2F2" if mono else _hex(hue, rng.uniform(.90, .96), sat * .6),
        "accent2": _hex((hue + rng.choice([.08, .5, -.08])) % 1, rng.uniform(.4, .55), sat),
        "header": C("header", ["classic", "band", "centered", "rule", "minimal", "stacked"]),
        "logo": C("logo", ["square", "circle", "shield", "octagon", "diamond", "bars", "wordmark"]),
        "title_case": C("title_case", ["title", "upper", "sentence"]),
        "heading_style": C("heading_style", ["plain", "rule_below", "rule_above", "band", "accent_text", "caps_small"]),
    }


LABELS = {
    "title": {"chequing": [("Account statement", "Relevé de compte"), ("Your chequing account statement", "Relevé de votre compte chèques"),
                           ("Personal banking statement", "Relevé bancaire personnel"), ("Statement of account", "État de compte")],
              "savings": [("Savings account statement", "Relevé de compte d'épargne"), ("Your savings statement", "Votre relevé d'épargne")],
              "credit_card": [("Credit card statement", "Relevé de carte de crédit"), ("Your monthly statement", "Votre relevé mensuel"),
                              ("Statement", "Relevé")],
              "line_of_credit": [("Line of credit statement", "Relevé de marge de crédit"), ("Personal line of credit", "Marge de crédit personnelle")],
              "business_chequing": [("Business account statement", "Relevé de compte d'entreprise"), ("Business banking statement", "Relevé bancaire entreprise"),
                                    ("Commercial account statement", "Relevé de compte commercial")],
              "combined": [("Combined statement", "Relevé consolidé"), ("Your banking statement", "Votre relevé bancaire"),
                           ("Consolidated account statement", "Relevé de comptes consolidé")]},
    "period": [("Statement period", "Période du relevé"), ("For the period", "Pour la période"), ("Statement from", "Relevé du")],
    "account": [("Account number", "Numéro de compte"), ("Account", "Compte"), ("Account no.", "Nº de compte")],
    "opening": [("Opening balance", "Solde d'ouverture"), ("Balance forward", "Solde reporté"), ("Previous balance", "Solde précédent"),
                ("Beginning balance", "Solde au début")],
    "closing": [("Closing balance", "Solde de clôture"), ("Ending balance", "Solde à la fin"), ("Balance on", "Solde au")],
    "credits": [("Deposits", "Dépôts"), ("Total deposits", "Total des dépôts"), ("Deposits & credits", "Dépôts et crédits"), ("Credits", "Crédits")],
    "debits": [("Withdrawals", "Retraits"), ("Total withdrawals", "Total des retraits"), ("Cheques & debits", "Chèques et débits"), ("Debits", "Débits")],
    "balance_col": [("Balance", "Solde"), ("Daily balance", "Solde quotidien"), ("Balance ($)", "Solde ($)")],
    "date_col": [("Date", "Date"), ("Posting date", "Date d'inscription"), ("Posted", "Inscrit le")],
    "trans_col": [("Transaction date", "Date de l'opération"), ("Trans. date", "Date opér."), ("Date", "Date")],
    "post_col": [("Posting date", "Date d'inscription"), ("Post date", "Date inscr."), ("Posted", "Inscrit")],
    "desc_col": [("Description", "Description"), ("Transaction details", "Détails de l'opération"), ("Details", "Détails"),
                 ("Activity", "Opération")],
    "amount_col": [("Amount", "Montant"), ("Amount ($)", "Montant ($)"), ("Transaction amount", "Montant de l'opération")],
    "previous": [("Previous balance", "Solde précédent"), ("Previous statement balance", "Solde du relevé précédent"),
                 ("Balance from last statement", "Solde du dernier relevé")],
    "payments": [("Payments", "Paiements"), ("Payments & credits", "Paiements et crédits"), ("Payments received", "Paiements reçus")],
    "refunds": [("Other credits", "Autres crédits"), ("Credits & refunds", "Crédits et remboursements"), ("Returns", "Retours")],
    "purchases": [("Purchases", "Achats"), ("Purchases & debits", "Achats et débits"), ("New charges", "Nouveaux achats")],
    "cash": [("Cash advances", "Avances de fonds")],
    "fees": [("Fees", "Frais"), ("Fees charged", "Frais imputés")],
    "interest": [("Interest", "Intérêts"), ("Interest charged", "Intérêts imputés")],
    "new_balance": [("New balance", "Nouveau solde"), ("Total balance", "Solde total"), ("Balance due", "Solde dû")],
    "minimum": [("Minimum payment", "Paiement minimum"), ("Minimum payment due", "Paiement minimum dû"), ("Minimum amount due", "Montant minimum dû")],
    "due": [("Payment due date", "Date d'échéance du paiement"), ("Due date", "Date d'échéance"), ("Please pay by", "Veuillez payer d'ici le")],
    "limit": [("Credit limit", "Limite de crédit"), ("Credit line", "Limite autorisée")],
    "available": [("Available credit", "Crédit disponible"), ("Credit available", "Crédit disponible")],
    "advances": [("Advances", "Avances"), ("Withdrawals & advances", "Retraits et avances")],
    "apr": [("Annual interest rate", "Taux d'intérêt annuel"), ("Interest rate", "Taux d'intérêt")],
    "summary": [("Account summary", "Sommaire du compte"), ("Summary of your account", "Résumé de votre compte"),
                ("Your account at a glance", "Votre compte en un coup d'œil")],
    "activity": [("Account activity", "Activité du compte"), ("Transaction details", "Détail des opérations"),
                 ("Details of your account activity", "Détail de l'activité de votre compte"), ("Transactions", "Opérations")],
    "contact": [("Questions? Contact us", "Des questions? Communiquez avec nous"), ("Customer service", "Service à la clientèle")],
    "page": [("Page {p} of {n}", "Page {p} de {n}"), ("{p} of {n}", "{p} de {n}"), ("{p}/{n}", "{p}/{n}")],
    "continued": [("continued", "suite")],
    "payments_sec": [("Payments and other credits", "Paiements et autres crédits")],
    "purchases_sec": [("Purchases and other charges", "Achats et autres débits")],
    "fees_sec": [("Fees and interest", "Frais et intérêts")],
    "total_for": [("Total", "Total")],
    "holder": [("Prepared for", "Préparé pour"), ("Primary cardholder", "Titulaire principal"), ("Account holder", "Titulaire")],
    "points": [("Rewards points", "Points de récompense")],
    "coupon": [("Detach and return this portion with your payment", "Détachez et retournez cette partie avec votre paiement")],
    "amount_paid": [("Amount paid", "Montant payé")],
    "card_total": [("Total for card ending", "Total pour la carte se terminant par")],
    "card_sec": [("Card ending", "Carte se terminant par")],
    "accounts": [("Your accounts", "Vos comptes"), ("Account overview", "Aperçu des comptes")],
    "carried": [("CARRIED FORWARD", "REPORT À NOUVEAU")],
    "brought": [("BROUGHT FORWARD", "SOLDE REPORTÉ")],
}


class BilingualLabel(str):
    """A complete bilingual label whose translations render on separate lines."""


def bilingual_label(value: str) -> str:
    if ' / ' not in value:
        return value
    parts = list(dict.fromkeys(part.strip() for part in value.split(' / ')))
    return BilingualLabel('\n'.join(parts))


def label(fam: dict, key: str) -> str:
    en, fr = LABELS[key][fam["label_pick"].get(key, 0) % len(LABELS[key])]
    lang = fam["language"]
    s = fr if lang == "fr" else (en if lang == "en" else f"{en} / {fr}")
    return bilingual_label(s) if lang == "bi" else s


DEP_COLS = [["date", "desc", "debit", "credit", "balance"], ["date", "desc", "credit", "debit", "balance"],
            ["date", "desc", "signed", "balance"], ["date", "desc", "debit", "credit"], ["date", "desc", "signed"],
            ["date", "desc", "amount_drcr", "drcr", "balance"]]
CARD_COLS = [["trans", "post", "desc", "amount"], ["post", "desc", "amount"], ["trans", "desc", "amount"],
             ["trans", "post", "ref", "desc", "amount"], ["trans", "post", "desc", "debit", "credit"],
             ["trans", "desc", "fxcol", "amount"], ["trans", "post", "desc", "amount_drcr", "drcr"]]
LOC_COLS = [["date", "desc", "debit", "credit", "balance"], ["date", "desc", "signed", "balance"], ["date", "desc", "amount"],
            ["date", "desc", "amount_drcr", "drcr", "balance"]]


def family_layout(seed: int, product: str, language: str, style: dict, bal: "Balancer | None" = None,
                  region: str = "ca") -> dict:
    rng = random.Random(seed)
    C = _chooser(rng, bal)
    deposit = product in ("chequing", "savings", "business_chequing", "combined")
    if deposit:
        cols = C("cols_deposit", DEP_COLS)
    elif product == "credit_card":
        cols = C("cols_card", CARD_COLS)
    else:
        cols = C("cols_loc", LOC_COLS)
    renderer = "flow" if product == "combined" else C("renderer", ["flow", "ledger"], [78, 22])
    import gen2
    dial_key = "us" if region == "us" else ("fr" if language == "fr" else "en")
    fr_like = language == "fr"
    amount_style = rng.choice(["fr", "fr", "fr_ng", "fr_dollar"] if fr_like else
                              (["en", "en", "en", "en_dollar", "en_ng"] if language == "en" else ["en", "fr", "en_dollar"]))
    date_choices = (["d mois", "d MOIS", "dd/mm", "yyyy-mm-dd", "dd mois"] if fr_like else
                    ["d Mon", "Mon d", "MON dd", "mm/dd", "dd/mm", "yyyy-mm-dd", "dd-Mon", "mm/dd/yy", "Mon dd"])
    if language == "bi":
        date_choices = ["yyyy-mm-dd", "dd/mm", "d Mon", "mm/dd"]
    long_choices = ["d mois yyyy"] if fr_like else (["Month d, yyyy", "d Month yyyy", "MON dd, yyyy", "yyyy-mm-dd"]
                                                     if language == "en" else ["yyyy-mm-dd", "d Month yyyy"])
    fam = {
        "seed": seed, "product": product, "language": language, "columns": cols,
        "amount_style": amount_style,
        "neg_style": rng.choice(["minus", "paren", "cr", "trailing"] if not deposit else ["minus", "minus", "paren", "trailing"]),
        "date_style": rng.choice(date_choices), "long_date": rng.choice(long_choices),
        "date_every_row": rng.random() < .65, "balance_every_row": rng.random() < .6,
        "opening_row": rng.random() < .7, "closing_row": rng.random() < .45, "totals_row": rng.random() < .4,
        "sections": (not deposit and product == "credit_card" and rng.random() < .55),
        "summary": rng.choice(["list", "boxed", "grid", "sidebar"] + (["formula"] if product == "credit_card" else [])),
        "info": rng.choice(["kv_right", "kv_box", "inline", "kv_left"]),
        "address_side": rng.choice(["left", "left", "right"]),
        "table_style": rng.choice(["ruled", "zebra", "plain", "boxed", "dotted", "ruled_light"]),
        "thead": rng.choice(["filled", "underline", "caps", "accent_text", "boxed"]),
        "row_pad": round(rng.uniform(1.0, 4.2), 1), "desc_case": rng.choice(["as_is", "as_is", "upper", "title"]),
        "fx_display": rng.choice(["second_line", "inline"]),
        "currency_on_totals": rng.random() < .6, "currency_on_rows": rng.random() < .15,
        "messages": rng.random() < .55, "legal_paras": rng.choice([0, 1, 2, 3]), "ocr_line": rng.random() < .4,
        "coupon": product in ("credit_card", "line_of_credit") and rng.random() < .7,
        "page_fmt": rng.randrange(3), "running_head": rng.random() < .8,
        "label_pick": {k: rng.randrange(8) for k in LABELS},
        "activity": round(rng.uniform(.6, 2.2), 2), "fx_fee_separate": rng.random() < .6,
        "show_transit": rng.random() < .5,
        "currency_display": C("currency_display", ["none", "header", "heads", "symbol"]),
        "date_hint": rng.random() < .7,
        "renderer": renderer,
        "date_group": renderer == "flow" and "date" in cols and C("date_group", [False, True], [80, 20]),
        "amount_align": C("amount_align", ["right", "left"], [88, 12]),
        "summary_pos": C("summary_pos", ["top", "bottom"], [80, 20]),
        "by_card": rng.random() < .75,
        "dialect": C("dialect_" + dial_key, gen2.DIALECTS_FOR[dial_key]),
        "max_len": C("max_len", [None, 24, 30, 38], [55, 15, 15, 15]),
        "ledger_font_size": round(rng.uniform(7.2, 9.2), 1),
    }
    for k in ("amount_style", "neg_style", "date_style", "long_date", "summary", "info", "table_style", "thead",
              "desc_case", "fx_display"):
        if bal:  # re-pick through the balancer so rare values get covered
            opts = {"amount_style": ["fr", "fr_ng", "fr_dollar"] if fr_like else (["en", "en_dollar", "en_ng"] if language == "en" else ["en", "fr", "en_dollar"]),
                    "neg_style": ["minus", "paren", "cr", "trailing"] if not deposit else ["minus", "paren", "trailing"],
                    "date_style": date_choices, "long_date": long_choices,
                    "summary": ["list", "boxed", "grid", "sidebar"] + (["formula"] if product == "credit_card" else []),
                    "info": ["kv_right", "kv_box", "inline", "kv_left"],
                    "table_style": ["ruled", "zebra", "plain", "boxed", "dotted", "ruled_light"],
                    "thead": ["filled", "underline", "caps", "accent_text", "boxed"],
                    "desc_case": ["as_is", "upper", "title"], "fx_display": ["second_line", "inline"]}[k]
            fam[k] = C(k + ("_fr" if fr_like and k in ("amount_style", "date_style", "long_date") else ""), opts)
    return fam


# ---------------------------------------------------------------- formatting
def fmt_amount(value: str, fam: dict, *, negative: bool = False, total: bool = False, deposit_balance: bool = False) -> str:
    d = abs(Decimal(value))
    st = fam["amount_style"]
    if st.startswith("fr"):
        body = f"{d:.2f}".replace(".", ",") if st == "fr_ng" else f"{d:,.2f}".replace(",", " ").replace(".", ",")
    else:
        body = f"{d:.2f}" if st == "en_ng" else f"{d:,.2f}"
    cur = st.endswith("dollar") or (total and fam["currency_on_totals"]) or fam["currency_on_rows"]
    if cur:
        sym = fam.get("_symbol")  # explicit CA$/US$ when the layout shows currency by symbol
        if st.startswith("fr"):
            body = f"{body}\u00a0{sym or '$'}"
        else:
            body = f"{sym or '$'}{body}"
    if not negative:
        return body
    ns = fam["neg_style"]
    if deposit_balance and ns == "cr":
        ns = "minus"
    if ns == "paren":
        return f"({body})"
    if ns == "cr":
        return f"{body} CR"
    if ns == "trailing":
        return f"{body}-"
    return f"-{body}"


def fmt_date(iso: str, style: str, language: str) -> str:
    d = date.fromisoformat(iso)
    fr = language == "fr"
    if style == "d Mon":
        return f"{d.day} {MON_EN[d.month - 1]}"
    if style == "Mon d":
        return f"{MON_EN[d.month - 1]} {d.day}"
    if style == "Mon dd":
        return f"{MON_EN[d.month - 1]} {d.day:02d}"
    if style == "MON dd":
        return f"{MON_EN[d.month - 1].upper()} {d.day:02d}"
    if style == "dd-Mon":
        return f"{d.day:02d}-{MON_EN[d.month - 1]}"
    if style == "mm/dd":
        return f"{d.month:02d}/{d.day:02d}"
    if style == "dd/mm":
        return f"{d.day:02d}/{d.month:02d}"
    if style == "mm/dd/yy":
        return f"{d.month:02d}/{d.day:02d}/{d.year % 100:02d}"
    if style == "yyyy-mm-dd":
        return d.isoformat()
    if style == "d mois":
        return f"{d.day} {MON_FR[d.month - 1]}"
    if style == "dd mois":
        return f"{d.day:02d} {MON_FR[d.month - 1]}"
    if style == "d MOIS":
        return f"{d.day} {MON_FR[d.month - 1].upper().rstrip('.')}"
    if style == "Month d, yyyy":
        return f"{calendar.month_name[d.month]} {d.day}, {d.year}"
    if style == "d Month yyyy":
        return f"{d.day} {calendar.month_name[d.month]} {d.year}"
    if style == "MON dd, yyyy":
        return f"{MON_EN[d.month - 1].upper()} {d.day:02d}, {d.year}"
    if style == "d mois yyyy":
        return f"{d.day}{'er' if d.day == 1 else ''} {MONTH_FR[d.month - 1]} {d.year}"
    raise ValueError(style)


SMALL = {"of", "and", "or", "the", "a", "an", "to", "for", "at", "in", "on", "by", "de", "du", "des", "la", "le",
         "les", "et", "au", "aux", "d'", "à"}


def _case(s: str, how: str, language: str = "en") -> str:
    if how == "upper":
        return s.upper()
    if how == "title" and language == "en":
        words = s.split(" ")
        return " ".join(w if (i and w.lower() in SMALL) or w.isupper() else w[:1].upper() + w[1:]
                        for i, w in enumerate(words))
    return s


def mask_account(num: str, rng: random.Random) -> str:
    digits = num.replace(" ", "").replace("-", "")
    if " " in num and rng.random() < .7:  # card
        return rng.choice([f"XXXX XXXX XXXX {digits[-4:]}", f"**** **** **** {digits[-4:]}", f"{digits[:4]} XXXX XXXX {digits[-4:]}"])
    return num if rng.random() < .6 else f"XXX{num[-5:]}"


# ---------------------------------------------------------------- presentation
def present(t: dict, fam: dict, style: dict) -> dict:
    """Build every printed string. Returns view with `cells` and a `fields` map for labels."""
    rng = random.Random(fam["seed"] * 7919 + int(t["period_start"].replace("-", "")))
    lang = "fr" if fam["language"] == "fr" else "en"
    default_cur = "USD" if t["region"] == "us" else "CAD"
    cdisp = fam["currency_display"] if t["currency"] == default_cur else "header"  # non-default currency: always explicit
    fam = dict(fam, currency_display=cdisp)
    if cdisp == "symbol":
        fam["_symbol"] = ({"CAD": "$\u00a0CA", "USD": "$\u00a0US"} if lang == "fr" else {"CAD": "CA$", "USD": "US$"})[t["currency"]]
        fam["currency_on_totals"] = True
    D = lambda iso: fmt_date(iso, fam["date_style"], lang)  # noqa: E731
    LD = lambda iso: fmt_date(iso, fam["long_date"], lang)  # noqa: E731
    deposit = t["product"] in ("chequing", "savings", "business_chequing")
    fields: dict[str, str] = {}

    def F(key: str, printed: str) -> str:
        fields[key] = printed
        return printed

    acct_print = mask_account(t["account_number"], rng)
    F("account_number", acct_print)
    currency_note = None
    names = {"CAD": ("Canadian dollars (CAD)", "dollars canadiens ($ CA)"), "USD": ("US dollars (USD)", "dollars américains ($ US)"),
             "MXN": ("Mexican pesos (MXN)", "pesos mexicains (MXN)")}
    if cdisp == "header":
        en, fr = names[t["currency"]]
        currency_note = (f"Tous les montants sont en {fr}" if fam["language"] == "fr" else
                         (f"All amounts are in {en}" if fam["language"] == "en" else f"All amounts are in {en} / Montants en {fr}"))
        F("currency_evidence", currency_note)
    elif cdisp == "symbol":
        F("currency_evidence", fam["_symbol"])
    if t.get("transit") and fam["show_transit"]:
        F("transit", t["transit"])
    F("statement_date", LD(t["statement_date"]))
    period = (f"{LD(t['period_start'])} – {LD(t['period_end'])}" if rng.random() < .5 else
              (f"{LD(t['period_start'])} {'au' if lang == 'fr' else 'to'} {LD(t['period_end'])}"))
    fields["period_start"], fields["period_end"] = LD(t["period_start"]), LD(t["period_end"])
    summary: list[tuple[str, str, str]] = []  # (label, printed, field)

    def dated(lab: str, iso: str) -> str:
        return f"{lab} {LD(iso)}" if lab.rstrip().endswith((" on", " au", "Balance on / Solde au")) else lab

    def S(key: str, lab: str, value: str, *, negative=False, total=True):
        p = fmt_amount(value, fam, negative=negative, total=total, deposit_balance=deposit)
        summary.append((lab, p, key))
        fields[key] = p

    if deposit:
        S("opening", f"{label(fam, 'opening')}", t["opening"], negative=Decimal(t["opening"]) < 0)
        S("total_credits", label(fam, "credits"), t["total_credits"])
        S("total_debits", label(fam, "debits"), t["total_debits"])
        S("closing", dated(label(fam, "closing"), t["period_end"]), t["closing"], negative=Decimal(t["closing"]) < 0)
    elif t["product"] == "credit_card":
        S("previous", label(fam, "previous"), t["previous"], negative=Decimal(t["previous"]) < 0)
        S("payments", label(fam, "payments"), t["payments"])
        if Decimal(t["credits"]) or rng.random() < .5:
            S("credits", label(fam, "refunds"), t["credits"])
        S("purchases", label(fam, "purchases"), t["purchases"])
        if Decimal(t["cash_advances"]) or rng.random() < .5:
            S("cash_advances", label(fam, "cash"), t["cash_advances"])
        S("fees", label(fam, "fees"), t["fees"])
        S("interest", label(fam, "interest"), t["interest"])
        S("new_balance", label(fam, "new_balance"), t["new_balance"], negative=Decimal(t["new_balance"]) < 0)
    else:
        S("previous", label(fam, "previous"), t["previous"])
        S("payments", label(fam, "payments"), t["payments"])
        S("advances", label(fam, "advances"), t["advances"])
        S("interest", label(fam, "interest"), t["interest"])
        S("new_balance", label(fam, "new_balance"), t["new_balance"])
    extra: list[tuple[str, str, str]] = []
    if not deposit:
        for key, lab in (("minimum", "minimum"), ("credit_limit", "limit"), ("available", "available")):
            p = fmt_amount(t[key], fam, total=True)
            extra.append((label(fam, lab), p, key))
            fields[key] = p
        fields["due_date"] = LD(t["due_date"])
        extra.insert(1, (label(fam, "due"), fields["due_date"], "due_date"))
        apr = t.get("apr_purchase") or t.get("apr")
        extra.append((label(fam, "apr"), F("apr", (apr.replace(".", ",") if lang == "fr" else apr) + " %"), "apr"))

    # transaction table
    cols = fam["columns"]
    head = {"date": label(fam, "date_col"), "trans": label(fam, "trans_col"), "post": label(fam, "post_col"),
            "desc": label(fam, "desc_col"), "ref": "Réf." if lang == "fr" else "Reference",
            "debit": label(fam, "debits"), "credit": label(fam, "credits"), "signed": label(fam, "amount_col"),
            "amount": label(fam, "amount_col"), "balance": label(fam, "balance_col"),
            "fxcol": "Montant en devise" if lang == "fr" else "Foreign currency"}
    head["amount_drcr"] = label(fam, "amount_col")
    head["drcr"] = "DT/CT" if lang == "fr" else "DR/CR"
    if fam.get("date_group"):
        cols = [c for c in cols if c != "date"]
    if t["product"] == "credit_card" and "debit" in cols:
        head["debit"], head["credit"] = label(fam, "purchases"), label(fam, "payments")
    elif t["product"] == "line_of_credit" and "debit" in cols:
        head["debit"], head["credit"] = label(fam, "advances"), label(fam, "payments")
    if cdisp == "heads":
        code = t["currency"]
        for c in ("debit", "credit", "signed", "amount", "balance", "amount_drcr"):
            head[c] = f"{head[c].replace(' ($)', '')} ({code})"
        F("currency_evidence", f"({code})")
    hint_note = None
    if fam["date_hint"] and fam["date_style"] in ("dd/mm", "mm/dd", "mm/dd/yy") and any(c in fam["columns"] for c in ("date", "trans", "post")):
        hint = {"dd/mm": "JJ/MM" if lang == "fr" else "DD/MM", "mm/dd": "MM/DD", "mm/dd/yy": "MM/DD/YY"}[fam["date_style"]]
        for c in ("date", "trans", "post"):
            head[c] = f"{head[c]} ({hint})"
        F("date_format_hint", f"({hint})")
        if fam.get("date_group"):
            hint_note = f"{'Dates' if lang != 'fr' else 'Dates'} ({hint})"
    printed_rows = []
    rows = t["rows"]
    cards = t.get("cards") or []
    by_card = t["product"] == "credit_card" and len(cards) > 1 and fam.get("by_card")

    def section_of(r: dict):
        if by_card:
            if r.get("card") is None:
                return ("payments", 0, None) if r["direction"] == "credit" else ("fees", 99, None)
            k = r["card"]
            return (f"card{k}", 1 + k, f"{label(fam, 'card_sec')} {cards[k]['last4']} – {cards[k]['holder']}")
        if fam["sections"]:
            if r["kind"] in ("payment", "refund"):
                return ("payments", 0, None)
            return ("fees", 2, None) if r["kind"].startswith(("fee", "interest")) else ("purchases", 1, None)
        return (None, 0, None)

    if by_card or fam["sections"]:
        rows = sorted(rows, key=lambda r: (section_of(r)[1], r["id"]))
    last_date, last_sec = None, None
    date_key = "trans_date" if ("trans" in cols and "post" not in cols) else "post_date"

    def close_section(sec_name):
        if by_card and sec_name and sec_name.startswith("card"):
            k = int(sec_name[4:])
            tot = Decimal(t["card_totals"][k])
            lex = F(f"card_total_{k}", fmt_amount(str(tot), fam, negative=tot < 0, total=True))
            printed_rows.append({"kind": "subtotal", "label": f"{label(fam, 'card_total')} {cards[k]['last4']}", "value": lex,
                                 "printed": {}, "cells": {}, "section": sec_name})

    for i, r in enumerate(rows):
        cells: dict[str, str] = {}
        p: dict[str, str] = {}
        sec, _, sec_title = section_of(r)
        if sec != last_sec:
            close_section(last_sec)
            last_date, last_sec = None, sec
        if fam.get("date_group") and r[date_key] != last_date:
            printed_rows.append({"kind": "dategroup", "label": D(r[date_key]), "printed": {}, "cells": {}, "section": sec})
            p["group_date"] = D(r[date_key])
        show_date = fam["date_every_row"] or r[date_key] != last_date
        last_date = r[date_key]
        desc = _case(r["description"], fam["desc_case"]) if fam["desc_case"] != "title" else r["description"].title()
        desc_lines = [desc]
        if r["fx"]:
            fx = r["fx"]
            amt = Decimal(fx["amount"])
            frfmt = fam["amount_style"].startswith("fr")
            minor = {"JPY": 0, "KWD": 3}.get(fx["currency"], 2)
            oa = f"{amt:,.{minor}f}"
            if frfmt:
                oa = oa.replace(",", "\u00a0").replace(".", ",")
            rate = fx["rate"].rstrip("0")
            rate = rate.replace(".", ",") if frfmt else rate
            fxtext = f"{oa} {fx['currency']} @ {rate}"
            p["fx_amount"], p["fx_currency"] = oa, fx["currency"]
            if "fxcol" in cols:
                cells["fxcol"] = f"{oa} {fx['currency']}"  # rate not printed in this layout
            else:
                p["fx_rate"] = rate
                if fam["fx_display"] == "second_line":
                    desc_lines.append(fxtext)
                else:
                    desc_lines[0] = f"{desc} {fxtext}"
        if t["product"] == "credit_card" and r["kind"] in ("purchase", "refund") and "ref" not in cols and rng.random() < .1:
            desc_lines.append(("Réf. " if lang == "fr" else "Ref. ") + f"{rng.randint(10**11, 10**12 - 1)}")
        for c in cols:
            if c in ("date", "post"):
                cells[c] = D(r["post_date"]) if (show_date or c == "post") else ""
            elif c == "trans":
                cells[c] = D(r["trans_date"]) if show_date or "post" in cols else ""
            elif c == "desc":
                cells[c] = "\n".join(desc_lines)
            elif c == "ref":
                cells[c] = f"{rng.randint(10**7, 10**8 - 1)}"
            elif c == "debit":
                cells[c] = fmt_amount(r["amount"], fam) if r["direction"] == "debit" else ""
            elif c == "credit":
                cells[c] = fmt_amount(r["amount"], fam) if r["direction"] == "credit" else ""
            elif c == "amount_drcr":
                cells[c] = fmt_amount(r["amount"], fam)
            elif c == "drcr":
                if t["product"] == "credit_card":
                    cells[c] = "CR" if r["direction"] == "credit" else ""
                else:
                    owed_up = r["direction"] == "debit"
                    cells[c] = ("DT" if lang == "fr" else "DR") if owed_up else ("CT" if lang == "fr" else "CR")
            elif c in ("signed", "amount"):
                neg = (r["direction"] == "debit") if deposit else (r["direction"] == "credit")
                if t["product"] == "line_of_credit":
                    neg = r["direction"] == "credit"
                cells[c] = fmt_amount(r["amount"], fam, negative=neg)
            elif c == "balance":
                last_of_day = i + 1 == len(rows) or rows[i + 1]["post_date"] != r["post_date"]
                if fam["balance_every_row"] or last_of_day:
                    cells[c] = fmt_amount(r["balance"], fam, negative=Decimal(r["balance"]) < 0, deposit_balance=deposit)
                else:
                    cells[c] = ""
        cells.setdefault("fxcol", "")
        for c in ("date", "trans", "post"):
            if cells.get(c):
                p[f"{c}_date"] = cells[c]
        amount_cell = next((cells[c] for c in ("debit", "credit", "signed", "amount", "amount_drcr") if cells.get(c)), "")
        if cells.get("drcr"):
            amount_cell = f"{amount_cell} {cells['drcr']}"  # adjacent columns read as one lexeme
            p["drcr"] = cells["drcr"]
        p["amount"] = amount_cell
        if cells.get("balance"):
            p["balance"] = cells["balance"]
        p["description"] = desc_lines[0]
        printed_rows.append({"row_id": r["id"], "cells": cells, "printed": p, "section": sec,
                             "section_title": sec_title})
    close_section(last_sec)
    opening_row = closing_row = None
    if deposit or t["product"] == "line_of_credit":
        ok = "opening" if deposit else "previous"
        ck = "closing" if deposit else "new_balance"
        if fam["opening_row"] and "balance" in cols:
            opening_row = (label(fam, "opening"), F("opening_row", fmt_amount(t[ok], fam, negative=Decimal(t[ok]) < 0, deposit_balance=deposit)))
        if fam["closing_row"] and "balance" in cols:
            closing_row = (dated(label(fam, "closing"), t["period_end"]), F("closing_row", fmt_amount(t[ck], fam, negative=Decimal(t[ck]) < 0, deposit_balance=deposit)))
    totals = None
    if fam["totals_row"] and ("debit" in cols) and "credit" in cols:
        if deposit:
            totals = (fields["total_debits"], fields["total_credits"])
    holder_line = " & ".join(t["holders"]) if len(t["holders"]) > 1 else t["holders"][0]
    title = _case(_title(fam, t), style["title_case"], "fr" if fam["language"] != "en" else "en")
    return {
        "title": title, "period": period, "account_print": acct_print, "summary": summary, "extra": extra,
        "head": head, "columns": cols, "rows": printed_rows, "opening_row": opening_row, "closing_row": closing_row,
        "totals": totals, "holder_line": holder_line, "fields": fields,
        "statement_date": LD(t["statement_date"]), "lang": lang, "currency_note": currency_note,
        "product_name": _product_name(t, fam, rng), "align": fam.get("amount_align", "right"),
        "total_col": next((c for c in ("amount", "amount_drcr", "signed", "debit") if c in cols), "desc"),
        "hint_note": hint_note,
        "summary_pos": fam.get("summary_pos", "top"),
    }


def _title(fam: dict, t: dict) -> str:
    opts = LABELS["title"][t["product"]]
    en, fr = opts[fam["label_pick"]["title"] % len(opts)]
    return fr if fam["language"] == "fr" else (en if fam["language"] == "en" else f"{en} / {fr}")


def _product_name(t: dict, fam: dict, rng: random.Random) -> str:
    fr = fam["language"] == "fr"
    if t["product"] == "credit_card":
        tier = random.Random(fam["seed"]).choice(["Classic", "Gold", "Platinum", "Cashback", "Travel Rewards", "Infinite", "Student", "No Fee"])
        net = random.Random(fam["seed"] + 1).choice(["Visa", "Mastercard", "Card"])
        return f"{net} {tier}" if not fr else f"{net} {tier} – carte de crédit"
    if t["product"] == "line_of_credit":
        return "Marge de crédit personnelle" if fr else "Personal Line of Credit"
    if t["product"] == "business_chequing":
        return random.Random(fam["seed"] + 3).choice(["Compte d'entreprise", "Forfait PME"] if fr else
                                                     ["Business Chequing", "Small Business Plan", "Commercial Operating Account"])
    if t["product"] == "combined":
        return "Relevé de comptes" if fr else "All accounts"
    names = {"chequing": (["Everyday Chequing", "Value Plus", "Unlimited Chequing", "Basic Banking", "Student Chequing"],
                          ["Compte chèques courant", "Forfait Valeur", "Compte illimité", "Compte de base"]),
             "savings": (["High Interest Savings", "Tax-Free Savings", "Everyday Savings", "Goal Saver"],
                         ["Épargne à intérêt élevé", "Compte d'épargne libre d'impôt", "Épargne quotidienne"])}
    en_l, fr_l = names[t["product"]]
    return random.Random(fam["seed"] + 2).choice(fr_l if fr else en_l)


# ---------------------------------------------------------------- combined statements
HEADER_ONLY = ("statement_date", "period_start", "period_end", "transit", "currency_evidence", "date_format_hint")


def present_combined(t: dict, fam: dict, style: dict) -> dict:
    top = present(dict(t, product="chequing", account_number=t["accounts"][0]["account_number"], opening="0.00",
                       closing="0.00", total_credits="0.00", total_debits="0.00", rows=[], transit=t["accounts"][0].get("transit")),
                  dict(fam, opening_row=False, closing_row=False, totals_row=False), style)
    lang = top["lang"]
    fields = {k: v for k, v in top["fields"].items() if k in ("account_number",) + HEADER_ONLY}
    overview, subs, rows = [], [], []
    for k, a in enumerate(t["accounts"]):
        sf = dict(fam, seed=fam["seed"] + 101 * (k + 1))
        if a["product"] == "line_of_credit":
            sf["columns"] = [c for c in fam["columns"]] if "balance" in fam["columns"] else ["date", "desc", "debit", "credit", "balance"]
        sv = present(a, sf, style)
        name = _product_name(a, sf, random.Random(k))
        key_bal = "closing" if a["product"] != "line_of_credit" else "new_balance"
        overview.append((f"{name} {sv['account_print']}", sv["fields"][key_bal]))
        for fk, fv in sv["fields"].items():
            if fk not in HEADER_ONLY:
                fields[f"a{k}.{fk}"] = fv
        for r in sv["rows"]:
            r["account"] = k
        rows.extend(sv["rows"])
        subs.append({"name": name, "view": sv})
    top.update({"combined": True, "accounts_overview": overview, "subs": subs, "rows": rows, "fields": fields,
                "columns": {f"a{k}": s["view"]["columns"] for k, s in enumerate(subs)},
                "title": _case(_title(fam, t), style["title_case"], "fr" if fam["language"] != "en" else "en"),
                "product_name": _product_name(t, fam, random.Random(0)), "lang": lang})
    return top


# ---------------------------------------------------------------- ledger (monospace print-out) renderer
def _fit(label_text: str, w: int) -> str:
    """Fit a header into w chars, keeping a trailing '(...)' hint such as (CAD) or (MM/DD)."""
    if len(label_text) <= w:
        return label_text
    if label_text.endswith(")") and "(" in label_text:
        hint = label_text[label_text.rindex("("):]
        if len(hint) < w:
            return (label_text[:w - len(hint) - 1].rstrip() + " " + hint)[:w]
    return label_text[:w]


def present_ledger(t: dict, fam: dict, style: dict) -> dict:
    """Fixed-width lines with explicit pagination and carried/brought-forward balances.

    Every line is kept within the printable width (font size is reduced if needed), so
    nothing is clipped at the page edge; header fields recorded in `fields` are printed.
    """
    import textwrap
    lf = dict(fam, date_every_row=True, sections=False, date_group=False, fx_display="inline", by_card=False,
              balance_every_row=True)
    v = present(t, lf, style)
    cols = [c for c in v["columns"] if c not in ("ref", "fxcol")]
    hint = v["fields"].get("date_format_hint")
    dw = 11 + (len(hint) + 1 if hint else 0)
    widths = {"date": dw, "trans": dw, "post": dw, "drcr": 5}
    num_cols = [c for c in cols if c in ("debit", "credit", "signed", "amount", "amount_drcr", "balance")]
    for c in num_cols:
        widths[c] = 17
    fixed = sum(widths.get(c, 0) for c in cols if c != "desc") + len(cols)
    fs = fam["ledger_font_size"]
    avail = style["page_w"] - 2 * style["margin_x"]
    while fs > 6.0 and int(avail / (fs * 0.602)) - 1 < fixed + 22:
        fs = round(fs - 0.2, 1)
    W = int(avail / (fs * 0.602)) - 1
    widths["desc"] = max(12, W - fixed)
    lh = fs * 1.22
    usable = style["page_h"] - style["margin_top"] - style["margin_bottom"] - 14
    per_page = int(usable / lh)

    def line(cells: dict) -> str:
        out = []
        for c in cols:
            val = cells.get(c, "")
            w = widths[c]
            out.append(val[:w].rjust(w) if c in num_cols else val[:w].ljust(w))
        return " ".join(out).rstrip()[:W]

    def wrap(text: str) -> list[str]:
        return [line for paragraph in text.splitlines() for line in (textwrap.wrap(paragraph, W) or [""])] or [""]

    def head_text(c: str) -> str:
        full = v["head"][c]
        first = full.splitlines()[0].split(" / ")[0]
        if full.endswith(")") and "(" in full and not first.endswith(")"):
            first = f"{first} {full[full.rindex('('):]}"  # keep (CAD) / (DD/MM) hints from bilingual heads
        return _fit(first.upper(), widths[c])

    header = line({c: head_text(c) for c in cols})
    rule = "-" * min(W, len(header) + 4)
    body = []
    for r in v["rows"]:
        cells = dict(r["cells"])
        if fam.get('lossless_ledger'):
            # Pilot truth round trips require the complete descriptor, including
            # FX continuations. The legacy truncated print-out stays available.
            description = cells.get('desc', '')
            if cells.get('fxcol'):
                description += ' ' + cells['fxcol']
            parts = textwrap.wrap(' '.join(description.upper().split()), widths['desc'],
                                  break_long_words=False, break_on_hyphens=False) or ['']
            if any(len(part) > widths['desc'] for part in parts):
                raise ValueError('ledger descriptor token exceeds column')
            cells = {c: cells.get(c, '') for c in cols}
            cells['desc'] = parts[0]
            r['cells'] = dict(cells, desc='\n'.join(parts))
            r['printed']['description'] = ' '.join(parts)
            lines_out = [line(cells)] + [line({'desc': part}) for part in parts[1:]]
            body.append(('\n'.join(lines_out), r))
            continue
        desc0 = cells.get("desc", "").split("\n")[0]
        if cells.get("fxcol"):  # no foreign-currency column in the print-out: keep FX evidence inline
            desc0 = f"{desc0} {cells['fxcol']}"
        cells["desc"] = desc0[:widths["desc"]].upper().rstrip()
        cells = {c: cells.get(c, "") for c in cols}
        r["cells"] = cells  # labels describe exactly what the print-out shows
        r["printed"]["description"] = cells["desc"]
        for fk in ("fx_amount", "fx_currency", "fx_rate"):  # keep labels only for what survived truncation
            if fk in r["printed"] and r["printed"][fk].upper() not in cells["desc"]:
                del r["printed"][fk]
        body.append((line(cells), r))
    if v.get("opening_row") and "balance" in cols:
        body.insert(0, (line({"desc": v["opening_row"][0].upper()[:widths["desc"]], "balance": v["opening_row"][1]}),
                        {"cells": {"balance": v["opening_row"][1]}}))
    if v.get("closing_row") and "balance" in cols:
        body.append((line({"desc": v["closing_row"][0].upper()[:widths["desc"]], "balance": v["closing_row"][1]}),
                     {"cells": {"balance": v["closing_row"][1]}}))
    inst = t["institution"]
    first = wrap(inst["name"].upper()) + wrap(f"P.O. BOX {inst['po_box']}  {inst['city'].upper()} {inst['region_code']}")
    first += [""] + [ln.center(W).rstrip() for ln in wrap(v["title"].upper())] + [""]
    for h in [v["holder_line"]] + t["address"]:
        first += wrap(h.upper())
    fr = v["lang"] == "fr"
    f = v["fields"]
    first += [""] + wrap(f"{'COMPTE' if fr else 'ACCOUNT'}: {v['account_print']}")
    if f.get("transit"):
        first += wrap(f"TRANSIT: {f['transit']}")
    first += wrap(f"{'PÉRIODE' if fr else 'PERIOD'}: {f['period_start']} - {f['period_end']}")
    first += wrap(f"{'DATE DU RELEVÉ' if fr else 'STATEMENT DATE'}: {f['statement_date']}")
    if v.get("currency_note"):
        first += wrap(v["currency_note"])
    first.append("")
    summary_spans = []
    for lab, val, field_key in v["summary"] + v["extra"]:
        labels = [line for paragraph in str(lab).upper().splitlines()
                  for line in (textwrap.wrap(paragraph, W) or [""])]
        label_spans = []
        for label_text in labels[:-1]:
            label_spans.append({'page': 1, 'line': len(first), 'start': 0,
                                'end': len(label_text), 'text': label_text})
            first.append(label_text)
        lab = labels[-1]
        label_line = len(first)
        label_spans.append({'page': 1, 'line': label_line, 'start': 0, 'end': len(lab), 'text': lab})
        first.append(f"{lab} {'.' * max(2, W - len(lab) - len(val) - 2)} {val}"
                     if len(lab) + len(val) + 4 <= W else lab)
        if len(lab) + len(val) + 4 > W:
            first.append(val.rjust(W))
        value_line = len(first)-1
        summary_spans.append({'key': 'a0.'+field_key, 'label': label_spans[-1], 'labels': label_spans,
            'value': {'page': 1, 'line': value_line, 'start': len(first[value_line])-len(val),
                      'end': len(first[value_line]), 'text': val}})
    first += ["", header, rule]
    cont = [f"{inst['name'].upper()}  {v['account_print']}"[:W], header, rule]
    pages, cur, page_no = [], list(first), 1
    has_bal = "balance" in cols
    carry_lab, brought_lab = label(lf, "carried"), label(lf, "brought")
    fields = dict(v["fields"])
    for i, (ln, r) in enumerate(body):
        if len(cur) + ln.count('\n') >= per_page - 2 and i > 0:
            if has_bal:
                prev = body[i - 1][1]["cells"].get("balance", "")
                cur.append(line({"desc": carry_lab, "balance": prev}))
                fields[f"carried_{page_no}"] = prev
            pages.append(cur)
            page_no += 1
            cur = list(cont)
            if has_bal:
                cur.append(line({"desc": brought_lab, "balance": prev}))
                fields[f"brought_{page_no}"] = prev
        cur.extend(ln.split('\n'))
    if not body:
        cur.append("AUCUNE OPÉRATION" if fr else "NO ACTIVITY")
    pages.append(cur)
    v.update({"ledger_pages": pages, "ledger_summary_spans": summary_spans, "fields": fields, "columns": cols, "ledger_font": style["font_mono"], "ledger_size": fs,
              "ledger_lh": round(lh, 2)})
    return v
