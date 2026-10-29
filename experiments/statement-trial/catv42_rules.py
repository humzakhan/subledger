"""Authored precision evidence. Empty lexicons deliberately confer no acceptance."""
import re
import unicodedata

HIGH_CONFIDENCE=0.999

# Entries are literal EN/FR name phrases, matched on accent-folded word boundaries.
# L2-compatible cafe/coffee and restaurant variants intentionally share evidence.
LEXICON={
 'coffee_shop':'coffee|café|cafe|brûlerie|roastery|espresso',
 'cafe':'coffee|café|cafe|brûlerie|roastery|espresso',
 'non_alcoholic_beverage_venue':'tea shop|bubble tea|boba|salon de thé',
 'smoothie_juice_bar':'smoothie|juice bar|bar à jus|jus santé',
 'restaurant':'restaurant|ristorante|pizzeria|sushi|bistro|grill|steakhouse|taverne|diner|cuisine|trattoria|taqueria',
 'casual_eatery':'restaurant|pizzeria|sushi|bistro|diner|taqueria|sandwich|cantine|casse croûte',
 'fast_food_restaurant':'burger|pizza|poutine|taco|sandwich|casse croûte|fast food|frites|hot dog',
 'food_court':'food court|aire de restauration',
 'food_truck_stand':'food truck|camion de cuisine|camion restaurant',
 'food_and_beverage_store':'grocery|groceries|supermarket|supermarché|épicerie|alimentation|foods|food market|marché alimentaire',
 'market':'grocery|épicerie|supermarket|supermarché|food market|marché alimentaire',
 'farmers_market':'farmers market|farmer s market|marché fermier|marché public',
 'pharmacy_and_drug_store':'pharmacy|pharmacie|drug store|drugstore|drugs|apothicaire',
 'convenience_store':'convenience|dépanneur|depanneur|mini mart|minimart|couche tard|7 eleven',
 'warehouse_club_store':'costco|sam s club|wholesale club|club entrepôt',
 'department_store':'department store|grand magasin',
 'discount_store':'dollar|discount store|magasin à rabais',
 'superstore':'walmart|superstore|supercentre',
 'second_hand_store':'thrift|second hand|friperie|consignment|ressourcerie',
 'fashion_and_apparel_store':'clothing|apparel|vêtements|vetements|fashion|lingerie|boutique mode|menswear|womenswear|chaussures|shoes',
 'personal_care_and_beauty_store':'beauty supply|cosmetics|cosmétiques|skincare|parfumerie|maquillage',
 'hardware_home_and_garden_store':'hardware|quincaillerie|garden center|garden centre|jardinerie|matériaux de construction',
 'office_supply_store':'office supplies|office supply|fournitures de bureau|papeterie|bureau en gros|staples',
 'electronics_store':'electronics|électronique|audio video|computer store|informatique',
 'books_music_and_video_store':'bookstore|book shop|books|librairie|record store|disquaire',
 'animal_and_pet_store':'pet store|pet shop|pet supplies|animalerie|aquarium supplies',
 'flowers_and_gifts_store':'florist|fleuriste|flower shop|gift shop|boutique cadeaux',
 'arts_crafts_and_hobby_store':'craft store|craft supplies|hobby shop|art supplies|fournitures d art|laine|yarn',
 'musical_instrument_and_pro_audio_store':'music store|musical instruments|guitar|guitare|piano|instruments de musique',
 'sporting_goods_store':'sporting goods|sports equipment|articles de sport|bicycle shop|bike shop|magasin de vélos',
 'toys_and_games_store':'toys|jouets|game store|magasin de jeux',
 'gas_station':'gas station|essence|petro canada|shell|chevron|esso|fuel station|sunoco|exxon|mobil',
 'fueling_station':'gas station|essence|petro canada|shell|chevron|esso|fuel station|sunoco|exxon|mobil',
 'ev_charging_station':'charging station|supercharger|borne de recharge|ev charging',
 'taxi_or_ride_share_service':'taxi|cab service|towncar|town car|limousine|limo|chauffeur',
 'water_taxi_service':'water taxi|taxi nautique',
 'ferry_service':'ferry|traversier|traversiers',
 'parking':'parking|stationnement', 'parking_lot':'parking|stationnement',
 'parking_garage':'parking garage|parking|stationnement',
 'toll_station':'toll|péage', 'travel_service':'travel agency|agence de voyages|voyages',
 'hotel':'hotel|hôtel', 'inn':'inn|auberge', 'resort':'resort|centre de villégiature',
 'bed_and_breakfast':'bed and breakfast|b b|gîte',
 'campground':'campground|camping', 'rv_park':'rv park|camping vr',
 'automotive_service':'auto repair|auto service|automotive|garage|mécanique|rustproofing|antirouille|tire|pneu',
 'vehicle_service':'auto repair|auto service|automotive|garage|mécanique|tire|pneu',
 'vehicle_parts_store':'auto parts|automotive parts|pièces auto|pieces auto',
 'auto_dealer':'auto sales|car dealer|concessionnaire|ford|toyota|honda|chevrolet|hyundai',
 'vehicle_dealer':'vehicle sales|concessionnaire|motorcycles|motos|rv sales',
 'dental_clinic':'dental|dentist|dentaire|dentiste|orthodont',
 'vision_or_eye_care_clinic':'optical|optometry|optometrist|optométrie|opticien|lunetterie|eye care',
 'primary_care_or_general_clinic':'medical clinic|clinique médicale|family medicine|médecine familiale',
 'walk_in_clinic':'walk in clinic|clinique sans rendez vous',
 'urgent_care_clinic':'urgent care|soins urgents',
 'pediatric_clinic':'pediatric|pédiatri',
 'physical_medicine_and_rehabilitation':'physiotherapy|physiothérapie|physical therapy|rehabilitation|réadaptation',
 'behavioral_or_mental_health_clinic':'psychology|psychologie|psychotherapy|psychothérapie|mental health|santé mentale',
 'diagnostics_imaging_or_lab_service':'medical imaging|imagerie médicale|radiology|radiologie|diagnostic lab',
 'hospital':'hospital|hôpital', 'general_hospital':'hospital|hôpital',
 'specialty_hospital':'hospital|hôpital',
 'gym':'gym|fitness|conditionnement physique',
 'fitness_studio':'fitness|pilates|yoga|crossfit|studio de danse',
 'golf_course':'golf', 'swimming_pool':'swimming pool|piscine',
 'skating_rink':'skating|patinoire|ice rink', 'sports_complex':'sports complex|complexe sportif',
 'movie_theater':'cinema|cinéma|cineplex|movie theater|movie theatre',
 'museum':'museum|musée', 'art_gallery':'art gallery|galerie d art',
 'amusement_park':'amusement park|parc d attractions|waterpark|parc aquatique',
 'aquarium':'aquarium', 'zoo':'zoo', 'arcade':'arcade', 'casino':'casino',
 'comedy_club':'comedy club|comedy|humour', 'theatre_venue':'theatre|théâtre|theater',
 'music_venue':'concert|music hall|salle de spectacle',
 'brewery':'brewery|brewing|brasserie|microbrasserie',
 'distillery':'distillery|distillerie', 'winery':'winery|vineyard|vignoble',
 'bar':'bar|pub|tavern|taverne', 'lounge':'lounge|bar',
 'laundry_service':'laundry|laundromat|dry cleaners|nettoyeur|buanderie|laverie',
 'personal_or_beauty_service':'hair salon|haircut|coiffure|barber|barbier|nail salon|esthétique|salon de beauté',
 'wellness_service':'massage|spa|wellness|bien être',
 'animal_or_pet_service':'veterinary|vétérinaire|pet grooming|toilettage|kennel|pension canine',
 'food_service':'catering|traiteur', 'tutoring_service':'tutoring|tutorat|soutien scolaire',
 'preschool':'preschool|garderie|daycare', 'kindergarten':'kindergarten|maternelle',
 'attorney_or_law_firm':'law firm|attorney|avocat|legal|juridique',
 'legal_service':'law|legal|avocat|juridique|notaire',
 'printing_service':'printing|imprimerie|impression',
 'storage_facility':'self storage|mini storage|entreposage|storage units',
 'shipping_or_delivery_service':'courier|shipping|messagerie|livraison|colis',
 'security_service':'security systems|home security|alarm|alarme|sécurité résidentielle',
 'home_service':'plumbing|plomberie|electrician|électricien|roofing|toiture|pest control|extermination|house cleaning|ménage',
 'building_or_construction_service':'construction|contractor|entrepreneur|renovation|rénovation',
 'real_estate_service':'real estate|immobilier|realtor|courtier immobilier',
 'event_or_party_service':'party rental|location de réception|event planning|organisation événement',
}

