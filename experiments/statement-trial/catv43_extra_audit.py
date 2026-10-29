"""Independent readback of new v4.3 invariants; never prints review samples."""
from catv43_common import *
from catv43_rules import veto,source_veto,NEW_RULES,clean_name,token_truncate,food_brand
from catv43_amounts import DELIVERY_MINIMUM
from collections import Counter,defaultdict

def main() -> None:
    tax=taxonomy();parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open())}
    aliases=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    invalid={i:source_veto(p,tax,aliases) for i,p in parents.items()}
    expected_provinces={'calgary':'AB','edmonton':'AB','toronto':'ON','ottawa':'ON','vancouver':'BC','montreal':'QC','quebec':'QC'}
    for i,p in parents.items():
        if p['country']=='CA' and norm_key(p['city']) in expected_provinces and p['region']!=expected_provinces[norm_key(p['city'])]:invalid[i]='canadian_city_region_mismatch'
        if food_brand(p['name'],p['l3'],tax) and p['l3']!='fast_food_restaurant':invalid[i]='specific_fast_food'
    selection=json.loads((OUT/'reports/selection.json').read_text())
    identity=defaultdict(set);surviving=Counter();render=Counter();counts=Counter();train=Counter()
    price={p['id']:p for p in json.loads((OUT/'contracts/merchant_amounts.json').read_text())['entries']}
    parent_events=Counter();chain_events=Counter();fuel_brands=Counter()
    fuel_brand_by_place={}
    for i,p in parents.items():
        if tax['l3'][p['l3']]['l2']=='travel_and_transportation.fuel_and_charging':
            name=norm_key(p['name'])
            fuel_brand_by_place[i]=next((brand for brand in ('petro canada','shell','esso','chevron','exxon','mobil','sunoco','valero','circle k','bp','arco','ultramar','marathon') if re.search(r'\b'+re.escape(brand)+r'\b',name)),'independent_or_other_brand')
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        for line in path.open(encoding='utf-8'):
            r=json.loads(line);counts['rows']+=1;leaf=r['l3'];physical=r['place_id'] is not None
            merchant=physical or r.get('digital_service') or r.get('transit_service') or r.get('biller')
            if not merchant:continue
            if r['split']=='train':train[leaf]+=1
            if r.get('chain_id'):identity['chain:'+r['chain_id']].add(leaf)
            for kind in ('chain','business','normalized_name'):
                value=r['group_ids'].get(kind)
                if value:identity[kind+':'+value].add(leaf)
            if physical:
                p=parents[r['place_id']];parent_events[p['id']]+=1
                if p['id'] in fuel_brand_by_place:fuel_brands[fuel_brand_by_place[p['id']]]+=1
                if p.get('chain_id'):chain_events[p['chain_id']]+=1
                if invalid[p['id']]:surviving[invalid[p['id']]]+=1
                profile=int(next(op.split('_')[-1] for op in r['render_ops'] if op.startswith('profile_')))
                display=clean_name(repair(p['name']))
                display=display.upper() if profile%3==0 else display.lower() if profile==9 else display
                if profile in (2,3):
                    display=token_truncate(display,22 if profile==2 else 25)
                    if not (p['name'].casefold().startswith(display.casefold()) and display.split()[-1].casefold() in [x.casefold() for x in p['name'].split()]):render['broken_truncated_token']+=1
                if profile==4:display=''.join(c for c in unicodedata.normalize('NFKD',display) if not unicodedata.combining(c))
                if display not in r['descriptor']:render['missing_rendered_name']+=1
                if profile not in (5,6) and ' | '+p['city']+' '+p['region'] not in r['descriptor']:render['fused_locality']+=1
            if re.search(r'[®™]|(?<!\w)TM(?!\w)',r['descriptor']):render['trademark_junk']+=1
            # Every fixed subscription leaf/provider must carry the point id;
            # explicit digital_content/cloud contracts are also checked.
            if r.get('subscription') or r.get('digital_service') or leaf in ('streaming_subscription','software_subscription'):
                counts['subscription_rows']+=1;point=price.get(r.get('price_point_id'))
                if not point or any(r.get(k)!=point[v] for k,v in [('amount','amount'),('currency','currency'),('subscription_provider','provider'),('subscription_plan','plan'),('tax_scenario','tax_scenario')]):counts['subscription_off_point']+=1
                elif point['provider'] not in r['descriptor'].upper():counts['subscription_off_point']+=1
                elif r.get('billing_country')!=point['tax_scenario'].split('-')[0] or r.get('billing_region')!=point['tax_scenario'].split()[0].split('-')[1]:render['subscription_billing_geography']+=1
            proc=r.get('processor','').upper()
            platform=next((k for k in DELIVERY_MINIMUM if k in proc),None)
            if platform:
                counts['delivery_rows']+=1
                if Decimal(r['amount'])<Decimal(DELIVERY_MINIMUM[platform][r['currency']]):counts['delivery_below_minimum']+=1
    conflicts={k:sorted(v) for k,v in identity.items() if len(v)>1}
    rules=selection['veto_rules']
    if any(k not in rules for k in NEW_RULES):raise ValueError('veto rule count missing')
    # Include zero counts for inherited ordered veto rules, rather than silently
    # omitting rules that found no candidates in this frozen source pool.
    for rule in ('nonbusiness:intersection','nonbusiness:house_number_street','nonbusiness:street_only','nonbusiness:landmark_only',
      'tobacco_no_supported_leaf','health_contradiction','b2b_contradiction','nonconsumer_energy',
      'pharmacy_contradiction','automotive_contradiction','event_staffing_not_household_security',
      'food_not_pet','meals_not_coffee','medical_not_retail_food'):
        rules.setdefault(rule,{'dropped_parents':selection['dropped'].get(rule,0),'relabelled_parents':0,'cleaned_parents':0})
    for rule in rules:rules[rule]['surviving_rows']=surviving[rule]
    result={**{k:counts[k] for k in ('rows','subscription_rows','subscription_off_point','delivery_rows','delivery_below_minimum')},
      'identities_checked':len(identity),'conflicting_identities':len(conflicts),'conflicts':conflicts,
      'veto_surviving_rows':sum(surviving.values()),'veto_rules_reported':len(rules),'veto_rules':rules,
      'render_violations':dict(render),'max_emitted_per_place':max(parent_events.values(),default=0),'max_emitted_per_physical_chain':max(chain_events.values(),default=0),
      'thin_recovery_train_rows':{k:train[k] for k in ('arts_and_crafts_space','planetarium','stadium_arena')},
      'fuel_brand_rows':dict(fuel_brands),
      'taxonomy_limitation':'338 inherited L3s: specialty_store for jewellery/liquor and gaming_venue for billiards, evidence subtypes retained; no new unsupported taxonomy leaves',
      'v42_preserved':sha(V42/'frozen_splits.json')==json.loads((OUT/'sources.json').read_text())['parent_v42_manifest_sha256'] and sha(V42/'reports/shard_sha256.json')==json.loads((OUT/'sources.json').read_text())['parent_v42_shards_sha256']}
    write(OUT/'reports/v43_audit.json',result)
    print('V43 READBACK',{k:v for k,v in result.items() if k not in ('veto_rules','conflicts')},flush=True)
    if conflicts or surviving or render or counts['subscription_off_point'] or counts['delivery_below_minimum'] or max(parent_events.values(),default=0)>1000 or max(chain_events.values(),default=0)>2000:
        raise ValueError('v4.3 structural readback failed; no baseline fitting permitted')

if __name__=='__main__':main()
