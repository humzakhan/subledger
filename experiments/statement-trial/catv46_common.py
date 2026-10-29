"""V4.1 contracts layered over the unchanged v4 helpers."""
from catv4_common import *
import catv4_common as v4
import csv

V4=OUT
V42=DATA/'synthetic/categorizer-v4.3'
V41=DATA/'synthetic/categorizer-v4.1'
SEED=202610280
OUT=DATA/'synthetic/categorizer-v4.6'
NATIVE=Path('/home/humza/tickmark-train/categorizer-v4.6')
SOURCE=REF/'places_v1.sqlite'
v4.SEED=SEED
v4.number.cache_clear()

def taxonomy() -> dict:
    return json.loads((OUT/'contracts/taxonomy_v2.json').read_text())

def partition(key: str) -> str:
    # Frozen v4 assignment lineage; v4.1 seed affects sampling/rendering only.
    n=int.from_bytes(hashlib.sha256(('202610274|'+key).encode()).digest()[:8],'big')%100
    return SPLITS[0 if n<60 else 1 if n<70 else 2 if n<80 else 3 if n<88 else 4 if n<95 else 5]

@lru_cache(maxsize=1)
def processors() -> dict:
    return json.loads((OUT/'contracts/processor_plausibility.json').read_text())

def merchant_rows(p: dict,contract: dict,ranges: dict) -> list[dict]:
    rows=v4.merchant_rows(p,contract,ranges)
    name=clean_name(repair(p['name']));local=p.get('render_city',p['city'])+' '+p['region']
    store=str(1000+number('store|'+str(p['id']))%999000)
    terminal=str(100000+number('terminal|'+str(p['id']))%900000)
    l2=contract['l3'][p['l3']]['l2'];pc=processors()[l2]
    allowed=pc['chain_allowed'] if p['chain_id'] else pc['allowed']
    if p['l3'] in pc['direct_only_l3']:allowed=['']
    if p['l3'] in pc.get('l3_allowed',{}):allowed=pc['l3_allowed'][p['l3']]
    retail=contract['l3'][p['l3']]['l1'] in ('shopping','food_and_drink') or l2.endswith('fuel_and_charging')
    billed=l2.endswith(('utilities','communications'))
    for i,r in enumerate(rows):
        if i>=p.get('variants',10):break
        fr=r['language']=='fr'
        wrapper=('ACHAT ' if fr else 'PURCHASE ') if i%3==0 else ('PAIEMENT CARTE ' if fr else 'POS ') if i%3==1 else ('DÉBIT ' if fr else 'DEBIT ')
        if billed:wrapper=(('PAIEMENT FACTURE ','PRÉLÈVEMENT AUTORISÉ ','PAIEMENT RÉCURRENT ') if fr else ('BILL PAYMENT ','PREAUTHORIZED DEBIT ','RECURRING PAYMENT '))[i%3]
        proc=allowed[number('processor|'+str(p['id'])+'|'+str(i))%len(allowed)] if i in (0,3,7) else ''
        display=name.upper() if i%3==0 else name.lower() if i==9 else name
        # Keep whole audited merchant names.
        if i==4:display=''.join(c for c in unicodedata.normalize('NFKD',display) if not unicodedata.combining(c))
        suffix=(' STORE #'+store) if retail and i in (1,9) else (' TERM '+terminal) if i==8 and not billed else (' REF '+terminal) if i==8 and billed else ''
        # Preserve actual locality; change inclusion/style, never invent a town.
        locality=(' '+local) if i not in (5,6) else (' '+p['region']) if i==6 else ''
        text=wrapper+proc+display+suffix+(' |'+locality if locality else '')
        r.update(descriptor=text,descriptor_norm=normalize(text),processor=proc,
          store_token='STORE #'+store if retail and i in (1,9) else None,
          terminal_token='TERM '+terminal if i==8 and not billed else None,
          render_ops=['catv46_place_seeded',f'profile_{i}','fr_wrapper' if fr else 'en_wrapper',
            'processor:'+proc if proc else 'direct_merchant','source_locality' if locality else 'no_locality',
            'full_name'],
          generator_version='catv46-2',bookkeeping_rule_id=contract['l3'][p['l3']]['bookkeeping']['rule_id'],
          needs_context=contract['l3'][p['l3']]['bookkeeping']['needs_context'])
    rows=rows[:p.get('variants',10)]
    if not rows:return []
    # Frequency resampling: ten visible descriptor designs, bounded repeated
    # fictional events. Entire source place remains in its single frozen split.
    import copy
    events=[]
    for j in range(p.get('event_count',len(rows))):
        r=copy.deepcopy(rows[j%len(rows)])
        r['id']=r['id']+f'-e{j//len(rows):03d}'
        rng=random.Random(number('event|'+r['id']))
        r.update(amount=decimal_amount(rng,ranges[p['l3']]['min'],ranges[p['l3']]['max']),
          date=str(date(2025,1,1)+timedelta(days=rng.randrange(730))),
          account_type=rng.choices(('credit_card','chequing','savings'),weights=(70,29,1))[0],
          client_type=rng.choices(('personal','self_employed','rental'),weights=(85,12,3))[0])
        if billed and (j%len(rows))%3 in (0,1):r['account_type']='chequing'
        r['render_ops'].append('frequency_resampled_event')
        events.append(r)
    for r in events:
        r.update(acceptance_path=p['acceptance_path'],acceptance_evidence=p['acceptance_evidence'],merchant_name=p['name'],audit_identity=p['audit_identity'],
          repetition_group='chain:'+p['chain_id'] if p.get('chain_id') else 'payee:'+p['norm_key'])
        if p.get('render_city')=='':
            r.update(city=None,city_origin='source_locality_omitted_as_unreliable')
        if p['l3']=='taxi_or_ride_share_service' and re.search(r'\b(?:town ?car|limousine|limo|chauffeur)\b',norm_key(p['name'])):
            r['amount']=decimal_amount(random.Random(number('chauffeur|'+r['id'])),'60.00',ranges[p['l3']]['max'])
            r['amount_subtype']='chauffeured_vehicle'
    for r in events:
        apply_amount(r,p,ranges)
        apply_ticket(r,p,ranges)
    return events

