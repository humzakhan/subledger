"""Reject all ambiguous raw-business components before any baseline fit."""
from catv46_common import *
from catv46_prepare import dump_rows
from collections import Counter
import shutil
def main() -> None:
    if (OUT/'reports/baselines.json').exists():raise ValueError('no post-score pruning')
    from catv46_rules import source_veto
    tax=taxonomy();aliases=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    candidates=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()]
    bad={p['business_group'] for p in candidates if source_veto(p,tax,aliases)}
    report={'conflicts':{p['business_group']:source_veto(p,tax,aliases) for p in candidates if p['business_group'] in bad}}
    ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()];removed=[p for p in ps if p['business_group'] in bad];ps=[p for p in ps if p['business_group'] not in bad]
    archive=OUT/'attempts/budget-source-conflicts-1';(archive/'reports').mkdir(parents=True,exist_ok=False)
    for name in ('data','reproducibility','train_visible.sqlite'):
        path=OUT/name
        if path.exists():shutil.move(str(path),str(archive/name))
    for path in list((OUT/'reports').iterdir()):shutil.copyfile(path,archive/'reports'/path.name)
    native=NATIVE/'train_visible.sqlite'
    if native.exists():shutil.move(str(native),str(archive/'native_train_visible.sqlite'))
    native.with_suffix('.lookup.json').unlink(missing_ok=True)
    (OUT/'reports/build.json').unlink()
    dump_rows('merchant_parents',ps)
    frozen=json.loads((OUT/'frozen_splits.json').read_text());frozen['parents']['merchant_parents']=sha(OUT/'merchant_parents.jsonl')
    accepted=Counter(p['l3'] for p in ps)
    for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open()):
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]+=1
    frozen.update(source_l3_place_counts=dict(accepted),reuse_rendered_shards={'root':str(archive),'manifest_sha256':sha(archive/'reports/shard_sha256.json')},code_sha256={p.name:sha(p) for p in HERE.glob('catv46*.py')})
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/budget_source_rejections.json',{'rule':'reject every raw-business identity with multiple L3; no label votes or split moves','conflicts':report['conflicts'],'removed_parents':len(removed),'removed_events':sum(p['event_count'] for p in removed),'before_any_baseline':True})
    print('PRUNED',len(removed),sum(p['event_count'] for p in removed),'events',flush=True)
if __name__=='__main__':main()
