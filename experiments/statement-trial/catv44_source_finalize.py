"""One bounded source-contract consistency correction before any emitted row."""
from catv44_common import *
from catv44_rules import disambiguate,accept
from catv44_prepare import allowed
from collections import Counter,defaultdict

def main() -> None:
    if (OUT/'reports/build.json').exists():raise ValueError('cannot finalize after completed build')
    # Retain partial artifacts of the interrupted source-policy attempt; they
    # never supplied metrics or review samples and cannot enter the release.
    if (OUT/'data').exists():
        archive=OUT.parent/'categorizer-v4.4-source-attempt2'
        archive.mkdir(exist_ok=False)
        for name in ('data','reproducibility'):
            if (OUT/name).exists():(OUT/name).rename(archive/name)
    native_index=NATIVE/'train_visible.sqlite'
    if native_index.exists():native_index.rename(NATIVE/'train_visible.source-attempt2.sqlite')
    tax=taxonomy();mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture'];cm=json.loads((OUT/'contracts/chain_map.json').read_text())
    parents=[json.loads(l) for l in (OUT/'merchant_parents.jsonl').open()];counts=Counter();identities=defaultdict(set)
    regions=json.loads((OUT/'contracts/brand_regions.json').read_text())['entries']
    invalid={p['id'] for p in parents if p.get('brand_region_id') and not allowed(regions[p['brand_region_id']],p)}
    parents=[p for p in parents if p['id'] not in invalid]
    counts['region_exclusion_geojson']=len(invalid)
    for p in parents:
        leaf,rule=disambiguate(p,tax)
        if leaf!=p['l3']:
            counts[p['l3']+'->'+leaf]+=1;p.update(l3=leaf,l3_contract=rule,l3_evidence=p['name'])
        for k in (p.get('chain_id'),p['business_group'],p['norm_key']):
            if k:identities[k].add(leaf)
    conflicts={k for k,v in identities.items() if len(v)>1}
    if conflicts:raise ValueError(('source sibling conflicts',sorted(conflicts)))
    for p in parents:
        if p.get('chain_id'):cm['chain_l3'][p['chain_id']]=p['l3']
        path,evidence=accept(p,tax,cm['chain_l3'],mapping)
        if not path:raise ValueError(('lost acceptance',p['id'],evidence))
        p.update(acceptance_path=path,acceptance_evidence=evidence)
    with (OUT/'merchant_parents.jsonl').open('wb') as f:
        for p in parents:f.write(encode(p))
    write(OUT/'contracts/chain_map.json',cm)
    selection=json.loads((OUT/'reports/selection.json').read_text());selection['source_contract_corrections']=dict(counts)
    accepted=Counter(p['l3'] for p in parents)
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open()):
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]+=1
    selection['accepted_source_l3']=dict(accepted);write(OUT/'reports/selection.json',selection)
    allocation=json.loads((OUT/'reports/event_allocation.json').read_text());by=defaultdict(list)
    for p in parents:
        geo='QC' if p['country']=='CA' and p['region']=='QC' else p['country'];by[p['split'],geo,p['l3']].append(p)
    allocation['allocated']={'|'.join(k):{'target':sum(p['event_count'] for p in pool),'actual':sum(p['event_count'] for p in pool),'source_places':len(pool)} for k,pool in by.items()}
    allocation['v44_policy']='retained v4.3 source budgets with exclusions, full-component chain holdout/caps; target column records frozen retained budget, not the inherited frequency model'
    write(OUT/'reports/event_allocation.json',allocation)
    frozen=json.loads((OUT/'frozen_splits.json').read_text());frozen.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()})
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/source_contract_finalize.json',{'relabels':dict(counts),'no_emitted_rows':True,'no_baselines_or_samples_examined':True})
    print('SOURCE CONTRACT FINALIZED',dict(counts),flush=True)

if __name__=='__main__':main()