def fold(text: str) -> str:
    return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))).strip()

def phrase(text: str, words: str) -> bool:
    return any(re.search(r'(?<!\w)'+re.escape(fold(w))+r'(?!\w)',text) for w in words.split('|') if w)

STREET=r'(?:ave(?:nue)?|street|st|road|rd|boulevard|blvd|drive|dr|lane|ln|way|highway|hwy|rue|chemin|ch|route|rang|autoroute|terrace|terrasse|place|court|ct|crescent|croissant)'

def nonbusiness(name: str) -> str|None:
    text=fold(name)
    if re.search(r'\b'+STREET+r'\b',text) and re.search(r'\s(?:&|/|@|at|et|and)\s',name,re.I):return 'intersection'
    if re.match(r'^\d+[a-z]?\s+.+\b'+STREET+r'\b',text):return 'house_number_street'
    if re.fullmatch(r'(?:\d+\s+)?(?:rue|chemin|route|avenue|boulevard|rang)\s+[a-z0-9 ]+',text):return 'street_only'
    if re.fullmatch(r'[a-z0-9 ]+\s+'+STREET,text):return 'street_only'
    if re.fullmatch(r'(?:mount|mont|lake|lac|river|riviere|parc|park|bridge|pont)\s+[a-z0-9 ]+',text):return 'landmark_only'
    return None

