"""Author auditable realism tables from public aggregates and explicit assumptions."""
from catv41_common import *
import shutil

CA_URL='https://www150.statcan.gc.ca/n1/daily-quotidien/250521/dq250521a-eng.htm'
US_URL='https://www.bls.gov/news.release/cesan.nr0.htm'

# category: CA annual household dollars, US annual consumer-unit dollars,
# assumed share allocated to this payable channel, average ticket CA/US.
# Subdivision and ticket assumptions are authored, never attributed to surveys.
AGG={
 'groceries':(8659,6224,1.0,65,60),
 'restaurants':(3351,3945,.72,28,28),
 'coffee':(3351,3945,.28,7,7),
 'fuel':(2567,2411,1.0,65,55),
 'transit':(1799-1158,1131,.65,7,7),
 'air':(1158,1131,.35,450,450),
 'lodging':(910,1347,1.0,170,170),
 'apparel':(2739,2001,1.0,65,65),
 'pharmacy':(3087,6197,.30,25,25),
 'medical':(3087,6197,.20,180,180),
 'personal':(1860,978,.65,45,45),
 'beauty_retail':(1860,978,.35,35,35),
 'recreation':(5231,3609,.65,50,50),
 'subscriptions':(5231,3609,.20,18,18),
 'sports':(5231,3609,.15,45,45),
 # Housing aggregate allocations deliberately omit rent/mortgage/principal.
 'utilities':(76750*.321,26266,.09,110,110),
 'telecom':(76750*.321,26266,.06,85,85),
 'home_retail':(76750*.321,26266,.045,65,65),
 'home_service':(76750*.321,26266,.025,220,220),
 'other_retail':(2739,2001,.40,45,45),
 'auto_service':(12090,13318,.10,240,240),
 'parking':(12090,13318,.012,12,12),
 'other':(76750,78535,.015,180,180),
}

def bucket(k: str,v: dict) -> str:
    l2=v['l2']
    if l2=='shopping.food_retail' or k in ('convenience_store','warehouse_club_store','superstore'):return 'groceries'
    if l2.endswith('restaurants'):return 'restaurants'
    if l2.endswith('coffee_and_beverages'):return 'coffee'
    if l2.endswith('fuel_and_charging'):return 'fuel'
    if l2.endswith(('ground_transport','water_transport')):return 'transit'
    if l2.endswith('air_and_travel'):return 'air'
    if v['l1']=='lodging':return 'lodging'
    if l2.endswith('pharmacies'):return 'pharmacy'
    if v['l1']=='health_care':return 'medical'
    if k=='personal_care_and_beauty_store':return 'beauty_retail'
    if l2.endswith('clothing_and_beauty'):return 'apparel'
    if l2.endswith('personal_care'):return 'personal'
    if l2.endswith('utilities'):return 'utilities'
    if l2.endswith('communications'):return 'telecom'
    if l2.endswith('home_and_office'):return 'home_retail'
    if l2.endswith('construction_and_home'):return 'home_service'
    if l2.endswith('vehicle_maintenance'):return 'auto_service'
    if l2.endswith('parking'):return 'parking'
    if v['l1']=='digital_services':return 'subscriptions'
    if v['l1']=='sports_and_recreation':return 'sports'
    if v['l1']=='arts_and_entertainment' or v['l1']=='food_and_drink':return 'recreation'
    if v['l1']=='shopping':return 'other_retail'
    return 'other'

DENY_L1={'geographic_entities','cultural_and_historic'}
DENY_L2={'sports_and_recreation.parks_and_trails','community_and_government.public_safety',
 'community_and_government.government_and_defense','community_and_government.public_facilities',
 'education.schools','education.higher_education','services_and_business.finance'}
DENY_LEAVES={'shopping_mall','campus','campus_building','library','education_office',
 'sculpture_statue','street_art','skate_park','sport_field','sport_court','park_and_ride',
 'school_district_office','research_institute','corporate_or_business_office','utility_energy_infrastructure',
 'rest_stop','train_station','airport','air_transport_facility_or_service',
 'ground_transport_facility_or_service','rail_facility_or_service','water_transport_facility_or_service',
 'government_office','food_bank','political_organization','youth_organization',
 'civic_center','community_and_government','community_center','civic_organization','social_or_community_service',
 'farm','industrial_facility_or_service','manufacturer','radio_station','television_station',
 'sport_team','sport_league','housing_or_property_service','apartment','condominium','senior_living_facility',
 'services_and_business','education','health_care','travel_and_transportation'}

