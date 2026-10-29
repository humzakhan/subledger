"""VAL/contract-only correction rules, frozen before reading any test sample."""
from catv41_common import *

RULES=[
 {'id':'nature_or_civic_nonpayee','l3':'*','pattern':r'\b(national wildlife refuge|wildlife refuge|nature preserve|nature reserve|state park|national park|county park|park district|courthouse|public library|police station|fire station)\b','reason':'protected/civic location is not evidence of a payable merchant'},
 {'id':'transit_operator_positive','l3':['public_transit_facility_or_service'],'pattern':r'\b(transit|metro|transportation authority|transport authority|public transportation|bus lines?|trolley|tramway|commuter)\b','require':True,'reason':'require visible public passenger operator evidence, not arbitrary source category'},
 {'id':'transit_infrastructure_or_charter','l3':['public_transit_facility_or_service'],'pattern':r'\b(station|stop|shelter|depot|garage|center|centre|terminal|bus sales|school bus|coaches?|charter|limousine|limo)\b','reason':'site/infrastructure, dealer, school/charter coach is not ordinary public fare payee'},
 {'id':'chauffeur_not_short_fare','l3':['taxi_or_ride_share_service'],'pattern':r'\b(limousine|limo|chauffeur|charter|worldwide transportation)\b','reason':'specialized chauffeured service does not support small routine fare amount contract'},
 {'id':'amusement_park_not_tour','l3':['amusement_park'],'pattern':r'\b(tours?|cruises?|charter|safari)\b','reason':'tour operator is not amusement park'},
 {'id':'warehouse_club_not_supplier','l3':['warehouse_club_store'],'pattern':r'\b(welding|industrial|electrical supply|plumbing supply|gas and welding|construction supply)\b','reason':'trade supplier is not household membership warehouse club'},
 {'id':'retail_not_contracting','l3':['hardware_home_and_garden_store'],'pattern':r'\b(locating|locators?|contractors?|contracting|construction|excavating|roofing|paving|plumbing services?|electricians?)\b','reason':'service contractor, not retail home/hardware store'},
 {'id':'sports_facility_not_retail','l3':['sports_complex','sport_or_fitness_facility'],'pattern':r'\b(sporting goods|sportswear|sports apparel|equipment store|pro shop)\b','reason':'retailer is not sports facility'},
 {'id':'general_store_not_clinic','l3':['superstore','warehouse_club_store'],'pattern':r'\b(therapy|counselling|counseling|rehabilitation|clinic|dental|chiropractic|massage|rage room)\b','reason':'clinical/wellness/experiential service contradicts superstore/warehouse club'},
 {'id':'groceries_not_alcohol_only','l3':['food_and_beverage_store'],'pattern':r'\b(liquor|lcbo|saq|wine and spirits|beer store|beer shop)\b','reason':'alcohol-only payee does not support food.groceries budget contract'},
 {'id':'telecom_billing_not_installer','l3':['telecommunications_service'],'pattern':r'\b(cabling|installation|repair|contractor|wiring|fiber optics|network solutions|equipment|supply)\b','reason':'installer/equipment service is not recurring household telecom billing provider'},
]

def main():
    path=OUT/'reports/val_fix_registration.json'
    if path.exists():raise FileExistsError(path)
    write(path,{'basis':'VAL rows and general source/format contract integrity only; no test review rows read at registration',
      'frozen_before_test_sample_read':True,'rules':RULES,
      'format_fixes':['BILL PAYMENT/PAD utility profiles use chequing, not credit-card account',
        'conservative direct-only shopping processors; fast-food only direct or delivery processors'],
      'transit_backfill':'If payable physical public operators cannot supply target frequencies, add explicitly authored STM OPUS/PRESTO/COMPASS/MTA NYCT/VENTRA/CLIPPER fare events, household-disjoint generic templates, never source POI payments. Amounts fictional routine fare bands.',
      'weight_policy':'unchanged aggregate/ticket weights, payability filters only; fixed caps remain 1000 events/place, 2000/chain',
      'initial_shards_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),
      'source_code_sha256':sha(Path(__file__))})
    print('VAL RULES FROZEN',sha(path),flush=True)

if __name__=='__main__':main()
