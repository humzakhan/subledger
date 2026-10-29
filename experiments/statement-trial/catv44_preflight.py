"""Source-only structural diagnostics before any augmentation or baseline."""
from catv44_common import *
from collections import Counter,defaultdict
from catv44_rules import veto,source_veto,disambiguate,display_clean
from catv44_prepare import allowed

def main() -> None:
    tax=taxonomy();ids=defaultdict(set);owners=defaultdict(set);counts=Counter();bad=Counter();chains=Counter();leaves=Counter()
    ps=[json.loads(l) for l in (OUT/'merchant_parents.jsonl').open()]
    ns=[json.loads(l) for l in (OUT/'nonmerchant_parents.jsonl').open()]
    aliases=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    regions=json.loads((OUT/'contracts/brand_regions.json').read_text())['entries']
    nsi_records={r['nsi_id']:r for b in json.loads((REF/'raw/chains/v3.1-catpatch3/lookup_brands.json').read_text()) for r in b.get('records',[]) if r.get('nsi_id')}
    for p in ps:
        n=p['event_count'];counts[tax['l3'][p['l3']]['l2']]+=n;leaves[p['l3']]+=n
        if source_veto(p,tax,aliases):bad['veto']+=1
        if disambiguate(p,tax)[0]!=p['l3']:bad['l3_contract']+=1
        if p.get('brand_region_id') and not allowed(regions[p['brand_region_id']],p):bad['brand_region']+=1
        if p.get('brand_display'):
            spec=regions[p['brand_region_id']];record=nsi_records.get(spec.get('nsi_id'),{})
            expected=display_clean(record.get('tags',{}).get('name') or record.get('name') or spec['name'])
            if p['name']!=expected:bad['brand_display_binding']+=1
        for kind,key in [('chain',p['chain_id']),('business',p['business_group']),('normalized_name',p['norm_key']),('place',str(p['id'])),('city',p['city_group'])]:
            if key:
                if kind not in ('place','city'):ids[kind+':'+key].add(p['l3'])
                owners[kind+':'+key].add(p['split'])
        if p['chain_id']:chains[p['chain_id']]+=n
    for p in ns:
        owners['household:'+p['household']].add(p['split'])
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
            counts[tax['l3'][p['l3']]['l2']]+=1;leaves[p['l3']]+=1
            for kind,key in [('chain',p['direct_group']),('business',p['direct_group']),('normalized_name',p['direct_normalized_provider'])]:
                ids[kind+':'+key].add(p['l3']);owners[kind+':'+key].add(p['split'])
    if max(chains.values(),default=0)>2000:bad['chain_event_cap']+=1
    conflicts={k:sorted(v) for k,v in ids.items() if len(v)>1}
    overlaps={k:sorted(v) for k,v in owners.items() if 'train' in v and len(v)>1 and (not k.startswith('city:') or 'test_unseen_city' in v)}
    weights=defaultdict(float)
    for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open()):weights[r['l2']]+=float(r['frequency_weight'])
    freq={k:{'share':counts[k]/sum(counts.values()),'target':weights[k],'pass':abs(counts[k]/sum(counts.values())/weights[k]-1)<=.3} for k in sorted(weights,key=lambda k:-weights[k])[:10]}
    result={'conflicts':conflicts,'overlaps':overlaps,'violations':dict(bad),'frequency_forecast':freq,'physical_max_chain':max(chains.values()),'leaves':dict(leaves)}
    train=Counter()
    for p in ps:
        if p['split']=='train':train[p['l3']]+=p['event_count']
    for p in ns:
        if p['split']=='train' and (p.get('digital_service') or p.get('transit_service') or p.get('biller')):train[p['l3']]+=1
    result['thin_recovery_train_forecast']={k:train[k] for k in ('arts_and_crafts_space','planetarium','stadium_arena','cloud_hosting')}
    # Bounded constructor diagnostics cover each L3/country/chain/processor family
    # and every explicit provider before the expensive full-population render.
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());seen=set();constructor_rows=0
    for p in ps:
        key=p['l3'],p['country'],bool(p['chain_id'])
        if key in seen:continue
        seen.add(key);q={**p,'event_count':10}
        constructor_rows+=len(merchant_rows(q,tax,ranges))
    seen=set()
    for p in ns:
        if not(p.get('digital_service') or p.get('transit_service') or p.get('biller')):continue
        key=p.get('direct_group'),p['l3'],p['country'],p.get('price_currency'),tuple(p.get('transport_amounts',[]))
        if key in seen:continue
        seen.add(key);nonmerchant_row(p,tax);constructor_rows+=1
    result['bounded_constructor_diagnostic_rows']=constructor_rows
    write(OUT/'reports/preflight.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='leaves'},indent=2),flush=True)
    if conflicts or overlaps or bad or not all(v['pass'] for v in freq.values()):raise ValueError('source structural preflight failed before rendering')

if __name__=='__main__':main()
