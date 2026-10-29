"""Final localized-banner and remaining source-contract corrections, pre-score."""
from catv44_common import *
from catv44_rules import *
from collections import Counter,defaultdict
import copy
import shutil

ARCHIVE=DATA/'synthetic/categorizer-v4.4-development2'
URL='https://www.loblaw.ca/en/who-we-are/'

def main() -> None:
    if OUT.exists():raise FileExistsError(OUT)
    OUT.mkdir();(OUT/'reports').mkdir();shutil.copytree(ARCHIVE/'contracts',OUT/'contracts');shutil.copytree(ARCHIVE/'licenses',OUT/'licenses')
    tax=taxonomy();mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture'];cm=json.loads((OUT/'contracts/chain_map.json').read_text());regions=json.loads((OUT/'contracts/brand_regions.json').read_text())
    records={r['nsi_id']:r for b in json.loads((REF/'raw/chains/v3.1-catpatch3/lookup_brands.json').read_text()) for r in b.get('records',[]) if r.get('nsi_id')}
    old=[json.loads(l) for l in (ARCHIVE/'merchant_parents.jsonl').open()];parents=[];changed=set();drop=Counter();changes=Counter()
    for p in old:
        previous=copy.deepcopy(p);rid=p.get('brand_region_id');spec=regions['entries'].get(rid,{})
        rec=records.get(spec.get('nsi_id'),{});tags=rec.get('tags',{})
        if p.get('brand_display') and rec:
            display=display_clean(tags.get('name') or rec.get('name') or p['name'])
            if tags.get('brand:wikidata')=='Q1820137':
                if p['country']!='CA':drop['brand_region']+=1;continue
                display='Pharmaprix' if p['region']=='QC' else 'Shoppers Drug Mart'
                banner='pharmaprix' if p['region']=='QC' else 'shoppers'
                rid='region44:localized:'+banner
                regions['entries'][rid]={'group':p['chain_id'],'name':display,'include':['ca-qc'] if banner=='pharmaprix' else ['ca'],'exclude':[] if banner=='pharmaprix' else ['ca-qc'],'url':URL,'retrieved':'2026-10-28','basis':'Quebec Pharmaprix banner; Shoppers Drug Mart elsewhere in Canada'}
                p['brand_region_id']=rid
            if display!=p['name']:changes['localized_record_display']+=1;p.update(name=display,norm_key=norm_key(display))
            if tags.get('leisure')=='amusement_arcade':p['brand_hint_l3']='arcade'
            if tags.get('leisure')=='dance' and tags.get('dance:teaching')=='yes':p['brand_hint_l3']='fitness_studio'
            if p.get('brand_hint_l3'):p['l3_evidence']={'nsi_id':rec.get('nsi_id'),'tags':tags,'name':p['name']}
        leaf,rule=disambiguate(p,tax)
        if leaf!=p['l3']:changes[p['l3']+'->'+leaf]+=1
        if rule:p.update(l3=leaf,l3_contract=rule)
        reason=source_veto(p,tax,cm['alias_groups'])
        if reason:drop[reason]+=1;continue
        if p!=previous:changed.add(p['id'])
        parents.append(p)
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
    removed=set()
    for pool in comps.values():
        reason='cross_split_brand_identity' if len({p['split'] for p in pool})>1 else 'brand_category_conflict' if len({p['l3'] for p in pool})>1 else None
        if reason:
            drop[reason]+=len(pool);removed.update(p['id'] for p in pool)
    parents=[p for p in parents if p['id'] not in removed]
    for p in parents:
        if p.get('chain_id'):cm['chain_l3'][p['chain_id']]=p['l3']
        path,evidence=accept(p,tax,cm['chain_l3'],mapping)
        if not path:raise ValueError(('final acceptance',p['id'],evidence))
        if (path,evidence)!=(p['acceptance_path'],p['acceptance_evidence']):changed.add(p['id'])
        p.update(acceptance_path=path,acceptance_evidence=evidence)
    for name in ('before_tokens.json','event_allocation.json','selection.json'):
        shutil.copyfile(ARCHIVE/'reports'/name,OUT/'reports'/name)
    shutil.copyfile(ARCHIVE/'nonmerchant_parents.jsonl',OUT/'nonmerchant_parents.jsonl')
    with (OUT/'merchant_parents.jsonl').open('wb') as f:
        for p in parents:f.write(encode(p))
    accepted=Counter(p['l3'] for p in parents)
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open()):
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]+=1
    write(OUT/'contracts/chain_map.json',cm);write(OUT/'contracts/brand_regions.json',regions)
    contract=json.loads((OUT/'contracts/l3_disambiguation.json').read_text());contract['rules'].update(localized_banner='Use NSI record display, not merged-family display; Pharmaprix Quebec, Shoppers Drug Mart elsewhere in Canada',fastfood_lexeme='Explicit fastfood/fast food -> fast_food_restaurant',instruction='School/academy/instruction names cannot confer performance-venue acceptance',dance='NSI leisure=dance with dance:teaching=yes -> fitness_studio',hybrid_venue='Explicit amusement_arcade purpose -> arcade, ahead of incidental restaurant tag',nonretail_fuel='Cardlock/fleet fueling excluded from consumer-retail gas cohort')
    contract['code_sha256']=sha(HERE/'catv44_rules.py');write(OUT/'contracts/l3_disambiguation.json',contract)
    write(OUT/'contracts/q6_informational_review.json',{'version':'catv44-q6-anchor-1','seed':SEED+9,'anchor_sha256':sha(ARCHIVE/'reports/review_rows.json'),'anchor_root':str(ARCHIVE),'policy':'Retain the fixed-seed development2 draw IDs where still present, use final repaired row bodies; removed IDs replaced by smallest SHA256(seed|q6-replacement|id) within same split. Forty per split. This is a curated informational read, not an unbiased precision estimate or R6b. Algorithm frozen before final rendering; replacement content not examined.'})
    selection=json.loads((OUT/'reports/selection.json').read_text())
    for k,n in drop.items():
        selection['dropped'][k]=selection['dropped'].get(k,0)+n;selection['veto_rules'].setdefault(k,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=n
    selection.update(final_display_changes=dict(changes),final_display_exclusions=dict(drop),accepted_source_l3=dict(accepted));write(OUT/'reports/selection.json',selection)
    sources=json.loads((ARCHIVE/'sources.json').read_text());sources['v44_public_urls'].append(URL);write(OUT/'sources.json',sources)
    receipt=json.loads((ARCHIVE/'reports/development_review_receipt.json').read_text());receipt['second_q6']={'sample_sha256':sha(ARCHIVE/'reports/review_rows.json'),'review_sha256':sha(ARCHIVE/'reports/self_review.json'),'rows_read':240,'flags':10,'changes':dict(changes),'exclusions':dict(drop)}
    receipt['final_q6_policy']='anchored curated informational read, with deterministic replacements, not an unbiased estimate';write(OUT/'reports/development_review_receipt.json',receipt)
    frozen=json.loads((ARCHIVE/'frozen_splits.json').read_text());frozen.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},code_sha256={p.name:sha(p) for p in HERE.glob('catv44*.py')},reuse_rendered_shards={'root':str(ARCHIVE),'manifest_sha256':sha(ARCHIVE/'reports/shard_sha256.json'),'policy':'hash-verified unchanged rows reused; changed parents fully regenerated; all rows rescored; independent 1% rerender'},rerender_parent_ids=sorted(changed&{p['id'] for p in parents}))
    write(OUT/'frozen_splits.json',frozen)
    print('FINAL POLICY',len(parents),'changes',dict(changes),'exclusions',dict(drop),'rerender',len(frozen['rerender_parent_ids']),flush=True)

if __name__=='__main__':main()
