"""V4.3 policy plus nonconsumer veto and conservative listing cleanup."""
from catv43_rules import *
from catv43_rules import source_veto as prior_source_veto
from normalize import repair

NONCONSUMER=r'\b(?:support cent(?:er|re)|head office|headquarters|corporate|holdings?|cardlock|fleet station|siege social|distribut(?:ing|or|ors|ion)|wholesale|warehous(?:e|ing)|offices?|administration|administrative|transit union|transit division|transit district \d+|bus facility|coming soon|opening soon)\b'
LISTING=r'\b(?:unofficial|permanently|temporarily closed|closed|open|coming soon|opening soon|pickup and delivery)\b|\|.*\b(?:wic|store)\b|\b(?:superstore louie|boulevard ja|atn ma|n\.? reading)\b|\s+-\s+[^|]*(?:sushi|steak|japanese|cuisine)|~|\bon .+ app\b'
NEW_RULES=(*NEW_RULES,'universal_nonconsumer','listing_artifact','brand_region','nonleaf','identity_conflict','llm_drop','llm_invalid','nonconsumer_professional_property_scope','unsupported_transit_fare')

def nonconsumer(name: str) -> bool:
    text=fold(name)
    if phrase(text,'costco|sam s club|wholesale club|club entrepot'):
        text=re.sub(r'\b(?:wholesale|warehouse)\b','',text)
    return bool(re.search(NONCONSUMER,text))

def artifact(name: str) -> bool:
    return bool(re.search(LISTING, name, re.I))

def display_clean(name: str, city: str='') -> str:
    text=clean_name(repair(name)).split('|',1)[0].split('~',1)[0]
    text=re.sub(r'\b(?:PERMANENTLY CLOSED|TEMPORARILY CLOSED|UNOFFICIAL|CLOSED|OPEN|Pickup and Delivery)\b','',text,flags=re.I)
    text=re.sub(r'\s+-\s+.*\b(?:Sushi|Steak|Japanese|Cuisine|Chinese|Italian|Mexican)\b.*$','',text,flags=re.I)
    text=re.sub(r'\s+on\s+.+?\s+App\b.*$','',text,flags=re.I)
    # Keep the real banner lexeme; remove franchisee and locality suffixes.
    m=re.search(r'\bNO\s?FRILLS\b',text,re.I)
    if m:text=m.group(0)
    if city:text=re.sub(r'\s+'+re.escape(city)+r'(?:\s+[A-Z])?$','',text,flags=re.I)
    return re.sub(r'\s+',' ',text).strip(' -')

def source_veto(p: dict,tax: dict,aliases: dict) -> str|None:
    from catv46_policy import source_category
    if p['l3']=='food_and_beverage_store' and (source_category(p)=='liquor_store' or re.search(r'\b(?:liquor|lcbo|saq|wine and spirits|beer store|beer shop)\b',fold(p['name']))):return 'alcohol_source_not_groceries'
    if p['l3']=='public_transit_facility_or_service':
        return 'unsupported_transit_fare'
    if p['l3'] in ('building_or_construction_service','real_estate_service','b2b_service','b2b_transportation_and_storage_service','wholesaler'):
        return 'nonconsumer_professional_property_scope'
    if nonconsumer(p.get('source_name_v43',p['name'])):return 'universal_nonconsumer'
    if artifact(p['name']):return 'listing_artifact'
    return prior_source_veto(p,tax,aliases)

def valid_leaves(tax: dict) -> set[str]:
    ancestors=set(tax['l1'])|set(tax['l2'])|{k.split('.')[-1] for k in tax['l2']}
    from catv46_policy import MERGES
    return set(tax['l3'])-ancestors-set(MERGES)
