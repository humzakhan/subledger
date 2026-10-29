"""Final source-budget/product receipts; inherited contracts remain immutable."""
from catv44_common import *
from collections import Counter,defaultdict

def main() -> None:
    totals=Counter();sources=Counter();physical=0;chain=Counter();max_place=0
    with (OUT/'merchant_parents.jsonl').open(encoding='utf-8') as f:
        for line in f:
            p=json.loads(line);geo='QC' if p['country']=='CA' and p['region']=='QC' else p['country'];key=p['split']+'|'+geo+'|'+p['l3']
            totals[key]+=p['event_count'];sources[key]+=1;physical+=p['event_count'];max_place=max(max_place,p['event_count'])
            if p.get('chain_id'):chain[p['chain_id']]+=p['event_count']
    allocation=json.loads((OUT/'reports/event_allocation.json').read_text())
    allocation.update(allocated={k:{'target':v,'actual':v,'source_places':sources[k]} for k,v in sorted(totals.items())},
      physical_events=physical,unique_source_places=sum(sources.values()),max_events_per_place=max_place,max_events_per_chain=max(chain.values(),default=0),
      v44_policy='final frozen retained budgets; target field equals retained budget, not a re-estimated frequency target',merchant_parents_sha256=sha(OUT/'merchant_parents.jsonl'))
    write(OUT/'reports/event_allocation.json',allocation)
    products=Counter();operators=Counter();fares=defaultdict(Counter);unsupported=0
    with (OUT/'nonmerchant_parents.jsonl').open(encoding='utf-8') as f:
        for line in f:
            p=json.loads(line)
            if not p.get('fare_product'):continue
            product=p['fare_product'];products[product]+=1;operator=p.get('transport_name',p.get('direct_normalized_provider','unknown'));operators[operator]+=1
            fares[product][p['fare_amount']]+=1
            if operator.startswith('OC TRANSPO'):unsupported+=1
    write(OUT/'reports/final_fare_product_counts.json',{'nonmerchant_parents_sha256':sha(OUT/'nonmerchant_parents.jsonl'),'products':dict(products),'operators':dict(operators),'amounts_by_product':{k:dict(v) for k,v in fares.items()},'incorrect_oc_transpo_recipes':unsupported,
      'contract_count_scope':'Inherited transport/fare contract row_counts describe input recipes. These are final retained product/amount counts; omitted definitions are provenance, not emitted events.'})
    from catv44_rules import artifact,LISTING
    before=Counter();rows=0;reused=None
    prior=DATA/'synthetic/categorizer-v4.3'
    cache=DATA/'synthetic/categorizer-v4.4-display-null-attempt/reports/artifact_pattern_comparison.json'
    if cache.exists():
        old=json.loads(cache.read_text())
        if old['v43_shard_manifest_sha256']==sha(prior/'reports/shard_sha256.json') and old['pattern']==LISTING:
            rows=old['v43_rows_read'];before.update(old['v43_matches_per_split']);reused={'path':str(cache),'sha256':sha(cache),'basis':'same unchanged v4.3 manifest and listing pattern; previous full 1,465,422-row measurement'}
    if not reused:
        for path in sorted((prior/'data').glob('*/*.jsonl')):
            with path.open(encoding='utf-8') as f:
                for line in f:
                    r=json.loads(line);rows+=1
                    if r['place_id'] is not None or r.get('digital_service') or r.get('transit_service') or r.get('biller'):
                        if artifact(r.get('merchant_name') or '') or artifact(r['descriptor']):before[r['split']]+=1
    if rows!=json.loads((prior/'reports/readback_audit.json').read_text())['rows']:raise ValueError('incomplete v4.3 artifact comparison')
    extra=json.loads((OUT/'reports/v44_audit.json').read_text())
    write(OUT/'reports/artifact_pattern_comparison.json',{'pattern':LISTING,'definition':'merchant_name OR rendered descriptor; all physical and explicit digital/transit/biller merchant events; one count per matching event',
      'v43_rows_read':rows,'v43_matching_rows':sum(before.values()),'v43_matches_per_split':dict(before),
      'v44_rows_read':extra['rows'],'v44_matching_rows':extra['v44']['violations']['R12'],
      'v43_measurement_reused':reused,
      'v43_shard_manifest_sha256':sha(prior/'reports/shard_sha256.json'),'v44_shard_manifest_sha256':sha(OUT/'reports/shard_sha256.json')})
    print('METADATA44 physical',physical,'fare products',sum(products.values()),'OC incorrect',unsupported,'artifact events before/after',sum(before.values()),extra['v44']['violations']['R12'],flush=True)

if __name__=='__main__':main()
