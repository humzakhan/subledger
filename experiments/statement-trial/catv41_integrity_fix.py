"""One pre-baseline integrity round: reject public-art/field POIs overlooked initially."""
from catv41_common import *
from collections import Counter
import shutil

DENY={'sculpture_statue','street_art','skate_park','sport_field','sport_court','park_and_ride'}

def resume(archive: Path) -> None:
    """Resume the same correction after a cross-device metadata move failed."""
    if (OUT/'data').exists():raise RuntimeError('unexpected rendered data during correction')
    old=json.loads((archive/'frozen_splits.json').read_text())
    initial=json.loads((OUT/'reports/event_allocation.json').read_text())
    drops=Counter()
    for key,v in initial['strata'].items():
        leaf=key.split('|')[-1]
        if leaf in DENY:drops[leaf]+=v['source_places']
    p=OUT/'merchant_parents.jsonl';parents=[json.loads(line) for line in p.open()]
    if any(r['l3'] in DENY or 'event_count' in r for r in parents):raise ValueError('unexpected correction checkpoint')
    removed_source=sum(old['source_l3_place_counts'].pop(k,0) for k in DENY)
    old['parents']['merchant_parents']=sha(p)
    old['merchant_parent_counts']=dict(Counter(r['split'] for r in parents))
    old['excluded']['public_art_field_infrastructure_category']=removed_source
    shutil.move(str(OUT/'reports/event_allocation.json'),str(archive/'event_allocation.json'))
    for relative in ('reports/pre_render_parent_completion.json','reports/floor_effect.csv'):
        shutil.copyfile(OUT/relative,archive/Path(relative).name)
    write(OUT/'frozen_splits.json',old)
    from catv41_finalize_parents import main as complete
    complete()
    write(OUT/'reports/payability_integrity_fix.json',{'rounds_used':1,
      'basis':'source contract/integrity review only; no v4.1 review sample/baseline/final errors inspected',
      'denied_l3':sorted(DENY),'selected_parents_removed':dict(drops),'eligible_source_places_removed':removed_source,
      'merchant_parents_before_sha256':json.loads((archive/'frozen_splits.json').read_text())['parents']['merchant_parents'],
      'merchant_parents_after_sha256':sha(p),'frozen_before_sha256':sha(archive/'frozen_splits.json'),
      'frozen_after_sha256':sha(OUT/'frozen_splits.json'),'partial_attempt_archive':str(archive),
      'split_assignment_changes':0,'resume':'Cross-device rename failed after parent filtering; resumed same checkpoint using copy/move, no additional correction round.',
      'weights_change':'zero newly denied leaves and renormalize unchanged aggregate/ticket priors only'})
    print('PAYABILITY FIX',dict(drops),flush=True)

def main():
    if (OUT/'reports/baselines.json').exists():raise RuntimeError('no final-score-informed fixes')
    receipt=OUT/'reports/payability_integrity_fix.json'
    if receipt.exists():raise FileExistsError('one correction only')
    archive=NATIVE/'aborted-initial-build'
    if archive.exists():resume(archive);return
    archive.mkdir()
    # Only task-owned staging/output files; no recursive deletion.
    for relative in ('data','reproducibility','reports/integrity_fix.json','contracts/train_descriptor_exclusions.json'):
        src=OUT/relative;dest=archive/relative
        if not src.resolve().is_relative_to(OUT.resolve()) or not dest.resolve().is_relative_to(archive.resolve()):raise ValueError('archive boundary')
        if src.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(src),str(dest))
    for suffix in ('.sqlite','.lookup.json'):
        src=NATIVE/('train_visible'+suffix)
        if src.exists():src.rename(archive/src.name)
    old_manifest=sha(OUT/'frozen_splits.json')
    shutil.copyfile(OUT/'frozen_splits.json',archive/'frozen_splits.json')
    pay=json.loads((OUT/'contracts/transactable_categories.json').read_text())
    for k in DENY:pay['taxonomy_leaves'][k].update(allowed=False,reason='public art/outdoor field/infrastructure lacks transactable-payee evidence')
    write(OUT/'contracts/transactable_categories.json',pay)
    weight_rows=list(csv.DictReader((OUT/'contracts/l3_weights.csv').open()))
    for r in weight_rows:
        if r['l3'] in DENY:r.update(eligible_merchant=False,frequency_raw=0,frequency_weight=0,train_floor_rows=0,authored_allocation=0,rationale='nontransactable public art/outdoor field/infrastructure excluded in pre-baseline integrity review')
    total=sum(float(r['frequency_raw']) for r in weight_rows)
    for r in weight_rows:r['frequency_weight']=float(r['frequency_raw'])/total
    write_csv(OUT/'contracts/l3_weights.csv',weight_rows)
    p=OUT/'merchant_parents.jsonl';before=sha(p);parents=[json.loads(line) for line in p.open()];drops=Counter()
    keep=[]
    for row in parents:
        if row['l3'] in DENY:drops[row['l3']]+=1
        else:row.pop('event_count',None);keep.append(row)
    with p.open('wb') as f:
        for row in keep:f.write(encode(row))
    frozen=json.loads((OUT/'frozen_splits.json').read_text())
    frozen['parents']['merchant_parents']=sha(p)
    frozen['merchant_parent_counts']=dict(Counter(r['split'] for r in keep))
    selection=json.loads((OUT/'reports/selection.json').read_text())
    removed_source=0
    for k in DENY:
        removed_source+=frozen['source_l3_place_counts'].pop(k,0)
        selection['source_l3_counts'].pop(k,None)
    selection['dropped']['public_art_field_infrastructure_category']=removed_source
    write(OUT/'reports/selection.json',selection)
    frozen['excluded']['public_art_field_infrastructure_category']=removed_source
    # Reallocate only from revised payability/weights and existing source groups.
    shutil.move(str(OUT/'reports/event_allocation.json'),str(archive/'event_allocation.json'))
    for relative in ('reports/pre_render_parent_completion.json','reports/floor_effect.csv'):
        shutil.copyfile(OUT/relative,archive/Path(relative).name)
    write(OUT/'frozen_splits.json',frozen)
    from catv41_finalize_parents import main as complete
    complete()
    write(receipt,{'rounds_used':1,'basis':'source contract/integrity review only; no v4.1 sample, baseline or final errors inspected',
      'denied_l3':sorted(DENY),'selected_parents_removed':dict(drops),'eligible_source_places_removed':removed_source,
      'merchant_parents_before_sha256':before,'merchant_parents_after_sha256':sha(p),
      'frozen_before_sha256':old_manifest,'frozen_after_sha256':sha(OUT/'frozen_splits.json'),
      'partial_attempt_archive':str(archive),'split_assignment_changes':0,
      'weights_change':'zero only newly denied categories and renormalize remaining original aggregate/ticket weights; no target or ticket changes'})
    print('PAYABILITY FIX',dict(drops),flush=True)

if __name__=='__main__':main()