BILL_LEAVES={'public_utility','electric_utility_provider','natural_gas_utility_provider','water_utility_provider','telecommunications_service','insurance'}
RECURRING=BILL_LEAVES|{'streaming_subscription','software_subscription','cloud_hosting','digital_content','income_tax','sales_tax_remittance','payroll_tax_remittance','property_tax','government_fee'}
B2B={'building_or_construction_service','home_service','attorney_or_law_firm','legal_service','printing_service','shipping_or_delivery_service','storage_facility','b2b_service','b2b_office_and_professional_service','b2b_industrial_and_machine_service','supplier_or_distributor','wholesaler','manufacturer','industrial_facility_or_service','b2b_transportation_and_storage_service','b2b_energy_and_utility_service','b2b_science_and_technology_service'}

def veto(name: str, leaf: str, tax: dict) -> str|None:
    t=fold(name);l1=tax['l3'][leaf]['l1']
    if nonbusiness(name):return 'nonbusiness:'+str(nonbusiness(name))
    if phrase(t,'tobacco|vape|smoke|smoking|tabac|cannabis|dispensary'):return 'tobacco_no_supported_leaf'
    if phrase(t,'vitamin|vitamins|supplement|supplements|meds|hearing|miracle ear|green cross') and l1!='health_care':return 'health_contradiction'
    if phrase(t,'steel|acier|supply|industrial|industriel|wholesale|logistics|fulfillment|law|legal|construction|contractor') and leaf not in B2B and not (leaf=='warehouse_club_store' and phrase(t,'costco|sam s club|wholesale club')):return 'b2b_contradiction'
    if phrase(t,'generating station|oil company|oil gas|pipeline|centrale') and leaf in BILL_LEAVES:return 'nonconsumer_energy'
    if phrase(t,'pharmacy|pharmacie|drug|drugs|rite aid|walgreens|cvs') and leaf!='pharmacy_and_drug_store':return 'pharmacy_contradiction'
    if phrase(t,'krown|rustproofing|antirouille') and leaf not in {'automotive_service','vehicle_service'}:return 'automotive_contradiction'
    if phrase(t,'crowd management|crowd control') and leaf=='security_service':return 'event_staffing_not_household_security'
    if phrase(t,'fish and soul') and leaf=='animal_and_pet_store':return 'food_not_pet'
    if phrase(t,'clean eatz') and leaf in {'coffee_shop','cafe'}:return 'meals_not_coffee'
    # Prevent confirming keyword polysemy: medical/beauty coffee or food stores.
    if phrase(t,'clinic|clinique|medical|médical|dental|dentaire|pharma|dentist|dentiste') and l1 in {'shopping','food_and_drink'} and leaf!='pharmacy_and_drug_store':return 'medical_not_retail_food'
    return None

