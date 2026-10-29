"""Generate a reviewable v2 product contract from pinned public category tables."""
from __future__ import annotations
import csv
import json
import re
from collections import Counter, defaultdict
import yaml
from places_sources import ROOT, WORK, sha, write

DOC = ROOT / 'raw/documentation/2026-10-27'
# Each L2 is a useful rollup, not another source-dependent tree depth.
GROUPS = {
 'arts_and_entertainment': {
  'attractions': 'amusement_attraction amusement_park animal_attraction aquarium zoo rural_attraction rodeo science_attraction planetarium',
  'visual_arts': 'arts_and_crafts_space art_gallery sculpture_statue street_art makerspace museum',
  'events_and_performance': 'event_venue festival_venue fairgrounds performing_arts_venue comedy_club music_venue theatre_venue stadium_arena ticket_office_or_booth',
  'cinema_and_games': 'gaming_venue arcade casino movie_theater',
  'nightlife_and_clubs': 'nightlife_venue adult_entertainment_venue dance_club social_club country_club',
  'entertainment_other': 'arts_and_entertainment spiritual_advising astrological_advising psychic_advising'},
 'community_and_government': {
  'civic_and_community': 'community_and_government civic_organization civic_center labor_union political_organization social_or_community_service community_center food_bank youth_organization',
  'government_and_defense': 'government_office courthouse embassy government_department military_site military_base military_office',
  'public_facilities': 'public_facility public_fountain public_pathway public_plaza public_restroom',
  'public_safety': 'public_safety_service fire_station jail_or_prison police_station',
  'utilities': 'public_utility electric_utility_provider natural_gas_utility_provider water_utility_provider'},
 'cultural_and_historic': {
  'heritage': 'cultural_and_historic cultural_center historic_site castle fort lighthouse memorial_site cemetery monument',
  'religion': 'place_of_worship buddhist_place_of_worship christian_place_of_worship hindu_place_of_worship jewish_place_of_worship muslim_place_of_worship religious_landmark religious_organization religious_retreat_or_center'},
 'education': {
  'schools': 'place_of_learning academy elementary_school high_school kindergarten middle_school preschool specialty_school',
  'higher_education': 'college_university campus campus_building',
  'learning_and_research': 'education education_office school_district_office educational_facility educational_service tutoring_service library class_venue research_institute'},
 'food_and_drink': {
  'restaurants': 'food_and_drink restaurant casual_eatery fast_food_restaurant food_court food_truck_stand',
  'coffee_and_beverages': 'cafe non_alcoholic_beverage_venue coffee_shop smoothie_juice_bar',
  'bars_and_producers': 'alcoholic_beverage_venue bar brewery distillery lounge winery'},
 'geographic_entities': {
  'built_destinations': 'geographic_entities built_feature bridge building dam dock garden marina pier',
  'land_destinations': 'land_feature beach canyon forest hill island mountain nature_reserve valley scenic_viewpoint',
  'water_destinations': 'water_feature canal hot_springs lake ocean river sea waterfall'},
 'health_care': {
  'hospitals_and_emergency': 'health_care emergency_or_urgent_care_facility emergency_department urgent_care_clinic walk_in_clinic hospital general_hospital specialty_hospital',
  'primary_and_specialist': 'medical_service outpatient_care_facility pediatric_clinic primary_care_or_general_clinic reproductive_perinatal_and_womens_care specialized_health_care specialized_medical_facility surgery',
  'dental_and_vision': 'dental_clinic vision_or_eye_care_clinic',
  'mental_health_and_rehab': 'behavioral_or_mental_health_clinic complementary_and_alternative_medicine physical_medicine_and_rehabilitation',
  'diagnostics': 'diagnostics_imaging_or_lab_service'},
 'lifestyle_services': {
  'pets': 'animal_or_pet_service', 'personal_care': 'lifestyle_services personal_or_beauty_service wellness_service',
  'catering': 'food_service'},
 'lodging': {'hotels': 'lodging hotel inn resort bed_and_breakfast', 'camping': 'campground rv_park', 'private_accommodation': 'private_lodging'},
 'services_and_business': {
  'agriculture_and_industry': 'agricultural_service farm b2b_energy_and_utility_service b2b_industrial_and_machine_service manufacturer supplier_or_distributor wholesaler industrial_facility_or_service utility_energy_infrastructure',
  'business_professional': 'services_and_business b2b_service b2b_office_and_professional_service corporate_or_business_office design_service professional_service',
  'technology_and_science': 'b2b_science_and_technology_service technical_service environmental_or_ecological_service',
  'construction_and_home': 'building_or_construction_service home_service',
  'property': 'housing_or_property_service apartment condominium senior_living_facility real_estate_service',
  'finance': 'financial_service atm bank_or_credit_union',
  'legal': 'legal_service attorney_or_law_firm',
  'logistics_and_rental': 'b2b_transportation_and_storage_service rental_service shipping_or_delivery_service storage_facility',
  'media_and_print': 'media_service radio_station television_station printing_service',
  'household_and_events': 'event_or_party_service family_service laundry_service security_service',
  'communications': 'telecommunications_service'},
 'shopping': {
  'general_retail': 'shopping convenience_store department_store discount_store kiosk second_hand_store shopping_mall shopping_service specialty_store superstore warehouse_club_store',
  'food_retail': 'food_and_beverage_store market farmers_market',
  'clothing_and_beauty': 'fashion_and_apparel_store personal_care_and_beauty_store',
  'home_and_office': 'hardware_home_and_garden_store office_supply_store',
  'electronics_and_media': 'electronics_store books_music_and_video_store',
  'hobbies_and_gifts': 'animal_and_pet_store arts_crafts_and_hobby_store flowers_and_gifts_store musical_instrument_and_pro_audio_store sporting_goods_store toys_and_games_store',
  'pharmacies': 'pharmacy_and_drug_store',
  'vehicles': 'vehicle_parts_store vehicle_dealer auto_dealer'},
 'sports_and_recreation': {
  'parks_and_trails': 'sports_and_recreation park dog_park national_park playground recreational_trail_or_path',
  'fitness': 'sport_or_fitness_facility fitness_studio gym',
  'sport_facilities': 'golf_course skate_park skating_rink sport_court sport_field sports_complex swimming_pool',
  'sport_organizations': 'recreational_equipment_rental sport_league sport_or_recreation_club sport_team'},
 'travel_and_transportation': {
  'air_and_travel': 'travel_and_transportation air_transport_facility_or_service airport travel_service',
  'fuel_and_charging': 'fueling_station ev_charging_station gas_station',
  'ground_transport': 'ground_transport_facility_or_service public_transit_facility_or_service rail_facility_or_service train_station rest_stop toll_station taxi_or_ride_share_service',
  'parking': 'parking park_and_ride parking_garage parking_lot',
  'vehicle_maintenance': 'vehicle_service automotive_service',
  'water_transport': 'water_transport_facility_or_service ferry_service water_taxi_service'},
}

