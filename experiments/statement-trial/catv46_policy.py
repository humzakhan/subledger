"""Frozen v4.6 public-identity corrections; no network or private input discovery."""
from __future__ import annotations

import re
import json
from pathlib import Path
from functools import lru_cache
from decimal import Decimal
from places_lookup import norm_key

VERSION = 'catv46-policy-1'
ADMIN = re.compile(r'\b(?:twp|township|county|district|charter|municipality|municipal|r\s*m|m\s*r\s*c|canton|comte|borough|arrondissement)\b', re.I)
BOROUGHS: dict[str, tuple[str, str]] = {}
for city, region, names in [
    ('Montréal','QC', 'Villeray|Pointe-aux-Trembles|Anjou|Saint-Laurent|Saint-Leonard|Lasalle|Lachine|Verdun|Outremont|Ahuntsic|Cartierville|Rosemont|Hochelaga|Montreal-Nord|Pierrefonds|Roxboro|Saint-Michel|Plateau Mont-Royal|Riviere-des-Prairies'),
    ('Québec','QC','Beauport|Charlesbourg|Sainte-Foy|Sillery|Loretteville|Val-Belair|Cap-Rouge|Les Rivieres|Saint-Roch|Sainte-Foy-Sillery-Cap-Rouge'),
    ('Toronto','ON','North York|Scarborough|Etobicoke|York|East York|Willowdale|The Beaches|Don Mills'),
    ('Ottawa','ON','Nepean|Kanata|Gloucester|Vanier|Orleans'),
    ('Laval','QC','Chomedey|Sainte-Dorothee|Laval-des-Rapides|Pont-Viau'),
    ('Longueuil','QC','Saint-Hubert|Greenfield Park'),
    ('Gatineau','QC','Hull|Aylmer'),
    ('Vancouver','BC','Kitsilano|Yaletown|Gastown'),
    ('New York','NY','Manhattan|Brooklyn|Queens|Staten Island|Bronx'),
]:
    for name in names.split('|'): BOROUGHS[norm_key(name)] = (city,region)

for city,region,names in [
    ('Montréal','QC',"Ahuntsic-Cartierville|Cote-des-Neiges-Notre-Dame-de-Grace|Cote-des-Neiges|Notre-Dame-de-Grace|Le Plateau-Mont-Royal|Le Sud-Ouest|L'Ile-Bizard-Sainte-Genevieve|Ile-Bizard|Sainte-Genevieve|Mercier-Hochelaga-Maisonneuve|Pierrefonds-Roxboro|Riviere-des-Prairies-Pointe-aux-Trembles|Rosemont-La Petite-Patrie|Ville-Marie|Villeray-Saint-Michel-Parc-Extension|Parc-Extension|St-Laurent|St-Leonard|Pointe-Saint-Charles|Saint-Henri|Hochelaga-Maisonneuve"),
    ('Québec','QC','La Cite-Limoilou|La Haute-Saint-Charles|Limoilou|Saint-Emile|Lac-Saint-Charles'),
    ('Toronto','ON','Yorkville|Rexdale|Downsview|Parkdale|Liberty Village|Bloor West Village|Leaside|The Junction|Weston|Agincourt'),
    ('Ottawa','ON','Stittsville|Barrhaven|Centretown|Byward Market'),
    ('Winnipeg','MB','Saint Boniface|St Boniface|Transcona|Saint Vital|St Vital'),
    ('Calgary','AB','Bowness|Forest Lawn|Kensington'),
    ('Edmonton','AB','Strathcona|Old Strathcona'),
]:
    for name in names.split('|'):BOROUGHS[norm_key(name)]=(city,region)

CITY_OVERRIDES = {norm_key(k):v for k,v in {
    'Gatineau':('Gatineau','QC'), 'Langley Twp':('Langley','BC'),
    'North Vancouver District':('North Vancouver','BC'),
    'Redford Charter Township':('Redford','MI'),
    'Black River-Matheson':('', ''), 'Parkland County':('', ''),
}.items()}

