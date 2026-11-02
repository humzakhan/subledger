"""v7 ledger simulator: causal books for fictional Canadian entities (plan 2026-11-02-v7-ledger-dataset, D2-D11, D16).

build_ledger(index, seed) -> (meta, rows, copy): one ledger (plus an optional dropout copy). Amounts are Decimal
built from strings; sign convention: negative = money out of the holder on chequing/savings, negative = charge on
cards and credit lines. Everything is deterministic given (seed, ledger_id): no `hash()`, no set iteration.
"""
from __future__ import annotations

import bisect
import calendar
import hashlib
import math
import random
import re
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

import yaml

import pools
import tpl
import gen

VERSION = 'v7-sim-1'

CAT_LAWS = {  # schema.md 4.1: guide category -> permitted laws
    'Income': 'L01 L02 L03 L04 L05 L06 L07 L09 L11 L12 L13', 'Internal transfer': 'L01 L05 L09 L11 L14', 'Credit card payment': 'L01 L04 L05 L11 L14',
    'Groceries': 'L05 L06 L09 L12', 'Dining & coffee': 'L06 L09', 'Transportation': 'L01 L02 L09', 'Fuel': 'L06 L09',
    'Shopping & retail': 'L06 L08 L09 L12', 'Housing': 'L01 L02 L03 L04 L05 L11', 'Utilities & telecom': 'L01 L02 L03 L10 L11',
    'Subscriptions & software': 'L01 L02 L08 L10', 'Entertainment': 'L01 L08 L09', 'Travel': 'L08 L09', 'Health & pharmacy': 'L01 L08 L09',
    'Personal care': 'L05 L08 L09', 'Education': 'L01 L07 L08 L09', 'Insurance': 'L01 L02 L03 L07 L08 L11',
    'Fees & interest': 'L01 L02 L03 L09 L10 L13 L14', 'Government & taxes': 'L01 L02 L03 L04 L07 L08 L09 L11 L14', 'Gifts & donations': 'L01 L08 L09',
    'Professional services': 'L01 L05 L07 L08 L09 L10 L11 L12', 'Cash & ATM': 'L06 L09 L13', 'Other': 'L01 L09'}
CAT_LAWS = {k: tuple(v.split()) for k, v in CAT_LAWS.items()}
REMIX_P = 0.7          # D7 re-mix (2026-11-02): share of eligible individual-profile slots re-mixed
REMIX_AMT_SD = 0.6     # lognormal scale on re-mixed amount medians
INTERNAL_PAIRS = ('transfer', 'card_payment', 'loc_draw', 'loc_repay')   # schema.md biz_class 23: internal_transfer
BURST_SIGMA = 1.5   # fidelity fix 1 (2026-11-02): month-level burstiness of variable/visit streams
HERE = Path(__file__).resolve().parent
ARCH_IDS = [f'B{i:02d}' for i in range(1, 16)] + ['I1', 'I2', 'I3', 'I4']
TEST_ARCH = ('B11', 'B12', 'B13')
SEASON = {
    'flat': [1] * 12,
    'summer': [.75, .75, .85, .95, 1.1, 1.25, 1.35, 1.3, 1.05, .95, .85, .85],
    'winter': [1.3, 1.25, 1.1, .95, .85, .75, .7, .75, .9, 1.0, 1.15, 1.3],
    'q4_retail': [.8, .75, .85, .9, .95, .95, .9, .95, .95, 1.05, 1.3, 1.65],
    'school': [1.1, 1.1, 1.1, 1.05, 1.05, .9, .55, .6, 1.1, 1.15, 1.15, 1.0],
    'construction': [.45, .5, .7, 1.0, 1.25, 1.3, 1.3, 1.3, 1.25, 1.1, .75, .5],
    'tax_season': [1.3, 1.3, 1.6, 1.4, .9, .8, .75, .75, .8, .85, .9, .8],
    'resto': [.85, .85, .95, 1.0, 1.05, 1.15, 1.2, 1.2, 1.05, 1.0, .95, .95],
    'holiday_dip': [1.05, 1.0, 1.05, 1.05, 1.05, 1.0, .95, .9, 1.05, 1.05, 1.0, .8],
}
WD = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
DAYW = [.9, .9, .95, 1.0, 1.25, 1.35, .85]       # weekday weights for random postings
SALESW = [.85, .9, .95, 1.0, 1.25, 1.5, .8]       # weekday weights for retail-like sales
TAX = {'ON': (.13, 0), 'NS': (.14, 0), 'NB': (.15, 0), 'NL': (.15, 0), 'PE': (.15, 0), 'QC': (.05, .09975)}
WC_NAME = tpl.WC_BY_PROV
DEFAULT_ROWS = {'chequing': 60, 'credit_card': 80, 'savings': 3, 'loc': 3}
DENS_KEY = {'chequing': 'op', 'credit_card': 'cc', 'savings': 'sv', 'loc': 'loc'}
INFLOW = ('sale_in', 'payout', 'gov_in', 'benefit', 'refund_in')
FAMILY_FX = re.compile(r'USD(\{usd\}) @ (1\.\d+)')


def sha(*parts) -> str:
    return hashlib.sha256(':'.join(map(str, parts)).encode('utf-8')).hexdigest()


def money(x: float) -> Decimal:
    return Decimal(format(x, '.2f'))


def mdays(y: int, m: int) -> int:
    return calendar.monthrange(y, m)[1]


def mkdate(y: int, m: int, day: int) -> date:
    return date(y, m, max(1, min(day, mdays(y, m))))


def addm(y: int, m: int, k: int) -> tuple[int, int]:
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def pday(v) -> int:
    return 99 if str(v) == 'eom' else int(float(v))


def easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def nth_weekday(y: int, m: int, wd: int, n: int) -> date:
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))
    return d


