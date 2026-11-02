"""v7 descriptor layer: business templates T01-T52 and `G:` pools, bank dialects chqA/chqB/chqC.

Merchant lines (Overture/lexicon vendors) go through experiments/v6/gen.py render() unchanged; this layer only
swaps the chequing purchase prefix for chqB/chqC and handles template (non-merchant) lines. Template ids and
`G:` markers never appear in output. All text is upper case and accent folded.
"""
from __future__ import annotations

import random
import re

import gen

CAP = {'chqA': 25, 'chqB': 34, 'chqC': 30, 'cardA': 25, 'cardB': 25}

# id -> (EN variants, FR variants). {N} person, {ref} 4-9 digit reference, {n6} cheque number, {P} provider.
T = {
    'T01': (['MERCHANT DEPOSIT'], ['DEPOT MARCHAND']),
    'T02': (['MONERIS DEPOSIT', 'PAYSAFE DEP'], ['DEPOT MONERIS', 'DEPOT PAYSAFE']),
    'T03': (['SQUARE INC'], ['DEPOT SQUARE INC']),
    'T04': (['STRIPE PAYOUT'], ['VIREMENT STRIPE']),
    'T05': (['SHOPIFY PAYMENTS'], ['PAIEMENTS SHOPIFY']),
    'T06': (['PAYPAL TRANSFER'], ['VIREMENT PAYPAL']),
    'T07': (['GLOBAL PMT DEP', 'CHASE PAYMENTECH', 'CLOVER DEPOSIT'], ['DEPOT GLOBAL PMT', 'DEPOT CLOVER']),
    'T08': (['UBER PAYOUT', 'DOORDASH PAYOUT', 'SKIP PAYOUT'], ['VERSEMENT UBER', 'VERSEMENT DOORDASH']),
    'T10': (['E-TRANSFER {N}'], ['VIR INTERAC {N}']),
    'T11': (['E-TFR AUTODEP {N}'], ['DEP AUTO INTERAC {N}']),
    'T12': (['SEND E-TFR {N}'], ['ENVOI VIR INTERAC {N}']),
    'T13': (['CHQ DEPOSIT'], ['DEPOT CHEQUE']),
    'T14': (['MOBILE CHEQUE DEPOSIT'], ['DEPOT CHEQUE MOBILE']),
    'T15': (['ABM DEPOSIT', 'ATM CASH DEPOSIT'], ['DEPOT GUICHET']),
    'T16': (['BRANCH DEPOSIT', 'NIGHT DEPOSIT'], ['DEPOT SUCCURSALE', 'DEPOT DE NUIT']),
    'T17': (['ABM WITHDRAWAL', 'BRANCH WITHDRAWAL'], ['RETRAIT GUICHET', 'RETRAIT SUCCURSALE']),
    'T18': (['WIRE IN {ref}'], ['VIREMENT ENTRANT {ref}']),
    'T19': (['WIRE OUT {ref}'], ['VIREMENT SORTANT {ref}']),
    'T20': (['WIRE FEE'], ['FRAIS VIREMENT']),
    'T21': (['CHQ {n6}'], ['CHEQUE {n6}']),
    'T22': (['PAD CRA PAYROLL'], ['PAD ARC RETENUES']),
    'T23': (['PAD CRA GST/HST'], ['PAD ARC TPS/TVH']),
    'T24': (['PAD CRA INSTALMENT', 'CRA TXD'], ['PAD ARC ACOMPTE']),
    'T25Q': (['REVENU QUEBEC TVQ', 'REVENU QUEBEC'], ['REVENU QUEBEC TVQ', 'REVENU QUEBEC']),
    'T25R': (['REVENU QUEBEC RETENUES'], ['REVENU QUEBEC RETENUES']),
    'T26': (['RECEIVER GENERAL', 'CRA GST/HST REFUND'], ['RECEVEUR GENERAL', 'REMB ARC TPS/TVH']),
    'T27': (['WSIB', 'CNESST', 'WORKSAFEBC', 'WCB ALBERTA', 'WORKERS COMP NS'], ['CNESST', 'CSST']),
    'T31': (['{P} PAYROLL'], ['{P} PAIE']),
    'T32': (['PAYROLL PAYMENT {N}'], ['PAIE {N}']),
    'T33': (['WAGEPOINT SERVICE FEE', 'ADP FEE'], ['FRAIS ADP']),
    'T34': (['BUSINESS PLAN FEE'], ['FRAIS FORFAIT AFFAIRES']),
    'T35': (['EXCESS TRANSACTION FEE'], ['FRAIS OPERATIONS EXCED']),
    'T36': (['RETURNED ITEM', 'NSF CHEQUE'], ['ITEM RETOURNE', 'CHEQUE SANS PROVISION']),
    'T36C': (['CHARGEBACK', 'MERCHANT CHARGEBACK'], ['RETROFACTURATION', 'DEBIT RETROFACTURATION']),
    'T37': (['NSF FEE'], ['FRAIS SANS PROVISION']),
    'T38': (['MONERIS FEES', 'MERCHANT FEES', 'TERMINAL RENTAL'], ['FRAIS MARCHAND', 'LOCATION TERMINAL']),
    'T39': (['LOAN PMT {ref}', 'BUSINESS LOAN PAD'], ['PAIEMENT PRET {ref}']),
    'T40': (['BDC PAD', 'EQUIPMENT FINANCING PAD'], ['PAD BDC']),
    'T41': (['LOC INTEREST'], ['INTERET MARGE']),
    'T42': (['LOC ADVANCE'], ['AVANCE MARGE']),
    'T43': (['LOC PAYMENT'], ['PAIEMENT MARGE']),
    'T44': (['LEASE PAD', 'EQUIPMENT LEASE PAD', 'VEHICLE LEASE PAD'], ['PAD CREDIT-BAIL']),
    'T45-': (['TRANSFER TO {N}'], ['VIREMENT A {N}']),
    'T45+': (['TRANSFER FROM {N}'], ['VIREMENT DE {N}']),
    'T46': (['CHILD CARE SUBSIDY', 'CWELCC FUNDING'], ['SUBVENTION GARDERIE', 'MIN FAMILLE']),
    'T47': (['CANADA CHILD BENEFIT', 'GST CREDIT'], ['ALLOCATION CANADIENNE ENFANTS']),
    'T48': (['CPP RETIREMENT', 'OLD AGE SECURITY', 'RRIF PAYMENT'], ['RRQ RENTE', 'SECURITE VIEILLESSE', 'PAIEMENT FERR']),
    'T49': (['EI BENEFITS'], ['PRESTATIONS AE']),
    'T50': (['STUDENT AID DEPOSIT'], ['AIDE FINANCIERE ETUDES']),
    'T52': (['MORTGAGE PAD'], ['PRELEVEMENT HYPOTHEQUE']),
}
PROVIDERS = ['WAGEPOINT', 'ADP CANADA', 'CERIDIAN', 'PAYWORKS']
WC_BY_PROV = {'ON': 'WSIB', 'QC': 'CNESST', 'BC': 'WORKSAFEBC', 'AB': 'WCB ALBERTA', 'NS': 'WORKERS COMP NS'}