# (name, leaf, country, region, public consumer-service source)
BILLERS=[
 ('Hydro-Québec','electric_utility_provider','CA','QC','https://www.hydroquebec.com/residential/customer-space/payment/payment-options.html'),
 ('Hydro One','electric_utility_provider','CA','ON','https://www.hydroone.com/'),
 ('BC Hydro','electric_utility_provider','CA','BC','https://www.bchydro.com/index.html'),
 ('PG&E ELECTRIC','electric_utility_provider','US','CA','https://www.pge.com/'),
 ('Con Edison ELECTRIC','electric_utility_provider','US','NY','https://www.coned.com/en/'),
 ('Enbridge Gas','natural_gas_utility_provider','CA','ON','https://www.enbridgegas.com/ontario'),
 ('FortisBC GAS','natural_gas_utility_provider','CA','BC','https://www.fortisbc.com/'),
 ('Énergir','natural_gas_utility_provider','CA','QC','https://energir.com/en/residential'),
 ('PG&E GAS','natural_gas_utility_provider','US','CA','https://www.pge.com/'),
 ('Con Edison GAS','natural_gas_utility_provider','US','NY','https://www.coned.com/en/'),
 ('COQUITLAM UTILITIES WATER','water_utility_provider','CA','BC','https://coquitlam.ca/540/How-to-Pay-Your-Utility-Bill'),
 ('MONTRÉAL-OUEST TAXE EAU','water_utility_provider','CA','QC','https://montreal-ouest.ca/fr/finance-et-administration/taxes-et-evaluation/taxe-deau/'),
 ('PORTLAND WATER','water_utility_provider','US','OR','https://www.portland.gov/water/customer-service/pay-your-utility-bill'),
 ('Bell','telecommunications_service','CA','QC','https://www.bell.ca/'),
 ('Rogers','telecommunications_service','CA','ON','https://www.rogers.com/'),
 ('Telus','telecommunications_service','CA','BC','https://www.telus.com/en'),
 ('Vidéotron','telecommunications_service','CA','QC','https://www.videotron.com/en'),
 ('Verizon','telecommunications_service','US','NY','https://www.verizon.com/'),
 ('AT&T','telecommunications_service','US','CA','https://www.att.com/'),
 ('COMCAST XFINITY','telecommunications_service','US','MA','https://www.xfinity.com/national/'),
 ('STATE FARM INSURANCE','insurance','US','NY','https://www.statefarm.com/'),
 ('GEICO INSURANCE','insurance','US','CA','https://www.geico.com/'),
 ('DESJARDINS ASSURANCES AUTO','insurance','CA','QC','https://www.desjardins.com/en/insurance.html'),
]

def family(name: str) -> str:
    t=fold(name)
    if t.startswith('pg e'):return 'biller:pg e'
    if t.startswith('con edison'):return 'biller:con edison'
    return 'biller:'+t

def provider_aliases(name: str) -> list[str]:
    """Known identity aliases, including service-qualified names, before partitioning."""
    t=fold(name)
    if t.startswith('pg e'):return ['PG&E','Pacific Gas and Electric',name]
    if t.startswith('con edison'):return ['Con Edison','Consolidated Edison',name]
    if t.startswith('fortisbc'):return ['FortisBC',name]
    if t.startswith('comcast'):return ['Comcast','Xfinity',name]
    if t.startswith('state farm'):return ['State Farm',name]
    if t.startswith('geico'):return ['GEICO',name]
    if t.startswith('desjardins'):return ['Desjardins','Desjardins Assurances',name]
    return [name]
