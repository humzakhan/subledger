"""Explicit fictional public-operator fare events, never station POI charges."""
from catv41_common import *

def transit_parents(target: int) -> list[dict]:
    specs=[('CA','QC','STM OPUS TRANSIT',['3.75','4.00','4.25']),
      ('CA','ON','PRESTO TRANSIT',['3.30','3.35','3.70','4.00']),
      ('CA','BC','COMPASS TRANSIT',['2.65','3.20','3.35','4.65','6.35']),
      ('US','NY','MTA NYCT PAYGO',['2.90','3.00','5.80','6.00']),
      ('US','IL','VENTRA TRANSIT',['2.25','2.50','5.00']),
      ('US','CA','CLIPPER TRANSIT',['2.50','2.75','3.00','5.50'])]
    rows=[]
    for i in range(target):
        country,reg,name,amounts=specs[i%len(specs)]
        hh=f'fare41-{i:07d}';sp=partition('household|'+hh)
        if sp in SPLITS[3:]:sp='test_unseen_city'
        french=country=='CA' and reg=='QC' and i%10<7
        text=('ACHAT TITRE ' if french else 'PURCHASE ')+name
        source={'id':hh+'-t0','descriptor':text,'amount_sign':'negative','amount_bucket':'1_10',
          'account_type':'credit_card','label':'public_transit_fare','flags':{}}
        rows.append({'source':source,'l3':'public_transit_facility_or_service','household':hh,'split':sp,
          'source_file':'authored_public_operator_fares_v1','transit_service':True,
          'country':country,'region':reg,'language':'fr' if french else 'en',
          'fare_amount':amounts[number('fare_amount|'+hh)%len(amounts)]})
    write(OUT/'contracts/transit_payments.json',{'specifications':specs,'rows':target,
      'origin':'Authored hypothetical descriptors and fare bands with public agency/product names, not copied statements, current tariff verification, or new places acquisition.',
      'basis':'pre-test VAL fix registration: replace unsupported station/charter POIs with explicit public-operator fare evidence',
      'split_policy':'whole fictional household groups; generic formats can recur in ordinary splits, no unseen-brand claim'})
    return rows
