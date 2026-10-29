"""Generalized source/contract fixes after disclosed Q6 development review."""
from catv44_common import *
from catv44_rules import *
from collections import Counter,defaultdict
import copy
import math
import shutil

ARCHIVE=DATA/'synthetic/categorizer-v4.4-development1'

def main() -> None:
    if OUT.exists():raise FileExistsError(OUT)
    OUT.mkdir();(OUT/'reports').mkdir();shutil.copytree(ARCHIVE/'contracts',OUT/'contracts');shutil.copytree(ARCHIVE/'licenses',OUT/'licenses')
    tax=taxonomy();cm=json.loads((OUT/'contracts/chain_map.json').read_text());mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    regions=json.loads((OUT/'contracts/brand_regions.json').read_text());records={r['nsi_id']:r for b in json.loads((REF/'raw/chains/v3.1-catpatch3/lookup_brands.json').read_text()) for r in b.get('records',[]) if r.get('nsi_id')}
    old=[json.loads(l) for l in (ARCHIVE/'merchant_parents.jsonl').open()];non=[json.loads(l) for l in (ARCHIVE/'nonmerchant_parents.jsonl').open()]
    parents=[];drop=Counter();changed=set();relabels=Counter()
    for p in old:
        previous=copy.deepcopy(p);t=fold(p['name']);rid=p.get('brand_region_id')
        tags=records.get(regions['entries'].get(rid,{}).get('nsi_id'),{}).get('tags',{})
        shop=tags.get('shop')
        if shop=='cosmetics' and p['l3'] in ('automotive_service','vehicle_service','vehicle_parts_store'):
            drop['brand_category_conflict']+=1;continue
        if shop=='optician' and not phrase(t,'sunglass|sunglasses'):
            drop['unsupported_optical_retail']+=1;continue
        if shop=='cosmetics':
            if phrase(fold(p.get('source_name_v43','')),'hair salon|coiffure|spa'):drop['brand_category_conflict']+=1;continue
            p['brand_hint_l3']='personal_care_and_beauty_store'
        elif shop=='supermarket':
            if phrase(fold(p.get('source_name_v43','')),'pharmacy|gas station|fuel|liquor'):drop['brand_category_conflict']+=1;continue
            p['brand_hint_l3']='food_and_beverage_store'
        elif shop=='furniture':p.update(brand_hint_l3='shopping',name_subtype='furniture_no_dedicated_taxonomy_leaf')
        # Region-scoped branch prefixes previously missed the exact-alias route.
        for prefix,display in [('maxi','Maxi'),('provigo','Provigo'),('real canadian superstore','Real Canadian Superstore')]:
            if tax['l3'][p['l3']]['l2'] not in ('shopping.food_retail','shopping.general_retail'):continue
            if t==prefix or t.startswith(prefix+' '):
                if p['country']!='CA' or prefix in ('maxi','provigo') and p['region']!='QC':drop['brand_region']+=1;p['drop']=True;break
                group=cm['alias_groups'].get(prefix,'alias:'+prefix)
                rr='region44:branch:'+prefix.replace(' ','-')
                regions['entries'][rr]={'group':group,'name':display,'include':['ca-qc' if prefix in ('maxi','provigo') else 'ca'],'exclude':[],'url':'https://www.maxi.ca/en/store-locator' if prefix=='maxi' else 'https://www.provigo.ca/en/store-locator' if prefix=='provigo' else 'https://www.realcanadiansuperstore.ca/en/store-locator','retrieved':'2026-10-28'}
                p.update(name=display,norm_key=norm_key(display),chain_id=group,brand_display=True,brand_region_id=rr,brand_hint_l3='superstore' if prefix=='real canadian superstore' else 'food_and_beverage_store',regional_branch_family=True)
                break
        if p.pop('drop',False):continue
        if artifact(p['city']+' '+p['region']):p['render_city']=''
        leaf,rule=disambiguate(p,tax)
        if leaf!=p['l3']:relabels[p['l3']+'->'+leaf]+=1
        if rule:p.update(l3=leaf,l3_contract=rule,l3_evidence=p['name'])
        reason=source_veto(p,tax,cm['alias_groups'])
        if reason:drop[reason]+=1;continue
        if p!=previous or p['l3'] in ('convenience_store','market'):changed.add(p['id'])
        parents.append(p)
    # Newly recognized regional families bind complete components in one QC split.
    # Other cross-split identity ambiguities remain excluded, never half-moved.
    links={}
    def find(k: str) -> str:
        links.setdefault(k,k)
        while links[k]!=k:links[k]=links[links[k]];k=links[k]
        return k
    def keys(p: dict) -> list[str]:return [k for k in (p.get('chain_id'),p['business_group'],p['norm_key']) if k]
    for p in parents:
        ks=keys(p)
        for k in ks[1:]:links[find(k)]=find(ks[0])
    comps=defaultdict(list)
    for p in parents:comps[find(keys(p)[0])].append(p)
    kept=[]
    for pool in comps.values():
        if len({p['split'] for p in pool})>1:
            if any(p.get('regional_branch_family') for p in pool) and all(p['country']=='CA' and p['region']=='QC' for p in pool):
                for p in pool:p['split']='test_fr_qc';changed.add(p['id'])
            else:drop['cross_split_brand_identity']+=len(pool);continue
        leaves={p['l3'] for p in pool}
        if len(leaves)>1:drop['brand_category_conflict']+=len(pool);continue
        kept.extend(pool)
    parents=kept;chains=defaultdict(list)
    for p in parents:
        if p.get('chain_id'):chains[p['chain_id']].append(p)
    remove=set()
    for group,pool in chains.items():
        pool.sort(key=lambda p:number('source44final|'+str(p['id'])))
        for p in pool[200:]:remove.add(p['id'])
        pool=pool[:200];budget=min(sum(p['event_count'] for p in pool),2000)
        if sum(p['event_count'] for p in pool)>budget:
            extra=budget-len(pool)*10;old_extra=sum(p['event_count']-10 for p in pool)
            for p in pool:
                n=p['event_count']-10;add=min(extra,int(n*extra/old_extra)) if old_extra else 0
                p['event_count']=10+add;extra-=add;old_extra-=n;changed.add(p['id'])
    parents=[p for p in parents if p['id'] not in remove];drop['chain_source_cap']+=len(remove)
    # Restore only a conservative geographic floor using retained independent QC
    # capacity, before metrics. No labels, target frequency weights or scores used.
    total=sum(p['event_count'] for p in parents);qc=sum(p['event_count'] for p in parents if p['country']=='CA' and p['region']=='QC')
    need=max(0,math.ceil((.17*total-qc)/.83));added=need
    pool=sorted([p for p in parents if p['country']=='CA' and p['region']=='QC' and not p.get('chain_id')],key=lambda p:number('qc_floor44|'+str(p['id'])))
    while need:
        free=[p for p in pool if p['event_count']<1000]
        if not free:raise ValueError('QC floor has no retained independent source capacity')
        for p in free:
            n=min(10,need,1000-p['event_count']);p['event_count']+=n;need-=n
            if n:changed.add(p['id'])
            if not need:break
    for p in parents:
        if p.get('chain_id'):cm['chain_l3'][p['chain_id']]=p['l3']
        path,evidence=accept(p,tax,cm['chain_l3'],mapping)
        if not path:raise ValueError(('final acceptance',p['id'],evidence))
        if p['acceptance_path']!=path or p['acceptance_evidence']!=evidence:changed.add(p['id'])
        p.update(acceptance_path=path,acceptance_evidence=evidence)
    kept_non=[]
    for p in non:
        if p.get('transport_provider') and p.get('transport_name','').startswith('OC TRANSPO'):
            drop['operator_fare_token_collision']+=1;continue
        kept_non.append(p)
    non=kept_non
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());ranges['convenience_store'].update(min='3.00',max='45.00',rationale='v4.4 ordinary convenience basket, excludes imagined fuel/large bulk purchases')
    write(OUT/'contracts/amount_ranges.json',ranges)
    tickets=json.loads((OUT/'contracts/ticket_subtypes_v44.json').read_text());tickets['convenience']={'min':'3.00','max':'45.00','rationale':'authored ordinary small convenience basket; no fuel/large bulk purchase inferred'}
    write(OUT/'contracts/ticket_subtypes_v44.json',tickets)
    write(OUT/'contracts/chain_map.json',cm);write(OUT/'contracts/brand_regions.json',regions)
    contract=json.loads((OUT/'contracts/l3_disambiguation.json').read_text());contract['rules'].update(espresso_bar='nonalcoholic coffee/espresso bar -> coffee_shop; explicit pub/tavern/cocktail wins alcoholic bar',brand_tags='NSI supermarket/cosmetics evidence refines generic/incorrect retail leaves; conflicting automotive/cosmetics identities excluded; unsupported optical retail excluded',furniture='no furniture leaf: explicit furniture uses generic shopping, never hardware',locality='listing-artifact locality omitted; raw source city retained only as source evidence')
    contract['code_sha256']=sha(HERE/'catv44_rules.py');write(OUT/'contracts/l3_disambiguation.json',contract)
    for name in ('before_tokens.json','event_allocation.json','development_review_receipt.json'):
        shutil.copyfile(ARCHIVE/'reports'/name,OUT/'reports'/name)
    selection=json.loads((ARCHIVE/'reports/selection.json').read_text())
    for k,n in drop.items():
        selection['dropped'][k]=selection['dropped'].get(k,0)+n
        selection['veto_rules'].setdefault(k,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=n
    selection['q6_development_relabels']=dict(relabels);selection['q6_development_exclusions']=dict(drop);selection['qc_floor_added_events']=added
    # Count the known patterns over both source names and displayed-locality facts.
    before=[json.loads(l) for l in (V42/'merchant_parents.jsonl').open()]
    bad=[p for p in before if artifact(p['name']) or artifact(p['city']+' '+p['region'])]
    selection['before_artifacts']={'listing_parents':len(bad),'listing_events':sum(p['event_count'] for p in bad),'scope':'v4.3 source name or source locality, before descriptor exclusions'}
    accepted=Counter(p['l3'] for p in parents);accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    selection['accepted_source_l3']=dict(accepted);write(OUT/'reports/selection.json',selection)
    rank={p['id']:i for i,p in enumerate(old)}
    parents.sort(key=lambda p:rank[p['id']])
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    shutil.copyfile(ARCHIVE/'sources.json',OUT/'sources.json')
    frozen=json.loads((ARCHIVE/'frozen_splits.json').read_text());frozen.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},code_sha256={p.name:sha(p) for p in HERE.glob('catv44*.py')},reuse_rendered_shards={'root':str(ARCHIVE),'manifest_sha256':sha(ARCHIVE/'reports/shard_sha256.json'),'policy':'hash-verified unchanged rows reused; changed parents regenerated in full; all rows rescored; independent 1% rerender'},rerender_parent_ids=sorted(changed&{p['id'] for p in parents}))
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/development_review_receipt.json',{'sample_sha256':sha(ARCHIVE/'reports/review_rows.json'),'review_sha256':sha(ARCHIVE/'reports/self_review.json'),'rows_read':240,'flags':19,'corrections':dict(relabels),'exclusions':dict(drop),'qc_floor_added_events':added,'changed_parent_count':len(frozen['rerender_parent_ids']),'independent_precision_read':False,'baseline_scores_used':False})
    print('DEVELOPMENT FIX FROZEN',len(parents),len(non),'relabels',dict(relabels),'drops',dict(drop),'rerender',len(frozen['rerender_parent_ids']),'QC added',added,flush=True)

if __name__=='__main__':main()