def nonmerchant_row(p: dict,contract: dict) -> dict:
    r=v4.nonmerchant_row(p,contract)
    r.update(generator_version='catv46-2',processor='',bookkeeping_rule_id=contract['l3'][p['l3']]['bookkeeping']['rule_id'],
      needs_context=contract['l3'][p['l3']]['bookkeeping']['needs_context'])
    if p.get('jurisdiction'):
        r.update(country=p['country'],region=p['region'],currency='CAD' if p['country']=='CA' else 'USD',
          language=p['language'],jurisdiction=p['jurisdiction'],government_payment=True,
          label_source='authored_government_contract',render_ops=['fictional_bill_payment' if p['style']=='bill' else 'fictional_PAD',p['language']],
          amount_origin='fictional_government_range',currency_origin='authored_jurisdiction',
          account_type='chequing',client_type=p.get('client_type','personal'))
    if p.get('digital_service'):
        rng=random.Random(number('digital_amount|'+p['source']['id']))
        limits={'streaming_subscription':('8.00','25.00'),'software_subscription':('7.00','85.00'),
          'cloud_hosting':('5.00','200.00'),'digital_content':('1.00','25.00')}
        r.update(digital_service=True,country=p['country'],language=p['language'],
          currency='CAD' if p['country']=='CA' else 'USD',label_source='authored_explicit_digital_contract',
          account_type='credit_card',amount=decimal_amount(rng,*limits[p['l3']]),
          amount_origin='fictional_digital_service_range',currency_origin='authored_billing_country',
          render_ops=['authored_remote_recurring_payment','visible_service_disambiguator'])
    if p.get('transit_service'):
        r.update(transit_service=True,country=p['country'],region=p['region'],language=p['language'],
          currency='CAD' if p['country']=='CA' else 'USD',label_source='authored_public_operator_fare',
          account_type='credit_card',amount=p['fare_amount'],amount_origin='fictional_discrete_fare_band',
          currency_origin='authored_operator_country',render_ops=['authored_public_operator_fare'])
        if p.get('fare_product'):
            r.update(date='2026-10-28',fare_product=p['fare_product'],fare_operator=p['fare_operator'],fare_source_url=p['fare_source_url'],fare_snapshot='2026-10-28')
    if p.get('direct_group'):
        r['chain_id']=p['direct_group']
        r['group_ids'].update(chain=p['direct_group'],business=p['direct_group'],normalized_name=p['direct_normalized_provider'])
        r['direct_identity_version']='catv46-direct-1'
    if p.get('biller'):
        r.update(biller=True,biller_name=p['biller_name'],biller_source=p['biller_source'],
          country=p['country'],region=p['region'],currency='CAD' if p['country']=='CA' else 'USD',
          language=p['language'],account_type='chequing',processor='',
          label_source='authored_sourced_consumer_biller',acceptance_path='authored_biller',
          acceptance_evidence=p['biller_source'],merchant_name=p['biller_name'],render_ops=['authored_consumer_bill'])
    elif p.get('digital_service') or p.get('transit_service'):
        r.update(acceptance_path='inherited_authored_provider',acceptance_evidence=p['source_file'],merchant_name=p['source']['descriptor'])
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text()) if not _ranges else _ranges
    if not _ranges:_ranges.update(ranges)
    lim=ranges[p['l3']]
    if not Decimal(lim['min'])<=Decimal(r['amount'])<=Decimal(lim['max']):
        r['amount']=decimal_amount(random.Random(number('range|'+r['id'])),lim['min'],lim['max'])
        r['amount_origin']='fictional_per_l3_range'
    r['bookkeeping_view']=contract['l3'][p['l3']]['bookkeeping']
    apply_amount(r,p,ranges)
    if p.get('audit_identity'):
        r.update(audit_identity=p['audit_identity'],audit_prompt_version=p['audit_prompt_version'],audit_model_sha256=p['audit_model_sha256'])
    return r

