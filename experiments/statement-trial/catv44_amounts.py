"""Exact sourced price scenarios and bounded fictional merchant-type tickets."""
import json
import random
import re
from decimal import Decimal,ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path

OUT=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.4')
# provider token, plan, currency, pre-tax base, source URL. Read 2026-10-28.
PRICES=[
 ('NETFLIX.COM','Standard with ads','USD','8.99','https://www.netflix.com/title/83195154'),
 ('NETFLIX.COM','Standard','USD','19.99','https://www.netflix.com/title/83195154'),
 ('NETFLIX.COM','Standard with ads','CAD','7.99','https://www.netflix.com/ca/title/83195154'),
 ('NETFLIX.COM','Standard','CAD','18.99','https://www.netflix.com/ca/title/83195154'),
 ('SPOTIFY','Premium Individual','CAD','13.99','https://www.spotify.com/ca-en/premium/'),
 ('SPOTIFY','Premium Individual','USD','12.99','https://www.spotify.com/us/premium/'),
 ('MICROSOFT*365','Personal monthly','USD','9.99','https://www.microsoft.com/en-us/microsoft-365/buy/compare-all-microsoft-365-products'),
 ('MICROSOFT*365','Personal monthly','CAD','11.50','https://www.microsoft.com/en-ca/microsoft-365/buy/compare-all-microsoft-365-products'),
 ('ADOBE CREATIVE CLOUD','Photography 1TB annual billed monthly','CAD','25.99','https://www.adobe.com/creativecloud/plans.html?msockid=21293a10ee176a46316b2cd5ef0a6bd3'),
 ('AUDIBLE MEMBERSHIP','Premium monthly','USD','14.95','https://www.audible.com/ep/memberbenefits'),
 ('AUDIBLE MEMBERSHIP','Standard monthly','CAD','8.99','https://www.audible.ca/ep/memberbenefits'),
 ('KINDLE UNLIMITED','Kindle+ monthly (legacy descriptor)','USD','11.99','https://www.aboutamazon.com/news/devices/what-is-kindle-plus'),
 ('DIGITALOCEAN','Basic regular 1GiB full month no extras','USD','6.00','https://www.digitalocean.com/pricing/droplets'),
 ('DIGITALOCEAN','Basic regular 2GiB full month no extras','USD','12.00','https://www.digitalocean.com/pricing/droplets'),
 ('AKAMAI LINODE','Nanode 1GB full month no extras','USD','5.00','https://www.akamai.com/cloud/pricing/cpu'),
]
TAX_SCENARIOS={'CAD':[('CA-ON fictional billing', '0.13'),('CA-QC fictional billing','0.14975')],
 'USD':[('US-OR fictional billing non-taxed','0.00')]}
# Explicit authored conservative totals, not platform policies or live tariffs.
DELIVERY_MINIMUM={'DOORDASH':{'CAD':'15.00','USD':'12.00'},'UBER EATS':{'CAD':'15.00','USD':'12.00'},'SKIP':{'CAD':'15.00','USD':'12.00'}}

def price_contract() -> dict:
    result=[]
    for provider,plan,currency,base,url in PRICES:
        for scenario,rate in TAX_SCENARIOS[currency]:
            total=(Decimal(base)*(Decimal('1')+Decimal(rate))).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
            result.append({'id':f'price43-{len(result):03d}','provider':provider,'plan':plan,'currency':currency,
              'base':base,'tax_rate':rate,'tax_scenario':scenario,'amount':str(total),'url':url,'retrieved':'2026-10-28'})
    return {'version':'catv44-price-1','entries':result,'tax_basis':'explicit fictional billing scenarios; rates authored, no claim of universal taxation; no FX',
      'date_policy':'snapshot transaction date 2026-10-28; no historical pricing claim','rounding':'Decimal ROUND_HALF_UP aggregate tax to .01',
      'delivery_minimum':DELIVERY_MINIMUM,'delivery_basis':'authored plausible order total floors; no claim that these are mandatory platform minimums',
      'unconfirmed':'CAD Kindle not emitted; CA Adobe list price from official indexed public page; USD-only DigitalOcean, no invented CAD conversion'}

@lru_cache(maxsize=1)
def prices() -> dict:
    return json.loads((OUT/'contracts/merchant_amounts.json').read_text())

