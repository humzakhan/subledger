"""V4.4 universal veto, clean display and explicit sibling contract."""
from catv43_rules import *
from catv43_rules import source_veto as prior_source_veto
from catv43_rules import veto as prior_veto

NONCONSUMER=r'\b(?:support cent(?:er|re)|head office|headquarters|corporate|holdings?|cardlock|fleet station|siege social|distribut(?:ing|or|ors|ion)|wholesale|warehous(?:e|ing)|offices?|administration|administrative|transit union|transit division|transit district \d+|bus facility|coming soon|opening soon)\b'
LISTING=r'\b(?:unofficial|permanently|temporarily closed|closed|coming soon|opening soon)\b|\|.*\b(?:wic|store)\b|\b(?:superstore louie|boulevard ja|atn ma|n\.? reading)\b'
NEW_RULES=(*NEW_RULES,'universal_nonconsumer','listing_artifact','brand_region','l3_contradiction','generic_l2_without_specific_evidence','brand_display_cleanup','unsupported_transit_fare')

def nonconsumer(name: str) -> bool:
    text=fold(name)
    # Explicit membership-club names are the only warehouse/wholesale exemption.
    if phrase(text,'costco|sam s club|wholesale club|club entrepot'):
        text=re.sub(r'\b(?:wholesale|warehouse)\b','',text)
    return bool(re.search(NONCONSUMER,text))

def artifact(name: str) -> bool:
    return bool(re.search(LISTING,fold(name)))

def display_clean(name: str) -> str:
    text=clean_name(name)
    text=re.sub(r'\b(?:UNOFFICIAL|PERMANENTLY CLOSED|TEMPORARILY CLOSED|CLOSED)\b\s*[-:–]?','',text,flags=re.I)
    text=text.split('|',1)[0].strip()
    return re.sub(r'\s+',' ',text).strip(' -')

def veto(name: str,leaf: str,tax: dict) -> str|None:
    if nonconsumer(name):return 'universal_nonconsumer'
    if artifact(name):return 'listing_artifact'
    if leaf in ('cafe','coffee_shop') and phrase(fold(name),'catering|traiteur'):return 'l3_contradiction'
    return prior_veto(name,leaf,tax)

def source_veto(p: dict,tax: dict,aliases: dict) -> str|None:
    t=fold(p['name'])
    if nonconsumer(p.get('source_name_v43',p['name'])):return 'universal_nonconsumer'
    if tax['l3'][p['l3']]['l1']=='arts_and_entertainment' and p['l3']!='arts_and_crafts_space' and phrase(t,'school|academy|academie|instruction|lessons'):return 'education_not_attraction'
    if p['l3']=='fashion_and_apparel_store' and phrase(t,'convenience store|grocery|pharmacy'):return 'retail_category_contradiction'
    if p['l3']=='pharmacy_and_drug_store' and phrase(t,'admixture|infusion services'):return 'institutional_pharmacy'
    if p['l3']=='fashion_and_apparel_store' and phrase(t,'optical|optometry|optometrist|pearle vision'):return 'unsupported_optical_retail'
    if p['l3']=='gas_station' and phrase(t,'leasing|property management|real estate'):return 'nonconsumer_energy'
    reason=veto(p['name'],p['l3'],tax)
    return reason or prior_source_veto(p,tax,aliases)

CONTRACT={
 'coffee':'coffee/espresso/roastery/brulerie -> coffee_shop; cafe-only -> cafe; brand-specific NSI coffee category -> coffee_shop',
 'fuel':'retail gas_station canonical; fueling_station reserved explicit fleet/commercial non-retail, excluded by consumer-only scope',
 'restaurant':'fast-food/fast-casual known chains -> fast_food_restaurant; explicit counter/sandwich/casse-croute -> casual_eatery; other supported restaurant -> restaurant',
 'bar_lounge':'restaurant/restaurant lounge -> restaurant; tavern/pub/bar-and-grill -> bar; lounge only without restaurant/bar evidence',
 'bakery':'no bakery leaf in 338 taxonomy; baked-goods/bakery name subtype -> food_and_beverage_store, never restaurant; recorded limitation',
 'auto':'repair/service/garage evidence -> automotive_service; parts-only name -> vehicle_parts_store; vehicle_service merged to automotive_service',
 'superstore':'Real Canadian Superstore/superstore/supercentre -> superstore, never grocery sibling',
 'market':'farmers market specific; generic market without grocery evidence -> market; grocery/supermarket -> food_and_beverage_store',
 'generic':'if source primary maps only generic L2 and name lacks more specific evidence, use generic L3 with explicit acceptance; contradictory specific claims dropped',
 'office':'office supplies/papeterie or registered office-supply brand required; business equipment alone is insufficient and dropped',
}