def write_csv(path: Path,rows: list[dict]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

_ranges: dict={}

from catv46_rules import clean_name,token_truncate
from catv46_amounts import apply_amount

from catv46_tickets import apply_ticket

# Layered correction keeps the inherited descriptor designs, exact subscription
# and fare contracts, while bounding consumer physical tickets independently.
_merchant_rows_v45 = merchant_rows
_nonmerchant_row_v45 = nonmerchant_row

def merchant_rows(p: dict, contract: dict, ranges: dict) -> list[dict]:
    from catv46_policy import amount_cap
    rows = _merchant_rows_v45(p, contract, ranges)
    for r in rows:
        low = Decimal(ranges[p['l3']]['min'])
        high = amount_cap(p, ranges)
        if p.get('ticket_tier') in ('luxury','furniture'):
            high = min(high, Decimal(r['ticket_max']))
        if r.get('delivery_minimum'):low=max(low,Decimal(r['delivery_minimum']))
        if r.get('amount_subtype')=='chauffeured_vehicle':low=max(low,Decimal('60'))
        if low>high:raise ValueError(('infeasible consumer amount',p['id'],low,high))
        rng=random.Random(number('consumer46|'+r['id']))
        a=int(low*100); b=int(high*100)
        # Lower-centred tickets, with a bounded long tail; integer cents only.
        cents=a+min(rng.randrange(b-a+1),rng.randrange(b-a+1))
        r.update(amount=str(Decimal(cents)/100),ticket_min=str(low),ticket_max=format(high,'.2f'),
                 ticket_contract='catv46-consumer-1',amount_origin='fictional_bounded_consumer_ticket',
                 city=p['city'] or None,city_origin=p['city_evidence'],generator_version='catv46-1',
                 category_cohort=p['category_cohort'],equivalent_payee=p['equivalent_payee'])
        r['descriptor']=re.sub(r'\s+',' ',r['descriptor']).strip()
        r['descriptor_norm']=normalize(r['descriptor'])
    return rows

def nonmerchant_row(p: dict, contract: dict) -> dict:
    r = _nonmerchant_row_v45(p, contract)
    r.update(generator_version='catv46-1')
    if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
        # Remote billers/providers have a billing jurisdiction, not a random
        # household postal city. No city is asserted without provider evidence.
        r['city']=None
        r['city_origin']='remote_provider_no_postal_city_assertion'
        if p.get('biller'):
            r['merchant_name']=p['biller_name']
            if r['country']=='US':
                r['language']='en'
                r['descriptor']=re.sub(r'^(?:PAIEMENT FACTURE|PRÉLÈVEMENT AUTORISÉ|PAIEMENT RÉCURRENT)\s+','BILL PAYMENT ',r['descriptor'])
        r['descriptor']=re.sub(r'\bOMNY\s+OMNY\b','OMNY',r['descriptor'])
        if r['country']=='US':
            r['language']='en'
            for french,english in [('PAIEMENT RÉCURRENT','RECURRING PAYMENT'),('PAIEMENT FACTURE','BILL PAYMENT'),('PRÉLÈVEMENT AUTORISÉ','PREAUTHORIZED DEBIT'),('ACHAT TITRE','PURCHASE'),('ACHAT','PURCHASE')]:
                if r['descriptor'].startswith(french+' '):r['descriptor']=english+r['descriptor'][len(french):];break
        r['descriptor']=re.sub(r'\s+',' ',r['descriptor']).strip()
        r['descriptor_norm']=normalize(r['descriptor'])
    return r
