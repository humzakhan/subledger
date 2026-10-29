"""Apply complete province-qualified borough aliases before source freeze."""
from __future__ import annotations
from catv46_common import *
from catv46_policy import BOROUGHS,CITY_OVERRIDES,city_policy
from catv46_prepare import dump_rows
from catv46_llm import identity

def main() -> None:
    if (OUT/'frozen_splits.json').exists():raise ValueError('cannot refresh frozen parents')
    spec=json.loads((OUT/'contracts/city_policy.json').read_text());pairs={k:set(v) for k,v in spec['localities'].items()}
    tax=yaml.safe_load((OUT/'contracts/taxonomy_audit_v2.yaml').read_text())
    inputs=json.loads((OUT/'audit/identities.json').read_text());changed=json.loads((OUT/'audit/changed_identities.json').read_text())
    rows=[json.loads(x) for x in (OUT/'candidates.jsonl').open()];changes=[]
    for p in rows:
        city,region,evidence=city_policy(p['city'],p['region'],p['country'],pairs)
        if (city,region)==(p['city'],p['region']):continue
        changes.append({'id':p['id'],'before_city':p['city'],'after_city':city,'region':region})
        p.update(city=city,region=region,city_evidence=evidence)
        if city:p['city_group']='|'.join((p['country'],region,norm_key(city)))
        key,data=identity(p,tax);p['audit_identity']=key;p['acceptance_evidence']['audit_identity']=key
        inputs[key]=data;changed[key]=data
    train_cities={p['city_group'] for p in rows if p['split']=='train'}
    unsafe={p['equivalent_payee'] for p in rows if p['split']!='train' and p['city_group'] in train_cities}
    dropped=[p['id'] for p in rows if p['equivalent_payee'] in unsafe]
    rows=[p for p in rows if p['id'] not in set(dropped)]
    dump_rows('candidates',rows)
    spec.update(boroughs=BOROUGHS,overrides=CITY_OVERRIDES)
    write(OUT/'contracts/city_policy.json',spec)
    write(OUT/'audit/identities.json',inputs);write(OUT/'audit/changed_identities.json',changed)
    write(OUT/'reports/borough_refresh.json',{'changes':changes,'dropped_canonical_city_overlap':dropped,'before_rendering':True})
    print('GEO REFRESH',len(changes),'drops',len(dropped),flush=True)

if __name__=='__main__':main()
