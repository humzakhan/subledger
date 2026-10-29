"""Freeze source-only exclusions over hashed provisional deterministic events."""
from catv43_common import *
from catv43_rules import source_veto,NEW_RULES
from collections import Counter,defaultdict
import shutil
import sys

ARCHIVE=DATA/'synthetic/categorizer-v4.3-before-final-name-prune'
if '--source' in sys.argv:
    ARCHIVE=DATA/'synthetic'/sys.argv[sys.argv.index('--source')+1]
if ARCHIVE.resolve().parent!=(DATA/'synthetic').resolve() or not ARCHIVE.name.startswith('categorizer-v4.3-'):
    raise ValueError('source must be a provisional v4.3 sibling root')

def main() -> None:
    if OUT.exists() or NATIVE.exists():raise FileExistsError('prune output exists')
    OUT.mkdir();NATIVE.mkdir();(OUT/'reports').mkdir();shutil.copytree(ARCHIVE/'contracts',OUT/'contracts')
    for name in ('before_tokens.json','event_allocation.json','selection.json','development_review_receipt.json'):
        shutil.copyfile(ARCHIVE/'reports'/name,OUT/'reports'/name)
    tax=taxonomy();mapping=json.loads((OUT/'contracts/chain_map.json').read_text())
    oldparents=[json.loads(l) for l in (ARCHIVE/'merchant_parents.jsonl').open()]
    non=[json.loads(l) for l in (ARCHIVE/'nonmerchant_parents.jsonl').open()]
    parents=[];dropped=Counter();removed=[]
    selection=json.loads((OUT/'reports/selection.json').read_text())
    for rule in NEW_RULES:selection['veto_rules'].setdefault(rule,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})
    for p in oldparents:
        reason=source_veto(p,tax,mapping['alias_groups'])
        if reason:
            dropped[reason]+=1;removed.append(p['id'])
            selection['veto_rules'].setdefault(reason,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=1
        else:parents.append(p)
    with (OUT/'merchant_parents.jsonl').open('wb') as f:
        for p in parents:f.write(encode(p))
    shutil.copyfile(ARCHIVE/'nonmerchant_parents.jsonl',OUT/'nonmerchant_parents.jsonl')
    accepted=Counter(p['l3'] for p in parents)
    accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    selection['accepted_source_l3']=dict(accepted);selection['final_name_exclusions']=dict(dropped)
    for reason,n in dropped.items():selection['dropped'][reason]=selection['dropped'].get(reason,0)+n
    paths=Counter(p['acceptance_path'] for p in parents);by_path=Counter((p['acceptance_path'],p['l3']) for p in parents)
    selection['physical_parent_acceptance_paths']=dict(paths)
    selection['physical_parent_path_l3']=[{'path':p,'l3':l,'n':n} for (p,l),n in sorted(by_path.items())]
    write(OUT/'reports/selection.json',selection)
    allocation=json.loads((OUT/'reports/event_allocation.json').read_text());by=defaultdict(list);chains=Counter()
    for p in parents:
        geo='QC' if p['country']=='CA' and p['region']=='QC' else p['country']
        by[p['split'],geo,p['l3']].append(p)
        if p['chain_id']:chains[p['chain_id']]+=p['event_count']
    for key,values in allocation['allocated'].items():
        pool=by[tuple(key.split('|'))];values.update(actual=sum(p['event_count'] for p in pool),source_places=len(pool))
    allocation.update(physical_events=sum(p['event_count'] for p in parents),unique_source_places=len(parents),
      max_events_per_place=max(p['event_count'] for p in parents),max_events_per_chain=max(chains.values()),
      final_name_exclusion_source_ids_sha256=hashlib.sha256(encode(sorted(removed))).hexdigest(),
      final_name_exclusion_policy='retain prior bounded per-source event counts, no reallocation after final source-only exclusions')
    write(OUT/'reports/event_allocation.json',allocation)
    acceptance=json.loads((OUT/'contracts/label_acceptance.json').read_text());acceptance.update(veto_source_sha256=sha(HERE/'catv43_rules.py'),
      curation_revision='q6-source-name-exclusions-2',source_fields='name/city equality, explicit source alias evidence, complete name phrases and street cardinal suffixes')
    write(OUT/'contracts/label_acceptance.json',acceptance)
    sources=json.loads((ARCHIVE/'sources.json').read_text());sources.update(parent_v43_provisional_frozen_sha256=sha(ARCHIVE/'frozen_splits.json'),
      parent_v43_provisional_shards_sha256=sha(ARCHIVE/'reports/shard_sha256.json'),
      prior_q6_sha256=sha(ARCHIVE/'reports/review_rows.json'),prior_q6_review_sha256=sha(ARCHIVE/'reports/self_review.json'))
    write(OUT/'sources.json',sources)
    receipt=json.loads((OUT/'reports/development_review_receipt.json').read_text())
    review=json.loads((ARCHIVE/'reports/self_review.json').read_text())
    receipt.setdefault('subsequent_q6_reviews',[]).append({'rows_read':240,'sample_sha256':sha(ARCHIVE/'reports/review_rows.json'),
      'flags':len(review['unrealistic']),'review_path':str(ARCHIVE/'reports/self_review.json')})
    receipt['additional_exclusions']=dict(dropped)
    receipt['baseline_scores_used_for_curation']=False
    write(OUT/'reports/development_review_receipt.json',receipt)
    old=json.loads((ARCHIVE/'frozen_splits.json').read_text())
    old.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),
      contracts_sha256={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},
      code_sha256={p.name:sha(p) for p in HERE.glob('catv43*.py')},curation_revision='q6-source-name-exclusions-2',
      reuse_rendered_shards={'root':str(ARCHIVE),'manifest_sha256':sha(ARCHIVE/'reports/shard_sha256.json'),
        'policy':'reuse retained deterministic row bodies; rescore every row against a rebuilt train-only index; independently rerender the 1% subset'})
    write(OUT/'frozen_splits.json',old)
    write(OUT/'reports/final_name_exclusions.json',{'parents_before':len(oldparents),'parents_after':len(parents),'dropped':dict(dropped),
      'input_frozen_sha256':sha(ARCHIVE/'frozen_splits.json'),'input_shards_manifest_sha256':sha(ARCHIVE/'reports/shard_sha256.json'),
      'input_review_sha256':sha(ARCHIVE/'reports/self_review.json'),'labels_and_retained_event_counts_unchanged':True,
      'evaluation_status':'content-informed development diagnostics, not untouched final holdouts'})
    print('FINAL SOURCE EXCLUSIONS',dict(dropped),'retained parents',len(parents),flush=True)

if __name__=='__main__':main()