CONTRADICTIONS=[
 {'id':'parking_contractor','l3':['parking','parking_lot','parking_garage','park_and_ride'],'pattern':r'\b(asphalt|paving|concrete|contractor|construction|excavating|landscap|sealcoat|roofing)\w*','reason':'contractor name contradicts payable parking operator'},
 {'id':'attraction_stable','l3':['amusement_park','amusement_attraction','animal_attraction'],'pattern':r'\b(stable|equestrian|training|riding school|horse farm)\w*','reason':'training/stable is not amusement park'},
 {'id':'parking_other','l3':['parking','parking_lot','parking_garage'],'pattern':r'\b(church|baptist|school|cemetery|apartments?|residence|storage|towing|repair|auto sales|car wash|trucking)\b','reason':'place name describes another activity rather than parking merchant'},
 {'id':'retail_institution','l3':['food_and_beverage_store','convenience_store','restaurant','cafe','coffee_shop','pharmacy_and_drug_store'],'pattern':r'\b(courthouse|police department|fire station|cemetery|church|ministry|school district|public library)\b','reason':'institutional name contradicts retail/food category'},
 {'id':'payee_natural_feature','l3':'*','pattern':r'^(?:middle branch river|(?:north|south|east|west) branch river|lake \w+|mount \w+|\w+ river)$','reason':'bare natural feature name lacks merchant evidence'},
 {'id':'logistics_infrastructure','l3':['shipping_or_delivery_service','b2b_transportation_and_storage_service'],'pattern':r'\b(port authority|railroad crossing|railway crossing|rail yard|distribution center)\b','reason':'infrastructure is not household payable service'},
 {'id':'utilities_office','l3':['electric_utility_provider','natural_gas_utility_provider','water_utility_provider','public_utility'],'pattern':r'\b(substation|pumping station|power plant|treatment plant|reservoir|dam)\b','reason':'infrastructure rather than billing provider'},
]

def bookkeeping(k: str,v: dict) -> dict:
    b=v['budget'];label=b if isinstance(b,str) else str(b)
    l2=v['l2'];personal='personal/non-deductible'
    a=c=personal;notes='Personal default; merchant identity does not establish business/rental purpose.'
    uncertain=True
    if v['l1'] in ('geographic_entities','cultural_and_historic') or l2 in DENY_L2:
        notes='Reference/institution category; no expense routing without actual payment evidence.'
    elif v['l1']=='food_and_drink' or k=='food_service':
        a='8523';notes='Business meals generally 50% subject to purpose, records and exceptions; groceries/personal meals personal by default.'
    elif k in ('bank_fee','card_annual_fee','foreign_exchange_fee','overdraft_fee','processor_fee'):
        a='8710';c='8710';notes='Business/rental share of service charges only; no loan-principal or interest flag.';uncertain=False
    elif k in ('card_interest','loan_interest','mortgage_interest'):
        a='8710';c='8710';notes='Trace borrowed-fund use; interest only, principal excluded; restrictions may apply.'
    elif k in ('card_payment','loan_principal','mortgage_principal','internal_transfer','interbank_transfer','investment_transfer','cash_withdrawal','cash_deposit','person_to_person_transfer','international_remittance'):
        notes='Balance-sheet/cash movement; no expense from payment amount. Split principal/interest only with evidence.';uncertain=False
    elif k in ('income_tax','sales_tax_remittance','payroll_tax_remittance','tax_refund'):
        notes='Income tax personal/non-deductible; sales/payroll remittance settles liability; refund reverses applicable balance, never infer expense.';uncertain=False
    elif k=='property_tax':
        c='9180';notes='Rental-property share conditional; personal home tax personal. T2125 business-use-of-home handled separately.'
    elif k=='government_fee':
        a='8760';notes='Annual business licence only if supported; vehicle registration uses motor-vehicle allocation, personal registration personal.'
    elif k=='employee_payroll':
        a='9060';c='9060';notes='Employer wages supported by payroll records; distinguish payroll tax liability.'
    elif k in ('payroll_income','pension_income','benefit_income','interest_income','business_receipt'):
        notes='Income classification, not expense/deduction; business receipt requires revenue evidence.';uncertain=False
    elif k in ('merchant_refund','chargeback'):
        notes='Reverse original transaction classification with linked evidence; not automatically income.'
    elif k in ('personal_gift','political_contribution','charitable_donation'):
        notes='Personal/non-deductible business expense by default; separate receipt/credit treatment if supported.';uncertain=False
    elif l2.endswith('utilities'):
        a='9220';c='9220';notes='Business/rental utility share only; business-use-of-home requires separate calculation.'
    elif k=='telecommunications_service':
        a='9220';c='9270';notes='Business telephone/internet allocation; personal share excluded.'
    elif l2.endswith('legal') or k in ('professional_service','b2b_office_and_professional_service'):
        a='8860';c='8860';notes='Legal/accounting/professional fees only if evidence supports; capital costs excluded.'
    elif l2.endswith('construction_and_home'):
        a='8960';c='8960';notes='Repairs and maintenance only; improvements/capital assets excluded and reviewed separately.'
    elif k=='insurance':
        a='8690';c='8690';notes='Eligible business/rental insurance share; personal and vehicle policies require separate treatment.'
    elif l2.endswith('fuel_and_charging') or l2.endswith('vehicle_maintenance') or l2.endswith('parking'):
        a='9281';c='9281';notes='Motor-vehicle business/rental use needs trip records; commuting personal. Asset purchases are capital.'
    elif v['l1']=='lodging' or l2.endswith(('air_and_travel','ground_transport','water_transport')):
        a='9200';c='9270';notes='Business travel conditional; rental travel eligibility needs purpose review; personal trips excluded.'
    elif k=='office_supply_store':
        a='8810';c='8810';notes='Office supplies only; furniture/equipment capital treatment requires item evidence.'
    elif v['l1']=='digital_services':
        a='9270';c='9270';notes='Recurring business/rental software service only; subscriptions may be personal or capital licences.'
    elif k in ('storage_facility','rental_service'):
        a='8910';c='9270';notes='Supported operating rental/storage costs only; property rent and equipment/finance leases differ.'
    elif k=='printing_service':
        a='8810';c='8810';notes='Printing/office consumables conditional; advertising purpose may require 8521.'
    return {'rule_id':'catv41-bk-'+k,'l3':k,'t2125_line':a,'t776_line':c,
      'default':personal,'needs_context':True,'uncertain':uncertain,'status':'needs_context',
      'notes':notes,'scope':'experimental_taxonomy_contract_not_tax_advice',
      'loan_principal':k in ('loan_principal','mortgage_principal'),
      'interest':k in ('card_interest','loan_interest','mortgage_interest')}