# Extra leaves carry finer payment semantics than a physical POI alone can supply.
EXTRA = {
 'financial_transactions': {
  'transfers': 'internal_transfer interbank_transfer person_to_person_transfer international_remittance investment_transfer',
  'debt_payments': 'card_payment loan_principal mortgage_principal',
  'fees': 'bank_fee overdraft_fee card_annual_fee foreign_exchange_fee processor_fee',
  'interest': 'interest_income loan_interest mortgage_interest card_interest',
  'income_and_payroll': 'payroll_income business_receipt employee_payroll pension_income benefit_income',
  'reversals_and_cash': 'merchant_refund chargeback cash_withdrawal cash_deposit',
  'government_payments': 'income_tax sales_tax_remittance payroll_tax_remittance property_tax government_fee tax_refund',
  'gifts_and_donations': 'personal_gift charitable_donation political_contribution'},
 'digital_services': {'software_and_media': 'software_subscription cloud_hosting streaming_subscription digital_content'},
}

# Illustrative compatible MCCs, never an assertion of an observed merchant's MCC.
MCC = {
 'restaurant':'5812', 'casual_eatery':'5812', 'fast_food_restaurant':'5814', 'cafe':'5812 5814', 'coffee_shop':'5812 5814',
 'food_court':'5812 5814', 'food_truck_stand':'5812 5814', 'smoothie_juice_bar':'5812 5814', 'bar':'5813', 'lounge':'5813',
 'food_service':'5811', 'food_and_beverage_store':'5411 5499', 'convenience_store':'5499', 'farmers_market':'5499',
 'gas_station':'5541 5542', 'ev_charging_station':'5552', 'parking':'7523', 'parking_lot':'7523', 'parking_garage':'7523',
 'taxi_or_ride_share_service':'4121', 'public_transit_facility_or_service':'4111', 'rail_facility_or_service':'4112', 'train_station':'4112',
 'ferry_service':'4111', 'water_taxi_service':'4789', 'travel_service':'4722', 'airport':'4582',
 'hotel':'7011', 'inn':'7011', 'resort':'7011', 'bed_and_breakfast':'7011', 'private_lodging':'7011', 'campground':'7033', 'rv_park':'7033',
 'auto_dealer':'5511 5521', 'vehicle_parts_store':'5533', 'automotive_service':'7538',
 'pharmacy_and_drug_store':'5912', 'department_store':'5311', 'discount_store':'5310', 'warehouse_club_store':'5300',
 'fashion_and_apparel_store':'5691', 'electronics_store':'5732', 'office_supply_store':'5943', 'hardware_home_and_garden_store':'5251 5200',
 'books_music_and_video_store':'5942 5735', 'personal_care_and_beauty_store':'5977', 'animal_and_pet_store':'5995',
 'flowers_and_gifts_store':'5992 5947', 'arts_crafts_and_hobby_store':'5970 5945', 'musical_instrument_and_pro_audio_store':'5733',
 'sporting_goods_store':'5941', 'toys_and_games_store':'5945', 'second_hand_store':'5931',
 'movie_theater':'7832', 'museum':'7991', 'amusement_park':'7996', 'aquarium':'7998', 'zoo':'7998', 'arcade':'7994', 'casino':'7995',
 'music_venue':'7922', 'theatre_venue':'7922', 'dance_club':'7911', 'golf_course':'7992', 'gym':'7997', 'fitness_studio':'7997',
 'hospital':'8062', 'general_hospital':'8062', 'specialty_hospital':'8062', 'dental_clinic':'8021', 'vision_or_eye_care_clinic':'8042',
 'diagnostics_imaging_or_lab_service':'8071', 'physical_medicine_and_rehabilitation':'8049', 'primary_care_or_general_clinic':'8011',
 'college_university':'8220', 'elementary_school':'8211', 'middle_school':'8211', 'high_school':'8211', 'preschool':'8351',
 'kindergarten':'8211 8351', 'tutoring_service':'8299', 'library':'9399', 'attorney_or_law_firm':'8111', 'legal_service':'8111',
 'bank_or_credit_union':'6011 6012', 'atm':'6011', 'laundry_service':'7210', 'telecommunications_service':'4814',
 'electric_utility_provider':'4900', 'natural_gas_utility_provider':'4900', 'water_utility_provider':'4900',
 'printing_service':'2741', 'shipping_or_delivery_service':'4215', 'storage_facility':'4225', 'security_service':'7393',
 'real_estate_service':'6513', 'government_department':'9399', 'government_fee':'9399', 'income_tax':'9311', 'property_tax':'9311',
 'international_remittance':'4829', 'software_subscription':'5734', 'cloud_hosting':'4816', 'streaming_subscription':'4899', 'digital_content':'5815',
 'cash_withdrawal':'6010 6011', 'charitable_donation':'8398', 'political_contribution':'8651',
}