GENERIC = set(norm_key('the a an le la les de du des et and aux au restaurant restaurants cafe coffee shop store service services voyages travel grocery market pharmacy salon spa wellness center centre boutique bar grill pizza sushi japanese asian chinese thai vietnamese bangkok saigon').split())
CUISINES = {'japanese','asian','chinese','thai','vietnamese','bangkok','saigon','italian','mexican','korean','indian','cuisine','cuisines','restaurant'}
QSR = re.compile(r"\b(?:auntie anne\w*|subway|poulet rouge|sakura sushi express|mcdonald\w*|burger king|wendy\w*|taco bell|kfc|popeyes|pizza hut|domino\w*|little caesars|harvey\w*|a w|arby\w*|five guys|dairy queen|chick fil a|chipotle|qdoba|panda express|firehouse subs|jimmy john\w*|jersey mike\w*)\b")
COSMETIC = re.compile(r'\b(?:merle norman|sephora|ulta beauty|the body shop|bath body works|sally beauty)\b')
SHORT_BRANDS = [(re.compile(p),name) for p,name in [
    (r'^maxi\b','Maxi'),(r'^super c\b','Super C'),(r'^subway\b','Subway'),
    (r'^merle norman\b','Merle Norman'),(r'^sears hometown\b','Sears Hometown'),
]]
MERGES = {'market':'food_and_beverage_store','cloud_hosting':'software_subscription','pediatric_clinic':'primary_care_or_general_clinic',
          'rural_attraction':'zoo','superstore':'food_and_beverage_store'}
MERGE_REASONS = {
    'cloud_hosting':'Recurring hosted software resource; merge to software_subscription; exact cloud plan prices retained.',
    'event_venue':'Retained with >=200 train events from indexed places DB event-center source parents, local audited consumer rental purpose. Ambiguous Horton Events rejected.',
    'family_service':'Retained with >=200 train events from indexed places DB funeral-service source parents; do not mislabel funeral care as party planning.',
    'pediatric_clinic':'Primary outpatient physician care is a primary_care_or_general_clinic.',
    'rural_attraction':'Only source is petting_zoo: use evidenced zoo sibling.',
    'superstore':'Only Winn-Dixie source is food/liquor retail: food_and_beverage_store.',
}

def city_policy(city: str, region: str, country: str, localities: dict[str,set[str]]) -> tuple[str,str,str]:
    key=norm_key(city)
    if country=='CA' and key in BOROUGHS and region==BOROUGHS[key][1]:
        city,region=BOROUGHS[key]; key=norm_key(city)
    elif country=='US' and region=='NY' and key in BOROUGHS and BOROUGHS[key][1]=='NY':
        city,region=BOROUGHS[key]; key=norm_key(city)
    if key in CITY_OVERRIDES:
        city,fixed=CITY_OVERRIDES[key];region=fixed or region;key=norm_key(city)
    if ADMIN.search(key):
        # County names do not identify a postal town. Unverified administrative
        # forms are omitted rather than mechanically converting them to a city.
        return '',region,'administrative locality omitted'
    if not key or len(key)>45 or re.search(r'\d|[,/]|\b(?:street|road|avenue|boulevard|canada|usa)\b',key):
        return '',region,'unreliable locality omitted'
    if region.lower() not in localities.get(key,set()):
        return '',region,'unverified city-region pair omitted'
    return city,region,'localities pair; explicit parent map where applicable'

def clean_display(name: str) -> str | None:
    text=re.split(r'\s+[-–—/]\s+|[|~]',name,1)[0]
    text=re.sub(r'\b(?:Japanese/Asian|Chinese/Thai|Asian/Japanese)\s+Grocery\s+Store\b','',text,flags=re.I)
    # Fused unrelated storefronts are not identifiable consumer payees.
    if re.search(r'\b(?:amazon counter|amazon hub|pickup location)\b',text,re.I):return None
    if '/' in text:
        parts=text.split('/')
        if norm_key(parts[-1]) in norm_key(parts[0]).split():text=parts[0]
        else:return None
    text=re.sub(r'\s+',' ',text).strip(' -/.,')
    key=norm_key(text)
    for pattern,short in SHORT_BRANDS:
        if pattern.search(key):text=short;break
    text=re.sub(r'\s+\b(?:de|du|des|of|the|and|et|a|au|aux|d)\b$','',text,flags=re.I).strip()
    words=norm_key(text).split()
    if not words or set(words)<=GENERIC:return None
    if len(words)>1 and all(w in CUISINES for w in words):return None
    if len(words)!=len(set(words)):
        # Conservative rejection avoids doubled brand and descriptor fragments.
        return None
    return text

