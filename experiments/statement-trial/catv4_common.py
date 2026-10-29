"""Local public/synthetic categorizer v4 contracts; no private input discovery."""
from __future__ import annotations
import hashlib
import json
import random
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
import yaml
from normalize import repair, normalize, MOJIBAKE as LEGACY_MOJIBAKE
from places_lookup import norm_key, descriptor_key
from places_eval import rendered

SEED=202610274
HERE=Path(__file__).resolve().parent
DATA=Path('/mnt/f/projects/finance-models-data')
REF=DATA/'reference/places'
OUT=DATA/'synthetic/categorizer-v4'
NATIVE=Path('/home/humza/tickmark-train/categorizer-v4')
SOURCE=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')
TAX=Path('/mnt/f/projects/fml-catv4-wt/docs/taxonomy/taxonomy_v2.yaml')
SPLITS=('train','val','test_unseen_city','test_unseen_chain','not_in_db_control','test_fr_qc')
FORBIDDEN=re.compile(r'private(?:[/\\]|\b)|real-v1|holdout',re.I)
# C2/C3 UTF-8 bytes decoded as latin1/cp1252 need a continuation-byte
# character. A lone valid French Â or Portuguese Ã is not encoding damage.
MOJIBAKE=re.compile(r'[ÃÂ][\u0080-\u00bf€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ]|â[\u0080-\u00bf€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ]{2}|ðŸ|�|(?<=\w)\?(?=\w)')
REGIONS={'quebec':'QC','québec':'QC','pq':'QC','qc':'QC','ontario':'ON','on':'ON',
 'british columbia':'BC','bc':'BC','alberta':'AB','ab':'AB','manitoba':'MB','mb':'MB',
 'saskatchewan':'SK','sk':'SK','nova scotia':'NS','ns':'NS','new brunswick':'NB','nb':'NB',
 'newfoundland and labrador':'NL','nl':'NL','prince edward island':'PE','pe':'PE',
 'yukon':'YT','yt':'YT','northwest territories':'NT','nt':'NT','nunavut':'NU','nu':'NU'}

def encode(v: object) -> bytes:
    return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')

def write(p: Path,v: object) -> None:
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(encode(v))

def sha(p: Path) -> str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()

@lru_cache(maxsize=200000)
def number(s: str) -> int:
    return int.from_bytes(hashlib.sha256((str(SEED)+'|'+s).encode()).digest()[:8],'big')

def partition(key: str) -> str:
    n=number(key)%100
    return SPLITS[0 if n<60 else 1 if n<70 else 2 if n<80 else 3 if n<88 else 4 if n<95 else 5]

def region(value: str,country: str) -> str:
    return REGIONS.get(norm_key(value),value.upper().strip()) if country=='CA' else value.upper().strip()

def city_group(city: str,reg: str,country: str) -> str:
    return country+'|'+reg+'|'+norm_key(city)

def taxonomy() -> dict:
    return yaml.safe_load(TAX.read_text(encoding='utf-8'))

