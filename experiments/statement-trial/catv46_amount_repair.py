"""Repair cap/range intersection; independently check recipe amounts on 1%."""
from catv46_common import *
from catv46_policy import amount_cap,CAPS,leaf_tickets
from collections import Counter
import shutil
def main() -> None:
    if (OUT/'reports/baselines.json').exists():raise ValueError('repair before baseline only')
    parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open(buffering=1048576))};ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    write(OUT/'contracts/consumer_amounts.json',{'version':'catv46-consumer-2','ordinary_leaf_max':{k:str(min(Decimal(CAPS.get(k,leaf_tickets()['leaves'][k]['max'])),Decimal(v['max']))) for k,v in ranges.items()},'tier_purposes':{'luxury':['fashion_and_apparel_store'],'furniture':['hardware_home_and_garden_store','specialty_store']},'subtypes':{'pizza':'62','nails':'85','single_yoga':'35'},'distribution':'minimum of two seeded integer-cent uniforms; exact subscription points unchanged'})
    archive=OUT/'attempts/amount-tiers-2';archive.mkdir(parents=True,exist_ok=True)
    changed=Counter()
    for root in (OUT/'data',OUT/'reproducibility/first',OUT/'reproducibility/repeat'):
        for path in sorted(root.glob('*/*.jsonl')):
            stage=path.with_suffix('.tmp')
            with path.open(buffering=1048576) as src,stage.open('wb',buffering=1048576) as dst:
                for line in src:
                    r=json.loads(line)
                    if r['place_id'] is not None:
                        p=parents[r['place_id']];high=min(Decimal(r['ticket_max']),amount_cap(p,ranges));low=Decimal(r['ticket_min'])
                        if high<Decimal(r['ticket_max']):
                            rng=random.Random(number('consumer46|'+r['id']));a=int(low*100);b=int(high*100)
                            r.update(amount=str(Decimal(a+min(rng.randrange(b-a+1),rng.randrange(b-a+1)))/100),ticket_max=str(high));changed[str(root.relative_to(OUT))]+=1
                    dst.write(encode(r))
            stage.replace(path)
    manifest={p.relative_to(OUT/'data').as_posix():sha(p) for p in sorted((OUT/'data').glob('*/*.jsonl'))}
    write(OUT/'reports/shard_sha256.json',manifest)
    rep=json.loads((OUT/'reports/reproducibility.json').read_text())
    # Existing build calls its initial subset root 'first'. Confirm actual roots.
    for key in ('first','repeat'):
        root=OUT/'reproducibility'/key
        if root.exists():rep[key]={p.relative_to(root).as_posix():sha(p) for p in sorted(root.glob('*/*.jsonl'))}
    subset={}
    for path in (OUT/'reproducibility/repeat').glob('*/*.jsonl'):
        for line in path.open(buffering=1048576):
            r=json.loads(line)
            if r['place_id'] is not None:subset[r['id']]=r
    wanted={r['place_id'] for r in subset.values()};checked=0;tax=taxonomy()
    for pid in wanted:
        for r in merchant_rows(parents[pid],tax,ranges):
            old=subset.get(r['id'])
            if old:
                if any(r[k]!=old[k] for k in ('amount','ticket_min','ticket_max')):raise ValueError(('recipe amount mismatch',r['id']))
                checked+=1
    rep['identical']=rep['first']==rep['repeat'];rep['amount_recipe_regenerated_rows']=checked
    write(OUT/'reports/reproducibility.json',rep)
    frozen=json.loads((OUT/'frozen_splits.json').read_text());frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv46*.py')};frozen['contracts_sha256']={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()};write(OUT/'frozen_splits.json',frozen)
    build=json.loads((OUT/'reports/build.json').read_text());build.update(frozen_splits_sha256=sha(OUT/'frozen_splits.json'),data_shards_manifest_sha256=sha(OUT/'reports/shard_sha256.json'));write(OUT/'reports/build.json',build)
    for name in ('precision_audit.json','precision_sample.jsonl','precision_sample_receipt.json','review_rows.json','review_sample.md','review_sample.json'):
        path=OUT/'reports'/name
        if path.exists():shutil.move(str(path),str(archive/name))
    # Reconstruct Q6's same selected IDs with corrected row values, no judging.
    sample=json.loads((archive/'review_rows.json').read_text());ids={r['id'] for pool in sample.values() for r in pool}
    corrected={}
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        for line in path.open(buffering=1048576):
            r=json.loads(line)
            if r['id'] in ids:corrected[r['id']]=r
    write(OUT/'reports/review_rows.json',{s:[corrected[r['id']] for r in rows] for s,rows in sample.items()})
    write(OUT/'reports/amount_repair.json',{'changed_bounds_rows':dict(changed),'independent_subset_recipe_rows':checked,'reproducibility':rep['identical'],'before_baseline':True})
    print('AMOUNT REPAIR',dict(changed),checked,rep['identical'],flush=True)
if __name__=='__main__':main()