def disambiguate(p: dict,tax: dict) -> tuple[str,str|None]:
    t=fold(p['name']);leaf=p['l3'];l1=tax['l3'][leaf]['l1'];l2=tax['l3'][leaf]['l2']
    if phrase(t,'superstore|supercentre|supercenter'):return 'superstore','superstore'
    if p.get('brand_hint_l3'):return p['brand_hint_l3'],'brand_tag_specificity'
    if leaf=='hardware_home_and_garden_store' and phrase(t,'furniture|meubles'):return 'shopping','furniture_generic'
    if leaf in ('gas_station','fueling_station'):return 'gas_station','fuel'
    if leaf in ('vehicle_service','automotive_service','vehicle_parts_store'):
        if phrase(t,'auto repair|car repair|car and truck service|car service|truck service|auto service|automotive service|garage|mecanique|tire|pneu'):return 'automotive_service','auto'
        if leaf=='vehicle_service':return 'automotive_service','auto'
    if l1=='food_and_drink' or l2=='shopping.food_retail':
        if phrase(t,'bakery|baking|boulangerie|patisserie|bake shop'):return 'food_and_beverage_store','bakery'
    if l1=='food_and_drink':
        if phrase(t,'fastfood|fast food|restauration rapide'):return 'fast_food_restaurant','restaurant'
        if phrase(t,'coffee bar|espresso bar|bar a cafe') and not phrase(t,'tavern|taverne|pub|cocktail'):return 'coffee_shop','coffee'
        if phrase(t,'resto|restaurant|ristorante') and leaf in ('cafe','coffee_shop'):return 'restaurant','restaurant'
        if phrase(t,'chipotle|poulet rouge|five guys|panera|qdoba|shake shack|sweetgreen|cava|blaze pizza') or food_brand(p['name'],leaf,tax):return 'fast_food_restaurant','restaurant'
        if phrase(t,'restaurant|ristorante|resto lounge|restaurant lounge') and not phrase(t,'pub|tavern|taverne|bar and grill|bar grill') and leaf in ('bar','lounge','restaurant','casual_eatery','fast_food_restaurant','food_and_drink'):return 'restaurant','bar_lounge'
        if phrase(t,'tavern|taverne|pub|bar and grill|bar grill|drunken burger') or phrase(t,'bar') and not phrase(t,'juice bar|bar a jus|coffee bar|sushi bar'):return 'bar','bar_lounge'
        if l2=='food_and_drink.coffee_and_beverages' and leaf in ('cafe','coffee_shop'):
            coffee=phrase(t,'coffee|espresso|roastery|brulerie|starbucks|tim hortons|dunkin|peet s')
            return ('coffee_shop' if coffee else 'cafe'),'coffee'
        if leaf in ('restaurant','casual_eatery','food_and_drink'):
            return ('casual_eatery' if phrase(t,'sandwich|cantine|casse croute|counter service') else 'restaurant'),'restaurant'
    if leaf in ('market','food_and_beverage_store'):
        if phrase(t,'farmers market|farmer s market|marche fermier|marche public'):return 'farmers_market','market'
        if phrase(t,'grocery|groceries|supermarket|supermarche|epicerie|alimentation|food market|marche alimentaire'):return 'food_and_beverage_store','market'
        if phrase(t,'market|marche'):return 'market','market'
    return leaf,None

def accept(p: dict,tax: dict,chains: dict,mapping: dict) -> tuple[str,object]:
    reason=source_veto(p,tax,{})
    if reason:return '',reason
    if p.get('l3_contract'):
        return 'explicit_l3_contract',{'contract':'catv44-l3-1','rule':p['l3_contract'],'evidence':p.get('l3_evidence',p['name'])}
    if p.get('chain_id') and p.get('brand_region_id'):
        return 'brand_identity',{'group':p['chain_id'],'region_contract':p['brand_region_id'],'display':p['name']}
    if p['l3'] in BILL_LEAVES:return '','consumer_biller_list_only'
    if phrase(fold(p['name']),LEXICON.get(p['l3'],'')):
        return 'confirming_keyword',{'lexicon':p['l3'],'matching_phrases':[w for w in LEXICON[p['l3']].split('|') if phrase(fold(p['name']),w)]}
    if p.get('specific_evidence'):return 'specific_source_evidence',p['specific_evidence']
    import json
    cats=json.loads(p['source_category_labels']) if p.get('source_category_labels') else {};ids=[cats.get('primary'),*(cats.get('alternates') or [])]
    if (p.get('confidence') or 0)>=HIGH_CONFIDENCE and all(c in mapping and mapping[c] in tax['l3'] and tax['l3'][mapping[c]]['l2']==tax['l3'][p['l3']]['l2'] for c in ids):
        return 'high_confidence_same_l2',{'confidence':p['confidence'],'threshold':HIGH_CONFIDENCE,'categories':ids,'l2':tax['l3'][p['l3']]['l2']}
    return '','no_positive_evidence'
