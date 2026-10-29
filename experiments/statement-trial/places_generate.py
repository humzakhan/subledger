"""Bounded public categorizer-reference export; never labels source data as gold."""
from __future__ import annotations
import json
import random
from collections import Counter
import sqlite3
import yaml
from places_sources import ROOT, WORK, sha, write
from places_eval import rendered
from places_build import group_hash

def main() -> None:
    output=ROOT/'categorizer_reference_train.jsonl'
    if output.exists():raise FileExistsError(output)
    contract=yaml.safe_load((ROOT/'taxonomy_v2.yaml').read_text())
    excluded={n for n,v in contract['l3'].items() if v['budget']=='reference.destination_only'}
    db=sqlite3.connect((ROOT/'places_v1.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    db.create_function('name_fold',1,lambda s:group_hash(s)%10,deterministic=True)
    rng=random.Random(202610273);selected=[];total=0;first_by_l3={}
    for row in db.execute('''SELECT id,name,l3,city,region,country,city_group,business_group,license,source_version,source_id
      FROM places WHERE city_fold NOT IN (0,1) AND business_fold NOT IN (0,1)
      AND name_fold(norm_key) NOT IN (0,1) AND control_holdout=0 AND l3<>'unmapped'
      AND category_disagreement=0 AND license IS NOT NULL AND license<>'[]' ORDER BY id'''):
        if row['l3'] in excluded:continue
        total+=1
        if row['l3'] not in first_by_l3:first_by_l3[row['l3']]=dict(row)
        if len(selected)<10000:selected.append(dict(row))
        elif (j:=rng.randrange(total))<10000:selected[j]=dict(row)
    db.close()
    # Reserve one representative per available source category before filling
    # the remaining fixed 10k place budget from the deterministic reservoir.
    reserved=list(first_by_l3.values());seen={r['id'] for r in reserved}
    selected=reserved+[r for r in selected if r['id'] not in seen][:max(0,10000-len(reserved))]
    raw_sha=json.loads((ROOT/'reports/build.json').read_text())['raw_sha256']
    with output.open('w',encoding='utf-8') as f:
        for row in selected:
            for r in rendered(row):
                leaf=contract['l3'][r['l3']]
                r.update({'l1':leaf['l1'],'l2':leaf['l2'],'budget':leaf['budget'],
                  'tax_status':leaf['bookkeeping']['status'],'label_origin':'public_source_mapping_not_reviewed_gold',
                  'taxonomy_version':contract['version'],'raw_input_sha256':raw_sha})
                f.write(json.dumps(r,ensure_ascii=False)+'\n')
    write(ROOT/'reports/generation.json',{'eligible_places':total,'sample_places':len(selected),'rows':len(selected)*6,
      'seed':202610273,'sha256':sha(output),'l3_place_counts':dict(Counter(r['l3'] for r in selected)),
      'unrepresented_contract_leaves':sorted(set(contract['l3'])-{r['l3'] for r in selected}),
      'excluded_reference_only_leaves':sorted(excluded),
      'group_rule':'city and business folds exclude all VAL/test groups and all not-in-DB controls',
      'purpose':'categorizer training reference; no model trained; source categories require human review before gold use'})
    print('exported',len(selected)*6,'rows',sha(output),flush=True)

if __name__=='__main__':main()