def source_category(p: dict) -> str:
    import json
    raw=p.get('source_category_labels')
    return json.loads(raw).get('primary','unavailable:'+p['l3']) if raw else 'unavailable:'+p['l3']

def explicit_leaf(p: dict) -> str | None:
    key=norm_key(p['name']);cat=source_category(p)
    if COSMETIC.search(key):return 'personal_care_and_beauty_store'
    if QSR.search(key) or cat in ('fast_food_restaurant','pretzel_shop','sandwich_shop'):return 'fast_food_restaurant'
    if cat=='liquor_store':return 'specialty_store'
    if cat in ('grocery_store','supermarket','specialty_foods_store') or p['l3']=='market':return 'food_and_beverage_store'
    if cat=='appliance_store' or key.startswith('sears hometown'):return 'electronics_store'
    if cat in ('caterer','catering_service') or ('catering' in key and p['l3'] in ('coffee_shop','cafe','restaurant','casual_eatery')):return 'restaurant'
    if key=='chocolato' or cat in ('dessert_shop','chocolate_cafe'):return 'cafe'
    return p['l3']

def identity_reject(p: dict) -> str | None:
    key=norm_key(p['name'])
    if key=='the body shop' and p['l3'] in ('automotive_service','vehicle_service'):return 'dominant_brand_collision'
    if re.search(r'\b(?:blinds to go|window furnishing)\b',key):return 'unsupported_furnishings_sibling'
    if re.search(r'\b(?:arena|arenas|stadium|stade)\b',key) and p['l3'] in ('stadium_arena','skating_rink','sports_complex','sport_or_fitness_facility','sport_or_recreation_club'):
        return 'no_sourced_consumer_admission'
    if p['l3'] in ('stadium_arena','sports_complex','event_venue') and not p.get('v46_consumer_service_evidence'):
        return 'no_sourced_consumer_admission'
    return None

CAPS = {'restaurant':'95','fast_food_restaurant':'42','casual_eatery':'48','cafe':'32',
        'family_service':'5000','event_venue':'1200',
        'coffee_shop':'22','non_alcoholic_beverage_venue':'22','smoothie_juice_bar':'20',
        'personal_or_beauty_service':'95','second_hand_store':'48','fitness_studio':'38',
        'skating_rink':'28','swimming_pool':'25','sport_or_fitness_facility':'45',
        'theatre_venue':'95','music_venue':'90','planetarium':'32','zoo':'55','aquarium':'55',
        'amusement_attraction':'50','arts_and_crafts_space':'65'}

@lru_cache(maxsize=1)
def leaf_tickets() -> dict:
    return json.loads(Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6/contracts/tickets.json').read_text())

def amount_cap(p: dict, ranges: dict) -> Decimal:
    leaf=p['l3'];spec=leaf_tickets();ceiling=CAPS.get(leaf,spec['leaves'][leaf]['max'])
    if p.get('ticket_tier')=='luxury' and leaf=='fashion_and_apparel_store':ceiling=spec['tiers']['luxury']['max']
    if p.get('ticket_tier')=='furniture' and leaf in ('hardware_home_and_garden_store','specialty_store'):ceiling=spec['tiers']['furniture']['max']
    cap=min(Decimal(ceiling),Decimal(ranges[leaf]['max']));key=norm_key(p['name']);category=source_category(p)
    if leaf in ('restaurant','fast_food_restaurant','casual_eatery') and (category=='pizza_restaurant' or re.search(r'\b(?:pizza|pizzeria|pizzaria)\b',key)):cap=min(cap,Decimal('62'))
    if leaf in ('restaurant','casual_eatery') and (category=='steakhouse' or re.search(r'\bsteak',key)):cap=min(cap,Decimal('115'))
    if category=='nail_salon' or re.search(r'\b(?:nail|nails|ongles|manicure)\b',key):cap=min(cap,Decimal('85'))
    if category=='yoga_studio' or re.search(r'\byoga\b',key):cap=min(cap,Decimal('35'))
    return cap
