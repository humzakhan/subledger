"""Measured source preservation, final fare counts and common-pattern comparison."""
from catv46_common import *
from catv46_rules import artifact,LISTING
from collections import Counter,defaultdict

def main() -> None:
    frozen=json.loads((OUT/'frozen_splits.json').read_text());selection=json.loads((OUT/'reports/selection.json').read_text())
    selection['inherited_v43_accepted_source_l3']=selection.get('accepted_source_l3',{})
    selection['accepted_source_l3']=frozen['source_l3_place_counts']
    selection['counts_scope']='Final v4.5 source counts; inherited_v43_accepted_source_l3 retains the original input ledger.'
    write(OUT/'reports/selection.json',selection)
    prior=DATA/'synthetic/categorizer-v4.3'
    inherited=json.loads((DATA/'synthetic/categorizer-v4.5/reports/artifact_pattern_comparison.json').read_text())
    if inherited['pattern']!=LISTING or inherited['v43_manifest_sha256']!=sha(prior/'reports/shard_sha256.json'):raise ValueError('historical measurement contract/manifest changed')
    before=Counter(inherited['v43_matches_per_split']);n=inherited['v43_rows_read']
    expected=json.loads((prior/'reports/build.json').read_text())['rows']
    if n!=expected:raise ValueError('incomplete v4.3 artifact readback')
    extra=json.loads((OUT/'reports/v45_new_gates.json').read_text());counts=json.loads((OUT/'reports/counts.json').read_text())
    audited=json.loads((OUT/'reports/v45_audit.json').read_text());audited['taxonomy_limitation']='338 inherited bookkeeping contracts retained; category/purpose policy and genuine-leaf guards define outputs. Source taxonomy supports jewellery in fashion retail; alcohol-only groceries-budget conflicts are rejected. No new unsupported leaves.';write(OUT/'reports/v45_audit.json',audited)
    write(OUT/'reports/artifact_pattern_comparison.json',{'pattern':LISTING,'definition':'merchant_name OR descriptor, all physical and explicit authored merchant events, one count per event',
      'v43_rows_read':n,'v43_measurement_reused_from_v45':True,'v43_matching_rows':sum(before.values()),'v43_matches_per_split':dict(before),'v45_rows_read':sum(counts['split_rows'].values()),'v45_matching_rows':extra['violations'].get('listing',0),
      'v43_manifest_sha256':sha(prior/'reports/shard_sha256.json'),'v45_manifest_sha256':sha(OUT/'reports/shard_sha256.json')})
    fares=defaultdict(Counter);operators=Counter()
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open(buffering=1048576)):
        if p.get('fare_product'):
            fares[p['fare_product']][p['fare_amount']]+=1;operators[p.get('transport_name',p.get('direct_normalized_provider','unknown'))]+=1
    write(OUT/'reports/final_fare_product_counts.json',{'products':{k:dict(v) for k,v in fares.items()},'operators':dict(operators),'source_parent_sha256':sha(OUT/'nonmerchant_parents.jsonl')})
    receipt=json.loads((OUT/'reports/input_receipt.json').read_text())
    preservation={'v43_frozen':sha(prior/'frozen_splits.json')==receipt['v43_frozen'],
      'v43_merchant':sha(prior/'merchant_parents.jsonl')==receipt['v43_merchant'],
      'v43_nonmerchant':sha(prior/'nonmerchant_parents.jsonl')==receipt['v43_nonmerchant'],
      'v44_frozen':sha(DATA/'synthetic/categorizer-v4.4/frozen_splits.json')==receipt['v44_preserved']}
    v45=DATA/'synthetic/categorizer-v4.5';v45_frozen=json.loads((v45/'frozen_splits.json').read_text())
    preservation['v45_frozen']=sha(v45/'frozen_splits.json')==json.loads((OUT/'prepared.json').read_text())['v45_frozen_sha256']
    preservation['v45_parents']=all(sha(v45/(name+'.jsonl'))==digest for name,digest in v45_frozen['parents'].items())
    write(OUT/'reports/preservation.json',preservation)
    sources=json.loads((OUT/'sources.json').read_text());sources['v46_parent_v45_frozen_sha256']=sha(DATA/'synthetic/categorizer-v4.5/frozen_splits.json')
    sources['v46_supplementary_support_receipt_sha256']=sha(OUT/'reports/supplementary_support.json')
    sources['v46_scope']='v4.5-derived fictional events, public places facts and inherited permissions; local changed-identity audit; not human gold'
    write(OUT/'sources.json',sources)
    category=json.loads((OUT/'contracts/category_policy.json').read_text())
    category['source_category_map'].update(market='food_and_beverage_store',liquor_store='specialty_store')
    category['source_evidence_guards']={'market':'food/grocery evidence required; mixed marketplace rejected','liquor_store':'alcohol-only purpose cannot use groceries budget','event_venue':'standalone venue versus hotel-operator purpose cohorts retain raw source categories and local audit evidence'}
    write(OUT/'contracts/category_policy.json',category)
    frozen['contracts_sha256']={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()}
    frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv46*.py')}
    write(OUT/'frozen_splits.json',frozen)
    build=json.loads((OUT/'reports/build.json').read_text());build['frozen_splits_sha256']=sha(OUT/'frozen_splits.json');write(OUT/'reports/build.json',build)
    print('METADATA artifacts before/after',sum(before.values()),extra['violations'].get('listing',0),'preserved',preservation,flush=True)

if __name__=='__main__':main()
