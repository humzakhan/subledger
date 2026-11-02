"""v7 vendor pools: Overture per-province cache (DuckDB), lexicon, fictional person names, canonical groups.

Fictional/public inputs only. Overture is read through DuckDB with column projection and cached per
province under F:/projects/finance-models-data/v7/cache/. Group split sides come from a frozen salt, so
every build (any --seed) assigns the same canonical payee group to the same side.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v6'))
import gen  # noqa: E402  (v6 renderer, imported unchanged)

DATA = Path('F:/projects/finance-models-data')
CACHE = DATA / 'v7' / 'cache'
MAP = DATA / 'v6' / 'map' / 'overture_map.json'
LEXICON = HERE.parents[1] / 'data' / 'lexicon' / 'merchants-na-v5.A.jsonl'
OVERTURE = DATA / 'reference/places/raw/overture/2026-10-21.0/ca_us.parquet'
SPLIT_SALT = 'v7-split-1'          # frozen; independent of --seed
TEST_GROUP_SHARE = 12              # percent of canonical groups on the test side
POOL_VERSION = 'v7-pools-3'
PROVINCES = ['ON', 'QC', 'BC', 'AB', 'MB', 'SK', 'NS', 'NB', 'NL', 'PE', 'NT', 'YT', 'NU']
ALIASES = {'QUEBEC': 'QC', 'ONTARIO': 'ON', 'BRITISH COLUMBIA': 'BC', 'ALBERTA': 'AB', 'NOVA SCOTIA': 'NS',
           'NEW BRUNSWICK': 'NB', 'MANITOBA': 'MB', 'SASKATCHEWAN': 'SK', 'NEWFOUNDLAND AND LABRADOR': 'NL',
           'PRINCE EDWARD ISLAND': 'PE', 'YUKON': 'YT', 'NORTHWEST TERRITORIES': 'NT', 'NUNAVUT': 'NU'}
STOP = frozenset('LE LA LES THE DE DU DES AU AUX ET AND L D CAFE RESTAURANT BAR PIZZA STORE INC LTD LTEE LLC CORP CO ENR '
                 'CIE COMPANY LIMITED INCORPORATED ENTERPRISES SENC SARL'.split())


class _Loader(yaml.SafeLoader):
    """YAML 1.2-style booleans: only true/false (so the province key ON is not parsed as True)."""


_Loader.yaml_implicit_resolvers = {
    k: [(t, rx) for t, rx in v if t != 'tag:yaml.org,2002:bool'] for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
_Loader.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile(r'^(?:true|false)$'), list('tf'))


def load_yaml(path: Path) -> dict:
    return yaml.load(path.read_text(encoding='utf-8'), Loader=_Loader)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def canon_key(name: str) -> str:
    """Canonical payee group key: stopwords, legal suffixes and store numbers removed; first 2 tokens.

    Names sharing the 2-token prefix merge into one group. The merge is a pure prefix key, so it is not
    transitive beyond the key itself (no union-find chaining).
    """
    toks = [t for t in re.findall(r'[A-Z0-9]+', gen.folded(name)) if not t.isdigit() and t not in STOP]
    if not toks:
        toks = re.findall(r'[A-Z0-9]+', gen.folded(name))[:2]
    return ' '.join(toks[:2])


def side_of(key: str) -> str:
    h = int(sha(f'{SPLIT_SALT}:{key}')[:8], 16) % 100
    return 'test' if h < TEST_GROUP_SHARE else 'train'


def overture_keys() -> tuple[set[str], set[str]]:
    core, pers = set(), set()
    mp = json.loads(MAP.read_text(encoding='utf-8'))['map']
    cats = set()
    for f in sorted((HERE / 'archetypes').glob('*.yaml')):
        spec = load_yaml(f)
        for s in spec['slots']:
            core.update(s['src'].get('ov', []))
            if s['src'].get('personal_mix'):
                cats.update(s.get('cats', []))
    pers = {k for k, c in mp.items() if c in cats and c != 'EXCLUDE'}
    return core, pers - core


def build_overture_cache(force: bool = False) -> dict:
    import duckdb
    CACHE.mkdir(parents=True, exist_ok=True)
    meta_path = CACHE / 'meta.json'
    if meta_path.exists() and not force:
        return json.loads(meta_path.read_text(encoding='utf-8'))
    t0 = time.perf_counter()
    core, pers = overture_keys()
    keys = sorted(core | pers)
    con = duckdb.connect(config={'memory_limit': '3GB', 'threads': '4', 'preserve_insertion_order': 'false'})
    query = '''SELECT id, names.primary, taxonomy.primary, addresses[1].locality, addresses[1].region, brand.names.primary
        FROM read_parquet(?) WHERE addresses[1].country='CA' AND names.primary IS NOT NULL
        AND list_contains(?, taxonomy.primary)
        QUALIFY row_number() OVER (PARTITION BY addresses[1].region, taxonomy.primary ORDER BY hash(id))
                <= CASE WHEN list_contains(?, taxonomy.primary) THEN 1500 ELSE 400 END'''
    mp = json.loads(MAP.read_text(encoding='utf-8'))['map']
    by_prov: dict[str, list] = defaultdict(list)
    cur = con.execute(query, [str(OVERTURE), keys, sorted(core)])
    street = re.compile(r'^\d+[A-Z]?\s')
    suffix = re.compile(r'(DR|ST|AVE|RD|BLVD|CRES|CRT|CT|LANE|WAY|HWY)\.?$')
    kept = dropped = 0
    while batch := cur.fetchmany(8192):
        for oid, name, tax, city, region, brand in batch:
            f = gen.folded(name).strip()
            if street.match(name.strip()) or suffix.search(f) or len(re.findall('[A-Z]', f)) < 3:
                dropped += 1
                continue
            if mp.get(tax) == 'Fuel' and re.search('CAFE|RESTAURANT|PIZZA|BISTRO|BAR|GRILL', f):
                dropped += 1
                continue
            prov = (region or '').upper().removeprefix('CA-')
            prov = ALIASES.get(prov, prov)
            if prov not in PROVINCES:
                continue
            by_prov[prov].append([oid, name, tax, city or '', brand or '', canon_key(brand or name)])
            kept += 1
    con.close()
    counts = {}
    for prov in PROVINCES:
        rows = sorted(by_prov.get(prov, []), key=lambda r: r[0])
        (CACHE / f'ov_{prov}.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
        counts[prov] = len(rows)
    meta = dict(version=POOL_VERSION, overture=str(OVERTURE), overture_size=OVERTURE.stat().st_size, map_sha256=file_sha(MAP),
                keys=len(keys), kept=kept, dropped=dropped, per_province=counts, seconds=round(time.perf_counter() - t0, 1))
    meta_path.write_text(json.dumps(meta, indent=1), encoding='utf-8')
    build_lex_regions()
    return meta


# ---------------------------------------------------------------- runtime pools (lazy, per process)
_OV: dict[str, dict] = {}
_LEX: dict | None = None
_MAP: dict | None = None


def category_map() -> dict:
    global _MAP
    if _MAP is None:
        _MAP = json.loads(MAP.read_text(encoding='utf-8'))['map']
    return _MAP


def province_pool(prov: str) -> dict:
    """{'by_key': {taxonomy: [place]}, 'cities': [(city, n)], 'groups': {...}} for one province."""
    if prov in _OV:
        return _OV[prov]
    rows = json.loads((CACHE / f'ov_{prov}.json').read_text(encoding='utf-8'))
    mp = category_map()
    by_key: dict[str, list] = defaultdict(list)
    city_n: dict[str, int] = defaultdict(int)
    chain_n: dict[str, int] = defaultdict(int)
    for r in rows:
        chain_n[r[5]] += 1
    side_cache: dict[str, str] = {}
    for oid, name, tax, city, brand, key in rows:
        side = side_cache.get(key) or side_cache.setdefault(key, side_of(key))
        # compact tuple: (id, name, city, brand, group, side, weight, tax); dicts are built on pick
        by_key[tax].append((oid, name, city, brand, key, side, chain_n[key] ** .5, tax))
        if city:
            city_n[city] += 1
    cities = sorted(city_n.items(), key=lambda kv: (-kv[1], kv[0]))[:60]
    _OV[prov] = dict(by_key=dict(by_key), cities=cities)
    return _OV[prov]


REGION_KEYS = {
    'QC': ('PROMUTUEL', 'DESJARDINS', 'BENEVA', 'CAPITALE', 'SSQ', 'PERSONNELLE', 'HYDRO QU', 'ENERGIR', 'VIDEOTRON', 'FIZZ', 'TELEBEC',
           'CEGEP', 'UQ', 'UNIVERSITE', 'COMMISSION SCOLAIRE', 'STM', 'RTC', 'RTL', 'STL', 'STO', 'STS', 'ARTM', 'EXO', 'BIXI', 'COMMUNAUTO',
           'JEAN COUTU', 'PHARMAPRIX', 'UNIPRIX', 'FAMILIPRIX', 'BRUNET', 'PROXIM', 'SAAQ', 'MONTREAL', 'QUEBEC', 'SHERBROOKE', 'LAVAL',
           'LONGUEUIL', 'GUZZO', 'EVENKO', 'ALOUETTES', 'CANADIENS', 'RONDE', 'TREMBLANT', 'ORFORD', 'BROMONT', 'SAUVEUR', 'MASSIF', 'IGA',
           'METRO', 'MAXI', 'PROVIGO', 'SUPER C', 'RONA', 'BMR', 'REMBOURSEMENT', 'HARNOIS'),
    'ON': ('TORONTO', 'ONTARIO', 'OTTAWA', 'BRAMPTON', 'HAMILTON', 'WATERLOO', 'GUELPH', 'LONDON HYDRO', 'OAKVILLE', 'BURLINGTON', 'DURHAM',
           'PEEL', 'GRAND RIVER', 'HYDRO ONE', 'ALECTRA', 'ENBRIDGE', 'MIWAY', 'TTC', 'GO TRANSIT', 'PRESTO', 'UP EXPRESS', 'ELEXICON', 'ENOVA',
           'YRT', 'OC TRANSPO', 'HUMBER', 'SENECA', 'SHERIDAN', 'CENTENNIAL', 'ALGONQUIN', 'CONESTOGA', 'FANSHAWE', 'MOHAWK', 'TDSB', 'MLSE',
           'BLUE JAYS', 'MAPLE LEAFS', 'ROGERS CENTRE', 'CN TOWER', 'RIPLEY', 'SCIENCE NORTH', 'BLUE MOUNTAIN', '407', 'MCMASTER'),
    'BC': ('VANCOUVER', 'BC ', 'TRANSLINK', 'FORTISBC', 'ICBC', 'SIMON FRASER', 'VICTORIA', 'WHISTLER', 'GROUSE', 'EVO CAR', 'MODO', 'MOBI',
           'BCIT', 'PACIFIC BLUE', 'UBC', 'PNE'),
    'AB': ('CALGARY', 'EDMONTON', 'ALBERTA', 'ENMAX', 'EPCOR', 'ATCO', 'FORTISALBERTA', 'SAIT', 'NAIT', 'LAKE LOUISE', 'SUNSHINE', 'CO OP', 'CO-OP'),
    'SK': ('SASK', 'REGINA', 'SGI', 'SASKATOON'),
    'MB': ('MANITOBA', 'WINNIPEG', 'MPI'),
    'NS': ('HALIFAX', 'NOVA SCOTIA', 'DALHOUSIE', 'HERITAGE GAS', 'BAY FERRIES'),
    'NB': ('NB POWER', 'UNB', 'MONCTON', 'FREDERICTON'),
    'NL': ('NEWFOUNDLAND', 'MEMORIAL'),
    'PE': ('MARITIME ELECTRIC',),
}
# Regional chains absent from Overture that span several provinces (fallback would otherwise allow them everywhere).
REGION_MULTI = {'LAWTONS': ['NB', 'NL', 'NS', 'PE']}
# Lexicon entries that make no sense on a business ledger's business accounts (personal-use slots keep them).
DENY_BUSINESS = re.compile(r'\b(PET|PETS|PAWS|PETSECURE|TRUPANION|TUGO|MEDIPAC|ALLIANZ GLOBAL|POLICYME|LEMONADE|HIPPO|HUMANIA|'
                           r'FORESTERS|IKON|SKI|RESORT|ZOO|AQUARIUM|CINEPLEX|CINEMA|ROBLOX|STEAM|EPIC GAMES|BLIZZARD|MUSEUM)\b')


def _regional(brand: str, key: str, regions: dict) -> list | None:
    present = regions.get(key)
    if present:
        return present if len(present) <= 5 else None
    f = gen.folded(brand)
    for kw, provs in REGION_MULTI.items():
        if re.search(r'(?<![A-Z])' + kw + r'(?![A-Z])', f):
            return list(provs)
    for prov, kws in REGION_KEYS.items():
        for kw in kws:
            if re.search(r'(?<![A-Z])' + re.escape(kw.strip()) + r'(?![A-Z])', f):
                return [prov]
    if brand != brand.encode('ascii', 'ignore').decode():
        return ['QC']
    return None


def build_lex_regions() -> dict:
    keys = set()
    with LEXICON.open(encoding='utf-8') as f:
        for line in f:
            keys.add(canon_key(json.loads(line)['brand']))
    out: dict[str, set] = defaultdict(set)
    for prov in PROVINCES:
        for r in json.loads((CACHE / f'ov_{prov}.json').read_text(encoding='utf-8')):
            if r[5] in keys:
                out[r[5]].add(prov)
    res = {k: sorted(v) for k, v in sorted(out.items())}
    (CACHE / 'lex_regions.json').write_text(json.dumps(res), encoding='utf-8')
    return res


def lex_regions() -> dict:
    p = CACHE / 'lex_regions.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else build_lex_regions()


def lexicon() -> dict:
    """{guide category: [brand entry]}; entries carry canonical group and side."""
    global _LEX
    if _LEX is not None:
        return _LEX
    out: dict[str, list] = defaultdict(list)
    with LEXICON.open(encoding='utf-8') as f:
        for line in f:
            p = json.loads(line)
            if p.get('country') not in ('CA', 'US', 'NA', None):
                continue
            if len(re.findall('[A-Z]', gen.folded(p['brand']))) < 3:
                continue
            key = canon_key(p['brand'])
            toks = [x.rstrip(' #') for x in p.get('tokens', []) if x.rstrip(' #')]
            out[p['category']].append(dict(name=p['brand'], aliases=toks, category=p['category'], city='', province='',
                                           source='lexicon', group=key, side=side_of(key), tax=None, weight=15, country=p.get('country'),
                                           id='lex:' + key))
    reg = lex_regions()
    for ents in out.values():
        for e in ents:
            e['provs'] = _regional(e['name'], e['group'], reg)
    _LEX = dict(out)
    return _LEX


def cache_state() -> dict:
    return json.loads((CACHE / 'meta.json').read_text(encoding='utf-8'))


# ---------------------------------------------------------------- fictional person names (not real people)
FIRST_EN = ('James Mary Robert Linda Michael Sarah David Karen Daniel Emily Matthew Laura Andrew Megan Joshua Kayla Ryan Amber '
            'Brandon Heather Justin Nicole Tyler Rachel Kevin Jessica Brian Melissa Eric Amanda Adam Stephanie Mark Lauren '
            'Scott Jennifer Greg Allison Paul Katie Derek Hannah Aaron Chloe Colin Erin Dylan Shannon Trevor Courtney Owen Leah '
            'Graham Fiona Gordon Wendy Neil Brenda Ross Tara Wade Holly Craig Dana Lyle Carla Glen Joan Brent Alison Cody '
            'Jill Todd Sheila Barry Lorna Clint Tamara Randy Gail Dean Marnie Curtis Pam Kyle Robyn Doug Cheryl Ian Bonnie').split()
FIRST_FR = ('Jean Marie Pierre Nathalie Luc Isabelle Michel Sylvie Andre Julie Marc Genevieve Francois Veronique Alain Caroline '
            'Jacques Sophie Denis Mylene Yves Chantal Guy Josee Claude Manon Rene Lucie Normand Johanne Gilles Brigitte '
            'Mathieu Audrey Samuel Catherine Olivier Marilou Simon Valerie Xavier Annick Etienne Sandrine Philippe Karine '
            'Gabriel Melanie Alexis Stephanie Antoine Renaud Benoit Lyne Raymond Monique Real Ginette Rejean Colette '
            'Maxime Emilie Vincent Camille Jonathan Laurence Charles Jessie Dominic Mireille Patrice Danielle Remi Hugo').split()
FIRST_OTHER = ('Wei Mei Jun Lin Hui Xin Ming Yan Li Ping Raj Priya Amit Anita Vikram Sunita Sanjay Neha Arjun Kavita Harpreet '
               'Gurpreet Manpreet Jasleen Balwinder Simran Rahul Pooja Imran Ayesha Omar Fatima Hassan Layla Ali Zainab '
               'Ahmed Yasmin Tariq Noor Khalid Samira Carlos Sofia Mateo Lucia Diego Valentina Luis Camila Jose Elena '
               'Mikhail Natasha Ivan Olga Dmitri Irina Andrei Katya Tomasz Agnieszka Piotr Magda Nguyen Linh Tuan Thu '
               'Minh Hoa Jin Soo Min Ji Hyun Eun Takeshi Yuki Kenji Aiko Kofi Ama Chidi Ngozi Tadesse Selam Maria Nikos '
               'Giorgos Eleni Luca Giulia Marco Chiara Joao Ana Pedro Ines Daniel Adriana').split()
LAST_EN = ('Smith Brown Wilson Campbell Anderson Thompson Taylor Walker Clark Murray Stewart Reid Fraser Ross Henderson '
           'Robertson MacDonald Cameron Graham Hamilton Johnston Kerr Gordon Hunt Morrison Mitchell Bell Watson Ferguson '
           'Harris Martin White Young King Wright Scott Green Baker Adams Nelson Carter Roberts Phillips Evans Turner '
           'Parker Collins Edwards Stevens Morgan Cooper Ward Cox Richardson Wood Bailey Hughes Foster Sanders Powell '
           'Long Patterson Hayes Price Bennett Gray James Watts Butler Simpson Fisher Dixon Hart Lawson Marsh Pratt '
           'Quinn Rowe Shaw Tate Vance Webb Yates Burke Doyle Flynn Gallagher Kelly Murphy Nolan OConnor Ryan Sullivan').split()
LAST_FR = ('Tremblay Gagnon Roy Cote Bouchard Gauthier Morin Lavoie Fortin Gagne Ouellet Pelletier Belanger Levesque Bergeron '
           'Leblanc Paquette Girard Simard Boucher Caron Beaulieu Cloutier Dube Poirier Fournier Lapointe Leclerc Lefebvre '
           'Poulin Thibault Desjardins Nadeau Martel Bernier Gosselin Dufour Demers Hebert Charbonneau Michaud Perron '
           'Savard Vachon Lachance Arsenault Doucet Gallant Landry Leger Melanson Richard Robichaud Comeau Theriault '
           'Aubin Brunet Chartrand Daigle Gervais Jolicoeur Labelle Marchand Pageau Rivard Sabourin Turcotte Valois').split()
LAST_OTHER = ('Wang Li Zhang Liu Chen Yang Huang Zhao Wu Zhou Singh Kaur Sharma Patel Gill Sandhu Dhillon Sidhu Brar Grewal '
              'Khan Ahmed Hussain Ali Malik Chaudhry Siddiqui Rahman Hashemi Haddad Nasser Farah Mohamed Abdi Garcia '
              'Hernandez Lopez Gonzalez Rodriguez Martinez Fernandez Silva Santos Costa Pereira Ivanov Petrov Kowalski '
              'Nowak Novak Kozlov Nguyen Tran Pham Le Kim Park Choi Lee Tanaka Sato Suzuki Okafor Adeyemi Mensah Tesfaye '
              'Papadakis Rossi Russo Bianchi Ferrari Esposito Kovacs Horvath Popescu Dimitrov Mazur Volkov').split()


def person_pool(rng: random.Random, n: int, province: str, lang: str) -> list[str]:
    """n distinct fictional full names (UPPER FIRST LAST). QC French-weighted; others EN/other mix."""
    out: list[str] = []
    seen: set[str] = set()
    fr_w = .6 if province == 'QC' else .18 if province == 'NB' else .03
    other_w = .28 if province in ('ON', 'BC', 'AB') else .15
    tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1
        u = rng.random()
        if u < fr_w:
            f, l = rng.choice(FIRST_FR), rng.choice(LAST_FR)
        elif u < fr_w + other_w:
            f, l = rng.choice(FIRST_OTHER), rng.choice(LAST_OTHER)
        else:
            f, l = rng.choice(FIRST_EN), rng.choice(LAST_EN)
        if rng.random() < .1:
            l = rng.choice(LAST_EN + LAST_FR + LAST_OTHER)
        name = gen.folded(f'{f} {l}')
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out



def place_dict(t: tuple, prov: str) -> dict:
    oid, name, city, brand, key, side, weight, tax = t
    return dict(id=oid, name=name, tax=tax, city=city, province=prov, brand=brand, group=key, side=side,
                category=category_map().get(tax, 'EXCLUDE'), source='overture', weight=weight)


if __name__ == '__main__':
    print(json.dumps(build_overture_cache(force='--force' in sys.argv), indent=1))
