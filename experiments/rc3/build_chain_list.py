"""Compile experiments/rc3/chain_list_src/*.txt into chain_list.jsonl (rc3 step 6b).

Source line grammar: `#<category> <CA|US|CAUS>` section header, then `Brand[*][|VARIANT;VARIANT]`
(a trailing `*` on the brand marks it ambiguous). Duplicate brands merge (variants and countries
unioned, ambiguity OR-ed, first category wins). World knowledge only; no real data. The output is
generated once and must not be edited after its CV hit rate is seen.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATEGORIES = (
    'income', 'internal_transfer', 'credit_card_payment', 'groceries', 'dining_coffee',
    'transportation', 'fuel', 'shopping_retail', 'housing', 'utilities_telecom',
    'subscriptions_software', 'entertainment', 'travel', 'health_pharmacy', 'personal_care',
    'education', 'insurance', 'fees_interest', 'government_taxes', 'gifts_donations',
    'professional_services', 'cash_atm', 'other')
COUNTRY = {'CA': ['CA'], 'US': ['US'], 'CAUS': ['CA', 'US']}
# Generic placeholders written during drafting that are not real brands/merchants.
DROP = {
    'ontario gas station', 'subway canada', 'mcdonalds canada', 'starbucks canada', 'tim hortons express',
    'mr mikes steakhousecasual', 'chick-fil-a mobile', 'panera mobile', 'tim hortons bakery',
    'real canadian superstore fuel', 'telus optik tv subscription', 'cbc news subscription',
    'lastpass premium', 'bumble boost', 'tinder gold', 'microsoft store subs', 'peacock premium',
    'sports bar canada', 'brewery taproom', 'board game cafe', 'museum admission', 'cineplex rec room bowling',
    'cineplex starburst', 'zone entertainment', 'playground arcade', 'sports bar canada',
    'pharmacie jean coutu familiprix', 'rose pharmacie', 'pharmacie proxim', 'clinique proxim',
    'clinique dentaire', 'clinique medicale', 'clinique optique', 'dental centre', 'vision direct',
    'orthopedic appliances', 'naturopathic clinic', 'chiropractor clinic', 'orthodontic clinic',
    'physiotherapy clinic', 'psychologue clinic', 'telehealth', 'rexall clinic', 'sally hansen',
    'pure aesthetics', 'nails studio', 'ongles', 'brow studio', 'dermatologie esthetique', 'pure spa',
    'cuts fitness', 'self-directed transfer', 'savings goal transfer', 'chequing cash',
    'wal-mart', 'dollar self storage', 'dollar value', 'peter jaeger', 'cashmere & silk', 'birchwood fashions',
    'pink salon', 'pizzeria gema', 'restaurant bouillon bilk', 'resto pub le cheval blanc', 'le cheval blanc',
    'pub saint-paul', 'pub ste-catherine', 'pub quartier latin', 'pub burger bar', 'bar le dep',
    'bar le boxer', 'les foufs', 'lollapalooza', 'bonnaroo', 'coachella', 'tomorrowland',
    'a&w us', 'rent a wreck canada', 'student transportation', 'interac parking', 'parkopedia',
    'societe de l assurance auto parking', 'nav canada parking', 'poste de peage a25',
    'aeroport parking yul', 'canadian border services', 'nav canada', 'via rail canada', 'via rail vacation',
    'canadian rockies travel', 'pearson driving', 'rosetta stone education', 'music lessons us',
    'wish.com', 'wayfair us', 'big lots us', 'carter s outlet', 'bath body', 'lids us', 'dick s house of sport',
    'rock bottom brewery', 'gordon biersch', 'yard house', 'yard house bar', 'buffalo wild wings bar',
    'topgolf swing suite', 'liquor barn', 'gamestop events', 'valve steam store', 'escape games canada',
    'cashback reward', 'dollar shave club', 'costco wholesale',
    'pop', 'copa', 'only', 'justice', 'express', 'garage', 'coach', 'cleo', 'wish', 'max', 'box', 'wave', 'sage',
    'spaces', 'monster', 'tile', 'bird', 'lime', 'bolt', 'spin', 'ro', 'wag', 'rh', 'brilliant', 'medium',
}
PREFER = {
    'rexall': 'health_pharmacy', 'giant tiger': 'shopping_retail', 'dollar general': 'shopping_retail',
    'dollar tree': 'shopping_retail', 'family dollar': 'shopping_retail', 'big lots': 'shopping_retail',
    'pearle vision': 'health_pharmacy', 'lenscrafters': 'health_pharmacy', 'warby parker': 'health_pharmacy',
    'goodlife fitness': 'personal_care', 'dave buster s': 'entertainment', 'chuck e cheese': 'entertainment',
    'walt disney world': 'entertainment', 'seaworld': 'entertainment', 'busch gardens': 'entertainment',
    'six flags': 'entertainment', 'salvation army': 'gifts_donations', 'h r block': 'professional_services',
    'turbotax': 'subscriptions_software', 'paypal transfer': 'other', 'turo': 'transportation',
}
FORCE_AMBIG = {
    'uber', 'amazon', 'costco', 'walmart', 'paypal transfer', 'shoppers drug mart', 'rexall', 'canadian tire',
    'target', 'giant tiger', 'dollarama', 'london drugs', 'best buy', 'staples', 'home depot', 'lowes',
    'circle k', '7-eleven', 'sobeys pharmacy', 'loblaws', 'instacart', 'amazon prime', 'apple services',
    'google play', 'app store', 'microsoft 365', 'steam', 'ymca', 'sams club', 'bjs wholesale club',
    'meijer', 'fred meyer', 'dollar general', 'dollar tree', 'family dollar', 'big lots', 'goodwill',
    'gopuff', 'hooters', 'dave & busters', 'chuck e cheese', 'hard rock cafe', 'casinos',
}


def norm(text: str) -> str:
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    return text


def key(brand: str) -> str:
    return re.sub(r'[^a-z0-9]+', ' ', norm(brand).lower()).strip()


def main() -> int:
    merged: dict[str, dict] = {}
    conflicts: list[str] = []
    for path in sorted((HERE / 'chain_list_src').glob('*.txt')):
        category = country = None
        for number, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            line = raw.strip()
            if not line:
                continue
            if line.startswith('#'):
                category, country = line[1:].split()
                if category not in CATEGORIES or country not in COUNTRY:
                    raise SystemExit(f'{path.name}:{number}: bad header {line}')
                continue
            name, _, variants_raw = line.partition('|')
            name = name.strip()
            ambiguous = name.endswith('*')
            name = name.rstrip('*').strip()
            k = key(name)
            if not k or k in DROP:
                continue
            variants = [norm(v).upper().strip() for v in variants_raw.split(';') if v.strip()]
            variants.append(norm(name).upper())
            entry = merged.get(k)
            if entry is None:
                entry = merged[k] = {'brand': name, 'variants': [], 'category': category,
                                     'ambiguous': False, 'country': []}
            elif entry['category'] != category:
                conflicts.append(f'{name}: {entry["category"]} vs {category} ({path.name}:{number})')
                entry['ambiguous'] = True
                if k in PREFER:
                    entry['category'] = PREFER[k]
                continue
            for v in variants:
                if v and v not in entry['variants']:
                    entry['variants'].append(v)
            for c in COUNTRY[country]:
                if c not in entry['country']:
                    entry['country'].append(c)
            entry['ambiguous'] = entry['ambiguous'] or ambiguous or k in FORCE_AMBIG
    rows = list(merged.values())
    for row in rows:
        row['country'].sort()
        row['variants'] = row['variants'][:8]
    out = HERE / 'chain_list.jsonl'
    with out.open('w', encoding='utf-8', newline='\n') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    counts = Counter(r['category'] for r in rows)
    amb = Counter(r['category'] for r in rows if r['ambiguous'])
    assert len({key(r['brand']) for r in rows}) == len(rows)
    assert all(r['category'] in CATEGORIES for r in rows)
    print(len(rows), 'brands;', sum(r['ambiguous'] for r in rows), 'ambiguous')
    for c in CATEGORIES:
        print(f'{c}\t{counts.get(c, 0)}\t{amb.get(c, 0)}')
    for c in conflicts:
        print('CONFLICT', c, file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
