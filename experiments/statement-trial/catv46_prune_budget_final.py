from catv46_common import *
from catv46_prepare import dump_rows
from catv46_rules import source_veto
from collections import Counter
import shutil
ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open(buffering=1048576)];tax=taxonomy();aliases=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
bad={p['business_group'] for p in ps if source_veto(p,tax,aliases)};removed=[p for p in ps if p['business_group'] in bad];ps=[p for p in ps if p['business_group'] not in bad]
archive=OUT/'attempts/partial-budget-source-2';archive.mkdir(parents=True,exist_ok=False)
for name in ('data','reproducibility','train_visible.sqlite'):
 path=OUT/name
 if path.exists():shutil.move(str(path),str(archive/name))
native=NATIVE/'train_visible.sqlite'
if native.exists():shutil.move(str(native),str(archive/'native_train_visible.sqlite'))
native.with_suffix('.lookup.json').unlink(missing_ok=True)
dump_rows('merchant_parents',ps)
frozen=json.loads((OUT/'frozen_splits.json').read_text());frozen['parents']['merchant_parents']=sha(OUT/'merchant_parents.jsonl');accepted=Counter(p['l3'] for p in ps)
for p in map(json.loads,(OUT/'nonmerchant_parents.jsonl').open(buffering=1048576)):
 if p.get('biller') or p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]+=1
frozen['source_l3_place_counts']=dict(accepted);frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv46*.py')};write(OUT/'frozen_splits.json',frozen)
write(OUT/'reports/budget_name_rejections.json',{'generic_budget_guard':'alcohol-only source category OR alcohol-only name must not receive groceries budget','removed_parent_ids':[p['id'] for p in removed],'removed_events':sum(p['event_count'] for p in removed),'before_baseline':True})
print('BUDGET GUARD',len(removed),sum(p['event_count'] for p in removed),flush=True)
