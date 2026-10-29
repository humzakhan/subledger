"""Versioned authored specificity and veto rules, frozen before rendering."""
from catv42_rules import *
from catv42_rules import veto as inherited_veto
from catv42_rules import nonbusiness as inherited_nonbusiness
from functools import lru_cache

@lru_cache(maxsize=4)
def _generic_taxonomy_names(leaves: tuple[str,...]) -> frozenset[str]:
    return frozenset(fold(k.replace('_',' ')) for k in leaves)

LEXICON=dict(LEXICON)
LEXICON.update({
 'taxi_or_ride_share_service':'taxi|taxis|cab|cabs|taxicab|uber|lyft|towncar|town car|limousine|limo|chauffeur',
 'public_transit_facility_or_service':'transit|transport en commun|stm|opus|presto|oc transpo|translink|compass|go transit|exo|rtc|mbta|mta|omny|bart|clipper|cta|ventra|wmata|smartrip',
 'parking':'parking|stationnement|impark|green p|indigo parking|precise parklink|spothero|parkmobile|honkmobile',
 'parking_lot':'parking lot|stationnement|impark|green p',
 'parking_garage':'parking garage|parking souterrain|stationnement etage',
 'toll_station':'toll|peage|407 etr|e zpass|ezpass|fastrak',
 'planetarium':'planetarium|planetario',
 'stadium_arena':'stadium|stade|arena|centre bell|scotiabank arena',
 'arts_and_crafts_space':'pottery painting|paint your own pottery|ceramic cafe|ceramique cafe|atelier ceramique|atelier de poterie|arts and crafts studio|art studio|atelier d art',
 'specialty_store':'jewelry|jewellery|jeweler|jeweller|bijouterie|liquor|wine shop|wine store|spirits store|saq|lcbo',
 'gaming_venue':'billiard|billiards|billard|pool hall',
})

NEW_RULES=('foods_wholesale','landmark_suffix','generic_name','institutional_pharmacy',
 'custom_printing_apparel','resto_lounge','burger_bar','vehicle_dealer','coffee_equipment',
 'guitar_workshop','hybrid_coffee_food','pottery_cafe','trademark_cleanup','specific_jewellery',
 'specific_liquor','specific_billiards','specific_fast_food','alternate_specificity','chain_canonical',
 'foods_without_retail_evidence','retail_host_tenant','printing_not_office_retail','packaging_not_office_retail',
 'ambiguous_generic_brand','canadian_city_region_mismatch','cross_split_brand_identity','chain_source_cap',
 'nonbusiness:street_only_direction','city_only_name','unidentified_location_name','education_not_attraction',
 'warehouse_membership_unsubstantiated')

FAST_FOOD_BRANDS={
 'popeyes':'popeyes','popeye s':'popeyes','a w':'a w','little caesars':'little caesars','little caesar s':'little caesars',
 'valentine':'valentine','burger king':'burger king','mcdonald s':'mcdonalds','mcdonalds':'mcdonalds',
 'kfc':'kfc','kentucky fried chicken':'kfc','wendy s':'wendys','wendys':'wendys',
 'taco bell':'taco bell','del taco':'del taco','dairy queen':'dairy queen','five guys':'five guys',
 'dave s hot chicken':'daves hot chicken','charleys cheesesteaks':'charleys cheesesteaks',
}

def food_brand(name: str,leaf: str,tax: dict) -> str|None:
    if tax['l3'][leaf]['l1']!='food_and_drink':return None
    t=fold(name)
    return next((brand for alias,brand in FAST_FOOD_BRANDS.items() if re.match(re.escape(alias)+r'(?:\b|$)',t)),None)

def clean_name(name: str) -> str:
    name=re.sub(r'(?<!\w)TM(?!\w)|[®™]',' ',name)
    return re.sub(r'\s+',' ',name).strip()

def token_truncate(name: str, limit: int) -> str:
    """Never split whitespace-delimited tokens, including complete hyphenated names."""
    if len(name)<=limit:return name
    tokens=name.split();kept=[]
    for token in tokens:
        if kept and len(' '.join([*kept,token]))>limit:break
        kept.append(token)
    while len(kept)>1 and kept[-1].casefold() in ('&','and','et','de','du','des','the'):
        kept.pop()
    return ' '.join(kept)