# chqB / chqC dialect forms from schema.md section 6: id -> (B_en, B_fr, C_en, C_fr)
D = {
    'T10': ('INTERAC E-TRANSFER RECEIVED {N}', 'VIREMENT INTERAC RECU {N}', 'E-TRANSFER FROM {N}', 'VIR INTERAC DE {N}'),
    'T11': ('INTERAC E-TRANSFER AUTODEPOSIT {N}', 'DEPOT AUTO VIR INTERAC {N}', 'AUTODEPOSIT {N}', 'DEPOT AUTOMATIQUE {N}'),
    'T12': ('INTERAC E-TRANSFER SENT {N}', 'VIREMENT INTERAC ENVOYE {N}', 'E-TRANSFER TO {N}', 'VIR INTERAC A {N}'),
    'T01': ('MERCHANT DEPOSIT {ref}', 'DEPOT MARCHAND {ref}', 'CARD SETTLEMENT NO REF {ref}', 'REGLEMENT CARTES NO REF {ref}'),
    'T22': ('PRE-AUTH DEBIT CRA PAYROLL', 'PRELEVEMENT ARC RETENUES SALAIRE', 'PAD CRA PAYROLL NO REF {ref}', 'PAD ARC RETENUES NO REF {ref}'),
    'T23': ('PRE-AUTH DEBIT CRA GST/HST', 'PRELEVEMENT ARC TPS/TVH', 'PAD CRA GST/HST NO REF {ref}', 'PAD ARC TPS/TVH NO REF {ref}'),
    'T31': ('PRE-AUTH DEBIT {P} PAYROLL', 'PRELEVEMENT {P} PAIE', '{P} PAYROLL NO REF {ref}', '{P} PAIE NO REF {ref}'),
    'T34': ('BUSINESS PLAN MONTHLY FEE', 'FRAIS MENSUELS FORFAIT AFFAIRES', 'BUSINESS PLAN FEE', 'FRAIS FORFAIT AFFAIRES'),
    'T21': ('CHEQUE NO. {n6}', 'CHEQUE NO {n6}', 'CHQ {n6}', 'CHEQUE {n6}'),
    'T39': ('LOAN PAYMENT {ref}', 'PAIEMENT DE PRET {ref}', 'LOAN PMT NO REF {ref}', 'PAIEMENT PRET NO REF {ref}'),
}
PERSON_IDS = {'T10', 'T11', 'T12', 'T32', 'T45', 'T45-', 'T45+'}
PAD_IDS = {'T22', 'T23', 'T24', 'T25Q', 'T25R', 'T27', 'T31', 'T33', 'T39', 'T40', 'T44', 'T52', 'T38'}
REF_IDS = {'T01', 'T02', 'T03', 'T04', 'T05', 'T06', 'T07', 'T08', 'T15', 'T16', 'T20', 'T26', 'T34', 'T35', 'T37',
           'T41', 'T42', 'T43', 'T46', 'T47', 'T48', 'T49', 'T50', 'T13', 'T14'} | PAD_IDS

