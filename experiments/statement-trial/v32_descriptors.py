"""Fictional taxonomy-v0 identities; profile shapes never supply source words."""
from __future__ import annotations

import hashlib
import random
import math
import re
import string
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import replace
from collections import Counter
from functools import lru_cache

import gen2

MXN_LOCATIONS = (
    ('Ciudad de México', 'CDMX'), ('Guadalajara', 'JAL'), ('Monterrey', 'NL'),
    ('Puebla', 'PUE'), ('León', 'GTO'), ('Tijuana', 'BCN'), ('Mérida', 'YUC'),
    ('Querétaro', 'QRO'), ('Cancún', 'QROO'), ('Toluca', 'MEX'),
)

# Fixed, reviewed opaque billing identities. No generated letter strings and no
# category-specific naming rule is applied to these merchants.
OPAQUE_BRANDS = tuple(('''
ASHBRIDGE AURORA BAYFIELD BELLWETHER BIRCHWOOD BLUEBIRD BRIARVALE BRIGHTLANE
BROOKFIELD CANDLEWOOD CEDARVALE CLEARBROOK CLOVERDALE COPPERFINCH CORALBAY CRESTWOOD
DAWNLIGHT DEERFIELD DRIFTWOOD EAGLECREST EASTBROOK ELMHAVEN EVERGREEN FAIRHAVEN
FARADAY FERNDALE FIELDSTONE FIRELIGHT FOXHOLLOW GLENHAVEN GOLDENROD GREENBRIAR
GREYHAVEN HARBORLINE HAWTHORNE HAZELWOOD HEDGEROW HIGHLAND HILLSTONE HOLLOWAY
HONEYCOMB IVYBRIDGE JUNIPER KEYSTONE LAKEFRONT LANTERN LARKSPUR LAURELWOOD
LINDEN LONGMEADOW LUCIOLE MAPLEWOOD MARIGOLD MEADOWBROOK MERRIVALE MILLSTONE
MOONRISE MOSSWOOD NORTHWIND OAKHAVEN OAKRIDGE OCEANVALE ORCHARD OTTERVALE
OVERLAND PARKSTONE PEARLSTONE PINECONE PINEHURST PONDEROSA PRAIRIE PRIMROSE
QUAILRIDGE QUARTZLINE RAVENWOOD REDBERRY REDWOOD RIDGELINE RIVERBEND RIVERSTONE
ROSEWOOD ROWANFIELD SAGEBRUSH SANDSTONE SEABROOK SEAGLASS SEQUOIA SILVERLEAF
SKYWARD SNOWBERRY SOLSTICE SOUTHWIND SPARROWHILL SPRINGVALE STARLING STONEBRIDGE
STONEFIELD SUMMERSET SUNCREST SUNRISE SWEETBRIAR TAMARACK THISTLE TIMBERLINE
TRILLIUM TWINBROOK UPLAND VALERIAN VERDANT VIOLET WATERSHED WESTHAVEN
WESTWOOD WHITECAP WILDBERRY WILLOWDALE WINDERMERE WINTERGREEN WOODLAND YARROW
YELLOWBIRCH ARCADIA BOREALIS CARMINE DELPHINE EDELWEISS FABLE GALILEO
''').split())
OPAQUE_SURNAMES = tuple(('''
HARLOW RUSSELL PARKER BENNETT CARSON CARTER COLLINS DALTON ELLIOTT FLETCHER
GARNIER HAMILTON IRVING JENSEN KENDALL LAMBERT MOREAU NOLAN OLSEN PELLETIER
QUINN RENAUD SULLIVAN TREMBLAY UNDERWOOD VINCENT WALKER XAVIER YOUNG ZIMMERMAN
ARCHER BEAUMONT CHANDLER DESJARDINS EMERSON FONTAINE GAUTHIER HARRISON ISABEL
JEFFERSON KINGSLEY LEBLANC MITCHELL NEWTON OCONNOR PIERCE RICHARDS SINCLAIR
THOMPSON VILLENEUVE WALLACE YORK
''').split())
OPAQUE_ACRONYMS = ('ACV','BMC','CDL','DVP','EBC','FNC','GHL','HLC','IBC','JMV',
                   'KVC','LBC','MNV','NVC','OPC','PBL','QRC','RBG','SLC','TVC',
                   'UBC','VMC','WLC','XBC','YRC')

CHAIN_WORDS = ('ALDER', 'AMBER', 'ASPEN', 'BIRCH', 'CEDAR', 'CLOVE', 'CORAL', 'ELDER',
               'FERN', 'FINCH', 'FROST', 'GROVE', 'HAZEL', 'HERON', 'IVORY', 'JUNCO',
               'LARCH', 'LILAC', 'MAPLE', 'MEADOW', 'OLIVE', 'ORBIT', 'OTTER', 'PEARL',
               'PINE', 'QUAIL', 'RAVEN', 'REED', 'RIVER', 'ROBIN', 'ROWAN', 'WILLOW')