class Cal:
    """Canadian (and Quebec) bank holidays with weekend spill-over; business-day shifts."""

    def __init__(self, prov: str):
        h = set()
        for y in range(2021, 2030):
            fixed = [date(y, 1, 1), date(y, 7, 1), date(y, 12, 25), date(y, 12, 26), date(y, 9, 30)]
            for d in fixed:
                h.add(d)
                if d.weekday() == 5:
                    h.add(d + timedelta(days=2))
                elif d.weekday() == 6:
                    h.add(d + timedelta(days=1))
            h.add(easter(y) - timedelta(days=2))
            h.add(date(y, 5, 24) - timedelta(days=(date(y, 5, 24).weekday() - 0) % 7 or 7))   # Monday before May 25
            h.add(nth_weekday(y, 9, 0, 1))
            h.add(nth_weekday(y, 10, 0, 2))
            if prov != 'QC':
                h.add(nth_weekday(y, 8, 0, 1))
                if prov in ('ON', 'AB', 'BC', 'NB', 'SK', 'NS'):
                    h.add(nth_weekday(y, 2, 0, 3))
            else:
                h.add(date(y, 6, 24))
        self.h = h

    def bd(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.h

    def nbd(self, d: date) -> date:
        while not self.bd(d):
            d += timedelta(days=1)
        return d

    def pbd(self, d: date) -> date:
        while not self.bd(d):
            d -= timedelta(days=1)
        return d

    def add_bd(self, d: date, n: int) -> date:
        step = 1 if n >= 0 else -1
        for _ in range(abs(n)):
            d += timedelta(days=step)
            while not self.bd(d):
                d += timedelta(days=step)
        return d


# ------------------------------------------------------------------------------------------------ specs
_ARCH: dict | None = None


def archetypes() -> dict:
    global _ARCH
    if _ARCH is None:
        _ARCH = {}
        for aid in ARCH_IDS:
            _ARCH[aid] = pools.load_yaml(HERE / 'archetypes' / f'{aid}.yaml')
    return _ARCH


def archetype_for(index: int) -> str:
    """80% business, 20% individual; round-robin so every archetype appears in small builds."""
    if index % 5 == 4:
        return ARCH_IDS[15 + (index // 5) % 4]
    return ARCH_IDS[(index - index // 5) % 15]


def ledger_split(aid: str, seed: int, lid: str) -> str:
    if aid in TEST_ARCH:
        return 'test_archetype'
    u = int(sha(seed, lid, 'split')[:8], 16) / 16 ** 8
    u2 = int(sha(seed, lid, 'val')[:8], 16) / 16 ** 8
    if aid.startswith('I'):
        return 'test_vendor' if u < .10 else 'val' if u < .20 else 'train'
    if u < .12:
        return 'test_vendor'
    return 'val' if u2 < .05 else 'train'


# ------------------------------------------------------------------------------------------------ vendor sampling
_ALLOWED: dict = {}


def allowed(prov: str, key: str, side: str, city: str | None) -> tuple[list, list] | None:
    k = (prov, key, side, city)
    if k in _ALLOWED:
        return _ALLOWED[k]
    base = (prov, key, side, None)
    if base not in _ALLOWED:
        ents = [e for e in pools.province_pool(prov)['by_key'].get(key, []) if e[5] == side]
        _ALLOWED[base] = (ents, list(accumulate(e[6] for e in ents))) if ents else None
    if city is None:
        return _ALLOWED[base]
    b = _ALLOWED[base]
    sub = [e for e in b[0] if e[2] == city] if b else []
    _ALLOWED[k] = (sub, list(accumulate(e[6] for e in sub))) if sub else None
    return _ALLOWED[k]


_CAT_KEYS: dict = {}
NONMERCHANT = ('Cash & ATM', 'Fees & interest', 'Government & taxes', 'Internal transfer', 'Credit card payment', 'Income', 'Insurance')
REALTY_KEYS = frozenset(('property_management', 'commercial_real_estate', 'apartment', 'real_estate_service', 'condominium', 'university_housing'))


def keys_for_category(cat: str) -> list[str]:
    if cat in NONMERCHANT:
        return []
    if not _CAT_KEYS:
        core, per = pools.overture_keys()
        mp = pools.category_map()
        for k in sorted(core | per):
            _CAT_KEYS.setdefault(mp.get(k, 'EXCLUDE'), []).append(k)
    return _CAT_KEYS.get(cat, [])


class Row:
    __slots__ = ('acct', 'date', 'amt', 'st', 'slot', 'payee', 'ev', 'biz', 'personal', 'pair_type', 'grp', 'reversal_of',
                 'refund_of', 'decoy_of', 'cat', 'n6', 'tid', 'kind', 'stream', 'desc', 'rid', 'seq', 'extra', 'vk', 'purpose')

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))


class Stream:
    def __init__(self, slot, payee, idx, share, acct):
        self.slot, self.payee, self.i, self.share, self.acct = slot, payee, idx, share, acct
        self.law, self.lp, self.amt = slot['law'], slot.get('lp', {}) or {}, slot['amt']
        self.sid = slot['id'] if idx == 0 else f"{slot['id']}.{idx}"
        self.start = self.stop = None
        self.a0 = 0.0
        self.sd_in = 0.0
        self.day_off = 0
        self.steps: list = []
        self.ratem = 0.0
        self.elastic = False
        self.scale = 1.0
        self.month_pick = None
        self.wd = None
        self.payee2 = None
        self.fee = 0.0
        self.pocc = 1.0


class Ledger:
    def __init__(self, index: int, seed: int, targets: dict | None = None):
        self.index, self.seed = index, seed
        self.lid = f'L{index:06d}'
        self.aid = archetype_for(index)
        self.spec = archetypes()[self.aid]
        self.kind = self.spec['kind']
        self.split = ledger_split(self.aid, seed, self.lid)
        s = int(sha(seed, self.lid)[:12], 16)
        self.r = random.Random(s)
        self.rr = random.Random(s ^ 0x5EED5EED)      # render stream (descriptors only)
        self.targets = targets or {}
        self.side = 'test' if self.split == 'test_vendor' else 'train'
        self.rows: list[Row] = []
        self.groups: list[dict] = []
        self.streams: list[Stream] = []
        self.skipped: list[str] = []
        self.used: set = set()
        self.persons: dict[str, list] = {}
        self.pay_gross: dict[date, float] = defaultdict(float)
        self.statements: list[dict] = []
        self.guide_mismatch = 0
        self.shocks: list[str] = []
        self.decoys = 0
        self.payouts: list[Row] = []
        self.daily_fee = False
        self._obl: dict = {}
        self.fee_sep = False
        self.t = gen.merge(gen.defaults(), {'tail': {'template_ref_share': .3, 'fx_tail_share': 0}})

    # ------------------------------------------------------------------ draws
    def wchoice(self, d: dict):
        keys = list(d)
        return self.r.choices(keys, weights=[float(d[k]) for k in keys], k=1)[0]

    def draw_context(self):
        r, sp = self.r, self.spec
        self.n_months = r.randint(*sp['months'])
        s0 = r.randint(0, min(23, 45 - self.n_months))
        self.y0, self.m0 = addm(2023, 1, s0)
        self.start = date(self.y0, self.m0, 1)
        ye, me = addm(self.y0, self.m0, self.n_months - 1)
        self.end = mkdate(ye, me, 31)
        self.sim_start = date(*addm(self.y0, self.m0, -3), 1)
        self.mlist = []
        y, m = self.sim_start.year, self.sim_start.month
        while date(y, m, 1) <= self.end:
            self.mlist.append((y, m))
            y, m = addm(y, m, 1)
        self.wmonths = set(self.mlist[3:])
        self.prov = self.wchoice(sp['provinces'])
        self.cal = Cal(self.prov)
        pool = pools.province_pool(self.prov)
        cities = pool['cities'] or [('', 1)]
        self.city = r.choices([c for c, _ in cities], weights=[n ** .7 for _, n in cities], k=1)[0]
        self.entity = self.wchoice(sp['entity'])
        self.corp = self.entity == 'corp'
        # accounts: drawn by p; cards/savings that were not drawn may exist un-imported (hidden)
        self.accts: dict[str, dict] = {}
        bank_prof = r.choices(['chqA', 'chqB', 'chqC'], weights=[.5, .25, .25])[0]
        fr_p = .85 if self.prov == 'QC' else .30 if self.prov == 'NB' else .03
        bank_lang = 'fr' if r.random() < fr_p else 'en'
        for a in sp['accounts']:
            p = float(a['p'])
            drawn = r.random() < p
            hidden = (not drawn) and a['type'] in ('credit_card', 'savings') and r.random() < .3
            if not (drawn or hidden):
                continue
            card = a['type'] == 'credit_card'
            lang = ('fr' if r.random() < fr_p else 'en') if card else bank_lang
            self.accts[a['id']] = dict(id=a['id'], type=a['type'], role=a['role'], imported=drawn,
                                       profile=r.choice(['cardA', 'cardB']) if card else bank_prof, lang=lang,
                                       account_id=f'{self.lid}-{a["id"]}')
        if 'op' not in self.accts:
            raise RuntimeError('operating account missing')
        self.accts['op']['imported'] = True
        self.loc = 'loc' in self.accts
        # modes
        self.payroll_mode = self.wchoice(sp['payroll']['modes']) if 'payroll' in sp else 'none'
        self.owner_mode = self.wchoice(sp['owner_pay']['modes']) if 'owner_pay' in sp else 'none'
        tx = sp.get('tax', {})
        self.gst_freq = self.wchoice(tx['gst_freq']) if tx else 'none'
        im = self.wchoice(tx['instalment']) if tx else 'none'
        self.inst_mode = 'quarterly' if im == 'corp_monthly' and not self.corp else im
        self.itc = r.uniform(*[float(x) for x in tx['itc_pct']]) if tx else 0.0
        self.wh = r.uniform(.17, .27)
        self.er = r.uniform(.08, .11)
        self.wc_rate = r.uniform(.012, .045)
        self.margin = r.uniform(.05, .16)
        self.card_mode = self.wchoice({k: sp['card_payoff'][k] for k in ('full', 'partial', 'revolve')})
        po = sp['card_payoff'].get('pays_per_cycle', [1, 1])
        self.pays_per_cycle = r.randint(int(po[0]), int(po[1]))
        self.card_apr = r.uniform(.1999, .2499)
        self.loc_rate = r.uniform(.0795, .1195)
        self.pshare = r.uniform(*[float(x) for x in sp['personal_share']])
        rate = TAX.get(self.prov, (.05, 0))
        self.gst_rate, self.qst_rate = rate
        self.language_names = self.accts['op']['lang']

    # ------------------------------------------------------------------ vendors / payees
    def city_for_pick(self):
        return self.city

    def person_names(self, pool: str, n: int) -> list[str]:
        have = self.persons.setdefault(pool, [])
        if pool == 'owner':
            if not have:
                have.extend(pools.person_pool(self.r, 1, self.prov, 'en'))
            return have[:1]
        while len(have) < n:
            more = pools.person_pool(self.r, max(12, n * 2), self.prov, self.language_names)
            for m in more:
                if m not in have and all(m not in v for v in self.persons.values()):
                    have.append(m)
        return have

    def pick_place(self, keys: list[str]) -> tuple | None:
        r = self.r
        order = list(keys)
        r.shuffle(order)
        for prov in [self.prov] + [p for p in ('ON', 'QC') if p != self.prov]:
            for key in order:
                try:
                    pool = pools.province_pool(prov)
                except FileNotFoundError:
                    continue
                near = allowed(prov, key, self.side, self.city) if prov == self.prov and r.random() < .75 else None
                a = near or allowed(prov, key, self.side, None)
                if not a:
                    continue
                ents, cum = a
                for _ in range(6):
                    e = ents[bisect.bisect_left(cum, r.random() * cum[-1])]
                    if e[0] not in self.used and e[4] not in self.used:
                        self.used.add(e[0])
                        self.used.add(e[4])
                        return pools.place_dict(e, prov)
        return None

    def pick_lex(self, cat: str, hint: list[str] | None, strict: bool = False, personal: bool = False) -> dict | None:
        deny = self.kind == 'business' and not personal
        ents = [e for e in pools.lexicon().get(cat, []) if e['side'] == self.side and e['group'] not in self.used and
                (e['provs'] is None or self.prov in e['provs']) and (strict or e['country'] != 'US') and not (deny and pools.DENY_BUSINESS.search(gen.folded(e['name'])))]
        if hint:
            hs = [gen.folded(h) for h in hint]
            hit = [e for e in ents if any(h in gen.folded(e['name']) for h in hs)]
            if hit:
                ents = hit
            elif strict:
                return None            # foreign-vendor slots (FX tails) never fall back to a domestic brand
        if not ents:
            return None
        e = self.r.choice(ents)
        self.used.add(e['group'])
        return dict(e)

    def landlord_name(self, slot: dict) -> str:
        r = self.r
        sur = gen.folded(r.choice(pools.LAST_FR if self.prov == 'QC' and r.random() < .7 else pools.LAST_EN + pools.LAST_OTHER)).upper()
        sur2 = gen.folded(r.choice(pools.LAST_EN + pools.LAST_FR)).upper()
        mgmt = slot['id'] == 'pm_fee' or slot['biz'] == 'operating_expense'
        if self.prov == 'QC' and r.random() < .6:
            forms = ['GESTION %s INC', 'IMMEUBLES %s', '%s IMMOBILIER', 'GROUPE %s IMMOBILIER'] if not mgmt else ['GESTION IMMOBILIERE %s', '%s GESTION']
        elif mgmt:
            forms = ['%s PROPERTY MANAGEMENT', '%s PROPERTY MGMT', '%s REALTY SERVICES']
        else:
            forms = ['%s PROPERTIES', '%s HOLDINGS INC', '%s REALTY', '%s APARTMENTS LTD', '%s PROPERTIES INC', '%s MANAGEMENT LTD']
        name = r.choice(forms) % sur
        return name if r.random() > .12 else f'{sur} & {sur2} PROPERTIES'

    def make_payees(self, slot: dict, n: int) -> list[dict]:
        src, r = slot['src'], self.r
        out: list[dict] = []
        tids = [t for t in src.get('tpl', [])]

        def tpl_payee(tid: str, person: str | None = None):
            p = dict(kind='tpl' if person is None else 'person', tid=tid, var=r.randint(0, 5), N=person, P=r.choice(tpl.PROVIDERS),
                     name=None, group=None, cat=None)
            en = tid.replace('G:', '')
            base = tpl.T[tid][0][p['var'] % len(tpl.T[tid][0])] if tid in tpl.T else en
            if person:
                p['payee_id'] = 'PERSON:' + person
            elif tid.startswith('G:'):
                p['payee_id'] = 'TPL:' + tid
            else:
                p['payee_id'] = 'TPL:' + base.replace('{P}', p['P'])
            return p

        if 'ov' in src and (set(src['ov']) <= REALTY_KEYS or slot['biz'] == 'lease' or slot.get('purpose') == 'rent'):
            for _ in range(n):
                nm = self.landlord_name(slot)
                pl = dict(id='ll:' + nm, name=nm, tax=src['ov'][0], city=self.city, province=self.prov, brand='', group=nm, side=self.side,
                          category='Housing', source='template', weight=1.0)
                out.append(dict(kind='ov', place=pl, tid=None, var=0, N=None, name=nm, group=nm, cat=pl['category'],
                                payee_id='CORP:' + nm, P=None, tax=src['ov'][0]))
            return out
        if 'ov' in src or 'lex' in src or src.get('personal_mix'):
            for _ in range(n):
                if 'ov' in src:
                    pl = self.pick_place(src['ov'])
                elif 'lex' in src:
                    pl = self.pick_lex(src['lex'], src.get('hint'), strict=bool(slot.get('fx')), personal=bool(slot.get('personal')))
                else:
                    cats = [c for c in (slot.get('cats') or []) if c not in NONMERCHANT] or ['Shopping & retail']
                    cat = r.choice(cats)
                    pl = self.pick_lex(cat, None, personal=True) if r.random() < .3 else None
                    if pl is None:
                        pl = self.pick_place(keys_for_category(cat) or ['restaurant'])
                if pl is None:
                    continue
                vcat = pl.get('category')
                out.append(dict(kind='ov' if pl['source'] == 'overture' else 'lex', place=pl, tid=None, var=0, N=None,
                                name=pl['name'], group=pl['group'], cat=None if vcat == 'EXCLUDE' else vcat,
                                payee_id=pl['group'], P=None, tax=pl.get('tax')))
            return out
        if 'person' in src:
            names = self.person_names(src['person'], n)
            for i in range(n if src['person'] != 'owner' else 1):
                tid = r.choice(tids) if tids else 'T12'
                out.append(tpl_payee(tid, names[i]))
            return out
        for i in range(n):
            tid = tids[i % len(tids)] if i < len(tids) else r.choice(tids)
            if tid in tpl.PERSON_IDS or tid == 'T45':
                pool = {'wages_net': 'staff', 'subcontractor': 'contractors', 'lease': 'landlords', 'customer_receipt': 'customers',
                        'owner_draw': 'owner', 'owner_contribution': 'owner', 'shareholder_loan': 'owner'}.get(slot['biz'], 'family')
                names = self.person_names(pool, n)
                out.append(tpl_payee(tid, names[i % len(names)] if pool != 'owner' else names[0]))
            else:
                out.append(tpl_payee(tid))
        return out

    # ------------------------------------------------------------------ slot expansion
    def when_ok(self, w: dict) -> bool:
        for k, v in w.items():
            if k == 'payroll' and self.payroll_mode != v:
                return False
            if k == 'payroll_any' and self.payroll_mode == 'none' and self.owner_mode != 'salary':
                return False
            if k == 'owner' and self.owner_mode != v:
                return False
            if k == 'loc' and bool(v) != self.loc:
                return False
            if k == 'gst' and self.gst_freq != v:
                return False
            if k == 'corp' and bool(v) != self.corp:
                return False
            if k == 'sole_prop' and bool(v) == self.corp:
                return False
        return True

    def slot_ok(self, slot: dict) -> bool:
        of = slot['amt'].get('of')
        if slot['acct'] not in self.accts:
            return False
        if slot.get('pair') == 'card_payment' and not any(a['type'] == 'credit_card' for a in self.accts.values()):
            return False
        if not self.when_ok(slot.get('when', {})):
            return False
        if of == 'inst':
            mode = self.inst_mode
            return (mode == 'corp_monthly' and slot['law'] in ('L03', 'L02', 'L01', 'L11')) or \
                   (mode == 'quarterly' and slot['law'] in ('L07', 'L08'))
        if of == 'sales_tax':
            return self.gst_freq in ('monthly', 'quarterly')
        if of == 'sales_tax_inst':
            return self.gst_freq == 'annual'
        return self.r.random() < float(slot.get('w', 1))

    def expand(self):
        r = self.r
        slots = list(self.spec['slots'])
        if self.owner_mode == 'salary' and 'op' in self.accts:
            pct = [float(x) for x in self.spec['owner_pay']['pct']]
            med = max(300.0, self.sales_med * r.uniform(*pct) * .75 / 2)
            slots.append(dict(id='owner_salary', ev='payroll_out', src={'person': 'owner', 'tpl': ['T32']}, vk='person',
                              biz='wages_net', guide='U', law='L04', lp={'days': [15, 'eom']},
                              amt={'law': 'lognorm', 'med': str(med), 'sd': '0.08'}, n=[1, 1], acct='op'))
        self.fee_sep = False
        for slot in slots:
            if not self.slot_ok(slot):
                continue
            if self.kind == 'individual':
                slot = self.remix(slot)
            if slot['amt'].get('of') == 'proc_fee':
                self.fee_sep = True
            n = r.randint(*slot['n'])
            payees = self.make_payees(slot, n)
            if not payees:
                self.skipped.append(slot['id'])
                continue
            raw = [1 / (i + 1) ** .8 for i in range(len(payees))]
            tot = sum(raw)
            for i, p in enumerate(payees):
                st = Stream(slot, p, i, raw[i] / tot, slot['acct'])
                self.init_stream(st)
                self.streams.append(st)

    def remix(self, slot: dict) -> dict:
        """D7 re-mix (individual profiles only): cross-category sharing of cadence and amount laws.

        Only swaps to laws that schema.md section 4.1 permits for the slot's guide category: visit streams swap
        weekly <-> poisson, monthly bills swap among L01/L02/L10/L11 and gain day jitter and skipped months, fixed
        amounts become variable bills, and amount medians get a per-stream scale so ranges overlap across categories.
        Income, pairs, derived and government streams keep their structure."""
        r = self.r
        g = slot.get('guide')
        if g in (None, 'inherit', 'U'):
            g = (slot.get('src') or {}).get('lex')
        allowed = set(CAT_LAWS.get(g, ()))
        if slot.get('pair') or slot['amt'].get('law') == 'derived' or slot['ev'] not in ('purchase', 'bill_pad') or g in ('Income', 'Government & taxes', 'Housing')                 or slot['biz'] != 'personal' or r.random() > REMIX_P:
            return slot
        slot = dict(slot, lp=dict(slot.get('lp') or {}), amt=dict(slot['amt']))
        law = slot['law']
        if law in ('L06', 'L09'):
            tgt = r.choice(['L06', 'L09'])
            if tgt in allowed and tgt != law:
                slot['law'] = tgt
                slot['lp'] = {'rate': '4'} if tgt == 'L09' else {'wd': 'random'}
        elif law in ('L01', 'L02', 'L10', 'L11', 'L03'):
            opts = [x for x in ('L01', 'L02', 'L10', 'L11') if x in allowed]
            if law in opts or law == 'L03':
                tgt = r.choice(opts) if opts else law
                lp = slot['lp']
                day = lp.get('day', lp.get('due', 15))
                if law == 'L03':
                    tgt = law
                if tgt != law:
                    slot['law'] = tgt
                    slot['lp'] = lp = {'day': day}
                if tgt == 'L11':
                    lp.update(late_p='0.35', late_mean='5', skip_p='0.08', catchup_p='0.5')
                elif tgt in ('L01', 'L02', 'L10'):
                    lp.update(jitter=str(r.randint(1, 4)), skip=str(round(r.uniform(.03, .14), 3)))
        am = slot['amt']
        if am.get('law') == 'fixed' and r.random() < .6:
            am['law'] = 'lognorm'
            am['sd'] = str(round(r.uniform(.15, .35), 2))
        if 'med' in am:
            am['med'] = str(float(am['med']) * math.exp(r.gauss(0, REMIX_AMT_SD)))
        return slot

    def init_stream(self, st: Stream):
        r, a = self.r, st.amt
        st.day_off = 0 if st.i == 0 else r.randint(-3, 3)
        st.wd = WD.get(str(st.lp.get('wd', 'random')), r.randint(0, 6))
        med = float(a.get('med', 100))
        sd = float(a.get('sd', .3))
        law = a['law']
        if law in ('fixed', 'drift'):
            st.a0 = med * math.exp(r.gauss(0, sd))
        elif law == 'lognorm':
            st.a0 = med * math.exp(r.gauss(0, sd * .6))
            st.sd_in = sd * .8
        elif law == 'usage':
            st.a0 = med * math.exp(r.gauss(0, .25))
        elif law == 'hours':
            st.a0 = med * math.exp(r.gauss(0, .2))
        if law == 'drift':
            p = float(a.get('step_p', 0)) / 12
            pct = float(a.get('step_pct', .05))
            st.steps = [self.mlist_date(i) for i, _ in enumerate(self.mlist) if r.random() < p]
            st.sd_in = pct
        st.month_pick = r.randint(1, 12)
        # active interval: some payees start late or stop early (structural/government streams excepted)
        structural = st.slot['vk'] in ('gov', 'payprov', 'processor', 'lender', 'bank') or st.slot['ev'] in ('remit', 'payroll_out')
        if not structural and r.random() < .25:
            ws = self.start
            span = (self.end - ws).days
            if r.random() < .55:
                st.start = ws + timedelta(days=r.randint(30, max(31, int(span * .6))))
            else:
                st.stop = ws + timedelta(days=r.randint(int(span * .4), span))
        st.ratem = self.rate_month(st)
        st.elastic = st.law in ('L09', 'L12') and a['law'] != 'derived' and st.slot['ev'] in ('purchase', 'bill_pad', 'sale_in', 'cash') \
            and st.slot['biz'] not in ('tax_refund', 'owner_draw', 'owner_contribution', 'shareholder_loan', 'loc_draw_repay', 'capital_purchase') \
            or (st.law == 'L06' and st.slot['ev'] == 'purchase')

    def mlist_date(self, i: int) -> date:
        y, m = self.mlist[i]
        return date(y, m, 15)

    def rate_month(self, st: Stream) -> float:
        lp, law = st.lp, st.law
        if st.amt['law'] == 'derived':
            of = st.amt['of']
            if of.startswith('sales_') or law == 'L13':
                return 21.0 if law == 'L13' else 4.35 if law == 'L06' else 1.0
            if law == 'L09':
                return float(lp.get('rate', 1)) * st.share
            return 1.0 if law != 'L07' else len(lp.get('months', [])) / 12 or .33
        if law == 'L04':
            return float(len(lp.get('days', [15, 'eom'])))
        if law == 'L05':
            return 30.4 / max(1, float(lp.get('every', 14)))
        if law == 'L06':
            return 4.35 * (.85 if st.i == 0 else .5)
        if law == 'L07':
            return len(lp.get('months', [3, 6, 9, 12])) / 12
        if law == 'L08':
            return 1 / 12
        if law in ('L09', 'L12'):
            return float(lp.get('rate', 1)) * st.share
        if law == 'L13':
            return 16.0
        return .97

    # ------------------------------------------------------------------ density
    def calibrate(self):
        dens = self.spec.get('density', {})
        tgt = self.targets.get('rows_per_account_month', {})
        self.dens_target = {}
        for aid, a in self.accts.items():
            if not a['imported']:
                continue
            lo, hi = dens.get(DENS_KEY[a['type']], [10, 30])
            t = self.r.uniform(float(lo), float(hi))
            tv = tgt.get(a['type']) or tgt.get(a['type'].replace('_', '-'))
            if isinstance(tv, dict):
                tv = tv.get('p50')
            if tv and self.kind == 'individual':
                # fidelity fix 2: individual profiles centre on the real household p50 (YAML range kept as the spread);
                # business ledgers keep YAML density x density_scale and ignore household targets.
                t *= float(tv) / ((float(lo) + float(hi)) / 2)
            else:
                t *= float(self.targets.get('density_scale', 1.0))
                if tv and not isinstance(tgt.get(a['type']), dict):
                    t *= float(tv) / DEFAULT_ROWS[a['type']]
            self.dens_target[aid] = t
            fixed = ep = en = fixed_p = 0.0
            for st in self.streams:
                if st.acct != aid:
                    continue
                pers = bool(st.slot.get('personal')) and self.kind == 'business'
                if st.elastic:
                    if pers:
                        ep += st.ratem
                    else:
                        en += st.ratem
                else:
                    fixed += st.ratem
                    fixed_p += st.ratem if pers else 0
            fp = fnp = 1.0
            if ep > 0 and self.kind == 'business':
                fp = min(5.0, max(.05, (self.pshare * t - fixed_p) / ep))
            rest = t - fixed - ep * (fp if ep else 0)
            if en > 0:
                fnp = min(4.0, max(.1, rest / en))
            elif ep > 0 and self.kind != 'business':
                fp = min(4.0, max(.1, (t - fixed) / ep))
            for st in self.streams:
                if st.acct == aid and st.elastic:
                    st.scale = fp if (bool(st.slot.get('personal')) and self.kind == 'business') else fnp
                    if self.kind != 'business' and ep > 0 and en == 0:
                        st.scale = fp

    # ------------------------------------------------------------------ sales model
    def sales_model(self):
        r, sp = self.r, self.spec
        self.gross: dict[date, float] = {}
        self.tax_m: dict[tuple, float] = defaultdict(float)
        self.gross_m: dict[tuple, float] = defaultdict(float)
        self.vol: dict[str, dict] = defaultdict(dict)
        self.sales_med = 0.0
        if self.kind != 'business':
            return
        rv = sp['revenue']
        scale = float(rv['med']) * math.exp(r.gauss(0, float(rv['sd']) * .8))
        self.sales_med = scale
        curve = SEASON[rv.get('season', 'flat')]
        growth = r.gauss(.03, .08)
        ch = sp.get('channels', {})
        taxable = float(sp.get('sales', {}).get('taxable', .95))
        kinds = {'sales_card': 'card', 'sales_delivery': 'delivery', 'sales_online': 'online', 'sales_recurring': 'recurring',
                 'sales_dropin': 'dropin', 'sales_cash': 'cash'}
        wts = {'card': 1.0, 'delivery': .18, 'online': .5, 'recurring': 1.0, 'dropin': .6}
        present = set()
        for slot in sp['slots']:
            of = slot['amt'].get('of')
            if of in kinds and slot.get('when', {}).get('payroll') is None:
                present.add(kinds[of])
        pw = {k: wts[k] for k in present if k in wts}
        ptot = sum(pw.values()) or 1.0
        pshare = float(ch.get('processor', 0))
        cshare = float(ch.get('cash', 0))
        for ti, (y, m) in enumerate(self.mlist):
            month = scale * curve[m - 1] * (1 + growth) ** (ti / 12) * math.exp(r.gauss(0, .06))
            days = [date(y, m, d) for d in range(1, mdays(y, m) + 1)]
            w = [SALESW[d.weekday()] * (.35 if d in self.cal.h else 1.0) * math.exp(r.gauss(0, .22)) for d in days]
            tw = sum(w)
            for d, wi in zip(days, w):
                g = month * wi / tw
                self.gross[d] = g
                self.gross_m[(y, m)] += g
                tax_f = taxable * (self.gst_rate + self.qst_rate)
                self.tax_m[(y, m)] += g * tax_f
                inc = g * (1 + tax_f)
                for k, wk in pw.items():
                    self.vol[k][d] = inc * pshare * wk / ptot
                if 'cash' in present:
                    self.vol['cash'][d] = inc * cshare
        self.avg_gross = sum(self.gross_m.values()) / max(1, len(self.gross_m))

    # ------------------------------------------------------------------ rows
    def sign(self, st: Stream, tid: str | None) -> int:
        s, ev, biz = st.slot, st.slot['ev'], st.slot['biz']
        if ev in INFLOW:
            return 1
        if ev == 'cash':
            return 1 if (biz == 'customer_receipt' or tid in ('T15', 'T16')) else -1
        if ev == 'interest':
            return 1 if s.get('guide') == 'Income' else -1
        if ev == 'loan':
            return 1 if tid == 'T42' else -1
        if ev == 'owner':
            if biz == 'owner_contribution':
                return 1
            if biz == 'owner_draw':
                return -1
            return 1 if self.r.random() < .6 else -1
        return -1

    def emit(self, st: Stream, d: date, amount: Decimal, ev: str | None = None, **kw) -> Row | None:
        amount = amount.quantize(Decimal('0.01'))
        if d > self.end or d < self.sim_start:
            return None
        if st.start and d < st.start or st.stop and d > st.stop:
            return None
        a = self.accts[st.acct]
        if a['type'] in ('chequing', 'savings', 'loc') and not self.cal.bd(d):
            d = self.cal.nbd(d)
            if d > self.end:
                return None
        slot = st.slot
        row = Row(acct=st.acct, date=d, amt=amount, st=st, slot=slot, payee=st.payee, ev=ev or slot['ev'], biz=slot['biz'],
                  personal=bool(slot.get('personal')), stream=st.sid, vk=slot['vk'], purpose=slot.get('purpose'), **kw)
        row.seq = len(self.rows)
        self.rows.append(row)
        if slot['biz'] in ('wages_net', 'payroll_provider') and amount < 0 and slot['id'] != 'prov_fee':
            self.pay_gross[d] += float(-amount) / (1 - self.wh)
        return row

    def amount(self, st: Stream, d: date, k: float = 1.0) -> Decimal:
        a = st.amt
        law = a['law']
        r = self.r
        if law == 'fixed':
            v = st.a0
        elif law == 'drift':
            v = st.a0 * (1 + st.sd_in) ** sum(1 for s in st.steps if s <= d)
        elif law == 'lognorm':
            v = st.a0 * math.exp(r.gauss(0, st.sd_in))
        elif law == 'usage':
            sea = SEASON[st.slot.get('season', 'flat')][d.month - 1]
            v = st.a0 + float(a['usage_med']) * sea * math.exp(r.gauss(0, float(a['usage_sd'])))
        elif law == 'hours':
            sea = SEASON[st.slot.get('season', 'flat')][d.month - 1]
            v = st.a0 * sea ** .5 * math.exp(r.gauss(0, float(a.get('cv', .1))))
        else:
            v = st.a0
        v *= k
        step = a.get('round')
        if step:
            s = float(step)
            v = max(s, round(v / s) * s)
        return money(max(.5, v))

    def pois(self, lam: float) -> int:
        if lam <= 0:
            return 0
        if lam > 25:
            return max(0, round(self.r.gauss(lam, math.sqrt(lam))))
        l, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= self.r.random()
            if p <= l:
                return k
            k += 1

    def burst(self, st: Stream, y: int, m: int) -> float:
        """Mean-1 lognormal month multiplier for visit-type streams (shopping trips cluster; fidelity fix 1)."""
        b = st.__dict__.setdefault('_burst', {})
        if (y, m) not in b:
            b[(y, m)] = math.exp(self.r.gauss(0, BURST_SIGMA) - BURST_SIGMA ** 2 / 2)
        return b[(y, m)]

    def rand_day(self, y: int, m: int) -> date:
        r = self.r
        nd = mdays(y, m)
        while True:
            d = date(y, m, r.randint(1, nd))
            if r.random() < DAYW[d.weekday()] / 1.35:
                return d

    # ------------------------------------------------------------------ cadence laws
    def dates(self, st: Stream) -> list[tuple[date, float]]:
        r, lp, law = self.r, st.lp, st.law
        out: list[tuple[date, float]] = []
        cal = self.cal
        sea = SEASON[st.slot.get('season', 'flat')]
        sk = float(lp.get('skip', .01))
        if law in ('L01', 'L02', 'L10', 'L14'):
            day = pday(lp.get('day', lp.get('due', 15))) + st.day_off
            j = int(float(lp.get('jitter', 1 if law in ('L02', 'L10') else 0)))
            for y, m in self.mlist:
                if r.random() < sk:
                    continue
                d = mkdate(y, m, day) + timedelta(days=r.randint(-j, j) if j else 0)
                d = cal.pbd(d) if lp.get('shift') == 'pbd' else cal.nbd(d)
                out.append((d, 1.0))
        elif law == 'L03':
            off, j = int(float(lp.get('off', 0))), int(float(lp.get('jitter', 0)))
            for y, m in self.mlist:
                d = cal.add_bd(cal.pbd(mkdate(y, m, 31)), -off)
                if j:
                    d = cal.nbd(d + timedelta(days=r.randint(-j, 0)))
                out.append((d, 1.0))
        elif law == 'L04':
            for y, m in self.mlist:
                for dd in lp.get('days', [15, 'eom']):
                    d = cal.pbd(mkdate(y, m, pday(dd))) if (str(dd) == 'eom' or st.slot['biz'] in ('wages_net', 'payroll_provider')) else cal.nbd(mkdate(y, m, pday(dd)))
                    out.append((d, 1.0))
        elif law == 'L05':
            ev = max(1, int(float(lp.get('every', 14))))
            d = self.sim_start + timedelta(days=r.randint(0, ev - 1))
            if st.slot['biz'] in ('wages_net', 'payroll_provider') and ev == 14:
                d += timedelta(days=(4 - d.weekday()) % 7)         # fridays
            j = int(float(lp.get('jitter', 0)))
            while d <= self.end:
                out.append((cal.nbd(d + timedelta(days=r.randint(-j, j) if j else 0)), 1.0))
                d += timedelta(days=ev)
        elif law == 'L06':
            d = self.sim_start + timedelta(days=(st.wd - self.sim_start.weekday()) % 7)
            p = min(1.0, st.pocc * (.97 if not st.elastic else .85 if st.i == 0 else .5) * st.scale)
            while d <= self.end:
                if r.random() < min(1.0, p * self.burst(st, d.year, d.month)) and r.random() >= sk:
                    out.append((d, SEASON[st.slot.get('season', 'flat')][d.month - 1] if st.slot['ev'] == 'purchase' else 1.0))
                d += timedelta(days=7)
        elif law == 'L07':
            months = lp.get('months', [3, 6, 9, 12])
            day = pday(lp.get('day', 15)) + st.day_off
            for y, m in self.mlist:
                if m in months and r.random() >= sk:
                    out.append((cal.nbd(mkdate(y, m, day)), 1.0))
        elif law == 'L08':
            mo = int(lp['month']) if str(lp.get('month', 'random')).isdigit() else st.month_pick
            day = pday(lp.get('day', 0)) if lp.get('day') else (st.day_off * 3 + 10) % 27 + 1
            for y, m in self.mlist:
                if m == mo:
                    out.append((cal.nbd(mkdate(y, m, day)), 1.0))
        elif law == 'L09':
            base = float(lp.get('rate', 1)) * st.share * st.scale
            for y, m in self.mlist:
                lam = base * sea[m - 1] * self.burst(st, y, m)
                for _ in range(self.pois(lam)):
                    out.append((self.rand_day(y, m), 1.0))
        elif law == 'L11':
            late_p, late_mean = float(lp.get('late_p', .2)), float(lp.get('late_mean', 4))
            skip_p, catch = float(lp.get('skip_p', .05)), float(lp.get('catchup_p', .5))
            day = pday(lp.get('day', 1)) + st.day_off
            owed = False
            for y, m in self.mlist:
                if r.random() < skip_p:
                    owed = True
                    continue
                late = 0
                if r.random() < late_p:
                    late = 1 + int(r.expovariate(1 / max(.5, late_mean)))
                mult = 2.0 if (owed and r.random() < catch) else 1.0
                owed = False
                out.append((cal.nbd(mkdate(y, m, day) + timedelta(days=late)), mult))
        elif law == 'L12':
            base = float(lp.get('rate', 1)) * st.share * st.scale
            lag, sig = float(lp.get('lag', 14)), float(lp.get('lag_sigma', .5))
            for y, m in self.mlist:
                for _ in range(self.pois(base * sea[m - 1] * self.burst(st, y, m))):
                    inv = self.rand_day(y, m)
                    out.append((cal.nbd(inv + timedelta(days=max(1, round(lag * math.exp(r.gauss(0, sig)))))), 1.0))
        elif law == 'L13':
            d = self.sim_start
            while d <= self.end:
                if cal.bd(d) and r.random() < .8:
                    out.append((d, 1.0))
                d += timedelta(days=1)
        return out

    # ------------------------------------------------------------------ generation
    def gen_generic(self, st: Stream):
        for d, k in self.dates(st):
            tid = st.payee['tid']
            s = self.sign(st, tid)
            amt = self.amount(st, d, k)
            self.emit(st, d, amt * s)

    def volume_batches(self, st: Stream, vol: dict) -> dict[date, float]:
        cal, lp = self.cal, st.lp
        out: dict[date, float] = defaultdict(float)
        for d, v in sorted(vol.items()):
            if st.law == 'L06':
                lag = 2
                t = d + timedelta(days=lag)
                t += timedelta(days=(st.wd - t.weekday()) % 7)
                s = cal.nbd(t)
            else:
                lag = int(float(lp.get('lag', 1)))
                s = cal.add_bd(d if cal.bd(d) else cal.nbd(d), lag)
            out[s] += v * st.share
        return out

    def gen_sales(self, st: Stream):
        of = st.amt['of']
        kind = of[6:]
        vol = self.vol.get(kind)
        if not vol:
            return
        r = self.r
        batches = self.volume_batches(st, vol)
        is_cash = kind == 'cash'
        fr = 0 if is_cash else (r.uniform(.2, .3) if kind == 'delivery' else r.uniform(.021, .029))
        refund_rate = float(self.spec.get('sales', {}).get('refund_rate', .01))
        st.fee = fr
        self.payouts = getattr(self, 'payouts', [])
        for d in sorted(batches):
            gross = batches[d]
            if gross < 5:
                continue
            fee = gross * fr
            adj = gross * refund_rate * math.exp(r.gauss(0, .8)) if not is_cash else 0.0
            if not is_cash and r.random() < .012:
                adj = gross * r.uniform(1.05, 1.8)           # chargeback/refund wave: payout can go negative
            net = gross - adj - (0 if self.fee_sep else fee)
            if is_cash:
                net = round(net / 5) * 5 if r.random() < .4 else net
            row = self.emit(st, d, money(net))
            if row is not None and not is_cash:
                row.extra = dict(gross=gross, fee=fee, batch=d)
                self.payouts.append(row)

    def gen_fee(self, st: Stream):
        payouts = [p for p in getattr(self, 'payouts', []) if p.extra and p.extra.get('fee')]
        if not payouts:
            return
        r = self.r
        if st.law == 'L13':
            for p in payouts:
                if p.st.fee <= 0 or p.st.slot['ev'] != 'payout' or p.st.amt['of'] == 'sales_delivery':
                    continue
                d = self.cal.add_bd(p.date, r.randint(0, 1))
                row = self.emit(st, d, -money(p.extra['fee']))
                if row is not None:
                    self.new_group('payout_fee', [p, row])
        else:
            by_m: dict[tuple, float] = defaultdict(float)
            for p in payouts:
                by_m[(p.date.year, p.date.month)] += p.extra['fee']
            flat = r.uniform(25, 90)
            for y, m in self.mlist:
                v = flat if self.daily_fee else by_m.get((y, m), 0.0)
                d = self.cal.add_bd(self.cal.pbd(mkdate(y, m, 31)), -int(float(st.lp.get('off', 0))))
                self.emit(st, d, -money(v))

    def gen_payroll_provider(self, st: Stream):
        """Lump debit funding the pay run: net pay of the simulated employee roster."""
        r = self.r
        wages = next((s for s in self.spec['slots'] if s['amt']['law'] == 'hours'), None)
        med = float(wages['amt']['med']) if wages else max(500.0, self.sales_med * .3 / 6)
        cv = float(wages['amt'].get('cv', .15)) if wages else .15
        lo, hi = self.spec['payroll']['employees']
        n = max(1, r.randint(int(lo), max(1, int(hi))))
        means = [med * math.exp(r.gauss(0, .2)) for _ in range(n)]
        for d, k in self.dates(st):
            sea = SEASON[st.slot.get('season', 'flat')][d.month - 1] ** .5
            net = sum(m * sea * math.exp(r.gauss(0, cv)) for m in means if r.random() > .02)
            self.emit(st, d, -money(net))

    def months_obl(self, of: str, y: int, m: int) -> float:
        key = (of, y, m)
        c = self._obl
        if key in c:
            return c[key]
        v = 0.0
        if of in ('payroll_remit', 'payroll', 'wc'):
            g = sum(x for d, x in self.pay_gross.items() if d.year == y and d.month == m)
            v = g * (self.wh + self.er) if of == 'payroll_remit' else g if of == 'payroll' else g * self.wc_rate
        elif of == 'sales_tax':
            v = self.tax_m.get((y, m), 0.0) * (1 - self.itc * math.exp(self.r.gauss(0, .08)))
        elif of == 'sales_tax_inst':
            v = sum(self.tax_m.values()) / max(1, len(self.tax_m)) * (1 - self.itc)
        elif of == 'inst':
            rate = .125 if self.corp else .17
            v = self.avg_gross * self.margin * rate * math.exp(self.r.gauss(0, .03)) if self.kind == 'business' else 0.0
        elif of == 'itc_refund':
            v = self.tax_m.get((y, m), 0.0) * self.r.uniform(.05, .25)
        elif of == 'rent_pct':
            v = .08 * sum(float(x.amt) for x in self.rows if x.biz == 'customer_receipt' and x.amt > 0 and
                          x.date.year == y and x.date.month == m)
        c[key] = v
        return v

    def gen_remit(self, st: Stream):
        """Derived government/period flows: amount = obligation of the trailing period(s), at the law's dates."""
        r, of, lp = self.r, st.amt['of'], st.lp
        period = lp.get('period', 'month')
        due = pday(lp.get('due', 15))
        if of in ('sales_tax',) and st.law == 'L14':
            period = 'quarter' if self.gst_freq == 'quarterly' else 'month'
        if st.law == 'L14':
            span = 3 if period == 'quarter' else 1
            for y, m in self.mlist:
                if span == 3 and m % 3:
                    continue
                dy, dm = addm(y, m, 1)
                d = self.cal.nbd(mkdate(dy, dm, due))
                tot = sum(self.months_obl(of, *addm(y, m, -i)) for i in range(span))
                self.pay(st, d, tot)
        else:
            k = 12 if st.law == 'L08' else 3 if st.law == 'L07' and len(st.lp.get('months', [])) == 4 else 1
            occ = 2 if st.law == 'L04' else 1
            if of in ('inst', 'sales_tax_inst'):
                k = 3 if st.law == 'L07' else k
            for d, mult in self.dates(st):
                tot = sum(self.months_obl(of, *addm(d.year, d.month, -(i + 1))) for i in range(k)) / occ
                if of in ('inst', 'sales_tax_inst') and k in (3, 12) and st.law in ('L07', 'L08'):
                    tot = self.months_obl(of, d.year, d.month) * 3 if st.law == 'L07' else self.months_obl(of, d.year, d.month) * 12
                self.pay(st, d, tot * mult)

    def pay(self, st: Stream, d: date, total: float):
        if total < 5:
            return
        of = st.amt['of']
        s = self.sign(st, st.payee['tid'])
        if self.prov == 'QC' and of in ('payroll_remit', 'sales_tax'):
            part = .6 if of == 'payroll_remit' else self.gst_rate / (self.gst_rate + self.qst_rate)
            a1, a2 = money(total * part), money(total * (1 - part))
            self.emit(st, d, a1 * s)
            p2 = dict(st.payee, tid='T25R' if of == 'payroll_remit' else 'T25Q', var=0, payee_id='TPL:REVENU QUEBEC')
            st2 = Stream(st.slot, p2, 0, 1.0, st.acct)
            st2.sid = st.sid + '.rq'
            self.emit(st2, d, a2 * s)
        else:
            self.emit(st, d, money(total) * s)

    # ------------------------------------------------------------------ pair constructs
    def new_group(self, ptype: str, legs: list[Row]) -> dict:
        g = dict(type=ptype, legs=legs, idx=len(self.groups))
        self.groups.append(g)
        for lg in legs:
            lg.grp = g
            lg.pair_type = ptype
        return g

    def other_leg_acct(self, aid: str, kinds: tuple) -> str | None:
        for k, a in self.accts.items():
            if k != aid and a['type'] in kinds:
                return k
        return None

    def gen_transfer(self, st: Stream):
        r = self.r
        counter = self.other_leg_acct(st.acct, ('savings',)) or self.other_leg_acct(st.acct, ('chequing',))
        rev = r.random() < .2
        if counter is None:
            counter = '_ext'
            self.accts.setdefault('_ext', dict(id='_ext', type='savings', role='external', imported=False, profile='chqA',
                                               lang=self.language_names, account_id=f'{self.lid}-ext'))
        for d, k in self.dates(st):
            amt = self.amount(st, d, k)
            s1 = 1 if rev else -1
            a = self.emit(st, d, amt * s1)
            if a is None:
                continue
            st2 = Stream(st.slot, st.payee, 0, 1.0, counter)
            st2.sid = st.sid + '.leg'
            b = self.emit(st2, self.cal.add_bd(d, self.r.randint(0, 1)), -amt * s1)
            if b is not None:
                a.tid = b.tid = 'G:Internal transfer'
                self.new_group('transfer', [a, b])
            else:
                a.pair_type = 'transfer'
                self.new_group('transfer', [a])

    def run_loc(self):
        locs = [s for s in self.streams if s.slot.get('pair') in ('loc_draw', 'loc_repay') or s.slot['biz'] == 'loc_interest']
        if not self.loc or not locs:
            return
        r = self.r
        ev: list = []
        interest_st = None
        for st in locs:
            if st.slot['biz'] == 'loc_interest':
                interest_st = st
                continue
            kind = st.slot['pair']
            if st.amt['law'] == 'derived':
                span = range(len(self.mlist))
                due = pday(st.lp.get('due', 28))
                for y, m in self.mlist:
                    ev.append((self.cal.nbd(mkdate(y, m, due)), 1, 'repay_d', st, None))
            else:
                for d, k in self.dates(st):
                    ev.append((d, 0 if kind == 'loc_draw' else 1, kind, st, self.amount(st, d, k)))
        ev.sort(key=lambda e: (e[0], e[1], e[3].sid))
        bal = 0.0
        draws = [float(e[4]) for e in ev if e[2] == 'loc_draw']
        if draws and r.random() < .6:
            bal = r.uniform(0, 1.5) * (sum(draws) / len(draws))
        month_sum: dict[tuple, float] = defaultdict(float)
        d = self.sim_start
        evi = 0

        def mk(st, d, x, s):
            a = self.emit(st, d, money(x) * s)
            ls = Stream(st.slot, st.payee, 0, 1.0, 'loc')
            ls.sid = st.sid + '.loc'
            b = self.emit(ls, d, -money(x) * s)
            legs = [z for z in (a, b) if z is not None]
            for z in legs:
                z.tid = 'LOC'
            if legs:
                self.new_group(st.slot['pair'], legs)

        while d <= self.end:
            while evi < len(ev) and ev[evi][0] <= d:
                _, _, kind, st, nominal = ev[evi]
                evi += 1
                if kind == 'loc_draw':
                    x = float(nominal)
                    mk(st, d, x, 1)
                    bal += x
                else:
                    x = min(bal, float(nominal) if nominal is not None else max(bal * r.uniform(.12, .3), 0))
                    if x >= 20:
                        mk(st, d, x, -1)
                        bal -= x
            month_sum[(d.year, d.month)] += bal * self.loc_rate / 365
            if d.day == mdays(d.year, d.month) and interest_st is not None:
                i = month_sum[(d.year, d.month)]
                if i >= .5:
                    self.emit(interest_st, d, -money(i))
                    bal += i
            d += timedelta(days=1)

    def run_cards(self):
        r = self.r
        pay_st = next((s for s in self.streams if s.slot.get('pair') == 'card_payment'), None)
        for aid, a in self.accts.items():
            if a['type'] != 'credit_card':
                continue
            payer = pay_st.acct if pay_st else 'op'
            cday = r.randint(1, 28)
            due = pday(pay_st.lp.get('due', 21)) if pay_st else 21
            dummy_slot = pay_st.slot if pay_st else dict(id='card_pay', ev='card_pay', vk='bank', biz='personal' if self.kind == 'individual' else 'operating_expense', guide='Credit card payment', law='L14', lp={}, amt={'law': 'derived'}, n=[1, 1], src={}, acct=payer, personal=self.kind == 'individual')
            card_rows = [x for x in self.rows if x.acct == aid]
            by_cycle: dict[int, Decimal] = defaultdict(Decimal)
            stmts = []
            for y, m in self.mlist:
                stmts.append(mkdate(y, m, cday))
            prev_end = stmts[0] - timedelta(days=31)
            debt = Decimal(0)
            ps = Stream(dummy_slot, dict(kind='tpl', tid='G:Credit card payment', var=r.randint(0, 3), N=None, P=None, name=None, group=None,
                                          cat=None, payee_id='TPL:G:Credit card payment'), 0, 1.0, payer)
            ps.sid = 'card_pay'
            cs = Stream(dummy_slot, ps.payee, 0, 1.0, aid)
            cs.sid = 'card_pay.cc'
            ints = Stream(dict(dummy_slot, id='card_int', ev='interest', guide='Fees & interest', vk='bank'), dict(ps.payee, tid='G:Fees & interest'), 0, 1.0, aid)
            ints.sid = 'card_int'
            ints.slot = dict(ints.slot, pair=None)
            planned: list[tuple[date, Decimal]] = []
            idx = 0
            sorted_rows = sorted(card_rows, key=lambda x: x.date)
            opening_signed = Decimal(0)
            for k, send in enumerate(stmts):
                paid = Decimal(0)
                pay_here = []
                for pd_, pa in planned:
                    pay_here.append((pd_, pa))
                    paid += pa
                carry = debt - paid
                charges = Decimal(0)
                while idx < len(sorted_rows) and sorted_rows[idx].date <= send:
                    if sorted_rows[idx].date > prev_end:
                        charges -= sorted_rows[idx].amt
                    idx += 1
                interest = Decimal(0)
                if carry > Decimal('1') and self.card_mode != 'full':
                    interest = (carry * Decimal(str(round(self.card_apr / 12, 6)))).quantize(Decimal('.01'))
                elif carry > Decimal('1'):
                    interest = (carry * Decimal(str(round(self.card_apr / 12, 6)))).quantize(Decimal('.01'))
                if interest > 0 and send <= self.end:
                    ir = self.emit(ints, send, -interest)
                    if ir is not None:
                        ir.tid = 'G:Fees & interest'
                new_debt = carry + charges + interest
                # statement k: period (prev_end, send]; payments in this period were planned from statement k-1
                if a['imported'] and prev_end + timedelta(days=1) >= self.start and send <= self.end:
                    pay_total = sum((p for _, p in pay_here), Decimal(0))
                    self.statements.append(dict(account_id=a['account_id'], period_start=(prev_end + timedelta(days=1)).isoformat(),
                                                period_end=send.isoformat(), opening=str(-debt), closing=str(-new_debt),
                                                charges=str(charges), interest=str(interest), payments=str(pay_total)))
                debt = new_debt
                prev_end = send
                # plan payments of this statement into the next period
                planned = []
                if debt > Decimal('1') and k + 1 < len(stmts):
                    nxt = stmts[k + 1]
                    if self.card_mode == 'full':
                        total = debt if r.random() > .08 else (debt * Decimal(str(r.uniform(.3, .8)))).quantize(Decimal('1'))
                    elif self.card_mode == 'partial':
                        total = (debt * Decimal(str(r.uniform(.25, .75)))).quantize(Decimal('10'))
                    else:
                        total = max(Decimal('10'), (debt * Decimal('.03')).quantize(Decimal('1')) + Decimal(str(r.choice([0, 0, 25, 50]))))
                    cap = Decimal(str(2.0 * float(charges))) if charges > 0 else debt
                    if debt > max(cap, Decimal('50')) * Decimal('1.25'):
                        total = max(total, debt - max(cap, Decimal('50')))      # a credit limit stops unbounded carrying
                    total = min(debt, max(Decimal('5'), total))
                    n = self.pays_per_cycle if total > 60 else 1
                    base = send + timedelta(days=r.randint(14, 24)) if due == 21 else mkdate(*addm(send.year, send.month, 1), due)
                    cut = total
                    first = Decimal(0) if n == 1 else (total / 2 if r.random() < .15 else Decimal(str(r.uniform(.25, .75))) * total).quantize(Decimal('5')).quantize(Decimal('.01'))
                    cut_d = 0
                    for j in range(n):
                        part = first if (j == 0 and n > 1) else cut
                        part = max(Decimal('1'), min(part, cut)) if n > 1 and j == 0 else part
                        cut -= part
                        cut_d += r.randint(1, 6) if j else r.randint(0, 3)
                        pdate = min(base + timedelta(days=cut_d), nxt - timedelta(days=2))
                        pdate = max(pdate, send + timedelta(days=3))
                        pdate = self.cal.nbd(pdate)
                        if pdate > nxt:
                            pdate = self.cal.pbd(nxt)
                        planned.append((pdate, part))
                        if pdate > self.end:
                            continue
                        # card leg lands 0-2 business days after the chequing debit, never beyond the cycle end
                        cdate = min(self.cal.add_bd(pdate, r.randint(0, 2)), nxt)
                        o = self.emit(ps, pdate, -part)
                        c = self.emit(cs, cdate, part)
                        legs = [x for x in (o, c) if x is not None]
                        if o is not None:
                            o.tid = 'G:Credit card payment'
                        if c is not None:
                            c.tid = 'G:Credit card payment'
                        if legs:
                            self.new_group('card_payment', legs)
                        else:
                            planned.pop()

    def run_reversals(self):
        r = self.r
        for st in self.streams:
            if st.slot['ev'] != 'reversal':
                continue
            for d, _ in self.dates(st):
                if st.slot['vk'] == 'processor':
                    cands = [p for p in self.rows if p.acct == st.acct and p.biz == 'processor_payout' and p.amt > 0 and
                             timedelta(days=1) <= d - p.date <= timedelta(days=10) and p.ev == 'payout']
                    if not cands:
                        continue
                    want = self.amount(st, d)
                    orig = min(cands, key=lambda p: (abs(p.amt - want), p.seq))
                    # the processor claws back an entire small settlement batch, so the legs offset exactly
                    row = self.emit(st, d, -orig.amt, ev='reversal')
                    ptype = 'chargeback'
                else:
                    cands = [p for p in self.rows if p.acct == st.acct and p.biz == 'customer_receipt' and p.amt > 0 and
                             p.ev == 'sale_in' and p.date >= self.start - timedelta(days=60) and p.date <= d]
                    if not cands:
                        continue
                    orig = r.choice(cands)
                    row = self.emit(st, orig.date + timedelta(days=r.randint(3, 10)), -orig.amt, ev='reversal')
                    ptype = 'reversal'
                if row is None:
                    continue
                row.reversal_of = orig
                self.new_group(ptype, [orig, row])

    def run_refunds(self):
        r = self.r
        p0 = .012 if self.kind == 'individual' else .008
        cats = ('Shopping & retail', 'Travel', 'Entertainment', 'Subscriptions & software', 'Groceries', 'Health & pharmacy',
                'Personal care', 'Education')
        for x in list(self.rows):
            if x.ev != 'purchase' or x.vk not in ('ov', 'lex') or x.amt >= 0 or x.grp is not None or x.payee['cat'] not in cats:
                continue
            if r.random() > p0:
                continue
            full = r.random() < .8
            v = -x.amt if full else money(float(-x.amt) * r.uniform(.2, .9))
            d = x.date + timedelta(days=r.randint(2, 10))
            st = x.st
            row = self.emit(st, d, v, ev='refund_in')
            if row is None:
                continue
            row.refund_of = x
            self.new_group('refund', [x, row])

    def run_decoys(self):
        r = self.r
        good = [g for g in self.groups if g['type'] in ('card_payment', 'transfer', 'loc_draw', 'loc_repay') and len(g['legs']) == 2 and
                all(self.accts[l.acct]['imported'] for l in g['legs'])]
        if not good:
            return
        want = max(1, math.ceil(len(good) / 7))
        owner = self.person_names('owner', 1)[0]
        fam = self.person_names('family', 6)
        for g in r.sample(good, min(len(good), want)):
            legs = [l for l in g['legs'] if self.accts[l.acct]['type'] in ('chequing', 'savings')]
            if not legs:
                continue
            leg = r.choice(legs)
            d = leg.date + timedelta(days=r.randint(-3, 3))
            sgn = 1 if leg.amt > 0 else -1
            biz = ('customer_receipt' if sgn > 0 else 'owner_draw') if self.kind == 'business' else 'personal'
            purpose = r.choice(['unknown', None]) if self.kind == 'individual' and sgn < 0 else None
            tid = 'T10' if sgn > 0 else ('T45-' if biz == 'owner_draw' else 'T12')
            person = owner if biz == 'owner_draw' else r.choice(fam)
            slot = dict(id='decoy', ev='sale_in' if sgn > 0 else 'bill_pad', vk='person', biz=biz, guide='U', law='L09', lp={}, amt={'law': 'fixed'},
                        acct=leg.acct, purpose=purpose, n=[1, 1], src={})
            pay = dict(kind='person', tid=tid, var=0, N=person, P=None, name=None, group=None, cat=None, payee_id='PERSON:' + person)
            st = Stream(slot, pay, 0, 1.0, leg.acct)
            st.sid = 'decoy'
            row = self.emit(st, d, abs(leg.amt) * sgn)
            if row is None:
                continue
            row.decoy_of = g
            self.decoys += 1

    def run_shocks(self):
        r = self.r
        k = r.randint(1, 3)
        pool = [s for s in self.streams if s.slot['ev'] == 'purchase' and s.slot['vk'] in ('ov', 'lex') and s.amt['law'] != 'derived' and s.acct in self.accts]
        for _ in range(k):
            if not pool:
                break
            st = r.choice(pool)
            d = self.start + timedelta(days=r.randint(20, max(21, (self.end - self.start).days - 10)))
            self.emit(st, self.cal.nbd(d), -self.amount(st, d, r.uniform(4, 9)))
            self.shocks.append('one_off:' + st.slot['id'])

    # ------------------------------------------------------------------ mapping / finalise
    def category(self, row: Row) -> str | None:
        sl, ev, vk, biz, pt, p = row.slot, row.ev, row.vk, row.biz, row.pair_type, row.payee
        if pt in ('transfer', 'loc_draw', 'loc_repay'):
            return 'Internal transfer'
        if pt == 'card_payment':
            return 'Credit card payment'
        if ev == 'cash':
            return 'Cash & ATM'
        if ev in ('refund_in', 'reversal') and (row.refund_of or row.reversal_of):
            o = row.refund_of or row.reversal_of
            if o.cat is None and o.rid is None:
                o.cat = self.category(o)
            return o.cat
        if ev == 'fee' and vk in ('bank', 'processor'):
            return 'Fees & interest'
        if ev == 'interest' and row.amt < 0:
            return 'Fees & interest'
        if ev in ('interest', 'benefit'):
            return 'Income'
        if vk == 'gov' and (biz in ('payroll_remit', 'sales_tax_remit', 'income_tax_instalment', 'workers_comp', 'tax_refund') or sl.get('guide') == 'Government & taxes'):
            return 'Government & taxes'
        if ev in ('sale_in', 'payout') and biz in ('customer_receipt', 'processor_payout'):
            return 'Income'
        if biz == 'personal' and ev == 'sale_in' and sl.get('guide') == 'Income':
            return 'Income'
        if sl.get('purpose') == 'mortgage':
            return 'Housing'
        if vk == 'payprov' and p.get('tid') == 'T33':
            return 'Professional services'
        if biz == 'payroll_provider':
            return None
        if biz in ('wages_net', 'owner_draw', 'owner_contribution', 'shareholder_loan', 'loc_draw_repay'):
            return None
        if biz == 'loan_payment':
            return 'Housing' if sl.get('purpose') == 'mortgage' else None
        if biz == 'loc_interest':
            return 'Fees & interest'
        if biz == 'lease':
            if sl.get('purpose') == 'rent' or (p['kind'] == 'ov' and p.get('tax') in ('property_management', 'commercial_real_estate')):
                return 'Housing'
            return None
        if biz == 'subcontractor':
            return 'Professional services' if p['kind'] in ('ov', 'lex') else None
        if p['kind'] == 'person':
            return {'rent': 'Housing', 'gift': 'Gifts & donations', 'unknown': 'Other'}.get(row.purpose)
        if p['kind'] in ('ov', 'lex'):
            g = sl.get('guide')
            if g == 'U':
                return None
            if g not in ('inherit', None):
                return g
            return p['cat']
        g = sl.get('guide')
        if vk in ('bank', 'lender') and ev in ('purchase', 'bill_pad', 'loan') and g not in (None, 'inherit', 'U'):
            return g                    # wire/bank-rail purchase of goods: slot guide (documented extension of rule 16)
        return None

    def assign_cheques(self):
        by_acct: dict[str, list[Row]] = defaultdict(list)
        for x in self.rows:
            if x.payee and x.payee.get('tid') == 'T21' and x.amt < 0:
                by_acct[x.acct].append(x)
        r = self.r
        for aid, rs in sorted(by_acct.items()):
            n = r.randint(100, 4000)
            for x in sorted(rs, key=lambda z: (z.date, z.seq)):
                n += 1 + (r.randint(1, 4) if r.random() < .12 else 0)
                x.n6 = f'{n:06d}'
                x.date = self.cal.nbd(x.date + timedelta(days=r.randint(3, 10)))

    def render_all(self):
        rr = self.rr
        arch_sq = self.aid in ('B01', 'B06', 'B12', 'B13')
        t_base = gen.merge(self.t, {'processor_prefix_share': dict(SQ=.14 if arch_sq else .04, TST=.06, PAYPAL=.03, GOOGLE=.01, APPLE=.01, AMZN=.01,
                                                                  UBER=.005, DD=.005, SP=.01, OTHER_STAR=.005)}) if self.kind == 'business' else self.t
        t_fx = gen.merge(t_base, {'tail': {'fx_tail_share': 1.0}})
        for x in self.rows:
            a = self.accts[x.acct]
            lang, prof = a['lang'], a['profile']
            p = x.payee
            acct_kind = 'credit_card' if a['type'] in ('credit_card',) else 'chequing'
            tid = x.tid or p.get('tid')
            if p['kind'] in ('ov', 'lex'):
                pl = dict(p['place'])
                pl['category'] = p['cat'] or pl.get('category') or 'Shopping & retail'
                pl['province'] = pl.get('province') or self.prov
                base_prof = 'chqA' if prof in ('chqA', 'chqB', 'chqC') else prof
                use = t_fx if x.slot.get('fx') else t_base
                d, _ = gen.render(pl, acct_kind, base_prof, use, rr)
                m = FAMILY_FX.search(d)
                if m:
                    rate = Decimal(m.group(2))
                    d = d.replace('{usd}', str((abs(x.amt) / rate).quantize(Decimal('.01'))))
                if prof in ('chqA', 'chqB', 'chqC'):
                    d = tpl.dialect_merchant(d, prof, lang, x.ev == 'bill_pad', rr)
                if x.ev == 'refund_in':
                    d = ('REMBOURSEMENT ' if lang == 'fr' else rr.choice(['REFUND ', 'RETURN '])) + d
                x.desc = d
                continue
            if tid and tid.startswith('G:'):
                cat = tid[2:]
                sgn = 1 if x.amt > 0 else -1
                kind = tpl.g_kind(cat, x.ev, sgn, a['type'])
                if cat == 'Cash & ATM' and kind == 'in' and (x.biz != 'customer_receipt'):
                    kind = 'in'
                x.desc = tpl.render_g(cat, kind, rr.randint(0, 9), lang, acct_kind, prof, self.prov, self.t, rr)
                continue
            if tid == 'LOC':
                adv = (x.amt < 0) if a['type'] == 'loc' else (x.amt > 0)
                x.desc = tpl.render_template('T42' if adv else 'T43', 0, lang, 'chqA' if prof.startswith('card') else prof, {}, rr)
                continue
            if tid == 'T45':
                tid = 'T45+' if x.amt > 0 else 'T45-'
            elif tid == 'T21' and x.amt > 0:
                tid = 'T13'
            elif tid == 'T36' and x.pair_type == 'chargeback':
                tid = 'T36C'
            vals = dict(N=p.get('N') or '', P=p.get('P') or 'ADP CANADA', n6=x.n6 or '000000', prov=self.prov)
            if tid not in tpl.T:
                tid = 'T01'
            if p.get('kind') == 'person' and tid in ('T10', 'T11', 'T12') and x.amt > 0 and tid == 'T12':
                tid = 'T10'
            x.desc = tpl.render_template(tid, p.get('var', 0), lang, 'chqA' if prof.startswith('card') else prof, vals, rr)

    def finalize(self):
        for x in self.rows:
            if x.cat is None:
                x.cat = self.category(x)
            sg = x.slot.get('guide')
            if sg not in (None, 'inherit', 'U') and x.cat != sg and x.decoy_of is None and x.pair_type is None and x.ev not in ('refund_in', 'reversal'):
                self.guide_mismatch += 1
        # group deltas recorded from all generated legs
        for g in self.groups:
            g['delta'] = sum((l.amt for l in g['legs']), Decimal(0))
        # keep imported accounts inside the window
        keep = [x for x in self.rows if self.start <= x.date <= self.end and self.accts[x.acct]['imported']]
        keep.sort(key=lambda x: (x.date, x.acct, x.seq))
        for i, x in enumerate(keep):
            x.rid = f'{self.lid}:{i:06d}'
        return keep

    def build(self):
        self.draw_context()
        self._obl: dict = {}
        self.sales_model()
        self.expand()
        self.calibrate()
        derived_after = []
        for st in self.streams:
            of = st.amt.get('of') if st.amt['law'] == 'derived' else None
            sl = st.slot
            if sl.get('pair') in ('loc_draw', 'loc_repay') or sl['biz'] == 'loc_interest' or sl.get('pair') == 'card_payment' or sl['ev'] in ('reversal', 'card_pay'):
                continue
            if sl.get('pair') == 'transfer':
                continue
            if of is None:
                self.gen_generic(st)
            elif of.startswith('sales_') and of not in ('sales_tax', 'sales_tax_inst'):
                self.gen_sales(st)
            elif of == 'payroll':
                self.gen_payroll_provider(st)
            else:
                derived_after.append(st)
        for st in derived_after:
            if st.amt['of'] == 'proc_fee':
                self.daily_fee = any(s.amt.get('of') == 'proc_fee' and s.law == 'L13' for s in self.streams)
        for st in derived_after:
            if st.amt['of'] == 'proc_fee':
                self.gen_fee(st)
        for st in derived_after:
            if st.amt['of'] != 'proc_fee':
                if st.amt['of'] in ('card_stmt', 'card_int', 'loc_bal', 'loc_pay'):
                    continue
                self.gen_remit(st)
        for st in self.streams:
            if st.slot.get('pair') == 'transfer':
                self.gen_transfer(st)
        self.run_loc()
        self.run_reversals()
        self.run_shocks()
        self.run_refunds()
        self.run_cards()
        self.run_decoys()
        self.assign_cheques()
        keep = self.finalize()
        self.render_all()
        return keep

    # ------------------------------------------------------------------ export view
    def export(self, keep: list[Row]):
        lid = self.lid
        gid = {}
        for g in self.groups:
            gid[g['idx']] = f'{lid}:g{g["idx"]:05d}'
        rows = []
        for x in keep:
            a = self.accts[x.acct]
            g = x.grp
            rows.append(dict(
                ledger_id=lid, account_id=a['account_id'], account_type=a['type'], currency='CAD',
                posted_date=x.date.isoformat(), amount=str(x.amt), raw_description=x.desc,
                row_id=x.rid, category=x.cat if x.cat is not None else 'Other', guide_mappable=x.cat is not None,
                biz_class='internal_transfer' if g and x.pair_type in INTERNAL_PAIRS else x.biz, payee_id=x.payee['payee_id'],
                stream_id=x.stream, pair_group_id=gid[g['idx']] if g else None, pair_type=x.pair_type if g else None,
                pair_legs=2 if g else None, pair_delta=str(g['delta']) if g else None,
                reversal_of=x.reversal_of.rid if x.reversal_of is not None and x.reversal_of.rid else None,
                refund_of=x.refund_of.rid if x.refund_of is not None and x.refund_of.rid else None,
                decoy_of=gid[x.decoy_of['idx']] if x.decoy_of else None, personal=bool(x.personal), ev=x.ev,
                split=self.split, archetype=self.aid, profile=a['profile']))
        meta = dict(ledger_id=lid, parent=None, archetype=self.aid, kind=self.kind, split=self.split, months=self.n_months,
                    start=self.start.isoformat(), end=self.end.isoformat(), province=self.prov, city=self.city, entity=self.entity,
                    accounts=[dict(account_id=a['account_id'], type=a['type'], profile=a['profile'], lang=a['lang'], imported=a['imported'])
                              for a in self.accts.values() if a['id'] != '_ext'],
                    payroll_mode=self.payroll_mode, owner_mode=self.owner_mode, gst_freq=self.gst_freq, inst_mode=self.inst_mode,
                    card_mode=self.card_mode, loc=self.loc, rows=len(rows), decoys=self.decoys, shocks=self.shocks,
                    skipped_slots=self.skipped, guide_slot_mismatch=self.guide_mismatch, card_statements=self.statements,
                    pair_groups=len(self.groups), version=VERSION)
        return meta, rows


def _dropout(meta: dict, rows: list[dict], seed: int) -> tuple[dict, list[dict]] | None:
    r = random.Random(int(sha(seed, meta['ledger_id'], 'dropout')[:12], 16))
    if r.random() >= .2:
        return None
    lid = meta['ledger_id'] + 'd'
    accts = [a for a in meta['accounts'] if a['imported']]
    others = [a for a in accts if a['type'] != 'chequing']
    mode = 'account' if others and r.random() < .5 else 'months'
    if mode == 'account':
        drop = r.choice(others)['account_id']
        rows2 = [x for x in rows if x['account_id'] != drop]
        detail = drop
    else:
        months = sorted({x['posted_date'][:7] for x in rows})
        k = min(len(months) - 1, r.randint(1, 3))
        gone = set(r.sample(months, k))
        rows2 = [x for x in rows if x['posted_date'][:7] not in gone]
        detail = sorted(gone)
    if not rows2:
        return None
    new = []
    for i, x in enumerate(rows2):
        y = dict(x)
        y['ledger_id'] = lid
        y['account_id'] = x['account_id'].replace(meta['ledger_id'], lid, 1)
        y['row_id'] = f'{lid}:{i:06d}'
        old = x['row_id']
        y['parent_row_id'] = old
        new.append(y)
    idmap = {x['parent_row_id']: x['row_id'] for x in new}
    for y in new:
        for k in ('reversal_of', 'refund_of'):
            y[k] = idmap.get(y[k]) if y[k] else None
        for k in ('pair_group_id', 'decoy_of'):
            if y[k]:
                y[k] = y[k].replace(meta['ledger_id'], lid, 1)
    m2 = dict(meta, ledger_id=lid, parent=meta['ledger_id'], rows=len(new), dropout=dict(mode=mode, detail=detail), card_statements=[],
              accounts=[dict(a, account_id=a['account_id'].replace(meta['ledger_id'], lid, 1)) for a in meta['accounts']])
    return m2, new


def build_ledger(index: int, seed: int, targets: dict | None = None):
    """Return (meta, rows, dropout) where dropout is None or (meta, rows) for the 20% dropout copy."""
    led = Ledger(index, seed, targets)
    keep = led.build()
    meta, rows = led.export(keep)
    return meta, rows, _dropout(meta, rows, seed)