def additional_veto(name: str,leaf: str,tax: dict) -> str|None:
    t=fold(name)
    retail=phrase(t,'grocery|supermarket|supermarche|epicerie|retail|food market|marche alimentaire|store|magasin')
    if phrase(t,'foods|food') and phrase(t,'corp|corporation|inc|llc|distributor|distributors|wholesale') and not retail:return 'foods_wholesale'
    if tax['l3'][leaf]['l2']=='shopping.food_retail' and phrase(t,'foods|food') and not phrase(t,'grocery|groceries|supermarket|supermarche|epicerie|retail|market|marche|store|magasin|depot'):return 'foods_without_retail_evidence'
    if phrase(t,'stairs|stairway|trail|lookout|bridge|escalier|belvedere|sentier|pont'):return 'landmark_suffix'
    if re.fullmatch(r'(?:the |le |la )?(?:grocery store|restaurant|food store|cafe|coffee shop|pharmacy|pharmacie|epicerie|parking|stationnement)',t):return 'generic_name'
    generic={'the','le','la','grocery','groceries','food','foods','restaurant','cafe','coffee','shop','store','pharmacy','pharmacie','drugstore','drug','parking','stationnement','epicerie','supermarket','supermarche','market','marche','farmers','farmer','s','hardware','art','studio','liquor','jewellery','jewelry','taxi','transit','service','services','inc','llc','ltd'}
    if t and set(t.split())<=generic:return 'generic_name'
    if t in _generic_taxonomy_names(tuple(tax['l3'])):return 'generic_name'
    if t in ('standard','the standard'):return 'ambiguous_generic_brand'
    if tax['l3'][leaf]['l1']=='shopping' and phrase(t,'ifixandrepair|ubreakifix|phone repair|cell phone repair|computer repair|screen repair|repair service|reparation cellulaire|reparation telephone|auto care center|auto care centre|vision center|vision centre|bitcoin|crypto|atm'):return 'retail_host_tenant'
    if leaf=='warehouse_club_store' and not phrase(t,LEXICON['warehouse_club_store']):return 'warehouse_membership_unsubstantiated'
    if leaf=='office_supply_store' and phrase(t,'print marketing|print and marketing|printing|print centre|print center|imprimerie|impression'):return 'printing_not_office_retail'
    if leaf=='office_supply_store' and phrase(t,'packaging|emballage|food containers'):return 'packaging_not_office_retail'
    if leaf in ('golf_course','amusement_attraction','amusement_park') and phrase(t,'school|ecole|academy|academie'):return 'education_not_attraction'
    if leaf=='pharmacy_and_drug_store' and phrase(t,'long term care|ltc|institutional|institution|nursing|hospital|hopital|chronic|chronic care|chsld|care home|specialty pharmacy|specialite'):return 'institutional_pharmacy'
    if leaf=='fashion_and_apparel_store' and phrase(t,'print|printing|impression|imprimerie|screenprint|screen printing|embroidery|broderie|custom apparel'):return 'custom_printing_apparel'
    if leaf in ('auto_dealer','vehicle_dealer'):return 'vehicle_dealer'
    if leaf in ('coffee_shop','cafe') and phrase(t,'equipment|tuning|rentals|machines|repair|reparation'):return 'coffee_equipment'
    if leaf=='musical_instrument_and_pro_audio_store' and phrase(t,'build workshop|building workshop|guitar workshop|atelier lutherie'):return 'guitar_workshop'
    if leaf in ('coffee_shop','cafe') and phrase(t,'chinese restaurant|restaurant chinois|sushi|buffet'):return 'hybrid_coffee_food'
    if leaf in ('coffee_shop','cafe') and phrase(t,'ceramic cafe|ceramique cafe|pottery painting|paint your own pottery'):return 'pottery_cafe'
    if phrase(t,'resto lounge|resto bar|restaurant lounge') and leaf!='restaurant':return 'resto_lounge'
    if phrase(t,'burger') and phrase(t,'bar|pub|tavern|taverne') and leaf!='bar':return 'burger_bar'
    return None

def nonbusiness(name: str) -> str|None:
    reason=inherited_nonbusiness(name)
    if reason:return reason
    if re.fullmatch(r'.+\b'+STREET+r'\s+(?:n|s|e|w|ne|nw|se|sw|north|south|east|west|nord|sud|est|ouest)',fold(name)):
        return 'street_only_direction'
    return None

def veto(name: str,leaf: str,tax: dict) -> str|None:
    reason=nonbusiness(name)
    return ('nonbusiness:'+reason) if reason else additional_veto(name,leaf,tax) or inherited_veto(name,leaf,tax)

def source_veto(p: dict,tax: dict,aliases: dict) -> str|None:
    reason=veto(p['name'],p['l3'],tax)
    if reason:return reason
    t=fold(p['name'])
    if p.get('city') and t==fold(p['city']):return 'city_only_name'
    if re.search(r'&|/',p['name']) and not phrase(t,LEXICON.get(p['l3'],'')) and t not in aliases and not food_brand(p['name'],p['l3'],tax):
        return 'unidentified_location_name'
    return None

def refine(p: dict,tax: dict,mapping: dict) -> tuple[str,str|None]:
    t=fold(p['name']);leaf=p['l3'];cats=json.loads(p['source_category_labels']) if p.get('source_category_labels') else {}
    evidence=' '.join([cats.get('primary') or '',*(cats.get('alternates') or [])]).replace('_',' ')
    if food_brand(p['name'],leaf,tax):return 'fast_food_restaurant','specific_fast_food' if leaf!='fast_food_restaurant' else None
    specific=[
      ('specific_jewellery','jewelry|jewellery|jeweler|jeweller|bijouterie','specialty_store'),
      ('specific_liquor','liquor|wine shop|wine store|spirits store|saq|lcbo','specialty_store'),
      ('specific_billiards','billiard|billiards|billard|pool hall','gaming_venue'),
      ('resto_lounge','resto lounge|resto bar|restaurant lounge','restaurant'),
      ('burger_bar','bar|pub|tavern|taverne','bar'),
      ('pottery_cafe','ceramic cafe|ceramique cafe|pottery painting|paint your own pottery','arts_and_crafts_space')]
    for rule,words,new in specific:
        if rule=='specific_fast_food' and tax['l3'][leaf]['l1']!='food_and_drink':continue
        if rule=='burger_bar' and not phrase(t,'burger'):continue
        if rule in ('specific_jewellery','specific_liquor') and tax['l3'][leaf]['l1']!='shopping':continue
        if phrase(t,words) or (rule in ('specific_jewellery','specific_liquor','specific_billiards') and phrase(fold(evidence),words)):
            return new,rule if leaf!=new else None
    # Prefer an alternate's concrete existing leaf over a generic mapped leaf.
    if leaf in ('sport_or_fitness_facility','fashion_and_apparel_store','food_and_beverage_store','arts_and_entertainment','science_attraction','restaurant'):
        choices={mapping[c] for c in (cats.get('alternates') or []) if c in mapping and mapping[c] in tax['l3'] and mapping[c]!=leaf}
        supported=[l for l in choices if phrase(t,LEXICON.get(l,''))]
        if len(supported)==1:return supported[0],'alternate_specificity'
    return leaf,None

import json
