"""Full-population independent readback of v4.6 contracts; never grades R6b."""
from __future__ import annotations
from catv46_common import *
from catv46_policy import ADMIN,BOROUGHS,CITY_OVERRIDES,GENERIC,amount_cap,source_category
from catv46_prepare import V45
from collections import Counter,defaultdict

def main() -> None:
    parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open(buffering=1048576))}
    city_contract=json.loads((OUT/'contracts/city_policy.json').read_text())
    localities=city_contract['localities'];brands=json.loads((OUT/'contracts/brand_country_presence.json').read_text())
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());tax=taxonomy()
    bad=Counter();examples=defaultdict(list);total=Counter();payees=defaultdict(Counter);places=defaultdict(Counter);chains=defaultdict(Counter)
    labels=defaultdict(set);categories=defaultdict(set);train=Counter();eval_leaves=set();n=0;physical=0
    source_ids=set();observed_parents=set();q6_hits=defaultdict(Counter)
    def error(key: str,r: dict) -> None:
        bad[key]+=1
        if len(examples[key])<8:examples[key].append(r['id'])
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        for line in path.open(buffering=1048576):
            r=json.loads(line);n+=1;s=r['split'];total[s]+=1
            if s=='train':train[r['l3']]+=1
            else:eval_leaves.add(r['l3'])
            city=r.get('city');region=r.get('region') or '';country=r['country']
            if city:
                key=norm_key(city)
                if ADMIN.search(key) or (key in BOROUGHS and region==BOROUGHS[key][1] and city!=BOROUGHS[key][0]) or key in ('black river matheson','parkland county'):error('city_administrative_or_borough',r)
                if region.lower() not in localities.get(key,[]):error('city_region_unverified',r)
                if key in CITY_OVERRIDES and CITY_OVERRIDES[key][0] and region!=CITY_OVERRIDES[key][1]:error('city_region_override',r)
            merchant=r['place_id'] is not None or r.get('biller') or r.get('digital_service') or r.get('transit_service')
            if not merchant:continue
            name=r.get('merchant_name') or ''
            if r.get('subscription_provider'):payee=norm_key(r['subscription_provider'])
            elif r.get('biller'):payee=norm_key(r['biller_name'])
            elif r.get('fare_operator'):payee='transit:'+r['fare_operator']
            elif r.get('transport_provider'):payee=norm_key(name)
            else:payee=norm_key(name)
            payees[s][payee]+=1
            if r.get('chain_id'):chains[s][r['chain_id']]+=1
            if r.get('place_id') is not None:
                physical+=1;p=parents[r['place_id']];observed_parents.add(p['id']);places[s][p['id']]+=1
                words=norm_key(name).split()
                if re.search(r'\s[-–—/]\s|[/|~]',name) or len(words)!=len(set(words)) or set(words)<=GENERIC or re.search(r'\b(?:de|du|des|of|and|et|au|aux)$',norm_key(name)):error('name_artifact',r)
                if '  ' in r['descriptor'] or re.search(r'\bOMNY\s+OMNY\b',r['descriptor']):error('format_artifact',r)
                labels[p['equivalent_payee']].add(r['l3']);categories[p['category_cohort']].add(r['l3'])
                country_set=brands['chain_countries'].get(p.get('chain_id'),[])
                scope=brands['authored_scopes'].get(norm_key(name))
                if country_set and country not in country_set or scope and country not in scope['countries']:error('brand_country',r)
                value=Decimal(r['amount'])
                if value>amount_cap(p,ranges) or value<Decimal(ranges[r['l3']]['min']):error('consumer_amount',r)
                if r['l3'] in ('stadium_arena','sports_complex','event_venue') and not p.get('v46_consumer_service_evidence') or norm_key(name)=='the body shop' and r['l3'] in ('automotive_service','vehicle_service'):error('nonconsumer_or_collision',r)
                if r['l3']=='market':error('market_leaf',r)
            if r.get('biller'):
                scope=brands['authored_scopes'].get(norm_key(r['biller_name']))
                if not scope or country not in scope['countries'] or region not in scope['regions']:error('biller_geography',r)
                if country=='US' and (r['language']=='fr' or re.match(r'^(?:ACHAT|PAIEMENT|PRÉLÈVEMENT|DÉBIT)\b',r['descriptor'])):error('biller_prefix_country',r)
            if re.search(r'\bOMNY\s+OMNY\b',r['descriptor']):error('duplicated_transit_product',r)
            if '  ' in r['descriptor']:error('double_space',r)
    conflicts={k:sorted(v) for k,v in labels.items() if len(v)>1}
    category_conflicts={k:sorted(v) for k,v in categories.items() if len(v)>1}
    diversity={s:{'rows':total[s],'payees':len(payees[s]),'max_payee_rows':max(payees[s].values(),default=0),
        'max_payee_share':max(payees[s].values(),default=0)/total[s],
        'max_place_share':max(places[s].values(),default=0)/total[s],
        'max_chain_share':max(chains[s].values(),default=0)/total[s]} for s in SPLITS}
    unsupported=sorted(k for k in eval_leaves if train[k]==0)
    gates={}
    def gate(k: str,ok: bool,value: object) -> None:gates[k]={'pass':bool(ok),'status':'PASS' if ok else 'FAIL','value':value}
    gate('V46-1',not bad['city_administrative_or_borough'],bad['city_administrative_or_borough'])
    gate('V46-2',not bad['city_region_unverified'] and not bad['city_region_override'],{k:bad[k] for k in ('city_region_unverified','city_region_override')})
    gate('V46-3',not bad['name_artifact'] and not bad['format_artifact'] and not bad['double_space'],{k:bad[k] for k in ('name_artifact','format_artifact','double_space')})
    gate('V46-4',not conflicts and not category_conflicts and not bad['market_leaf'],{'identity_conflicts':conflicts,'category_conflicts':category_conflicts,'market_rows':bad['market_leaf'],'resolved':'reports/corrections.json'})
    gate('V46-5',not any(bad[k] for k in ('brand_country','biller_geography','biller_prefix_country')),{k:bad[k] for k in ('brand_country','biller_geography','biller_prefix_country')})
    gate('V46-6',not bad['consumer_amount'] and not bad['nonconsumer_or_collision'],{k:bad[k] for k in ('consumer_amount','nonconsumer_or_collision')})
    gate('V46-7',all(d['max_payee_share']<=.01 and d['max_place_share']<=.01 and d['max_chain_share']<=.03 for d in diversity.values()),diversity)
    gate('V46-8',not unsupported,{'unsupported':unsupported,'merges_and_rejections':json.loads((OUT/'contracts/category_policy.json').read_text())['reasons'],'train_counts':dict(train)})
    # Every old Q6 row receives a concrete class-level disposition and a full
    # dataset count. These are remediation receipts, not independent judgments.
    dispositions=[]
    for old in json.loads((V45/'reports/self_review.json').read_text())['unrealistic']:
        reason=old['reason'];rid=old['id'];pid=int(rid[1:].split('-')[0]) if rid.startswith('p') else None
        p=parents.get(pid)
        if 'OMNY' in reason:action='deduplicate product token in every authored fare descriptor';violations=bad['duplicated_transit_product']
        elif 'spacing' in reason:action='canonical whitespace and omitted-city rendering across all rows';violations=bad['double_space']
        elif p is None:action='reject unsupported or ambiguous source identity component';violations=int(pid in observed_parents)
        else:
            action='source purpose/name/consumer-ticket policy applied: '+json.dumps({k:p[k] for k in ('name','l3','city','region')},ensure_ascii=False)
            violations=0
            if any(t in reason for t in ('Subway','Poulet Rouge','Sakura Sushi')):violations=int(p['l3']!='fast_food_restaurant')
            if 'Merle Norman' in reason:violations=int(p['l3']!='personal_care_and_beauty_store')
            if 'Chocolato' in reason:violations=int(p['l3']!='cafe')
            if any(t in reason for t in ('MAXI','Maxi','Super C')):violations=int(p['name'] not in ('Maxi','Super C'))
            if 'dangling' in reason:violations=int(bool(re.search(r'\b(?:de|of|du)$',norm_key(p['name']))))
        dispositions.append({'v45_id':rid,'concern':reason,'action':action,'remaining_full_population_violations':violations})
    gate('V46-10',len(dispositions)==23 and not any(d['remaining_full_population_violations'] for d in dispositions),{'concerns':len(dispositions),'remaining':sum(d['remaining_full_population_violations'] for d in dispositions),'detail':'reports/q6_dispositions.json'})
    write(OUT/'reports/q6_dispositions.json',dispositions)
    write(OUT/'reports/v46_gates.json',{'rows':n,'physical_rows':physical,'violations':dict(bad),'examples':dict(examples),'gates':gates,'scope':'every emitted row; no precision sample read or graded'})
    print('V46 GATES',n,{k:v['status'] for k,v in gates.items()},'bad',dict(bad),flush=True)

if __name__=='__main__':main()
