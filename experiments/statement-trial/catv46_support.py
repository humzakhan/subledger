"""Add bounded indexed public-source training support for two unmergeable leaves.

No evaluation identity is moved into train. No new data fetch or DB mutation.
"""
from __future__ import annotations
from catv46_common import *
from catv46_policy import clean_display,city_policy,MERGE_REASONS,source_category
from catv46_llm import identity
from catv46_prepare import dump_rows,V45
from collections import Counter

def main() -> None:
    rows=[json.loads(x) for x in (OUT/'candidates.jsonl').open()]
    if any(p.get('v46_consumer_service_evidence') for p in rows):raise ValueError('support already prepared')
    tax=yaml.safe_load((OUT/'contracts/taxonomy_audit_v2.yaml').read_text())
    cities=json.loads((OUT/'contracts/city_policy.json').read_text())['localities']
    eval_cities={p['city_group'] for p in rows if p['split']!='train'}
    eval_names={p['norm_key'] for p in rows if p['split']!='train'}
    all_businesses={p['business_group'] for p in rows};ids={p['id'] for p in rows};added=[]
    for filename,leaf in [('funeral','family_service'),('event','event_venue')]:
        pool=json.loads((OUT/(filename+'_support_candidates.json')).read_text());count=0
        for p in pool:
            if p['l3']!=leaf or p['confidence'] is None or p['confidence']<.8 or p['id'] in ids or p.get('category_disagreement') or p['business_group'] in all_businesses:continue
            name=clean_display(p['name'])
            if not name or norm_key(name) in eval_names:continue
            city,region,evidence=city_policy(p['city'] or '',p['region'] or '',p['country'],{k:set(v) for k,v in cities.items()})
            group='|'.join((p['country'],region,norm_key(city))) if city else p['city_group']
            if group in eval_cities:continue
            p.update(name=name,norm_key=norm_key(name),city=city,region=region,city_group=group,city_evidence=evidence,
                source_name_v43=p['name'],original_l3=leaf,proposed_l3=leaf,original_l3_v45=None,
                chain_id=None,split='train',variants=10,event_count=110,
                v46_consumer_service_evidence='source '+source_category(p)+'; local audit must confirm direct consumer payable; fictional rental/funeral payment',
                label_source='place_category_map',map_confidence='source_category_mapping_not_human_gold',
                category_cohort='source:'+source_category(p),equivalent_payee='payee:'+norm_key(name),
                acceptance_path='local_llm_audited_v43',acceptance_evidence={'v46_source':'indexed places DB supplementary support','license':p['license'],'source_id':p['source_id']})
            key,d=identity(p,tax);p['audit_identity']=key;p['acceptance_evidence']['audit_identity']=key
            rows.append(p);added.append({'id':p['id'],'name':name,'leaf':leaf,'city':city,'source_id':p['source_id'],'audit_identity':key});count+=1
            all_businesses.add(p['business_group']);ids.add(p['id'])
            if count>=8:break
        if count==0:raise ValueError(('no eligible indexed support',leaf))
    # Regenerate only identities whose v4.6 parent differs from frozen v4.5;
    # sibling enums now include the two explicitly supported leaves.
    old_inputs=json.loads((V45/'audit/identities.json').read_text())
    inputs={};changed={}
    for p in rows:
        key=p['audit_identity']
        if key in old_inputs:
            inputs[key]=old_inputs[key]
        else:
            key,d=identity(p,tax);p['audit_identity']=key;p['acceptance_evidence']['audit_identity']=key
            inputs[key]=d;changed[key]=d
    non=[json.loads(x) for x in (OUT/'nonmerchant_candidates.jsonl').open()]
    previous=json.loads((OUT/'audit/identities.json').read_text())
    for p in non:
        key=p.get('audit_identity')
        if key:
            inputs[key]=previous[key]
            if key not in old_inputs:changed[key]=previous[key]
    dump_rows('candidates',rows)
    write(OUT/'audit/identities.json',inputs);write(OUT/'audit/changed_identities.json',changed)
    policy=json.loads((OUT/'contracts/category_policy.json').read_text());policy['reasons']=MERGE_REASONS
    policy['merges'].pop('family_service',None);policy['merges'].pop('event_venue',None)
    write(OUT/'contracts/category_policy.json',policy)
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    for leaf,low,high in [('family_service','500','5000'),('event_venue','100','1200')]:
        ranges[leaf].update(min=low,max=high,rationale='v4.6 fictional consumer funeral/venue rental payment range, not an empirical tariff')
    write(OUT/'contracts/amount_ranges.json',ranges)
    write(OUT/'reports/supplementary_support.json',{'source_query':'indexed norm_key prefix, at most 100 records per prefix; read-only','parents':added,'no_eval_to_train_moves':True,'audit_required':True})
    print('SUPPORT',Counter(a['leaf'] for a in added),'changed identities',len(changed),flush=True)

if __name__=='__main__':main()
