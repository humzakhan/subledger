"""Catalog-free descriptor syntax cleanup and seeded TRAIN-only corruption."""
from __future__ import annotations

import random
import re
import unicodedata

VERSION = 'descriptor-syntax-1'
PREFIX = re.compile(r'^(?:(?:POS|PURCHASE|ACHAT|DEBIT|DBT|CARD|CARTE|VISA|MASTERCARD|INTERAC)\b[\s:*/-]*)+', re.I)
STORE = re.compile(r'(?:\s+(?:STORE|MAGASIN|SUCC|TERMINAL|TERM)\s*#?\s*\d+\b|\s*#\s*\d+\b)', re.I)
CARD = re.compile(r'\s+(?:\*{2,}|X{2,})\s*\d{2,6}\b', re.I)
# Syntax-marked location suffix only: deliberately avoids a city catalog or
# indiscriminately deleting the last word of a merchant/nonmerchant descriptor.
LOCATION = re.compile(r'\s*[,|]\s*[^,|\d]{2,40}\s+(?:QC|ON|BC|AB|MB|SK|NB|NS|PE|NL|NT|NU|YT|CA|USA|US)\s*$', re.I)


def normalize(text: str) -> str:
    text = unicodedata.normalize('NFKC', text)
    cleaned = LOCATION.sub('', CARD.sub('', STORE.sub('', PREFIX.sub('', text))))
    cleaned = re.sub(r'\s+\d{3,}\s*$', '', cleaned)
    return ' '.join(cleaned.split()).strip(' -*/:') or text.strip()


def augment(text: str, rng: random.Random) -> str:
    """No added rows or label-conditioned vocabulary; parent split stays TRAIN."""
    if rng.random() < .25 and len(text) > 12:
        text = text[:rng.randint(max(12, len(text)*3//4), len(text))]
    if rng.random() < .35:
        text += ' #' + str(rng.randrange(1, 10000))
    if rng.random() < .35:
        text = rng.choice(['POS ', 'PURCHASE ', 'ACHAT ', 'DEBIT ', 'CARTE ']) + text
    if rng.random() < .15:
        # Paired transaction-language variants only; no category/brand additions.
        for en, fr in [('PAYMENT', 'PAIEMENT'), ('TRANSFER', 'VIREMENT'), ('FEE', 'FRAIS')]:
            a, b = (en, fr) if rng.random() < .5 else (fr, en)
            text = re.sub(r'\b'+a+r'\b', b, text, flags=re.I)
    return rng.choice([str.upper, str.lower, str.title])(text)