def inherited_apply_amount(r: dict,p: dict,ranges: dict) -> None:
    from catv44_common import number,decimal_amount
    text=r['descriptor'].upper()
    if p.get('digital_service'):
        token=next((v for v in sorted({x['provider'] for x in prices()['entries']},key=len,reverse=True) if v in text),None)
        currency=p.get('price_currency',r['currency'])
        choices=[x for x in prices()['entries'] if x['provider']==token and x['currency']==currency]
        if not choices:raise ValueError(('no verified subscription price',token,currency))
        point=choices[number('price|'+r['id'])%len(choices)]
        # The explicit tax scenario owns subscription billing geography; do not
        # leave inherited recipe geography looking like a contradictory tax claim.
        billing_country='CA' if point['tax_scenario'].startswith('CA-') else 'US'
        billing_region=point['tax_scenario'].split()[0].split('-')[1]
        r.update(amount=point['amount'],currency=currency,price_point_id=point['id'],subscription=True,
          amount_origin='sourced_plan_with_explicit_fictional_tax_scenario',currency_origin='sourced_plan_currency',date='2026-10-28',
          subscription_provider=point['provider'],subscription_plan=point['plan'],tax_scenario=point['tax_scenario'],
          source_recipe_country=p['country'],country=billing_country,region=billing_region,
          billing_country=billing_country,billing_region=billing_region)
        if p.get('source_file')=='authored_sourced_subscription_provider_v43':
            r.update(acceptance_path='authored_subscription_provider',acceptance_evidence=point['url'],merchant_name=point['provider'])
    elif p.get('transport_provider'):
        amounts=p['transport_amounts'];r.update(amount=amounts[number('transport|'+r['id'])%len(amounts)],
          amount_origin='fictional_discrete_transport_ticket',transport_provider=True,transport_source=p['transport_source'],
          acceptance_path='authored_transport_provider',acceptance_evidence=p['transport_source'],merchant_name=p['transport_name'],
          label_source='authored_sourced_transport_provider',render_ops=['authored_sourced_transport_ticket'])
    elif r['place_id'] is not None:
        low=ranges[r['l3']]['min'];high=ranges[r['l3']]['max']
        platform=next((k for k in DELIVERY_MINIMUM if k in r.get('processor','').upper()),None)
        if platform:
            low=str(max(Decimal(low),Decimal(DELIVERY_MINIMUM[platform][r['currency']])))
            high=str(max(Decimal(high),Decimal(low)))
            r.update(delivery_platform=platform,delivery_minimum=low)
        if r.get('amount_subtype')=='chauffeured_vehicle':low='60.00'
        r['amount']=decimal_amount(random.Random(number('ticket43|'+r['id'])),low,high)
        r['amount_origin']='fictional_merchant_type_ticket_with_delivery_floor'
    elif r['l3'] in ('cash_withdrawal','cash_deposit'):
        # Existing review also noted fractional ATM denominations.
        r['amount']=str((Decimal(r['amount'])/Decimal('20')).quantize(Decimal('1'),rounding=ROUND_HALF_UP)*Decimal('20'))
        if Decimal(r['amount'])<Decimal(ranges[r['l3']]['min']):r['amount']=str(((Decimal(ranges[r['l3']]['min'])/Decimal('20')).to_integral_value(rounding='ROUND_CEILING'))*Decimal('20'))
        r['amount_origin']='fictional_20_unit_cash_denomination'
    value=Decimal(r['amount']);limits=ranges[r['l3']]
    if not value.is_finite() or not Decimal(limits['min'])<=value<=Decimal(limits['max']):
        raise ValueError(('final amount outside frozen L3 contract',r['l3'],r['amount']))

def subtype(p: dict) -> str|None:
    from catv44_rules import fold,phrase
    t=fold(p.get('name',''))
    if p['l3']=='taxi_or_ride_share_service':
        return 'taxi_chauffeur' if phrase(t,'towncar|town car|limousine|limo|chauffeur') else 'taxi_local'
    if p.get('name_subtype')=='bakery_no_dedicated_taxonomy_leaf':return 'bakery'
    if p['l3']=='convenience_store':return 'convenience'
    if p['l3']=='market':return 'corner_grocery'
    if p['l3']=='food_and_beverage_store':
        return 'grocery' if p.get('brand_region_id') or phrase(t,'supermarket|supermarche') else 'corner_grocery'
    return None

@lru_cache(maxsize=1)
def ticket_contract() -> dict:
    return json.loads((OUT/'contracts/ticket_subtypes_v44.json').read_text())

def apply_amount(r: dict,p: dict,ranges: dict) -> None:
    inherited_apply_amount(r,p,ranges)
    if r['place_id'] is not None:
        from catv44_common import number,decimal_amount
        kind=subtype(p)
        if kind:
            spec=ticket_contract()[kind]
            low=max(Decimal(spec['min']),Decimal(ranges[r['l3']]['min']),Decimal(r.get('delivery_minimum','0')))
            high=min(Decimal(spec['max']),Decimal(ranges[r['l3']]['max']))
            if low>high:raise ValueError(('incompatible ticket ranges',kind))
            r.update(amount=decimal_amount(random.Random(number('ticket44|'+r['id'])),str(low),str(high)),
              ticket_subtype=kind,amount_origin='fictional_bounded_v44_subtype',amount_subtype='chauffeured_vehicle' if kind=='taxi_chauffeur' else kind)
    if p.get('fare_product'):
        r.update(fare_product=p['fare_product'],fare_source=p['fare_source_v44'],date='2026-10-28',
          amount_origin='sourced_fare_or_pass' if 'STORED VALUE' not in p['fare_product'] else 'authored_stored_value_credit',
          acceptance_evidence=p['fare_source_v44'])
