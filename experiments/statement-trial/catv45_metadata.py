"""Measured source preservation, final fare counts and common-pattern comparison."""
from catv45_common import *
from catv45_rules import artifact,LISTING
from collections import Counter,defaultdict

def main() -> None:
    frozen=json.loads((OUT/'frozen_splits.json').read_text());selection=json.loads((OUT/'reports/selection.json').read_text())
    selection['inherited_v43_accepted_source_l3']=selection.get('accepted_source_l3',{})
    selection['accepted_source_l3']=frozen['source_l3_place_counts']
    selection['counts_scope']='Final v4.5 source counts; inherited_v43_accepted_source_l3 retains the original input ledger.'
    write(OUT/'reports/selection.json',selection)
    prior=DATA/'synthetic/categorizer-v4.3';before=Counter();n=0
    for path in sorted((prior/'data').glob('*/*.jsonl')):
        for line in path.open():
            r=json.loads(line);n+=1
            if r['place_id'] is not None or r.get('biller') or r.get('digital_service') or r.get('transit_service'):
                if artifact(r.get('merchant_name') or '') or artifact(r['descriptor']):before[r['split']]+=1
    expected=json.loads((prior/'reports/build.json').read_text())['rows']
    if n!=expected:raise ValueError('incomplete v4.3 artifact readback')
    extra=json.loads((OUT/'reports/v45_new_gates.json').read_text());counts=json.loads((OUT/'reports/counts.json').read_text())
    write(OUT/'reports/artifact_pattern_comparison.json',{'pattern':LISTING,'definition':'merchant_name OR descriptor, all physical and explicit authored merchant events, one count per event',
      'v43_rows_read':n,'v43_matching_rows':sum(before.values()),'v43_matches_per_split':dict(before),'v45_rows_read':sum(counts['split_rows'].values()),'v45_matching_rows':extra['violations'].get('listing',0),
      'v43_manifest_sha256':sha(prior/'reports/shard_sha256.json'),'v45_manifest_sha256':sha(OUT/'reports/shard_sha256.json')})
    fares=defaultdict(Counter);operators=Counter()
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open()):
        if p.get('fare_product'):
            fares[p['fare_product']][p['fare_amount']]+=1;operators[p.get('transport_name',p.get('direct_normalized_provider','unknown'))]+=1
    write(OUT/'reports/final_fare_product_counts.json',{'products':{k:dict(v) for k,v in fares.items()},'operators':dict(operators),'source_parent_sha256':sha(OUT/'nonmerchant_parents.jsonl')})
    receipt=json.loads((OUT/'reports/input_receipt.json').read_text())
    preservation={'v43_frozen':sha(prior/'frozen_splits.json')==receipt['v43_frozen'],
      'v43_merchant':sha(prior/'merchant_parents.jsonl')==receipt['v43_merchant'],
      'v43_nonmerchant':sha(prior/'nonmerchant_parents.jsonl')==receipt['v43_nonmerchant'],
      'v44_frozen':sha(DATA/'synthetic/categorizer-v4.4/frozen_splits.json')==receipt['v44_preserved']}
    write(OUT/'reports/preservation.json',preservation)
    print('METADATA artifacts before/after',sum(before.values()),extra['violations'].get('listing',0),'preserved',preservation,flush=True)

if __name__=='__main__':main()