def crosswalk(r: dict) -> tuple[str|None,str]:
    """Only explicit source strings/flags disambiguate legacy transaction classes."""
    text=norm_key(r['descriptor']);label=r['label'];positive=r['amount_sign']=='positive'
    if r.get('flags',{}).get('refund') and re.search(r'\b(refund|remboursement|return)\b',text):
        return 'merchant_refund','explicit_refund'
    if label=='credit_card_payment':return 'card_payment','direct'
    rules={
      'internal_transfer':[(r'own account|internal transfer|virement interne','internal_transfer'),
         (r'interac|e transfer|etransfer','person_to_person_transfer'),
         (r'wire|remittance','international_remittance'),(r'investment|brokerage','investment_transfer')],
      'income':[(r'payroll|salary|paie|salaire','payroll_income'),
         (r'interest earned|interest credit|interet|intérêt','interest_income'),
         (r'pension','pension_income'),(r'benefit|allocation','benefit_income')],
      'cash_atm':[(r'withdrawal|retrait','cash_withdrawal'),(r'cash deposit|depot especes','cash_deposit')],
      'fees_interest':[(r'overdraft|decouvert','overdraft_fee'),(r'annual fee','card_annual_fee'),
         (r'foreign exchange fee|fx fee','foreign_exchange_fee'),
         (r'purchase interest|card interest','card_interest'),(r'mortgage interest','mortgage_interest'),
         (r'loan interest','loan_interest'),(r'interest earned|interest credit','interest_income'),
         (r'monthly account fee|account service fee|frais mensuels|frais de service','bank_fee')],
      'government_taxes':[(r'tax refund|remboursement impot','tax_refund'),
         (r'property tax|taxe fonciere','property_tax'),(r'gst|hst|qst|tps|tvq|sales tax','sales_tax_remittance'),
         (r'payroll tax','payroll_tax_remittance'),(r'income tax|impot revenu','income_tax')],
    }
    for pattern,leaf in rules.get(label,[]):
        if re.search(pattern,text):
            if leaf in ('cash_withdrawal','cash_deposit') and positive!=(leaf=='cash_deposit'):
                return None,'contradictory_cash_direction'
            return leaf,'explicit_descriptor_rule'
    return None,'ambiguous_crosswalk'

def amount_ranges(contract: dict) -> dict:
    # Fictional per-L3 table; broad bands are deliberately conservative, not a
    # learned distribution or a claim that all place categories are expenditures.
    bands={'food_and_drink':('2.00','250.00'),'shopping':('3.00','800.00'),
      'lodging':('45.00','1800.00'),'health_care':('10.00','1500.00'),
      'education':('15.00','2500.00'),'services_and_business':('20.00','2500.00'),
      'travel_and_transportation':('2.50','600.00'),'lifestyle_services':('10.00','500.00'),
      'arts_and_entertainment':('5.00','300.00'),'sports_and_recreation':('5.00','400.00')}
    overrides={'coffee_shop':('2.00','35.00'),'cafe':('2.00','65.00'),
      'gas_station':('10.00','180.00'),'ev_charging_station':('2.00','60.00'),
      'parking_lot':('2.00','60.00'),'payroll_income':('500.00','6500.00'),
      'bank_fee':('1.00','35.00'),'card_interest':('1.00','250.00')}
    return {k:{'min':overrides.get(k,bands.get(v['l1'],('5.00','700.00')))[0],
      'max':overrides.get(k,bands.get(v['l1'],('5.00','700.00')))[1],
      'currency_scope':['CAD','USD'],'scale':2,'distribution':'uniform_integer_cents_fictional'}
      for k,v in contract['l3'].items()}

def decimal_amount(rng: random.Random,low: str,high: str) -> str:
    return str(Decimal(rng.randint(int(Decimal(low)*100),int(Decimal(high)*100)))/Decimal('100'))