def _plausible_stem_pair(left: str, right: str) -> bool:
    """Reject compound names that pair opposite directional roots."""
    a, b = left.upper().replace(' ', ''), right.upper().replace(' ', '')
    opposites = (('NORTH', 'SOUTH'), ('EAST', 'WEST'), ('UPPER', 'LOWER'), ('HIGH', 'LOW'))
    return not any((x in a and y in b) or (y in a and x in b) for x, y in opposites)


def _compound(left: str, right: str) -> str | None:
    return f'{left.upper().replace(" ", "")}-{right.upper().replace(" ", "")}' if _plausible_stem_pair(left, right) else None


MERCHANT_STEM_POOL = tuple(dict.fromkeys(
    OPAQUE_BRANDS + OPAQUE_SURNAMES + tuple(
        _compound(left, right) for left in gen2.M_ADJ for right in gen2.M_NOUN
        if _plausible_stem_pair(left, right)) + tuple(
        _compound(left, right) for left in OPAQUE_BRANDS for right in gen2.M_NOUN
        if _plausible_stem_pair(left, right)) + tuple(
        _compound(left, right) for left in gen2.M_ADJ for right in OPAQUE_BRANDS
        if _plausible_stem_pair(left, right))))
CATEGORY_NAMES = dict(zip(VOCAB_KEYS := (
    'income', 'internal_transfer', 'credit_card_payment', 'groceries', 'dining_coffee',
    'transportation', 'fuel', 'shopping_retail', 'housing', 'utilities_telecom',
    'subscriptions_software', 'entertainment', 'travel', 'health_pharmacy', 'personal_care',
    'education', 'insurance', 'fees_interest', 'government_taxes', 'gifts_donations',
    'professional_services', 'cash_atm', 'other'), (
    'WORKS', 'RESERVE', 'PAYMENT', 'MARKET', 'COFFEE', 'TRANSIT', 'FUEL', 'RETAIL', 'HOMES',
    'ENERGY', 'SOFTWARE', 'THEATRE', 'AIR', 'PHARMACY', 'SALON', 'ACADEMY', 'SHIELD',
    'SERVICES', 'REVENUE', 'FOUNDATION', 'ADVISORY', 'ATM', 'COLLECTIVE'), strict=True))

# Each category has an authored fictional merchant/organization vocabulary.
VOCAB = {
    'income': ('Cloudlark Payroll', 'Orbit Studio Invoices', 'Maple Pension Services'),
    'internal_transfer': ('Own Account Transfer', 'Household Savings', 'Reserve Account'),
    'credit_card_payment': ('Fictiva Card Payment', 'Northstar Card Services', 'Household Autopay'),
    'groceries': ('Cedar Basket Market', 'Épicerie Renard Bleu', 'Prairie Pantry'),
    'dining_coffee': ('Café Hirondelle', 'Amber Spoon Bistro', 'Willow Coffee'),
    'transportation': ('Lakeside Transit', 'Vélo Horizon', 'Harbour Taxi'),
    'fuel': ('Silver Birch Fuel', 'Essence Boréale', 'Cobalt Service Station'),
    'shopping_retail': ('Foxglove Outfitters', 'Atelier Neige', 'Copper Finch Books'),
    'housing': ('Cedar Haven Rentals', 'Logis des Pins', 'Stonegate Mortgage'),
    'utilities_telecom': ('Polar Grid Energy', 'Réseau Azur', 'Cloudline Mobile'),
    'subscriptions_software': ('Streamly Media', 'Cloudlark Software', 'Orbit Workspace'),
    'entertainment': ('Cinéma Luciole', 'Frost Theatre', 'Lantern Arcade'),
    'travel': ('Alpine Sparrow Air', 'Auberge des Brumes', 'Seaglass Rail'),
    'health_pharmacy': ('Juniper Pharmacy', 'Clinique des Érables', 'Clearwater Dental'),
    'personal_care': ('Studio Lavande', 'Pinecrest Barber', 'Lotus Day Spa'),
    'education': ('Larch Learning', 'École des Cèdres', 'Aurora Courseware'),
    'insurance': ('Beacon Shield Insurance', 'Assurance Fictive', 'Evergreen Cover'),
    'fees_interest': ('Fictiva Account Services', 'Northstar Interest', 'Ledger Service Fee'),
    'government_taxes': ('Fictional Revenue Office', 'Service Fiscal Exemple', 'Civic Licensing'),
    'gifts_donations': ('Fondation Luciole', 'Maple Shelter Fund', 'Seabird Community Trust'),
    'professional_services': ('Blue Heron Accounting', 'Conseil Boréal', 'Granite Legal Studio'),
    'cash_atm': ('Fictiva ATM', 'Guichet Exemple', 'Household Cashpoint'),
    'other': ('Miscellany Works', 'Services Divers Exemple', 'Oddments Collective'),
}