def read_csv(name: str) -> list[dict]:
    return list(csv.DictReader((DOC / name).open(encoding='utf-8-sig')))

def key(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', s.lower()).rstrip('s')

def budget(leaf: str, l1: str, l2: str) -> str:
    if l1=='financial_transactions':
        if leaf=='interest_income':return 'income.interest'
        if leaf in {'merchant_refund','chargeback','tax_refund'}:return 'reversal.link_original'
        if leaf in {'cash_withdrawal','cash_deposit'}:return 'movement.cash'
        if l2=='transfers':return 'movement.transfer'
        if l2=='debt_payments':return 'movement.card_payment' if leaf=='card_payment' else 'movement.debt_principal'
        if l2=='income_and_payroll':return 'business.payroll' if leaf=='employee_payroll' else 'income.'+leaf
        if l2=='fees':return 'finance.fees'
        if l2=='interest':return 'finance.interest_expense'
        if l2=='government_payments':return 'taxes.'+leaf
        return 'giving.'+leaf
    if l1=='geographic_entities' or leaf in {'public_fountain','public_pathway','public_plaza','public_restroom','sculpture_statue','street_art','religious_landmark'}:
        return 'reference.destination_only'
    if l1=='food_and_drink':return {'restaurants':'food.dining','coffee_and_beverages':'food.coffee','bars_and_producers':'food.alcohol_and_bars'}[l2]
    if l1=='digital_services':return 'subscriptions.software' if leaf in {'software_subscription','cloud_hosting'} else 'subscriptions.media'
    if l1=='lodging':return 'travel.lodging'
    if l1=='health_care':return 'health.medical'
    if l1=='education':return 'education.learning'
    if l1=='arts_and_entertainment':return 'leisure.entertainment'
    if l1=='sports_and_recreation':return 'leisure.fitness_and_recreation'
    if l1=='cultural_and_historic':return 'community.culture_and_religion'
    if l1=='community_and_government':return 'home.utilities' if l2=='utilities' else 'community.government_and_civic'
    if l1=='lifestyle_services':return {'pets':'personal.pets','personal_care':'personal.care','catering':'food.catering'}[l2]
    if l1=='shopping':return {'food_retail':'food.groceries','clothing_and_beauty':'shopping.clothing_and_beauty',
        'home_and_office':'shopping.home_and_office','electronics_and_media':'shopping.electronics_and_media',
        'hobbies_and_gifts':'shopping.hobbies_and_gifts','pharmacies':'health.pharmacy','vehicles':'transport.vehicle_purchase_and_parts'}.get(l2,'shopping.general')
    if l1=='travel_and_transportation':return {'fuel_and_charging':'transport.fuel','parking':'transport.parking',
        'vehicle_maintenance':'transport.maintenance','air_and_travel':'travel.transport','ground_transport':'transport.transit_and_taxi',
        'water_transport':'transport.water'}[l2]
    return {'finance':'finance.provider_unknown_transaction','communications':'home.telecom','property':'home.property_services',
        'construction_and_home':'home.repairs_and_services','household_and_events':'personal.household_and_events',
        'logistics_and_rental':'business.shipping_and_rental','legal':'business.legal','technology_and_science':'business.technology',
        'agriculture_and_industry':'business.industry','media_and_print':'business.media_and_print'}.get(l2,'business.professional_services')

def bookkeeping(leaf: str, l1: str, l2: str) -> dict:
    # All candidates are conditional; no automatic tax filing or allocation.
    status, reason, a, b, flags = 'needs_context', 'business_or_rental_purpose_and_personal_use_allocation', [], [], []
    if l1 == 'geographic_entities' or leaf in {'public_fountain','public_pathway','public_plaza','public_restroom','sculpture_statue','street_art','religious_landmark'}:
        status, reason = 'not_an_expense_class', 'physical_destination_alone_does_not_describe_a_payment'
    elif l2 in {'transfers','debt_payments'} or leaf in {'cash_withdrawal','cash_deposit','sales_tax_remittance','payroll_tax_remittance'}:
        status, reason = 'balance_sheet', 'movement_of_assets_or_settlement_of_liability_not_current_expense'
    elif leaf in {'income_tax','payroll_income','pension_income','benefit_income','personal_gift','charitable_donation','political_contribution'}:
        status, reason = 'not_business_or_rental_expense', 'personal_tax_or_income_not_deductible_operating_expense'
    elif leaf in {'merchant_refund','chargeback','tax_refund'}:
        status, reason = 'needs_context', 'link_original_transaction_and_reverse_its_classification'
    elif leaf == 'interest_income':
        a,b,reason=['8230'],['8230'],'income_vs_capital_property_income_requires_source_and_client_context'
    elif leaf == 'business_receipt':
        a, b, reason = ['8299'], ['8141','8230'], 'identify_business_or_rental_income_and_exclude_collected_sales_tax'
    elif leaf == 'employee_payroll': a,b,reason=['9060'],['9060'],'employee_wages_vs_owner_draw_and_employer_obligations'
    elif leaf == 'property_tax': a,b=['9180'],['9180']
    elif l2 in {'fees','interest','finance'}: a,b=['8710'],['8710']; flags=['loan_use_tracing','principal_excluded']
    elif l1 == 'food_and_drink' or leaf == 'food_service':
        a,b=['8523'],[]; flags=['meals_usually_50_percent_T2125_subject_to_exceptions','no_arithmetic','T776_board_and_lodging_personal_expenses']
    elif l1 == 'lodging':
        a,b=['9200'],[]; flags=['T776_board_and_lodging_personal_expenses','business_travel_purpose']
    elif l2 in {'air_and_travel','ground_transport','water_transport'}:
        a,b=['9200'],['9200']; flags=['business_travel_purpose','meals_separate']
    elif l2 in {'fuel_and_charging','vehicle_maintenance','parking'}:
        a,b=['9281'],['9281']; flags=['business_distance_log','parking_and_travel_context']
    elif l2 in {'utilities','communications'}:
        a,b=['9220'],['9220']; flags=['mixed_use_allocation']
    elif l2 in {'legal','business_professional'}: a,b=['8860','8871'],['8860','8871']; flags=['capital_vs_current_review']
    elif leaf in {'printing_service','software_subscription','cloud_hosting'}:
        a,b=['8810','9270','9936'],['8810','9270','9936']; flags=['subscription_vs_capital','business_use']
    elif l2 in {'construction_and_home','household_and_events'}:
        a,b=['8960','9270','9936'],['8960','9270','9936']; flags=['repair_vs_improvement','current_vs_capital']
    elif l2 == 'property': a,b=['8910','8871','9936'],['8871','9270','9936']; flags=['rent_vs_purchase_vs_management']
    elif l2 == 'logistics_and_rental': a,b=['9275','8910','9270'],['9270','9200']; flags=['shipping_vs_rental_vs_storage']
    elif leaf == 'government_fee': a,b=['8760'],['9270']
    elif l1 == 'shopping' or l2 == 'agriculture_and_industry':
        a,b=['8320','8811','9270','9936'],['8810','8960','9270','9936']; flags=['invoice_items_required','inventory_vs_supply_vs_capital']
    elif l1 == 'health_care' or l2 == 'pharmacies':
        a,b=['9060','9270'],['9060']; flags=['personal_medical_not_business_expense','employee_benefit_context']
    elif l1 == 'education': a,b=['9270'],['9270']; flags=['skills_maintenance_vs_new_qualification','personal_use_excluded']
    elif l1 in {'arts_and_entertainment','sports_and_recreation'}:
        a,b=['8523','9270'],['9270']; flags=['club_dues_and_personal_recreation_excluded','entertainment_limit_if_eligible']
    elif l1 == 'cultural_and_historic' or l2 == 'civic_and_community':
        a,b=['8760','9270'],['9270']; flags=['donation_or_political_contribution_not_operating_expense']
    else:
        a,b=['9270'],['9270']; flags=['business_purpose_and_invoice_required','capital_and_personal_excluded']
    return {'status':status, 'reason':reason, 't2125_candidate_lines':a, 't776_candidate_lines':b, 'rule_flags':flags}

def main() -> None:
    basic = read_csv('basic_categories.csv')
    taxonomy = read_csv('taxonomy.csv')
    fsq = read_csv('fsq-categories-decoded.csv')
    l1 = {r['basic_category']: {'label':r['display_name']} for r in basic if r['level']=='0'}
    l1.update({k:{'label':k.replace('_',' ').title()} for k in EXTRA})
    l2, leaves = {}, {}
    for parent, groups in {**GROUPS, **EXTRA}.items():
        for group, names in groups.items():
            gid = parent + '.' + group
            l2[gid] = {'l1':parent, 'label':group.replace('_',' ').title()}
            for name in names.split():
                if name in leaves: raise ValueError('duplicate leaf ' + name)
                leaves[name]={'l1':parent,'l2':gid,'label':name.replace('_',' ').title(),
                    'place_based':parent not in EXTRA,'overture_categories':[], 'fsq_categories':[],
                    'mcc':MCC.get(name,'').split(), 'mcc_semantics':'compatible_examples_not_observed_assignment',
                    'budget':budget(name,parent,group), 'bookkeeping':bookkeeping(name,parent,group)}
    if missing := set(r['basic_category'] for r in basic) - leaves.keys(): raise ValueError(('missing basics', missing))
    mapping={}
    for r in taxonomy:
        dest=r['basicCategory']
        if dest in leaves:
            mapping[r['primary']]=dest
            leaves[dest]['overture_categories'].append(r['primary'])
    # Exact provider-label match then deepest reviewed provider ancestor. No fuzzy
    # inference of specific categories. Broad fallbacks explicitly remain broad.
    aliases={key(r['displayName']):mapping[r['primary']] for r in taxonomy if r['primary'] in mapping}
    aliases.update({'dininganddrinking':'food_and_drink','retail':'shopping',
        'businessandprofessionalservice':'services_and_business','healthandmedicine':'health_care',
        'landmarksandoutdoor':'geographic_entities','event':'event_venue','nightlifespot':'nightlife_venue',
        'grocerystore':'food_and_beverage_store','supermarket':'food_and_beverage_store',
        'coffeeshop':'coffee_shop','café':'cafe','fastfoodrestaurant':'fast_food_restaurant'})
    fsq_mapping={}
    for r in fsq:
        parts=r['category_label'].split(' > ')
        dest=next((aliases[key(p)] for p in reversed(parts) if key(p) in aliases),None)
        if dest:
            fsq_mapping[r['category_id']]={'l3':dest,'label':r['category_label'],
                'method':'exact_label' if key(parts[-1]) in aliases else 'ancestor_backoff'}
            leaves[dest]['fsq_categories'].append(r['category_id'])
    # v3.1 deliberately loses detail. Never turn a legacy class into a specific
    # new leaf without source evidence. Candidate sets define refinements.
    crosswalk={
      'dining_coffee':['food_and_drink'], 'groceries':['shopping.food_retail'],
      'shopping_retail':['shopping'], 'fuel':['travel_and_transportation.fuel_and_charging'],
      'transportation':['travel_and_transportation.ground_transport','travel_and_transportation.parking','travel_and_transportation.vehicle_maintenance','travel_and_transportation.water_transport'],
      'travel':['lodging','travel_and_transportation.air_and_travel'],
      'entertainment':['arts_and_entertainment','sports_and_recreation'],
      'health_pharmacy':['health_care','shopping.pharmacies'], 'personal_care':['lifestyle_services.personal_care','shopping.clothing_and_beauty'],
      'gifts_donations':['financial_transactions.gifts_and_donations','shopping.hobbies_and_gifts'],
      'utilities_telecom':['community_and_government.utilities','services_and_business.communications'],
      'subscriptions_software':['digital_services'], 'insurance':[],
      'income':['financial_transactions.income_and_payroll','interest_income'], 'internal_transfer':['financial_transactions.transfers'],
      'credit_card_payment':['card_payment'], 'cash_atm':['cash_withdrawal','cash_deposit'],
      'government_taxes':['financial_transactions.government_payments'],
      'fees_interest':['financial_transactions.fees','financial_transactions.interest'],
      'housing':['services_and_business.property','mortgage_principal','mortgage_interest'],
      'education':['education'], 'professional_services':['services_and_business.business_professional','services_and_business.legal','services_and_business.technology_and_science'],
      'other':[]}
    # Insurance is a distinct financial service subtype in source taxonomy. Add
    # an explicit leaf rather than claim it is a generic fee.
    for name,label,parent,group,codes in [('insurance','Insurance','services_and_business','finance','6300')]:
        leaves[name]={'l1':parent,'l2':parent+'.'+group,'label':label,'place_based':True,
          'overture_categories':[],'fsq_categories':[],'mcc':codes.split(),
          'mcc_semantics':'compatible_examples_not_observed_assignment','budget':'insurance',
          'bookkeeping':{'status':'needs_context','reason':'insured_risk_and_business_or_rental_use_life_insurance_exclusions',
            't2125_candidate_lines':['8690'],'t776_candidate_lines':['8690'],'rule_flags':['personal_vs_business','policy_type_required']}}
    crosswalk['insurance']=['insurance']
    for r in taxonomy:
        if r['primary'] in {'insurance_agency','insurance_company','insurance_service'}:
            old=mapping.get(r['primary'])
            if old: leaves[old]['overture_categories'].remove(r['primary'])
            mapping[r['primary']]='insurance'; leaves['insurance']['overture_categories'].append(r['primary'])
    for r in fsq:
        if 'insurance' in r['category_name'].lower():
            old=fsq_mapping.get(r['category_id'])
            if old: leaves[old['l3']]['fsq_categories'].remove(r['category_id'])
            fsq_mapping[r['category_id']]={'l3':'insurance','label':r['category_label'],'method':'explicit_insurance'}
            leaves['insurance']['fsq_categories'].append(r['category_id'])
    expanded={}
    for old, targets in crosswalk.items():
        candidates=sorted(n for n,v in leaves.items() if n in targets or v['l1'] in targets or v['l2'] in targets)
        expanded[old]={'l3_candidates':candidates,'relation':'split_requires_evidence' if len(candidates)>1 else 'direct' if candidates else 'unresolved_requires_evidence'}
    source_files=['basic_categories.csv','taxonomy.csv','fsq-categories-decoded.csv','visa.pdf','irs-mcc.pdf']
    contract={'version':'tickmark-taxonomy-2.0.0','status':'experimental_product_contract',
      'principle':'fine_leaves_with_explicit_parent_backoff_no_tax_deduction_from_merchant_alone',
      'source_references':json.loads((ROOT/'reports/category_sources.json').read_text()),
      'source_hashes':{n:sha(DOC/n) for n in source_files},
      'mcc_references':{'visa':'Merchant Data Standards Manual, October 2026 (downloaded 2026-10-27)',
        'irs':'Rev. Proc. 2004-43; historical reference, not current reporting advice',
        'mastercard':'Public Quick Reference Booklet, 16 April 2024; web-readable, file returned HTTP 403'},
      'cra_references':{'t2125':'https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/completing-form-t2125/expenses-section-form-t2125.html',
        't776':'https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/rental-income/completing-form-t776-statement-real-estate-rentals/rental-expenses-you-deduct.html'},
      'unmapped':{'l1':None,'l2':None,'reason':'source_category_not_in_pinned_mapping'},
      'budget_categories':{k:{'label':k.replace('.',' / ').replace('_',' ').title(),
        'scope':'personal_budget_rollup_not_invoice_item_or_deductibility'} for k in sorted({v['budget'] for v in leaves.values()})},
      'l1':l1,'l2':l2,'l3':leaves,'fsq_mapping':fsq_mapping,'v31_crosswalk':expanded}
    # Authoring/integrity guards, not performance tests.
    if not (12<=len(l1)<=18 and 50<=len(l2)<=80 and 200<=len(leaves)<=350):
        raise ValueError(('taxonomy size',len(l1),len(l2),len(leaves)))
    for name,v in leaves.items():
        if v['l2'] not in l2 or l2[v['l2']]['l1']!=v['l1']: raise ValueError(name)
        for m in v['mcc']:
            if not re.fullmatch('[0-9]{4}',m): raise ValueError(m)
    out=WORK/'docs/taxonomy';out.mkdir(parents=True,exist_ok=True)
    (out/'taxonomy_v2.yaml').write_text(yaml.safe_dump(contract,allow_unicode=True,sort_keys=False),encoding='utf-8')
    (ROOT/'taxonomy_v2.yaml').write_bytes((out/'taxonomy_v2.yaml').read_bytes())
    write(ROOT/'taxonomy_mapping.json',{'overture':mapping,'fsq':fsq_mapping})
    summary={'l1':len(l1),'l2':len(l2),'l3':len(leaves),'overture_mapped':len(mapping),
      'fsq_mapped':len(fsq_mapping),'fsq_total':len(fsq),'fsq_methods':dict(Counter(v['method'] for v in fsq_mapping.values()))}
    write(ROOT/'reports/taxonomy.json',summary)
    lines=['# Tickmark taxonomy v2','',
      'Experimental product contract, version `tickmark-taxonomy-2.0.0`, 2026-10-27.', '',
      f"{len(l1)} L1 / {len(l2)} L2 / {len(leaves)} L3. Machine contract: [taxonomy_v2.yaml](taxonomy_v2.yaml).", '',
      'Each L3 has explicit parents and budget/bookkeeping views. Generic source basic categories',
      'are represented as explicitly broad leaves; they do not supply unavailable detail.',
      'When evidence supports only a parent, return that parent and retain uncertainty.', '',
      'The public Overture September 2026 category snapshot is the latest taxonomy CSV linked',
      'by the October release documentation. Primary labels map through its official basic-category',
      'crosswalk. Unknown or newly introduced labels remain unmapped. FSQ mappings use exact',
      'labels or a known ancestor; ancestor backoff is reported, not a fine-category claim.', '',
      'MCCs are compatible examples, not observed assignments or a complete network registry.',
      'Visa and IRS snapshots and hashes are local; Mastercard returned HTTP 403 and its public',
      'web-readable booklet informed the design only. No network-owned manual is redistributed.', '',
      'Bookkeeping candidates require invoices, client purpose, direction and allocation.',
      'Current expense, inventory, capital property, principal and personal use must be distinguished.',
      '`needs_context` records these specific missing facts. No arithmetic or tax deduction is inferred.',
      'Meals carry a usual 50% T2125 rule flag with exceptions; T776 board and lodging are personal expenses.',
      'Refunds reverse the linked original class; cash and card payments move balance-sheet amounts.',
      'Tax forms and rules need accountant review before production use.', '',
      'CRA references: [T2125](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/completing-form-t2125/expenses-section-form-t2125.html),',
      '[T776](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/rental-income/completing-form-t776-statement-real-estate-rentals/rental-expenses-you-deduct.html).', '',
      '## Hierarchy', '', '| L1 | L2 | L3 |', '|---|---|---|']
    lines += [f"| {v['l1']} | {v['l2'].split('.')[-1]} | {n} |" for n,v in leaves.items()]
    lines += ['', '## Budget view', '',
      'These rollups differ from the merchant/place hierarchy. Money movements do not count as consumption;',
      'reversals link to the original transaction, and physical destinations alone are reference categories.', '',
      '| Budget category | L3 count |','|---|---|']
    lines += [f'| {k} | {n} |' for k,n in sorted(Counter(v['budget'] for v in leaves.values()).items())]
    lines += ['', '## v3.1 crosswalk', '',
      'Every coarse merchant category splits into finer leaves; source evidence selects the leaf.',
      'Multiple v3.1 classes can share new parents (e.g. retail and groceries both under shopping).',
      'This is a parent merge, not a forced leaf merge. `other` cannot be converted without evidence.', '',
      '| v3.1 | Relation | Candidate count |', '|---|---|---|']
    lines += [f"| {n} | {v['relation']} | {len(v['l3_candidates'])} |" for n,v in expanded.items()]
    (out/'taxonomy_v2.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(summary,flush=True)

if __name__=='__main__': main()
