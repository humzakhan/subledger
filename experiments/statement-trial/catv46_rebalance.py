"""Source-only event frequency repair before any baseline or review draw."""
from catv46_common import *
from catv46_prepare import dump_rows
from collections import defaultdict,Counter
import copy,shutil
def main() -> None:
    if (OUT/'reports/baselines.json').exists():raise ValueError('no score-informed event allocation')
    ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()];ns=[json.loads(x) for x in (OUT/'nonmerchant_parents.jsonl').open()];tax=taxonomy()
    archive=OUT/'attempts/partial-render-1';archive.mkdir(parents=True,exist_ok=True)
    for name in ('data','reproducibility','train_visible.sqlite'):
        path=OUT/name
        if path.exists():shutil.move(str(path),str(archive/name))
    native=NATIVE/'train_visible.sqlite'
    if native.exists():shutil.move(str(native),str(archive/'native_train_visible.sqlite'))
    for suffix in ('.lookup.json',):native.with_suffix(suffix).unlink(missing_ok=True)
    for name in ('integrity_fix.json','build.json','shard_sha256.json','counts.json','coverage.json','lookup.json','reproducibility.json','review_rows.json','review_sample.json','review_sample.md','integrity.json'):
        path=OUT/'reports'/name
        if path.exists():shutil.move(str(path),str(archive/name))
    pools=defaultdict(list)
    for p in ns:
        if p.get('digital_service') and p['split']=='train':pools[p['direct_normalized_provider']].append(p)
    additions=Counter()
    for provider,pool in sorted(pools.items()):
        for i in range(1500):
            p=copy.deepcopy(pool[i%len(pool)]);p['source']['id']+='-v46-frequency-'+str(i);p['household']+='-v46-frequency-'+str(i)
            ns.append(p);additions[provider]+=1
    reductions=Counter()
    train=Counter()
    for p in ps:
        if p['split']=='train':train[p['l3']]+=p['event_count']
    for l2 in ('shopping.pharmacies','shopping.clothing_and_beauty'):
        remaining=3000
        pool=sorted((p for p in ps if p['split']=='train' and tax['l3'][p['l3']]['l2']==l2 and p['event_count']>1),key=lambda p:number('frequency46|'+str(p['id'])))
        for p in pool:
            n=min(remaining,p['event_count']-1,max(0,train[p['l3']]-220));p['event_count']-=n;remaining-=n;reductions[l2]+=n;train[p['l3']]-=n
            if not remaining:break
        if remaining:raise ValueError('insufficient bounded reduction capacity')
    dump_rows('merchant_parents',ps);dump_rows('nonmerchant_parents',ns)
    frozen=json.loads((OUT/'frozen_splits.json').read_text());shutil.copyfile(OUT/'frozen_splits.json',archive/'frozen_splits.json')
    frozen['parents']={name:sha(OUT/(name+'.jsonl')) for name in ('merchant_parents','nonmerchant_parents')}
    frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv46*.py')};frozen['v46_frequency_repair']='reports/frequency_repair.json'
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/frequency_repair.json',{'added_existing_audited_provider_events':dict(additions),'reduced_train_physical_events':dict(reductions),'no_identity_label_split_or_price_change':True,'partial_render_archived':str(archive),'before_any_baseline':True})
    (OUT/'source_frequency_pending.txt').unlink()
    print('REBALANCED',dict(additions),dict(reductions),flush=True)
if __name__=='__main__':main()