@dataclass(frozen=True)
class Merchant:
    merchant_id: str
    clean_name: str
    merchant_type: str
    category_seed: str
    language: str
    city: str
    province: str
    category_opaque: bool = False
    minimum_visible: int = 1
    processor_class: str = 'ordinary'
    descriptor_stem: str = ''


def merchant_catalogue(rng: random.Random, n: int = 1104,
                       language_mix: Mapping[str, float] | str = 'bilingual') -> list[Merchant]:
    if not 46 <= n <= 100000:
        raise ValueError('merchant_count_bound')
    result = []
    opaque_indices = set()
    for category_index in range(len(VOCAB)):
        indices = list(range(category_index, n, len(VOCAB)))
        selected = sorted(indices, key=lambda i: hashlib.sha256(f'opaque:{i}'.encode()).digest())[:round(len(indices) * .55)]
        opaque_indices.update(selected)
    stem_order = sorted(range(n), key=lambda i: hashlib.sha256(f'merchant-stem:{i}'.encode()).digest())
    stem_rank = {index: rank for rank, index in enumerate(stem_order)}
    for i in range(n):
        category = tuple(VOCAB)[i % len(VOCAB)]
        rank = stem_rank[i]
        stem = MERCHANT_STEM_POOL[rank % len(MERCHANT_STEM_POOL)]
        if rank >= len(MERCHANT_STEM_POOL):
            stem += str(rank // len(MERCHANT_STEM_POOL) + 1)
        if '-' in stem:
            left, right = stem.split('-', 1)
            style = rank % 100
            visible_stem = f'{left}-{right}' if style == 0 else f'{left}{right}' if style < 10 else f'{left} {right}'
        else:
            visible_stem = stem
        # Most compounds are ordinary two-word or fused names; one percent
        # retain a conventional hyphen so the surface does not overuse them.
        name = f'{visible_stem} {CATEGORY_NAMES[category]}'
        opaque = i in opaque_indices
        if opaque:
            name = visible_stem
        type_hash = int.from_bytes(hashlib.sha256(f'processor-class:{i}'.encode()).digest()[:4], 'big')
        if category == 'dining_coffee':
            processor_class = 'restaurant' if type_hash % 2 == 0 else 'cafe'
        elif category in ('shopping_retail', 'groceries', 'health_pharmacy', 'personal_care', 'fuel') and type_hash % 2 == 0:
            processor_class = 'small_shop'
        elif category in ('shopping_retail', 'subscriptions_software', 'entertainment', 'travel',
                          'education', 'professional_services', 'gifts_donations') and type_hash % 3 == 0:
            processor_class = 'online_seller'
        else:
            processor_class = 'ordinary'
        lang = 'FR' if i % 4 == 0 else 'EN'
        city, province, *_ = rng.choice(gen2.QC if lang == 'FR' else gen2.CA)
        mid = hashlib.sha256(f'{i}:{name}'.encode()).hexdigest()[:20]
        result.append(Merchant(f'm-{mid}', name, category, category, lang, city, province, opaque,
                               processor_class=processor_class, descriptor_stem=visible_stem))
    prefixes = Counter(m.clean_name[:end] for m in result for end in range(1, len(m.clean_name) + 1))
    return [replace(m, minimum_visible=next((end for end in range(min(5,len(m.clean_name)), len(m.clean_name)+1)
                                            if prefixes[m.clean_name[:end]] == 1), len(m.clean_name))) for m in result]


HOLDOUT_FRACTION = '0.15'
NON_MERCHANT_CATEGORIES = frozenset(('income', 'internal_transfer', 'credit_card_payment', 'cash_atm'))


@lru_cache(maxsize=8)
def heldout_catalogue(seed: int, split: str | None = None) -> tuple[list[Merchant], set[str]]:
    """Reproducible public catalogue/holdout, independent of world sidecars."""
    import json
    from decimal import Decimal
    def key(*parts: object) -> int:
        return int.from_bytes(hashlib.sha256(json.dumps(parts, separators=(',', ':')).encode()).digest(), 'big')
    merchants = merchant_catalogue(random.Random(key(seed, 'merchants')))
    eligible = [m for m in merchants if m.category_seed not in NON_MERCHANT_CATEGORIES]
    count = round(Decimal(len(merchants)) * Decimal(HOLDOUT_FRACTION))
    selected = sorted(eligible, key=lambda m: key(seed, 'merchant-holdout', m.merchant_id))[:count]
    heldout_ids = {m.merchant_id for m in selected}
    # Canonicalization removes spacing and punctuation so fused, spaced, and
    # hyphenated spellings consume the same reserved stem token.
    def canonical(stem: str) -> str:
        return re.sub(r'[^A-Z0-9]', '', stem.upper())
    if split is None:
        return merchants, heldout_ids
    splits = ('train', 'val', 'test', 'ood_test')
    if split not in splits:
        raise ValueError('merchant_split_namespace')
    representatives = {}
    for stem in MERCHANT_STEM_POOL:
        token = canonical(stem)
        current = representatives.get(token)
        if current is None or (('-' in stem), len(stem), stem) < (('-' in current), len(current), current):
            representatives[token] = stem
    tokens = sorted((token for token in representatives if not _has_repeated_8gram(token)),
                    key=lambda token: key(seed, 'stem-namespace', token))
    block = len(tokens) // len(splits)
    if block < len(merchants):
        raise ValueError('merchant_split_namespace_capacity')
    named_by_split = {}
    for split_index, owner_split in enumerate(splits):
        group = sorted(merchants, key=lambda m: key(seed, 'split-stem-owner', owner_split, m.merchant_id))
        available = tokens[split_index * block:split_index * block + len(group)]
        named = []
        for merchant, token in zip(group, available):
            stem = representatives[token]
            if '-' in stem:
                left, right = stem.split('-', 1)
                style = key(seed, 'stem-style', owner_split, merchant.merchant_id) % 100
                visible = f'{left}-{right}' if style == 0 else f'{left}{right}' if style < 10 else f'{left} {right}'
            else:
                visible = stem
            name = visible if merchant.category_opaque else f'{visible} {CATEGORY_NAMES[merchant.category_seed]}'
            named.append(replace(merchant, clean_name=name, descriptor_stem=visible))
        named_by_split[owner_split] = named
    # Calculate minimum visible prefixes across every split's names, including
    # truncated and opaque forms. Thus no legal column cut can reveal a prefix
    # that belongs to a merchant in another split.
    prefixes = Counter(m.clean_name[:end] for group in named_by_split.values()
                       for m in group for end in range(1, len(m.clean_name) + 1))
    for owner_split, group in named_by_split.items():
        named_by_split[owner_split] = [
            replace(m, minimum_visible=next((end for end in range(min(5, len(m.clean_name)), len(m.clean_name) + 1)
                                             if prefixes[m.clean_name[:end]] == 1), len(m.clean_name)))
            for m in group]
    return named_by_split[split], heldout_ids


def normalized_descriptor(value: str) -> str:
    value = ''.join(c for c in unicodedata.normalize('NFD', value.upper()) if not unicodedata.combining(c))
    return ' '.join(value.split())[:256]


def _has_repeated_8gram(value: str) -> bool:
    seen = set()
    for index in range(max(0, len(value) - 7)):
        chunk = value[index:index + 8].upper()
        if any(char.isalnum() for char in chunk):
            if chunk in seen:
                return True
            seen.add(chunk)
    return False


PROCESSORS = ('SQ *', 'TST* ', 'PAYPAL *')
AMAZON_SHARE = .025
AMAZON_CODE_LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
AMAZON_CODE_DIGITS = '23456789'
PROCESSOR_BY_CLASS = {
    'restaurant': ('TST* ',),
    'cafe': ('SQ *',),
    'small_shop': ('SQ *',),
    'online_seller': ('PAYPAL *',),
}
STORE_LABELS = ('#', 'STORE ')
PROVINCE_CODES = frozenset(('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON',
                            'PE', 'QC', 'SK', 'YT'))
US_STATE_CODES = frozenset(('AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI',
                            'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI',
                            'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC',
                            'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT',
                            'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC'))
LOCATION_CODES = PROVINCE_CODES | US_STATE_CODES
US_LOCATIONS = (('BUFFALO', 'NY'), ('BURLINGTON', 'VT'), ('BOSTON', 'MA'),
                ('SEATTLE', 'WA'), ('PORTLAND', 'OR'), ('DETROIT', 'MI'),
                ('CHICAGO', 'IL'), ('MINNEAPOLIS', 'MN'), ('CLEVELAND', 'OH'),
                ('DENVER', 'CO'), ('PHOENIX', 'AZ'), ('SAN FRANCISCO', 'CA'),
                ('LOS ANGELES', 'CA'), ('TAMPA', 'FL'), ('NEW YORK', 'NY'))


def _rate(profile: Mapping, field: str, present: set[int], default: float) -> float:
    hist = profile.get(field, [])
    total = sum(item['n'] for item in hist)
    return sum(item['n'] for item in hist if set(item.get('codes', [])) & present) / total if total else default


def _draw_target(profile: Mapping, field: str, rng: random.Random, fallback: float) -> float:
    from world_calibration import numeric_draw
    value = numeric_draw(profile.get(field, []), rng)
    return fallback if value is None else value


def _store_number(rng: random.Random, profile: Mapping) -> str:
    """Return a conventional terminal/store identifier with sampled digit width."""
    width = max(2, min(5, round(_draw_target(profile, 'digit_run_length', rng, 4))))
    number = str(rng.randrange(10 ** (width - 1), 10 ** width))
    label = 'LOC ' if rng.random() < .01 else rng.choice(STORE_LABELS)
    return label + number


def _location(city: str, province: str, rng: random.Random) -> str:
    """Format an authored city with its standard province or state code."""
    province = province.upper().strip()
    if not city or province not in LOCATION_CODES:
        return ''
    city = ' '.join(city.upper().split())
    return rng.choice((f'{city} {province}', f'{city}, {province}'))


def _merchant_location(merchant: Merchant, currency: str) -> tuple[str, str]:
    """Assign stable fictional US or cross-border locations for USD rows."""
    if currency.upper() != 'USD':
        return merchant.city.upper(), merchant.province.upper()
    cross_border_key = hashlib.sha256((merchant.merchant_id + ':cross-border-canada').encode()).digest()
    cross_border = (merchant.category_seed != 'cash_atm'
                    and merchant.processor_class != 'online_seller'
                    and int.from_bytes(cross_border_key[:4], 'big') % 100 < 3)
    if cross_border:
        return merchant.city.upper(), merchant.province.upper()
    location_key = hashlib.sha256((merchant.merchant_id + ':us-location').encode()).digest()
    index = int.from_bytes(location_key[:4], 'big') % len(US_LOCATIONS)
    return US_LOCATIONS[index]


def _truncate_field(value: str, width: int, location_start: int | None = None) -> str:
    """Apply a sampled column limit without emitting a broken store identifier."""
    if len(value) <= width:
        return value.rstrip()
    cut = value[:width].rstrip(' ,;:/-')
    store = re.search(r'\s(?:#\d{2,5}|STORE \d{2,5}|LOC \d{2,5})(?:\s|,|$)', value)
    if store and store.start() < width < store.end():
        cut = value[:store.start()].rstrip()
    store_tail = re.search(r'\s(#|STORE|LOC)\s*(\d*)$', cut)
    if store_tail and not 2 <= len(store_tail.group(2)) <= 5:
        cut = cut[:store_tail.start()].rstrip()
    # If the fixed column boundary lands inside a two-letter province code,
    # keep the city text but never print a one-letter province fragment.
    province = re.search(r'(?:,\s*|\s+)([A-Z]{2})$', value)
    if province and province.start(1) < width < province.end(1):
        cut = value[:province.start(1)].rstrip(' ,')
    # Location tokens are tracked at append time. If the column cuts one,
    # retain a readable fragment only when it contains at least three letters;
    # a short fragment must not survive just because it resembles a state code.
    if location_start is not None and location_start < len(cut):
        visible_location = list(re.finditer(r'\S+', cut[location_start:]))
        if visible_location:
            last = visible_location[-1]
            token_start = location_start + last.start()
            token = last.group(0).rstrip(' ,;:/-')
            if sum(char.isalpha() for char in token) < 3:
                cut = cut[:token_start].rstrip(' ,;:/-')
    orphan = re.search(r'\s+([A-Z]{1,2})$', cut)
    if orphan and (orphan.group(1) not in LOCATION_CODES or
                   location_start is not None and orphan.start() >= location_start):
        cut = cut[:orphan.start()].rstrip()
        dangling_store = re.search(r'\s(?:#|STORE|LOC)\s*$', cut)
        if dangling_store:
            cut = cut[:dangling_store.start()].rstrip()
    return cut


def _clean_terminal_bank_reference(value: str) -> str:
    """Keep only complete, plausible references at fixed-width boundaries."""
    ref = re.search(r'\sREF(?:\s+(\d*))?$', value)
    if ref and (ref.group(1) is None or len(ref.group(1)) < 6):
        value = value[:ref.start()].rstrip()
    boilerplate = (r'(PAYMENT(?: THANK YOU| RECEIVED)?|PAIEMENT(?: - MERCI)?|'
                   r'PAYROLL|PAIE|VIREMENT(?: INTERAC)?|INTERAC|INTERNAL TRANSFER|'
                   r'TRANSFER TO OWN ACCOUNT|RETRAIT(?: GAB)?|ATM WITHDRAWAL)')
    terminal_number = re.match(r'^' + boilerplate + r'\s*#?\s*\d+\s*$', value)
    if terminal_number:
        value = terminal_number.group(1)
    return value.rstrip(' ,;:/-')


def _layout(value: str) -> tuple[int, ...]:
    codes = []
    for char in value:
        code = 0 if char.isalpha() else 1 if char.isdigit() else 2 if char.isspace() else 3
        if not codes or codes[-1] != code:
            codes.append(code)
    return tuple(codes)


def _template(names: tuple[str, ...], rng: random.Random, profile: Mapping,
              *, city: str = '', province: str = '', minimum: int = 1,
              processors: bool = True, bank_reference: bool = False,
              store_numbers: bool = True, city_location: bool = True) -> str:
    """Fit complete public templates to aggregate layouts, never synthesize words.

    A sampled layout is a selection target, not a character-writing recipe.
    Unattainable layouts retain the closest honest template.
    """
    from world_calibration import numeric_draw
    patterns = profile.get('patterns', [])
    target = rng.choices(patterns, [p['n'] for p in patterns])[0] if patterns else None
    target_codes = tuple(target['codes']) if target else ()
    target_length = _draw_target(profile, 'observed_field_width', rng, rng.choice((23, 25, 32, 40)))
    target_words = _draw_target(profile, 'descriptor_shape_words', rng, 4)
    # Conditional run lengths preserve padding without exposing source strings.
    target_space = [numeric_draw(hist, rng, integer=True) for code, hist in zip(target['codes'], target['lengths']) if code == 2] if target else []
    padding = max(1, min(16, int(max(target_space or [_draw_target(profile, 'whitespace_run_length', rng, 1)]))))
    digits_n = max(6 if bank_reference else 1, min(12, round(_draw_target(profile, 'digit_run_length', rng, 4))))
    digits = str(rng.randrange(10 ** (digits_n - 1), 10 ** digits_n))
    prefix_rate = _rate(profile, 'prefix', {1, 2, 3}, .25)
    digit_rate = _rate(profile, 'digit_run_present', {1}, .45)
    city_rate = _rate(profile, 'city_province_suffix', {1, 2}, .50)
    want_prefix, want_digits, want_city = (rng.random() < p for p in (prefix_rate, digit_rate, city_rate))
    candidates = []
    for index in range(96 if profile else 1):
        name = rng.choice(names)
        prefix = rng.choice(PROCESSORS) if processors and (want_prefix if index < 48 else rng.random() < .35) else ''
        value = prefix + name
        location_start = None
        if store_numbers and (want_digits if index < 48 else rng.random() < .5):
            value += (' REF ' + digits if bank_reference else ' ' + _store_number(rng, profile))
        if city_location and city and (want_city if index < 48 else rng.random() < .5):
            suffix = _location(city, province, rng)
            if suffix:
                location_start = len(value) + padding
                value += ' ' * padding + suffix
        width = max(len(prefix) + minimum, min(96, max(5, round(target_length))))
        ref = re.search(r'\sREF\s+\d{6,}$', value) if bank_reference else None
        if ref and width < len(value) and width > ref.start():
            # Never publish a partial REF token or a shortened reference number.
            value = value[:ref.start()].rstrip()
        else:
            value = _truncate_field(value, width, location_start)
        value = _clean_terminal_bank_reference(value)
        codes = _layout(value)
        shape_cost = (abs(len(codes) - len(target_codes)) + sum(a != b for a, b in zip(codes, target_codes))) if target else 0
        run_cost = 0
        if target and codes == target_codes:
            runs = re.findall(r'[^\W\d_]+|\d+|\s+|[^\w\s]+', value)
            for run, hist in zip(runs, target['lengths']):
                total = sum(item['n'] for item in hist)
                expected = sum((item['lo'] + item['hi']) * item['n'] / 2 for item in hist) / total if total else len(run)
                run_cost += abs(len(run) - expected) / 12
        cost = 5 * shape_cost + run_cost + abs(len(value) - target_length) / 5 + abs(len(value.split()) - target_words)
        cost += .4 * (bool(re.search(r'\d', value)) != want_digits)
        if _has_repeated_8gram(value):
            # Choose another bank-authored template or optional suffix layout.
            cost += 1_000_000
        candidates.append((cost, value))
    # Stable tie randomness comes only from the seeded, bounded candidate draw.
    return min(candidates, key=lambda item: item[0])[1]


def descriptor(merchant: Merchant, rng: random.Random, ctx: Mapping | None = None) -> str:
    """Select a bank surface; truncation cuts only at the end of the text."""
    ctx = ctx or {}
    profile = ctx.get('shape') or {}
    currency = str(ctx.get('currency', 'CAD')).upper()
    location_city, location_province = _merchant_location(merchant, currency)
    override = ctx.get('location_override')
    if isinstance(override, (tuple, list)) and len(override) == 2:
        # USD Canadian locations belong to stable merchant identities. A
        # per-purchase home/travel override cannot change that ownership.
        if currency != 'USD' or location_province in US_STATE_CODES and str(override[1]).upper() in US_STATE_CODES:
            location_city, location_province = str(override[0]).upper(), str(override[1]).upper()
    if merchant.category_seed == 'cash_atm':
        width = max(3, min(6, round(_draw_target(profile, 'digit_run_length', rng, 4))))
        reference = str(rng.randrange(10 ** (width - 1), 10 ** width))
        language = str(ctx.get('language', merchant.language)).upper()
        label = 'RETRAIT GAB' if language == 'FR' else 'ATM WITHDRAWAL'
        return _template((f'{label} {reference}',), rng, profile,
                         city=location_city, province=location_province,
                         minimum=len(label), processors=False, store_numbers=False,
                         city_location=True)
    if rng.random() < AMAZON_SHARE:
        code = [rng.choice(AMAZON_CODE_DIGITS), rng.choice(AMAZON_CODE_LETTERS),
                rng.choice(AMAZON_CODE_DIGITS), rng.choice(AMAZON_CODE_LETTERS),
                rng.choice(AMAZON_CODE_LETTERS), rng.choice(AMAZON_CODE_DIGITS),
                rng.choice(AMAZON_CODE_LETTERS), rng.choice(AMAZON_CODE_LETTERS),
                rng.choice(AMAZON_CODE_DIGITS)]
        return f'AMZN MKTP CA*{"".join(code)}'
    prefix_rate = _rate(profile, 'prefix', {1, 2, 3}, .10)
    options = PROCESSOR_BY_CLASS.get(merchant.processor_class, ())
    prefix_probability = min(.65, max(0.0, (prefix_rate - AMAZON_SHARE) / .23)) if options else 0.0
    prefix = rng.choice(options) if options and rng.random() < prefix_probability else ''
    allow_location = prefix != 'PAYPAL *' and merchant.processor_class != 'online_seller'
    allow_store = allow_location and (prefix != 'SQ *' or rng.random() < .01)
    display_name = merchant.clean_name.upper()
    if merchant.category_seed == 'dining_coffee' and not merchant.category_opaque:
        stem = merchant.descriptor_stem.upper() or display_name
        display_name = f'{stem} ' + ('COFFEE' if merchant.processor_class == 'cafe' else 'DINING')
    value = _template((prefix + display_name,), rng, profile,
                      city=location_city if allow_location else '',
                      province=location_province,
                      minimum=len(prefix) + merchant.minimum_visible,
                      processors=False, store_numbers=allow_store,
                      city_location=allow_location)
    if _has_repeated_8gram(value):
        # A rare stem can echo across the optional store/location tail. Keep
        # the stable merchant identity and render the ordinary name-only line.
        value = (prefix + display_name).rstrip()
        if _has_repeated_8gram(value):
            value = value[:len(prefix) + merchant.minimum_visible].rstrip()
    return value


def surface(name: str, rng: random.Random, profile: Mapping, split: str,
            identity: str = '', *, kind: str = '', merchant: Merchant | None = None,
            language: str = 'EN', account_currency: str = 'CAD') -> str:
    """Bank-authored text remains words, with optional terminal references.

    No character substitution, case scrambling, split marker or repeated fill.
    The split and opaque identity are deliberately absent from visible text.
    """
    value = re.sub(r'\bH\d{5,}\b', '', name.upper())
    value = ' '.join(value.split())
    names = (value,)
    minimum = 1
    if merchant and merchant.category_seed == 'cash_atm' and kind in ('purchase', 'cash', 'cash_withdrawal'):
        width = max(3, min(6, round(_draw_target(profile, 'digit_run_length', rng, 4))))
        reference = str(rng.randrange(10 ** (width - 1), 10 ** width))
        label = 'RETRAIT GAB' if language.upper() == 'FR' else 'ATM WITHDRAWAL'
        if account_currency.upper() == 'USD':
            location_index = int.from_bytes(hashlib.sha256((merchant.merchant_id + ':us-location').encode()).digest()[:4], 'big') % len(US_LOCATIONS)
            city, province = US_LOCATIONS[location_index]
        else:
            city, province = merchant.city.upper(), merchant.province.upper()
        return _template((f'{label} {reference}',), rng, profile, city=city,
                         province=province, minimum=len(label), processors=False,
                         store_numbers=False, city_location=True)
    if merchant and kind in ('refund', 'chargeback'):
        label = 'RETOUR ' if language.upper() == 'FR' else 'REFUND '
        names = (merchant.clean_name.upper(), label + merchant.clean_name.upper())
        # Keep the merchant visible even when the bank prefixes a refund label.
        minimum = merchant.minimum_visible + 7
    elif kind == 'card_payment':
        card_side = bool(re.search(r'\b(?:THANK YOU|RECEIVED)\b|PAIEMENT RE\u00c7U|PAIEMENT - MERCI', value))
        if card_side:
            names = (('PAIEMENT RE\u00c7U', 'PAIEMENT - MERCI') if language.upper() == 'FR'
                     else ('PAYMENT THANK YOU', 'PAYMENT RECEIVED'))
        else:
            names = (('PAIEMENT CARTE CR\u00c9DIT', 'PAIEMENT CARTE VISA', 'PAIEMENT CARTE MC')
                     if language.upper() == 'FR' else
                     ('AMEX PAYMENT', 'PAYMENT - TANGERINE MC', 'BILL PAYMENT VISA'))
        minimum = max(map(len, names))
    elif kind == 'interest':
        if 'EARNED' in value:
            names = (('INT\u00c9R\u00caT CR\u00c9DIT\u00c9', 'INT\u00c9R\u00caTS RE\u00c7US')
                     if language.upper() == 'FR' else ('INTEREST EARNED', 'INTEREST CREDIT'))
        else:
            names = (("FRAIS D'INT\u00c9R\u00caT", 'INT\u00c9R\u00caTS SUR ACHATS')
                     if language.upper() == 'FR' else ('INTEREST CHARGES', 'PURCHASE INTEREST'))
        minimum = max(map(len, names))
    elif kind == 'payroll':
        names = (('PAIE', 'DÉPÔT DE PAIE') if language.upper() == 'FR'
                 else ('PAYROLL', 'PAYROLL DEPOSIT', 'DIRECT DEPOSIT'))
    elif kind in ('cash', 'cash_withdrawal'):
        names = (('RETRAIT GAB', 'RETRAIT') if language.upper() == 'FR'
                 else ('ATM WITHDRAWAL', 'CASH WITHDRAWAL'))
        return _template(names, rng, profile, minimum=1, processors=False,
                         bank_reference=False, store_numbers=False, city_location=False)
    elif kind in ('transfer', 'fx_transfer'):
        names = (('VIREMENT INTERAC', 'VIREMENT ENTRE COMPTES') if language.upper() == 'FR'
                 else ('INTERAC E-TRANSFER', 'TRANSFER TO OWN ACCOUNT', 'INTERNAL TRANSFER'))
    elif kind == 'third_party_transfer':
        if 'OFF-STATEMENT' in value or 'OWN ACCOUNT' in value:
            names = (('VIREMENT VERS AUTRE COMPTE', 'TRANSFERT VERS COMPTE EXTERNE')
                     if language.upper() == 'FR' else
                     ('TRANSFER TO OWN ACCOUNT', 'TRANSFER TO EXTERNAL ACCOUNT'))
        else:
            names = (('VIREMENT INTERAC À TIERS', 'VIREMENT À UN PARTICULIER')
                     if language.upper() == 'FR' else
                     ('INTERAC E-TRANSFER TO PERSON', 'E-TRANSFER TO RECIPIENT'))
    elif kind in ('fee', 'fee_fx', 'nsf', 'reversal'):
        names = (('FRAIS DE COMPTE', 'FRAIS MENSUELS') if language.upper() == 'FR'
                 else ('ACCOUNT SERVICE FEE', 'MONTHLY ACCOUNT FEE'))
    elif kind == 'subscription':
        names = (('ABONNEMENT CLOUDLARK', 'PAIEMENT MENSUEL CLOUDLARK')
                 if language.upper() == 'FR' else
                 ('CLOUDLARK MONTHLY', 'CLOUDLARK SUBSCRIPTION'))
    if kind in ('transfer', 'fx_transfer', 'third_party_transfer'):
        # A bank-authored transfer phrase is indivisible: truncating its object
        # can leave a dangling "TO" or a one-letter recipient fragment.
        minimum = max(map(len, names))
    no_reference = kind in ('card_payment', 'interest', 'fee', 'fee_fx', 'nsf', 'reversal')
    return _template(names, rng, profile, minimum=minimum, processors=False,
                     bank_reference=not no_reference, store_numbers=not no_reference)