def main() -> None:
    if OUT.exists():raise FileExistsError(OUT)
    (OUT/'contracts').mkdir(parents=True);(OUT/'reports').mkdir();NATIVE.mkdir(exist_ok=True)
    tax=json.loads((V4/'contracts/taxonomy_v2.json').read_text())
    eligibility={k:{'allowed':v['l1'] not in DENY_L1 and v['l2'] not in DENY_L2 and k not in DENY_LEAVES and v['l1']!='financial_transactions',
      'l2':v['l2'],'reason':'payable_service_or_retail' if v['l1'] not in DENY_L1 and v['l2'] not in DENY_L2 and k not in DENY_LEAVES and v['l1']!='financial_transactions' else 'nonmerchant_institution_reference_or_financial_event_requires_explicit_descriptor'} for k,v in tax['l3'].items()}
    write(OUT/'contracts/transactable_categories.json',{'version':'catv41-payability-1','confidence_threshold':.8,
      'null_confidence':'drop','closed':'drop','taxonomy_leaves':eligibility,
      'source_category_policy':'mapped taxonomy L3 allowlist; raw source category ids retained for selected parents; no raw-category fallback',
      'government':'explicit authored payment events only, never government-office POIs'})
    write(OUT/'contracts/contradictions.json',CONTRADICTIONS)
    rules={k:bookkeeping(k,v) for k,v in tax['l3'].items()}
    for k,v in tax['l3'].items():v['bookkeeping']=rules[k]
    write(OUT/'contracts/bookkeeping_rules.json',rules)
    write_csv(OUT/'contracts/bookkeeping_rules.csv',[{**r} for r in rules.values()])
    write(OUT/'contracts/taxonomy_v2.json',tax)
    write(OUT/'contracts/amount_ranges.json',amount_ranges(tax))
    procs={}
    for l2 in sorted({v['l2'] for v in tax['l3'].values()}):
        allowed=['']
        if l2 in ('food_and_drink.restaurants','food_and_drink.coffee_and_beverages'):
            allowed=['','SQ *','TST*','CLOVER *','Uber Eats *','DOORDASH*']
        elif l2.startswith('shopping.') and l2 not in ('shopping.vehicles','shopping.pharmacies'):
            allowed=['','SQ *','PAYPAL *']
        elif l2 in ('lifestyle_services.personal_care','lifestyle_services.pets','lifestyle_services.catering',
          'arts_and_entertainment.visual_arts','services_and_business.household_and_events'):
            allowed=['','SQ *','CLOVER *']
        elif l2.startswith('digital_services.'):allowed=['','PAYPAL *']
        procs[l2]={'allowed':allowed,'reason':'small retail/food/service processors only; conservative direct billing elsewhere; no inferred processor relationship'}
    write(OUT/'contracts/processor_plausibility.json',procs)
    write_csv(OUT/'contracts/processor_plausibility.csv',[{'l2':k,'allowed':'|'.join(v['allowed']),'rationale':v['reason']} for k,v in procs.items()])
    group={}
    for k,v in tax['l3'].items():
        if eligibility[k]['allowed']:group.setdefault(bucket(k,v),[]).append(k)
    # Nonuniform within buckets: retain fine labels without equating all outlets.
    priors={'food_and_beverage_store':.8,'market':.10,'farmers_market':.10,
      'convenience_store':.25,'warehouse_club_store':.30,'superstore':.45,
      'restaurant':.5,'fast_food_restaurant':.35,'casual_eatery':.10,'food_truck_stand':.025,
      'food_court':.015,'food_and_drink':.01,'coffee_shop':.60,'cafe':.32,
      'smoothie_juice_bar':.05,'non_alcoholic_beverage_venue':.03,
      'gas_station':.85,'fueling_station':.10,'ev_charging_station':.05,
      'public_transit_facility_or_service':.7,'taxi_or_ride_share_service':.2,
      'toll_station':.08,'ferry_service':.015,'water_taxi_service':.005,
      'telecommunications_service':1,'electric_utility_provider':.45,'natural_gas_utility_provider':.25,
      'water_utility_provider':.20,'public_utility':.10}
    # Groceries channel: ordinary grocers 70%, convenience/warehouse 30%.
    priors.update(food_and_beverage_store=.56,market=.07,farmers_market=.07,
      convenience_store=.075,warehouse_club_store=.09,superstore=.135)
    rows=[]
    for k,v in tax['l3'].items():
        b=bucket(k,v);ca,us,portion,tc,tu=AGG[b];allowed=eligibility[k]['allowed']
        peers=group.get(b,[]);within=priors.get(k,1 if b not in ('groceries','restaurants','coffee','fuel','transit','utilities') else .005)
        denom=sum(priors.get(x,1 if b not in ('groceries','restaurants','coffee','fuel','transit','utilities') else .005) for x in peers) or 1
        allocation=portion*within/denom if allowed else 0
        fca=(ca/76750)*allocation/tc;fus=(us/78535)*allocation/tu
        rows.append({'l3':k,'l2':v['l2'],'eligible_merchant':allowed,'aggregate_bucket':b,
          'ca_annual_dollars':ca,'us_annual_dollars':us,'authored_allocation':allocation,
          'ca_ticket_assumption':tc,'us_ticket_assumption':tu,'frequency_raw':.5*fca+.5*fus,
          'frequency_weight':0,'train_floor_rows':200 if allowed else 0,
          'source':CA_URL+' | '+US_URL,'retrieved':'2026-10-27',
          'rationale':'50/50 normalized annual-spending share divided by authored ticket; authored within-bucket allocation; excludes nonpayable housing/insurance components; overlapping proxy buckets are assumptions, not a disjoint survey reconstruction' if allowed else 'excluded merchant POI or explicit nonmerchant event only'})
    total=sum(r['frequency_raw'] for r in rows)
    for r in rows:r['frequency_weight']=r['frequency_raw']/total
    write_csv(OUT/'contracts/l3_weights.csv',rows)
    write(OUT/'contracts/spending_aggregates.json',{'aggregates':AGG,'CA_total':76750,'US_total':78535,
      'periods':{'CA':2023,'US':2024},'formula':'w_l3 = normalize(0.5*(CAannual/76750)*allocation/CAticket + 0.5*(USannual/78535)*allocation/USticket)',
      'survey_not_frequency':'Tickets and fine-category allocations are authored assumptions; household/consumer-unit populations and years differ.',
      'proxy_caveats':'CA transit uses public minus air; US transit/air share a broad transport proxy. Housing subdivisions, recreation subdivisions and residual buckets are authored. Medical excludes most insurance. Other retail uses apparel proxy. No claim of survey-estimated L3 counts.'})
    sources=json.loads((V4/'sources.json').read_text());sources.update(seed=SEED,parent_seed=202610274,
      parent_dataset_root=str(V4),parent_frozen_sha256=sha(V4/'frozen_splits.json'),
      public_aggregates=[{'url':CA_URL,'retrieved':'2026-10-27','reference_period':2023,'license':'Statistics Canada Open Licence','attribution':'Statistics Canada, Survey of Household Spending, 2023, released 2025-05-21; Table 11-10-0222-01'},
        {'url':US_URL,'retrieved':'2026-10-27','reference_period':2024,'license':'U.S. government public domain','attribution':'Bureau of Labor Statistics, Consumer Expenditures 2024, Table A/B, released 2025-12-19'}])
    write(OUT/'sources.json',sources)
    shutil.copyfile(V4/'contracts/chain_map.json',OUT/'contracts/chain_map.json')
    print('contracts',len(rules),'payable',sum(v['allowed'] for v in eligibility.values()),flush=True)

if __name__=='__main__':main()
