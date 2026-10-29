"""Freeze all selection, labels, providers, amounts and capacity before rendering."""
from catv43_common import *
from catv43_rules import *
from catv43_providers import TRANSPORT,RETRIEVED
from catv43_amounts import price_contract
from catv43_cloud import supplement
from collections import Counter,defaultdict
import copy
import shutil
import time

def accept(p: dict,tax: dict,chains: dict,mapping: dict) -> tuple[str,object]:
    reason=veto(p['name'],p['l3'],tax)
    if reason:return '',reason
    if p['l3'] in BILL_LEAVES:return '','consumer_biller_list_only'
    if p.get('chain_id') and chains.get(p['chain_id'])==p['l3']:
        return 'brand_identity',{'group':p['chain_id'],'mapping':'canonical brand evidence then unweighted source-parent majority; one L3 per identity'}
    if phrase(fold(p['name']),LEXICON.get(p['l3'],'')):
        return 'confirming_keyword',{'lexicon':p['l3'],'matching_phrases':[w for w in LEXICON[p['l3']].split('|') if phrase(fold(p['name']),w)]}
    # Explicitly recorded specific category evidence can refine a broad mapped L3.
    if p.get('specific_evidence'):
        return 'specific_source_evidence',p['specific_evidence']
    cats=json.loads(p['source_category_labels']) if p.get('source_category_labels') else {}
    primary=cats.get('primary');alt=cats.get('alternates') or []
    if not isinstance(alt,list):return '','unknown_alternate_schema'
    ids=[primary,*alt]
    if (p.get('confidence') or 0)>=HIGH_CONFIDENCE and primary and all(isinstance(c,str) and c in mapping and mapping[c] in tax['l3'] and tax['l3'][mapping[c]]['l2']==tax['l3'][p['l3']]['l2'] for c in ids):
        return 'high_confidence_same_l2',{'confidence':p['confidence'],'threshold':HIGH_CONFIDENCE,'categories':ids,'l2':tax['l3'][p['l3']]['l2']}
    return '','no_positive_evidence'