# `G:` pools: (cat, kind) -> (EN, FR). Names come from gen.TEMPLATES where they exist.
G = {
    ('Income', 'pay'): (['PAYROLL DEPOSIT', 'DIRECT DEP PAYROLL', 'DIRECT DEPOSIT', 'PAYROLL / PAIE'], ['DEPOT SALAIRE', 'PAYROLL / PAIE', 'DEPOT DIRECT PAIE']),
    ('Income', 'interest'): (['INTEREST PAID'], ['INTERETS VERSES']),
    ('Fees & interest', 'fee'): (['MONTHLY ACCOUNT FEE', 'SERVICE CHARGE'], ['FRAIS MENSUELS', 'FRAIS DE SERVICE']),
    ('Fees & interest', 'card_interest'): (['PURCHASE INTEREST', 'INTEREST CHARGES'], ['INTERETS ACHATS', 'FRAIS INTERET']),
    ('Fees & interest', 'interest'): (['DEBIT INTEREST', 'OVERDRAFT INTEREST'], ['INTERETS DEBITEURS']),
    ('Cash & ATM', 'out'): (['ATM CASH WITHDRAWAL', 'ABM WITHDRAWAL', 'NETWORK ATM WITHDRAWAL'], ['RETRAIT GUICHET', 'RETRAIT GAB']),
    ('Cash & ATM', 'in'): (['ATM CASH DEPOSIT', 'ABM DEPOSIT'], ['DEPOT GUICHET']),
    ('Government & taxes', 'out'): (['CRA TXD', 'CANADA TXD', 'MUNICIPAL TAX PAYMENT', 'PROPERTY TAX', 'CITY TAX PAD'], ['PAIEMENT TAXES MUNICIPALES', 'CRA TXD']),
    ('Government & taxes', 'in'): (['RECEIVER GENERAL', 'CRA REFUND'], ['RECEVEUR GENERAL', 'REMB ARC']),
    ('Internal transfer', 'out'): (['TRANSFER TO SAVINGS', 'ONLINE TRANSFER TO SAVINGS', 'TFR-TO', 'INTERNET TRANSFER', 'ONLINE BANKING TRANSFER'], ['VIREMENT VERS EPARGNE', 'VIREMENT ENTRE COMPTES']),
    ('Internal transfer', 'in'): (['TRANSFER FROM CHEQUING', 'TFR-FR', 'TRANSFER FROM OWN SAVINGS', 'INTERNET TRANSFER'], ['VIREMENT DE COMPTE CHEQUES', 'VIREMENT ENTRE COMPTES']),
    ('Credit card payment', 'op'): (['CREDIT CARD PAYMENT', 'BILL PAYMENT CREDIT CARD', 'CARD BALANCE PAYMENT', 'PREAUTHORIZED PAYMENT'], ['PAIEMENT CARTE CREDIT', 'PAIEMENT CARTE DE CREDIT']),
    ('Credit card payment', 'cc'): (['PAYMENT - THANK YOU', 'PAYMENT RECEIVED - THANK YOU', 'PAYMENT FROM CHEQUING', 'ONLINE PAYMENT'], ['PAIEMENT - MERCI', 'PAIEMENT RECU MERCI']),
}


def g_kind(cat: str, ev: str, sign: int, acct_type: str, leg: str = '') -> str:
    if cat == 'Income':
        return 'interest' if ev == 'interest' else 'pay'
    if cat == 'Fees & interest':
        return 'card_interest' if acct_type in ('credit_card', 'loc') else 'interest' if ev == 'interest' else 'fee'
    if cat == 'Cash & ATM':
        return 'in' if sign > 0 else 'out'
    if cat == 'Government & taxes':
        return 'in' if sign > 0 else 'out'
    if cat == 'Internal transfer':
        return 'in' if sign > 0 else 'out'
    if cat == 'Credit card payment':
        return 'cc' if acct_type == 'credit_card' else 'op'
    return 'out'


