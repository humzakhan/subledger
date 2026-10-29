"""User-required ONE additional VAL/integrity fix after >10% initial self-review."""
from catv41_common import *
from catv41_val_rules import RULES
from collections import Counter
import shutil

def main():
    review=json.loads((OUT/'reports/self_review.json').read_text())
    reg=json.loads((OUT/'reports/val_fix_registration.json').read_text())
    if review['unrealistic_rate']<=.10:raise RuntimeError('mandatory correction trigger absent')
    if (OUT/'reports/baselines.json').exists():raise RuntimeError('no changes after final baseline')
    if RULES!=reg['rules'] or sha(HERE/'catv41_val_rules.py')!=reg['source_code_sha256']:raise ValueError('VAL rules changed after test read')
    if (OUT/'reports/val_fix.json').exists():raise RuntimeError('one additional pass already used')
    archive=NATIVE/'before-val-fix';archive.mkdir(exist_ok=False)
    initial=OUT/'reports/initial';initial.mkdir(exist_ok=False)
    old_frozen=sha(OUT/'frozen_splits.json')
    for name in ('frozen_splits.json','merchant_parents.jsonl','nonmerchant_parents.jsonl'):
        shutil.copyfile(OUT/name,archive/name)
    shutil.copytree(OUT/'contracts',archive/'contracts')
    # Preserve the initial population outside the release root, never delete it.
    for name in ('data','reproducibility','train_visible.sqlite'):
        src=OUT/name;dest=archive/name
        if not src.resolve().is_relative_to(OUT.resolve()) or not dest.resolve().is_relative_to(archive.resolve()):raise ValueError('archive boundary')
        if src.exists():shutil.move(str(src),str(dest))
    for suffix in ('.sqlite','.lookup.json'):
        p=NATIVE/('train_visible'+suffix)
        if p.exists():p.rename(archive/p.name)
    names=('build.json','counts.json','coverage.json','integrity.json','integrity_fix.json','lookup.json',
      'reproducibility.json','review_rows.json','review_sample.md','review_sample.json','self_review.json',
      'shard_sha256.json','readback_audit.json','tokens.json','event_allocation.json','pre_render_parent_completion.json','floor_effect.csv')
    for name in names:
        p=OUT/'reports'/name
        if p.exists():p.rename(initial/name)
    shutil.copyfile(OUT/'reports/selection.json',initial/'selection.json')
    exclusions=OUT/'contracts/train_descriptor_exclusions.json'
    if exclusions.exists():exclusions.rename(initial/'train_descriptor_exclusions.json')
    patterns=[(r,re.compile(r['pattern'],re.I)) for r in RULES]
    path=OUT/'merchant_parents.jsonl';keep=[];drops=Counter();removed_events=Counter()
    for line in path.open():
        p=json.loads(line);bad=[]
        for rule,pat in patterns:
            if rule['l3']!='*' and p['l3'] not in rule['l3']:continue
            hit=bool(pat.search(norm_key(p['name'])))
            if not hit if rule.get('require') else hit:bad.append(rule['id'])
        if bad:
            for rid in bad:drops[rid]+=1
            drops['any']+=1;removed_events[p['split']]+=p['event_count']
        else:p.pop('event_count',None);keep.append(p)
    with path.open('wb') as f:
        for p in keep:f.write(encode(p))
    current=json.loads((OUT/'contracts/contradictions.json').read_text())
    write(OUT/'contracts/contradictions.json',current+RULES)
    pc=processors()
    for l2,v in pc.items():
        if l2.startswith('shopping.'):v['allowed']=[''];v['reason']='Conservative direct retail descriptor; unsupported reader/online relationships omitted.'
        if l2=='food_and_drink.restaurants':v['l3_allowed']={'fast_food_restaurant':['','Uber Eats *','DOORDASH*']}
    write(OUT/'contracts/processor_plausibility.json',pc)
    write(OUT/'contracts/val_fix_applied.json',{'registration_sha256':sha(OUT/'reports/val_fix_registration.json'),
      'rule_source':'VAL and source/format contract integrity; registered before test review',
      'additional_pass':1,'no_test_specific_additions':True,
      'utility_bank_formats':'bank BILL PAYMENT/PAD -> chequing; recurring card charges retained'})
    frozen=json.loads((OUT/'frozen_splits.json').read_text())
    frozen['parents']['merchant_parents']=sha(path)
    frozen['merchant_parent_counts']=dict(Counter(p['split'] for p in keep))
    # Denominator stays conservative: prior eligible source L3 existence snapshot,
    # not relaxed when a new keyword rule removes compatible selected sources.
    frozen['source_count_scope']='Prior full confidence/payability source inventory; additional VAL rules measured on selected parents, denominator not reduced.'
    write(OUT/'frozen_splits.json',frozen)
    selection=json.loads((OUT/'reports/selection.json').read_text())
    for rid,n in drops.items():selection['dropped']['val_selected:'+rid]=n
    selection['val_drop_scope']='selected source parents, additional rules; earlier counters cover full source scan; per-rule overlaps possible'
    write(OUT/'reports/selection.json',selection)
    # The parent completer expects the prior floor file, then final report measures it.
    shutil.copyfile(initial/'floor_effect.csv',OUT/'reports/floor_effect.csv')
    shutil.copyfile(initial/'pre_render_parent_completion.json',OUT/'reports/pre_render_parent_completion.json')
    from catv41_finalize_parents import main as complete
    complete()
    write(OUT/'reports/val_fix.json',{'additional_passes_used':1,'trigger_unrealistic_rows':len(review['unrealistic']),
      'trigger_sample_rows':review['sample_rows'],'trigger_rate':review['unrealistic_rate'],
      'registration_sha256':sha(OUT/'reports/val_fix_registration.json'),'test_specific_rules_added':0,
      'selected_parent_drops':dict(drops),'prior_events_removed_before_reallocation':dict(removed_events),
      'retained_places':len(keep),'frozen_before_sha256':old_frozen,'frozen_after_sha256':sha(OUT/'frozen_splits.json'),
      'initial_population_archive':str(archive),'split_assignment_changes':0,
      'remaining_policy':'Exactly one additional pass; final sample failures remain failures, no further test-driven fixes.'})
    print('VAL FIX COMPLETE',dict(drops),'retained',len(keep),flush=True)

if __name__=='__main__':main()