def main() -> None:
    start=time.time()
    if OUT.exists() or NATIVE.exists():raise FileExistsError('v4.3 output already exists')
    OUT.mkdir();NATIVE.mkdir();(OUT/'reports').mkdir();shutil.copytree(V42/'contracts',OUT/'contracts')
    for stale in ('train_descriptor_exclusions.json','direct_provider_groups.json'):(OUT/'contracts'/stale).unlink(missing_ok=True)
    tax=taxonomy();mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    chainmap=json.loads((OUT/'contracts/chain_map.json').read_text());chains=chainmap['chain_l3']
    rules={r:{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0} for r in NEW_RULES}
    dropped=Counter();candidates=[]
    for line in (V41/'merchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line);p['original_l3']=p['l3'];old=p['name'];p['name']=clean_name(repair(old))
        if old!=p['name']:rules['trademark_cleanup']['cleaned_parents']+=1
        p['norm_key']=norm_key(p['name'])
        if p['country']=='CA' and norm_key(p['city']) in {'calgary':'AB','edmonton':'AB','toronto':'ON','ottawa':'ON','vancouver':'BC','montreal':'QC','quebec':'QC'} and p['region']!={'calgary':'AB','edmonton':'AB','toronto':'ON','ottawa':'ON','vancouver':'BC','montreal':'QC','quebec':'QC'}[norm_key(p['city'])]:
            dropped['canadian_city_region_mismatch']+=1;rules['canadian_city_region_mismatch']['dropped_parents']+=1;continue
        brand=food_brand(p['name'],p['l3'],tax)
        if brand:
            p['source_chain_id']=p['chain_id'];p['authored_brand']='brand43:'+brand
            p['chain_id']=p['chain_id'] or p['authored_brand']
            chains[p['chain_id']]='fast_food_restaurant'
            for alias,identity in FAST_FOOD_BRANDS.items():
                if identity==brand:chainmap['alias_groups'][alias]=p['chain_id']
        leaf,rule=refine(p,tax,mapping)
        if rule:
            rules[rule]['relabelled_parents']+=1;p['l3']=leaf
            p['specific_evidence']={'rule':rule,'original_l3':p['original_l3'],'source_categories':p['source_category_labels'],
              'taxonomy_limitation':'jewellery/liquor use specialty_store; billiards uses gaming_venue; no dedicated leaf in inherited 338'}
        reason=source_veto(p,tax,chainmap['alias_groups'])
        if reason:
            dropped[reason]+=1
            rules.setdefault(reason,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=1
            continue
        candidates.append(p)
    # Identity components include chain, business and normalized-name, avoiding
    # separate path-specific chain majorities. No events or model scores involved.
    link={}
    def find(x: str) -> str:
        link.setdefault(x,x)
        while link[x]!=x:link[x]=link[link[x]];x=link[x]
        return x
    def keys(p: dict) -> list[str]:
        return [x for x in (p.get('chain_id'),p.get('business_group'),p['norm_key'],p.get('authored_brand')) if x]
    for p in candidates:
        ks=keys(p)
        for k in ks[1:]:link[find(k)]=find(ks[0])
    components=defaultdict(list)
    for p in candidates:components[find(keys(p)[0])].append(p)
    canonical={}
    for group,pool in components.items():
        if len({p['split'] for p in pool})>1:
            for p in pool:p['drop_cross_split_brand']=True
            dropped['cross_split_brand_identity']+=len(pool);rules['cross_split_brand_identity']['dropped_parents']+=len(pool)
            continue
        brand_groups={p['authored_brand'] for p in pool if p.get('authored_brand')}
        if brand_groups:
            source_groups={p['source_chain_id'] for p in pool if p.get('source_chain_id')}
            identity=next(iter(source_groups)) if len(source_groups)==1 else min(brand_groups)
            for p in pool:p['chain_id']=identity
            for alias,brand in FAST_FOOD_BRANDS.items():
                if 'brand43:'+brand in brand_groups:chainmap['alias_groups'][alias]=identity
        refined=Counter(p['l3'] for p in pool if p.get('specific_evidence'))
        brand=Counter(chains[p['chain_id']] for p in pool if p.get('chain_id') in chains)
        votes=refined or brand or Counter(p['l3'] for p in pool)
        leaf=min(votes,key=lambda k:(-votes[k],k));canonical[group]=leaf
        for p in pool:
            if p['l3']!=leaf:rules['chain_canonical']['relabelled_parents']+=1
            p['l3']=leaf
            if p.get('chain_id'):chains[p['chain_id']]=leaf
    # Direct provider names are evidence-bearing service contracts. Keep one
    # service per real provider, omitting incompatible physical use/other services.
    non=[json.loads(l) for l in (V42/'nonmerchant_parents.jsonl').open()]
    old_biller_total=Counter(p.get('direct_group') for p in non if p.get('biller'))
    non=[p for p in non if not(p.get('digital_service') and 'AWS AMAZON' in p['source']['descriptor']) and not(p.get('biller') and p['l3']=='natural_gas_utility_provider' and family(p['biller_name']) in ('biller:pg e','biller:con edison'))]
    for p in non:
        if p.get('digital_service'):
            text=p['source']['descriptor']
            if 'KINDLE UNLIMITED' in text:
                # Public US price confirmed; no invented CAD conversion.
                p.update(country='US',language='en',price_currency='USD')
                p['source']['descriptor']='RECURRING PAYMENT KINDLE UNLIMITED'
            elif 'DIGITALOCEAN' in text:p['price_currency']='USD'
    # Replace omitted gas events with same-provider explicitly ELECTRIC events;
    # total biller-family budgets and split/household ownership remain unchanged.
    biller_pools=defaultdict(list)
    for p in non:
        if p.get('biller'):biller_pools[p['direct_group']].append(p)
    for group,pool in biller_pools.items():
        for i in range(old_biller_total[group]-len(pool)):
            p=copy.deepcopy(pool[i%len(pool)]);p['source']['id']+='-electric-replacement';non.append(p)
    direct=defaultdict(set)
    for p in non:
        if p.get('direct_group'):
            direct[p['direct_group']].add(p['l3'])
            direct[p['direct_normalized_provider']].add(p['l3'])
    if any(len(v)>1 for v in direct.values()):raise ValueError('direct provider still has multiple leaves')
    parents=[];paths=Counter();path_l3=Counter()
    for p in candidates:
        if p.get('drop_cross_split_brand'):continue
        related=set().union(*(direct[k] for k in keys(p)))
        if related and p['l3'] not in related:
            dropped['direct_provider_other_service']+=1;continue
        path,evidence=accept(p,tax,chains,mapping)
        if not path:
            dropped[str(evidence)]+=1
            if evidence in rules:rules[evidence]['dropped_parents']+=1
            continue
        p.update(acceptance_path=path,acceptance_evidence=evidence,event_count=10)
        parents.append(p);paths[path]+=1;path_l3[path,p['l3']]+=1
    # A recovered name-only identity can have >200 preselected places. Bound the
    # number of ten-design parents before event allocation, rather than allowing
    # its minimum design budget to exceed the 2000-event whole-chain cap.
    chain_pools=defaultdict(list)
    for p in parents:
        if p['chain_id']:chain_pools[p['chain_id']].append(p)
    excluded=set()
    for group,pool in chain_pools.items():
        if len(pool)>200:
            for p in sorted(pool,key=lambda p:number('chain_source_cap|'+str(p['id'])))[200:]:excluded.add(p['id'])
    for p in parents:
        if p['id'] in excluded:
            paths[p['acceptance_path']]-=1;path_l3[p['acceptance_path'],p['l3']]-=1
    parents=[p for p in parents if p['id'] not in excluded]
    dropped['chain_source_cap']=len(excluded);rules['chain_source_cap']['dropped_parents']=len(excluded)
    chainmap['chain_l3']=chains;write(OUT/'contracts/chain_map.json',chainmap)
    weights={r['l3']:float(r['frequency_weight']) for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open())}
    by=defaultdict(list);chain_counts=Counter()
    for p in parents:
        geo='QC' if p['country']=='CA' and p['region']=='QC' else p['country']
        by[p['split'],geo,p['l3']].append(p)
        if p['chain_id']:chain_counts[p['chain_id']]+=10
    targets={'train':100000,'val':15000,'test_unseen_city':15000,'test_unseen_chain':5000,'not_in_db_control':10000,'test_fr_qc':5000}
    allocated={};shortages={}
    for key,pool in sorted(by.items()):
        split,geo,leaf=key;n=targets[split] if split=='test_fr_qc' else targets[split]*{'QC':.2,'CA':.3,'US':.5}[geo]
        desired=max(200 if split=='train' else 20,round(n*10*weights[leaf]));remaining=max(0,desired-len(pool)*10)
        while remaining:
            free=[p for p in pool if p['event_count']<1000 and (not p['chain_id'] or chain_counts[p['chain_id']]<2000)]
            if not free:break
            increment=max(1,remaining//len(free))
            for p in free:
                cid=p['chain_id'];add=min(increment,remaining,1000-p['event_count'],2000-chain_counts[cid] if cid else 1000)
                p['event_count']+=add;remaining-=add
                if cid:chain_counts[cid]+=add
        actual=sum(p['event_count'] for p in pool);allocated['|'.join(key)]={'target':desired,'actual':actual,'source_places':len(pool)}
        if remaining:shortages['|'.join(key)]=remaining
    # Source-only capacity forecast exposed utility dilution from repeated events.
    # Compress repeat budgets uniformly, preserving >=200 train/20 eval stratum
    # floors and ten visible designs/source. No labels, identities or weights change.
    compression={}
    for key,pool in sorted(by.items()):
        before=sum(p['event_count'] for p in pool)
        target=max(len(pool)*10,200 if key[0]=='train' else 20,round(before*.90))
        target=min(target,before);remaining=target-len(pool)*10
        extra=sum(p['event_count']-10 for p in pool)
        desired={p['id']:p['event_count'] for p in pool}
        for p in pool:
            add=min(remaining,int((desired[p['id']]-10)*remaining/extra)) if extra else 0
            old_extra=desired[p['id']]-10
            p['event_count']=10+add;remaining-=add;extra-=old_extra
        if remaining:raise ValueError('repeat compression remainder')
        compression['|'.join(key)]={'before':before,'after':target,'factor':'0.90 with source and coverage floors'}
    chain_counts=Counter()
    for p in parents:
        if p['chain_id']:chain_counts[p['chain_id']]+=p['event_count']
    # Bind new provider aliases against all inherited physical and direct owners.
    owners=defaultdict(set);owner_group={};used=Counter(chain_counts)
    for p in parents:
        for k in keys(p):owners[k].add(p['split']);owner_group[k]=p.get('chain_id') or p['business_group']
    for p in non:
        if p.get('direct_group'):
            for k in (p['direct_group'],p['direct_normalized_provider']):owners[k].add(p['split']);owner_group[k]=p['direct_group']
            used[p['direct_group']]+=1
    specs=[]
    for j,(name,leaf,country,reg,aliases,url,amounts) in enumerate(TRANSPORT):
        known=[chainmap['alias_groups'].get(norm_key(a),norm_key(a)) for a in aliases]
        existing=[owner_group[k] for k in [*known,*(norm_key(a) for a in aliases)] if k in owner_group]
        group=existing[0] if existing else known[0]
        seen=set().union(*(owners[k] for k in [group,*known,*(norm_key(a) for a in aliases)]))
        if len(seen)>1:raise ValueError(('transport identity crosses splits',name,seen))
        sp=next(iter(seen)) if seen else partition('identity|'+group)
        if not seen and sp in SPLITS[3:]:sp='test_unseen_city'
        # A provider supplying another service is excluded, never relabelled.
        conflict=direct.get(group,set())-{leaf}
        if conflict:raise ValueError(('transport provider other-service ambiguity',name,conflict))
        n=max(0,2000-used[group]);used[group]+=n
        specs.append({'name':name,'l3':leaf,'country':country,'region':reg,'aliases':aliases,'url':url,'retrieved':RETRIEVED,
          'group':group,'split':sp,'new_events':n,'inherited_events':used[group]-n,'amounts':amounts})
        owners[group].add(sp);owner_group[group]=group
        for a in aliases:owners[norm_key(a)].add(sp);owner_group[norm_key(a)]=group
        for i in range(n):
            hh=f'transport43-{j:02d}-{i:05d}';fr=country=='CA' and (i%10<8 if reg=='QC' else i%10==0)
            source={'id':hh+'-t0','descriptor':('ACHAT TITRE ' if fr else 'PURCHASE ')+name+' REF '+str(10000000+number(hh)%90000000),
              'amount_sign':'negative','amount_bucket':'10_50','account_type':'credit_card','label':'public_transit_fare','flags':{}}
            non.append({'source':source,'l3':leaf,'household':hh,'split':sp,'country':country,'region':reg,'language':'fr' if fr else 'en',
              'source_file':'authored_transport_providers_v43','transit_service':True,'fare_amount':amounts[0],
              'transport_provider':True,'transport_amounts':amounts,'transport_source':url,'transport_name':name,
              'direct_group':group,'direct_normalized_provider':norm_key(aliases[0])})
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    overrides={'coffee_shop':('2.00','18.00'),'cafe':('3.00','35.00'),'non_alcoholic_beverage_venue':('4.00','20.00'),
      'fast_food_restaurant':('5.00','40.00'),'taxi_or_ride_share_service':('8.00','150.00'),
      'streaming_subscription':('3.00','35.00'),'software_subscription':('5.00','100.00'),
      'digital_content':('1.00','30.00'),'cloud_hosting':('4.00','200.00')}
    overrides.update({'parking':('2.00','60.00'),'parking_lot':('2.00','60.00'),'parking_garage':('2.00','60.00'),
      'public_transit_facility_or_service':('2.00','60.00'),'toll_station':('2.00','80.00'),'smoothie_juice_bar':('4.00','20.00')})
    for k,(lo,hi) in overrides.items():ranges[k].update(min=lo,max=hi,rationale='v4.3 merchant-type fictional tickets; exact subscription table overrides')
    pc=processors()
    for leaf,limits in ranges.items():
        allowed=pc[tax['l3'][leaf]['l2']]['allowed']
        if any('DOORDASH' in p.upper() or 'UBER EATS' in p.upper() for p in allowed) and Decimal(limits['max'])<Decimal('20.00'):
            limits.update(max='20.00',rationale='union of direct-ticket band and plausible delivery-order totals')
    write(OUT/'contracts/amount_ranges.json',ranges);write(OUT/'contracts/merchant_amounts.json',price_contract())
    write(OUT/'contracts/amount_subtypes.json',{'chauffeured_vehicle':{'min':'60.00','max':'150.00','l3':'taxi_or_ride_share_service'}})
    write(OUT/'contracts/transport_providers.json',{'version':'catv43-1','retrieved':RETRIEVED,'entries':specs,
      'amounts':'fictional discrete plausible tickets, not asserted live fares','cap':'new provider budget 2000 minus inherited events; inherited v4.2 direct-provider populations preserved, not augmented above 2000',
      'permission':'public identity facts only; no source prose copied; inherited dataset licenses retained'})
    write(OUT/'contracts/label_acceptance.json',{'version':'catv43-1','lexicon':LEXICON,'high_confidence':HIGH_CONFIDENCE,
      'veto_code_sha256':sha(HERE/'catv43_rules.py'),'chain_policy':'specific brand evidence then chain-map brand then unweighted source-parent majority; connected chain/business/name components before acceptance',
      'taxonomy_specificity':'specialty_store for jewellery/liquor, gaming_venue for billiards; preserved explicit evidence; 338-leaf contract unchanged'})
    cloud_receipt=supplement(parents,non,chainmap)
    write(OUT/'contracts/subscription_providers.json',cloud_receipt)
    parents.sort(key=lambda p:(SPLITS.index(p['split']),p['id']));non.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    accepted=Counter(p['l3'] for p in parents)
    accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    write(OUT/'reports/selection.json',{'candidate_scope':'frozen v4.1 parents; v4.2 nonmerchant lineage; sourced authored transport',
      'dropped':dict(dropped),'veto_rules':rules,'accepted_source_l3':dict(accepted),'physical_parent_acceptance_paths':dict(paths),
      'physical_parent_path_l3':[{'path':p,'l3':l,'n':n} for (p,l),n in sorted(path_l3.items())],
      'source_shortfalls':shortages,'wall_seconds':time.time()-start})
    write(OUT/'reports/event_allocation.json',{'allocated':allocated,'source_shortfalls':shortages,'repeat_compression':compression,'physical_events':sum(p['event_count'] for p in parents),
      'unique_source_places':len(parents),'max_events_per_place':max(p['event_count'] for p in parents),'max_events_per_chain':max(chain_counts.values(),default=0)})
    shutil.copyfile(V42/'reports/before_tokens.json',OUT/'reports/before_tokens.json')
    sources=json.loads((V42/'sources.json').read_text())
    sources.update(seed=SEED,parent_v42_manifest_sha256=sha(V42/'frozen_splits.json'),parent_v42_shards_sha256=sha(V42/'reports/shard_sha256.json'),
      transport_providers_sha256=sha(OUT/'contracts/transport_providers.json'),merchant_amounts_sha256=sha(OUT/'contracts/merchant_amounts.json'))
    write(OUT/'sources.json',sources)
    write(OUT/'frozen_splits.json',{'version':'catv43-1','seed':SEED,'assignment_seed':202610274,'frozen_before_rendering':True,
      'parents':{n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},'source_l3_place_counts':dict(accepted),
      'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv43*.py')},'parent_v42_sha256':sha(V42/'frozen_splits.json')})
    # Capacity forecast uses source totals only; no holdout contents or scores.
    l2=Counter()
    for p in parents:l2[tax['l3'][p['l3']]['l2']]+=p['event_count']
    for p in non:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):l2[tax['l3'][p['l3']]['l2']]+=1
    print('FROZEN',len(parents),len(non),'physical',sum(p['event_count'] for p in parents),'forecast transport',l2['travel_and_transportation.ground_transport']/sum(l2.values()),flush=True)
    print('THIN SOURCE COUNTS',{k:accepted[k] for k in ('arts_and_crafts_space','planetarium','stadium_arena')},flush=True)

if __name__=='__main__':main()