def fit_text(text: str, cap: int, vals: dict, rng: random.Random) -> str:
    """Fill placeholders; {N} is truncated mid-name so the head fits the profile cap."""
    ref = str(rng.randint(10 ** rng.randint(3, 8), 10 ** 9 - 1))
    text = text.replace('{ref}', vals.get('ref') or ref).replace('{n6}', vals.get('n6', '000000'))
    text = text.replace('{P}', vals.get('P', 'ADP CANADA'))
    if '{N}' in text:
        room = max(4, cap - len(text.replace('{N}', '')))
        text = text.replace('{N}', vals.get('N', 'JEAN TREMBLAY')[:room].rstrip())
    return text


def render_template(tid: str, var: int, lang: str, profile: str, vals: dict, rng: random.Random) -> str:
    """Return the descriptor of template `tid` (variant index `var`) for a chequing-family profile."""
    en, fr = T[tid]
    cap = CAP[profile if profile in CAP else 'chqA']
    is_fr = lang == 'fr'
    if profile in ('chqB', 'chqC') and tid in D:
        b_en, b_fr, c_en, c_fr = D[tid]
        base = (b_fr if is_fr else b_en) if profile == 'chqB' else (c_fr if is_fr else c_en)
    else:
        variants = fr if is_fr else en
        base = variants[var % len(variants)]
        if tid == 'T27' and vals.get('prov') in WC_BY_PROV and not is_fr:
            base = WC_BY_PROV[vals['prov']]
    out = fit_text(base, cap, vals, rng)
    if tid not in PERSON_IDS and '{' not in base:
        if profile == 'chqB' and tid in REF_IDS and not re.search(r'\d{4}', out) and tid not in D:
            out += ' ' + str(rng.randint(10 ** 5, 10 ** 9 - 1))
        elif profile == 'chqC' and tid in PAD_IDS and tid not in D and not re.search(r'\d{4}', out):
            out += ' NO REF ' + str(rng.randint(10 ** 5, 10 ** 6 - 1))
        elif profile == 'chqA' and tid in REF_IDS and rng.random() < .3:
            out += ' - ' + str(rng.randint(10 ** 4, 10 ** 9 - 1)) if rng.random() < .5 else ' ' + str(rng.randint(10 ** 5, 10 ** 9 - 1))
    return out


def render_g(cat: str, kind: str, var: int, lang: str, account: str, profile: str, province: str, t: dict, rng: random.Random) -> str:
    """`G:` pool line through gen.render() (source='template'), then B/C chequing dialect suffixes."""
    en, fr = G[(cat, kind)]
    names = fr if lang == 'fr' else en
    name = names[var % len(names)]
    p = dict(name=name, city='', province=province, category=cat, source='template')
    prof = profile if profile in ('cardA', 'cardB') else 'chqA'
    out, _ = gen.render(p, account, prof, t, rng)
    if profile == 'chqB' and cat in ('Government & taxes', 'Fees & interest') and not re.search(r'\d{4}', out):
        out += ' ' + str(rng.randint(10 ** 5, 10 ** 9 - 1))
    elif profile == 'chqC' and 'PAD' in out and 'NO REF' not in out:
        out += ' NO REF ' + str(rng.randint(10 ** 5, 10 ** 6 - 1))
    return out


PREFIX = re.compile(r'^(POS PURCHASE|DEBIT PURCHASE|ACHAT DEBIT)')


def dialect_merchant(desc: str, profile: str, lang: str, bill: bool, rng: random.Random) -> str:
    """Swap the gen.py chqA purchase prefix for chqB/chqC (or a T51 bill prefix on pre-authorised debits)."""
    m = PREFIX.match(desc)
    if not m:
        return desc
    rest = desc[m.end():].strip()
    if bill and rng.random() < .55:
        pre = (['PRELEVEMENT', 'PAIEMENT FACTURE'] if lang == 'fr' else ['PREAUTH DEBIT', 'BILL PMT'])[rng.random() < .4]
        return f'{pre} {rest}'
    if profile == 'chqB':
        pre = 'ACHAT INTERAC' if lang == 'fr' else ('INTERAC PURCHASE' if rng.random() < .6 else 'DEBIT MEMO PURCHASE')
        return f'{pre} {rest}'
    if profile == 'chqC':
        pre = 'ACHAT' if lang == 'fr' else 'PURCHASE'
        return f'{pre} {rest}'
    if lang == 'fr' and rng.random() < .85:
        return f'ACHAT DEBIT {rest}'
    return desc
