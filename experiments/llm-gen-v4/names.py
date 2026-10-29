"""Read-only public-name pool. Conservative lexical vetting, no name synthesis."""
import re
import sqlite3
import unicodedata

GENERIC = {'store','restaurant','cafe','bar','shop','gas station','pharmacy','hotel','market','bank','pizza','coffee'}

def load_pool(path: str) -> dict:
    pool = {'CA': [], 'US': []}
    with sqlite3.connect('file:'+path+'?mode=ro', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        maximum=db.execute('SELECT max(id) FROM places').fetchone()[0]
        windows=[1]+list(range(max(1,maximum-1000000),maximum,100000))+[maximum-1000]
        rows = (row for start in windows for row in db.execute('SELECT id,name,city,region,country,license,source FROM places WHERE id>=? AND id<? AND control_holdout=0 ORDER BY id LIMIT 1000',(start,start+1000)))
        for pid, name, city, region, country, license_, source in rows:
            if any(chr(34) in part for part in (name,city or '',region or '')):
                continue
            if any(c.isalpha() and 'LATIN' not in unicodedata.name(c,'') for c in name) or '+' in name:
                continue
            if not city or not region or not 3 <= len(name) <= 32 or len(name.split()) > 5:
                continue
            if re.search(r'[/&|;:!\n\r]|\s-\s|https?|\b(best|services|specializing|and more|official)\b', name, re.I):
                continue
            if re.search(r'\b(county|regional|municipality|township|district|division|parish)\b', city, re.I):
                continue
            if name.casefold().strip() in GENERIC or not any(c.isalpha() for c in name):
                continue
            pool[country].append(dict(id=pid,name=name,city=city,region=region,license=license_,source=source))
            if all(len(v) >= 2500 for v in pool.values()):
                break
    if any(len(v) < 100 for v in pool.values()):
        raise ValueError('insufficient vetted public names')
    return pool

def descriptor(rng, pool: list, lang: str, sign: str, index: int, debt: bool, bank: int) -> str:
    incoming = sign == ('-' if debt else '+')
    if incoming and debt:
        if index % 4 == 0: return 'PAIEMENT REÇU' if lang=='FR' else 'PAYMENT RECEIVED'
        return 'REMBOURSEMENT ACHAT' if lang=='FR' else 'PURCHASE REFUND'
    if index == 6 and debt:
        return 'INTÉRÊTS FACTURÉS' if lang == 'FR' else 'INTEREST CHARGED'
    if index % 4 == 0:
        if lang == 'FR':
            return ('PAIEMENT REÇU' if debt else 'VIREMENT INTERAC REÇU') if incoming else 'VIREMENT INTERAC ENVOYÉ'
        return ('PAYMENT RECEIVED' if debt else 'E-TRANSFER RECEIVED') if incoming else 'E-TRANSFER SENT'
    if index % 9 == 0:
        return ('VIREMENT DU COMPTE' if lang == 'FR' else 'TRANSFER FROM ACCOUNT') if incoming else ('VIREMENT VERS COMPTE' if lang == 'FR' else 'TRANSFER TO ACCOUNT')
    if index % 5 == 0 and not incoming:
        return 'PAIEMENT DE FACTURE' if lang == 'FR' else 'BILL PAYMENT'
    if index % 7 == 0:
        return ('INTÉRÊTS CRÉDITEURS' if lang == 'FR' else 'INTEREST CREDIT') if incoming else ('FRAIS MENSUELS' if lang == 'FR' else 'MONTHLY FEE')
    if incoming:
        return ('REMBOURSEMENT ACHAT' if debt else 'DÉPÔT DE PAIE') if lang == 'FR' else ('PURCHASE REFUND' if debt else 'PAYROLL DEPOSIT')
    place = rng.choice(pool)
    prefix = 'ACHAT' if lang == 'FR' else ('PURCHASE' if debt else 'POS')
    return ('{prefix} {name} #{store} {city} {region}', '{prefix} {name} {city} {region}',
            '{name} {city} {region} {prefix}')[bank].format(prefix=prefix, store=rng.randrange(10,999), **place)