def merchant_rows(p: dict,contract: dict,ranges: dict) -> list[dict]:
    # A replacement character destroys locality evidence. Exclude this parent;
    # never guess a spelling from a damaged public source locality.
    if MOJIBAKE.search(p['city']):return []
    rng=random.Random(number('render|'+str(p['id'])))
    name=repair(p['name'])
    base={**p,'name':name}
    variants=rendered(base)
    suffix=' '+p['city']+' '+p['region']
    food=contract['l3'][p['l3']]['l1']=='food_and_drink'
    variants += [dict(descriptor='SP '+name+suffix,variant='sp_locality'),
      dict(descriptor=('Uber Eats *' if food else 'PAYPAL *')+name+suffix,variant='uber_style' if food else 'paypal_locality'),
      dict(descriptor=('DOORDASH*' if food else 'SQ *')+name+suffix,variant='doordash_style' if food else 'sq_locality'),
      dict(descriptor=name.lower()+' #'+str(100+rng.randrange(9900))+suffix,variant='lowercase_store')]
    result=[];leaf=contract['l3'][p['l3']]
    for i,v in enumerate(variants):
        fr=p['country']=='CA' and (p['split']=='test_fr_qc' or i<(7 if p['region']=='QC' else 1))
        profile=i%3
        prefix=(('ACHAT ','PAIEMENT CARTE ','DÉBIT '),('PURCHASE ','POS ','DEBIT '))[not fr][profile]
        text=prefix+repair(v['descriptor'])
        ops=[v['variant'],'generic_profile_'+str(profile),'fr_wrapper' if fr else 'en_wrapper']
        if i==4:ops.append('accent_loss');text=''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c))
        amount=decimal_amount(rng,ranges[p['l3']]['min'],ranges[p['l3']]['max'])
        result.append({'id':f"p{p['id']}-r{i:02d}",'descriptor':text,'descriptor_norm':normalize(text),
          'amount':amount,'currency':'CAD' if p['country']=='CA' else 'USD','sign':'negative',
          'date':str(date(2025,1,1)+timedelta(days=rng.randrange(730))),
          'account_type':rng.choice(('chequing','savings','credit_card','LOC')),
          'client_type':rng.choice(('personal','self_employed','rental')),
          'l1':leaf['l1'],'l2':leaf['l2'],'l3':p['l3'],'budget_view':leaf['budget'],
          'bookkeeping_view':leaf['bookkeeping'],'needs_context':leaf['bookkeeping']['status']=='needs_context',
          'place_id':p['id'],'chain_id':p['chain_id'],'city':p['city'],'region':p['region'],'country':p['country'],
          'label_source':p['label_source'],'map_confidence':p['map_confidence'],
          'lookup_resolvable':False,'render_ops':ops,'language':'fr' if fr else 'en','split':p['split'],
          'group_ids':{'place':str(p['id']),'chain':p['chain_id'],'business':p['business_group'],
            'city':p['city_group'],'normalized_name':p['norm_key']},
          'source_id':p['source_id'],'source_version':p['source_version'],'source_license':p['license'],
          'operating_status':p['operating_status'],'amount_origin':'fictional_l3_range',
          'taxonomy_version':contract['version'],'generator_version':'catv4-1'})
    return result

def nonmerchant_row(p: dict,contract: dict) -> dict:
    r=p['source'];leaf=contract['l3'][p['l3']];rng=random.Random(number('nonmerchant|'+r['id']))
    buckets={'lt1':('0.01','0.99'),'1_10':('1.00','9.99'),'10_50':('10.00','49.99'),
      '50_200':('50.00','199.99'),'200_1000':('200.00','999.99'),'ge1000':('1000.00','6500.00')}
    low,high=buckets[r['amount_bucket']]
    text=repair(r['descriptor']);fr=bool(re.search(r'virement|retrait|frais|paie|d[ée]p[oô]t',text,re.I))
    return {'id':'n-'+r['id'],'descriptor':text,'descriptor_norm':normalize(text),
      'amount':decimal_amount(rng,low,high),'currency':'CAD','sign':r['amount_sign'],
      'date':str(date(2025,1,1)+timedelta(days=rng.randrange(730))),
      'account_type':{'business_chequing':'chequing','heloc':'LOC','loc':'LOC','line_of_credit':'LOC'}.get(r['account_type'],r['account_type']),
      'client_type':'self_employed' if r.get('flags',{}).get('business') else 'personal',
      'l1':leaf['l1'],'l2':leaf['l2'],'l3':p['l3'],'budget_view':leaf['budget'],
      'bookkeeping_view':leaf['bookkeeping'],'needs_context':leaf['bookkeeping']['status']=='needs_context',
      'place_id':None,'chain_id':None,'city':None,'region':None,'country':None,
      'label_source':'nonmerchant_crosswalk','map_confidence':'explicit_synthetic_descriptor_rule',
      'lookup_resolvable':False,'render_ops':['legacy_descriptor_preserved','amount_date_context_generated'],
      'language':'fr' if fr else 'en','split':p['split'],'group_ids':{'household':p['household']},
      'source_row_id':r['id'],'source_legacy_label':r['label'],'source_file':p['source_file'],
      'amount_origin':'fictional_source_bucket','currency_origin':'fictional_CAD_context_not_recovered',
      'taxonomy_version':contract['version'],'generator_version':'catv4-1'}
