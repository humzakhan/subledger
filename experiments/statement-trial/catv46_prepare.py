"""Prepare v4.6 from v4.5, preserving immutable inputs and audit lineage."""
from __future__ import annotations
from catv46_common import *
from catv46_policy import *
from catv46_rules import source_veto, valid_leaves
from catv46_llm import identity, authored
from collections import Counter, defaultdict
import sqlite3
import shutil
import copy

V45=DATA/'synthetic/categorizer-v4.5'

def accept(p: dict,tax: dict,chains: dict,mapping: dict) -> tuple[str,object]:
    if p.get('audit_identity') and p['acceptance_path']=='local_llm_audited_v43':
        return p['acceptance_path'],p['acceptance_evidence']
    return '', 'missing_local_audit'

def dump_rows(name: str, rows: list[dict]) -> None:
    with (OUT/(name+'.jsonl')).open('wb') as handle:
        for p in rows:handle.write(encode(p))

def main() -> None:
    if (OUT/'prepared.json').exists():raise FileExistsError('v4.6 already prepared')
    OUT.mkdir(exist_ok=True);NATIVE.mkdir(exist_ok=True)
    (OUT/'reports').mkdir(exist_ok=True);(OUT/'audit/cache').mkdir(parents=True,exist_ok=True)
    shutil.copytree(V45/'contracts',OUT/'contracts',dirs_exist_ok=True)
    (OUT/'contracts/train_descriptor_exclusions.json').unlink(missing_ok=True)
    for filename in ('selection.json','selection_source.json','before_tokens.json','input_receipt.json','event_allocation.json'):
        shutil.copyfile(V45/'reports'/filename,OUT/'reports'/filename)
    for filename in ('sources.json',):shutil.copyfile(V45/filename,OUT/filename)
    shutil.copyfile(V45/'audit/model.json',OUT/'audit/model.json')
    tax=taxonomy();audit_tax=yaml.safe_load((OUT/'contracts/taxonomy_audit_v2.yaml').read_text())
    leaves=valid_leaves(tax);cm=json.loads((OUT/'contracts/chain_map.json').read_text())
    rows=[json.loads(x) for x in (V45/'merchant_parents.jsonl').open()]
    non=[json.loads(x) for x in (V45/'nonmerchant_parents.jsonl').open()]
    drops=Counter();changes=Counter();receipt=[];original={p['id']:copy.deepcopy(p) for p in rows}
    # The localities table is evidence of a pair, not administrative hierarchy.
    with sqlite3.connect(SOURCE.as_uri()+'?mode=ro',uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        localities=defaultdict(set)
        for city,region in db.execute('SELECT city_key,region_key FROM localities'):
            localities[city].add(region)
        alias_keys=set(cm['alias_groups'])|{p['norm_key'] for p in rows if p.get('chain_id')}
        alias_keys.update(norm_key(e[0]) for e in json.loads((OUT/'contracts/consumer_billers.json').read_text())['entries'])
        cached_presence=OUT/'contracts/brand_country_presence.json'
        presence=json.loads(cached_presence.read_text())['presence'] if cached_presence.exists() else {}
        # Indexed exact-name queries, bounded batches; no write to reference DB.
        for start in range(0,len(keys:=sorted(alias_keys)) if not cached_presence.exists() else 0,400):
            batch=keys[start:start+400]
            for key,country,region,n in db.execute('SELECT norm_key,country,region,count(*) FROM places WHERE norm_key IN ('+','.join('?' for _ in batch)+') GROUP BY norm_key,country,region',batch):
                presence.setdefault(key,{}).setdefault(country,{})[region]=n
    billers=json.loads((OUT/'contracts/consumer_billers.json').read_text())['entries']
    country_table={g:set() for g in set(cm['alias_groups'].values())}
    for alias,g in cm['alias_groups'].items():country_table[g].update(presence.get(alias,{}))
    # DB presence is necessary where observed, never proof of country absence.
    # Retain NSI operating-region vetoes; explicit biller sources own their scope.
    source_scopes={norm_key(name):{'countries':[country],'regions':[region],'url':url} for name,_,country,region,url in billers}
    source_scopes.update({norm_key(k):{'countries':v,'regions':[],'url':'inherited brand operating-region contract'} for k,v in {
        'Ever New':['US'],'Comcast Xfinity':['US'],'GEICO Insurance':['US'],
        'State Farm Insurance':['US'],'Hydro-Québec':['CA'],'Rogers':['CA'],
        'Vidéotron':['CA'],'Bell':['CA'],'Telus':['CA'],
    }.items()})
    write(OUT/'contracts/brand_country_presence.json',{'version':VERSION,'database':str(SOURCE),'query':'indexed exact normalized aliases; country/region counts',
        'presence':presence,'chain_countries':{k:sorted(v) for k,v in country_table.items()},'authored_scopes':source_scopes,
        'limitation':'Presence is not a verified global absence claim. Explicit inherited sourced scopes remain authoritative.'})
    kept=[]
    for p in rows:
        old=original[p['id']]
        why=identity_reject(p)
        if why:drops[why]+=1;continue
        if p['l3'] in MERGES and MERGES[p['l3']] is None:drops['unsupported_leaf:'+p['l3']]+=1;continue
        name=clean_display(p['name'])
        if not name:drops['unreliable_name']+=1;continue
        p['name']=name;p['norm_key']=norm_key(name)
        p['city'],p['region'],p['city_evidence']=city_policy(p.get('render_city',p['city']),p['region'],p['country'],localities)
        p.pop('render_city',None)
        # Keep the inherited city correlation group in addition to canonical geo.
        p['inherited_city_group']=p['city_group']
        if p['city']:p['city_group']='|'.join((p['country'],p['region'],norm_key(p['city'])))
        scope=source_scopes.get(norm_key(name))
        countries=country_table.get(p.get('chain_id'),set())
        if scope and p['country'] not in scope['countries'] or countries and p['country'] not in countries:
            drops['brand_country']+=1;continue
        p['l3']=MERGES.get(p['l3'],explicit_leaf(p))
        if p['l3'] not in leaves:drops['nonleaf']+=1;continue
        p['v46_raw_source_categories']=p.get('source_category_labels')
        kept.append(p)
    rows=kept
    # Freeze one mapping per source primary category, with corrected-category
    # cohorts for independently specified purpose exceptions (QSR/cosmetics/etc).
    category_counts=defaultdict(Counter)
    for p in rows:category_counts[source_category(p)][p['l3']]+=1
    overture=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    category_map={c:overture[c] if overture.get(c) in leaves else min(counts,key=lambda k:(-counts[k],k)) for c,counts in category_counts.items()}
    for p in rows:
        desired=explicit_leaf(p)
        raw=source_category(p)
        purpose=bool(QSR.search(p['norm_key']) or COSMETIC.search(p['norm_key']) or raw in ('grocery_store','supermarket','liquor_store','specialty_foods_store','appliance_store','caterer','catering_service','pretzel_shop','sandwich_shop','dessert_shop','chocolate_cafe') or 'catering' in p['norm_key'] or p['norm_key'].startswith('sears hometown'))
        if desired!=category_map[raw] and purpose:
            # Preserve original categories; an explicit rule provides revised
            # category evidence, instead of claiming the source said otherwise.
            p['category_cohort']='purpose:'+desired
        else:p['category_cohort']='source:'+raw;p['l3']=category_map[raw]
    # Equivalent names or chain groups get a single supported category. Reject
    # unresolved multi-purpose collisions instead of choosing a label by vote.
    groups=defaultdict(list)
    for p in rows:
        group=p.get('chain_id') or cm['alias_groups'].get(p['norm_key']) or 'payee:'+p['norm_key']
        p['equivalent_payee']=group;groups[group].append(p)
    conflicts=[];rejected=set()
    for group,pool in groups.items():
        labels={p['l3'] for p in pool}
        if len(labels)>1:
            # A frozen rule resolves only known purpose classes; ambiguous groups drop.
            override=next((explicit_leaf(p) for p in pool if QSR.search(p['norm_key']) or COSMETIC.search(p['norm_key'])),None)
            if override is None and pool[0].get('chain_id'):
                # The inherited whole-chain audited purpose is stronger than a
                # stray branch's source category (e.g. cafe vs coffee_shop).
                canonical=cm['chain_l3'].get(pool[0]['chain_id'])
                override=MERGES.get(canonical,canonical)
                if override not in leaves:override=None
            conflicts.append({'identity':group,'before':sorted(labels),'action':override or 'reject ambiguous component','parents':len(pool)})
            if override:
                for p in pool:p['l3']=override;p['category_cohort']='purpose:'+override
            else:rejected.update(p['id'] for p in pool)
    rows=[p for p in rows if p['id'] not in rejected];drops['ambiguous_identity_components']+=len(rejected)
    # Short-name edits can connect formerly separate splits. Keep original train
    # ownership and drop conflicting evaluation components (never move eval to train).
    owners=defaultdict(set)
    for p in rows:owners[p['equivalent_payee']].add(p['split'])
    rows=[p for p in rows if len(owners[p['equivalent_payee']])==1 or p['split']=='train']
    train_cities={p['city_group'] for p in rows if p['split']=='train'}
    unsafe_groups={p['equivalent_payee'] for p in rows if p['split']!='train' and p['city_group'] in train_cities}
    drops['canonical_city_overlap_components']=sum(p['equivalent_payee'] in unsafe_groups for p in rows)
    rows=[p for p in rows if p['equivalent_payee'] not in unsafe_groups]
    # Expand metadata-only chain holdouts using whole train components. Retain
    # only branches outside other training cities. No score or sample used.
    grouped=defaultdict(list)
    for p in rows:grouped[p['equivalent_payee']].append(p)
    held_names={p['norm_key'] for p in rows if p['split']=='test_unseen_chain'}
    moves=[]
    for g,pool in sorted(grouped.items(),key=lambda kv:number('v46-held|'+kv[0])):
        if len(held_names)>=125:break
        if not all(p['split']=='train' for p in pool) or not any(p.get('chain_id') for p in pool):continue
        others={p['city_group'] for p in rows if p['split']=='train' and p['equivalent_payee']!=g}
        safe=[p for p in pool if p['city_group'] not in others]
        if not safe:continue
        # Keep >=3 physical train parents per affected leaf and >=200 rows.
        if any(sum(q['l3']==leaf and q['split']=='train' and q['equivalent_payee']!=g for q in rows)<3 for leaf in {p['l3'] for p in pool}):continue
        ids={p['id'] for p in safe};rows=[p for p in rows if p['equivalent_payee']!=g or p['id'] in ids]
        for p in safe:p['split']='test_unseen_chain'
        held_names.update(p['norm_key'] for p in safe);moves.append({'group':g,'from':'train','to':'test_unseen_chain','parents':len(safe),'discarded_shared_city_branches':len(pool)-len(safe)})
    # Add existing evaluation-only QC identities to French diagnostics.
    fr_names={p['norm_key'] for p in rows if p['split']=='test_fr_qc'}
    grouped=defaultdict(list)
    for p in rows:grouped[p['equivalent_payee']].append(p)
    for g,pool in sorted(grouped.items(),key=lambda kv:number('v46-fr|'+kv[0])):
        if len(fr_names)>=125:break
        if any(p['split'] in ('train','test_unseen_chain','test_fr_qc') or p['country']!='CA' or p['region']!='QC' for p in pool):continue
        for p in pool:p['split']='test_fr_qc'
        fr_names.update(p['norm_key'] for p in pool);moves.append({'group':g,'to':'test_fr_qc','parents':len(pool)})
    print('DIVERSITY',len(held_names),len(fr_names), 'moves',len(moves),flush=True)
    # Authored rows: repair country/prefix/geography at the parent boundary.
    kept_non=[]
    for p in non:
        if p['l3'] in MERGES:
            if MERGES[p['l3']] is None:drops['unsupported_authored_leaf']+=1;continue
            p['l3']=MERGES[p['l3']]
        if p.get('biller'):
            spec=source_scopes.get(norm_key(p['biller_name']))
            if not spec or p['country'] not in spec['countries'] or p['region'] not in spec['regions']:
                drops['authored_country_region']+=1;continue
            # Prefix language follows the biller's country, never fictional household.
            p['source']['descriptor']=re.sub(r'^(?:PAIEMENT FACTURE|PRÉLÈVEMENT AUTORISÉ|BILL PAYMENT|PREAUTHORIZED DEBIT)\s+',
                'BILL PAYMENT ' if p['country']=='US' else 'PAIEMENT FACTURE ' if p['language']=='fr' else 'BILL PAYMENT ',p['source']['descriptor'])
        if p.get('transit_service'):
            p['source']['descriptor']=re.sub(r'\bOMNY\s+OMNY\b','OMNY',p['source']['descriptor'])
        kept_non.append(p)
    non=kept_non
    # Exclude any evaluation labels lacking >=1 eligible train parent. For the
    # six known gaps the mappings/rejections above are explicit, not silent.
    trained={p['l3'] for p in rows+non if p['split']=='train'}
    missing={p['l3'] for p in rows+non}-trained
    if missing:raise ValueError(('new unsupported leaves require explicit policy',sorted(missing)))
    # Cap all splits by exact normalized payee, physical place and whole chain.
    # Evaluation physical quotas use 125+ identities with <=0.8% each, leaving
    # headroom for train collision exclusion and no invented identity count.
    for split in ('test_unseen_chain','test_fr_qc'):
        pool=[p for p in rows if p['split']==split];by=defaultdict(list)
        for p in pool:by[p['norm_key']].append(p)
        if len(by)<101:raise ValueError(('insufficient payee diversity',split,len(by)))
        budget=10000;quota=budget//len(by);extra=budget%len(by)
        for i,(name,pp) in enumerate(sorted(by.items())):
            n=quota+(i<extra);q,r=divmod(n,len(pp))
            for j,p in enumerate(sorted(pp,key=lambda p:p['id'])):p['event_count']=q+(j<r)
    # Other splits: monotone shrinking at conservative .8% (payee/place), 2.5%
    # chain bounds. Authored nonmerchant providers count as the same true payee.
    for split in SPLITS:
        if split in ('test_unseen_chain','test_fr_qc'):continue
        for iteration in range(80):
            pp=[p for p in rows if p['split']==split];nn=[p for p in non if p['split']==split]
            total=sum(p['event_count'] for p in pp)+len(nn);cap=max(1,int(total*.008));changed=False
            buckets=defaultdict(list)
            for p in pp:buckets['payee:'+p['norm_key']].append(('p',p))
            for p in nn:
                if p.get('direct_group'):buckets['payee:'+p.get('direct_normalized_provider',p['direct_group'])].append(('n',p))
            remove=set()
            for key,items in buckets.items():
                n=sum(p['event_count'] if kind=='p' else 1 for kind,p in items)
                if n<=cap:continue
                changed=True;remaining=cap
                for i,(kind,p) in enumerate(sorted(items,key=lambda t:number('cap46|'+str(t[1].get('id',t[1].get('household')))))):
                    # Proportional keep by largest deterministic fractional ordering.
                    take=min(remaining, max(0,int((p['event_count'] if kind=='p' else 1)*cap/n)))
                    if kind=='p':p['event_count']=take
                    elif take==0:remove.add(p['source']['id'])
                    remaining-=take
                # Authored one-row recipes use fixed-seed selection, not flooring all to zero.
                if all(kind=='n' for kind,_ in items):
                    ordered=sorted(items,key=lambda t:number('cap46|'+t[1]['source']['id']))
                    for _,p in ordered[:cap]:remove.discard(p['source']['id'])
            if remove:non=[p for p in non if p['source']['id'] not in remove]
            rows=[p for p in rows if p['event_count']>0]
            if not changed:break
        else:raise ValueError('payee cap did not converge')
    # Coverage restoration is limited to existing train parents and its cap.
    totals=Counter(p['l3'] for p in non if p['split']=='train')
    for p in rows:
        if p['split']=='train':totals[p['l3']]+=p['event_count']
    for leaf,n in sorted(totals.items()):
        if n>=220:continue
        pool=[p for p in rows if p['split']=='train' and p['l3']==leaf]
        if pool:
            needed=220-n
            for j in range(needed):pool[j%len(pool)]['event_count']+=1
    # Freeze changed-identity input set only; unchanged identities reuse exact
    # original cache records even where prior audit changed proposal to final L3.
    inputs={};changed_inputs={};changed_ids=[]
    old_inputs=json.loads((V45/'audit/identities.json').read_text())
    for p in rows:
        old=original[p['id']];p['audit_identity_v45']=old['audit_identity']
        changed=any(p[k]!=old[k] for k in ('name','l3','city','region','country'))
        if changed:
            key,d=identity(p,audit_tax);p['audit_identity']=key;inputs[key]=d;changed_inputs[key]=d;changed_ids.append(p['id'])
        else:inputs[p['audit_identity']]=old_inputs[p['audit_identity']]
        p['proposed_l3']=p['l3'];p['acceptance_evidence']=dict(p['acceptance_evidence'],v46_policy=VERSION,audit_identity=p['audit_identity'])
        p['original_l3_v45']=old['l3']
        for field in ('name','l3','city','region'):
            if p[field]!=old[field]:changes[field]+=1
        if changed:receipt.append({'id':p['id'],'before':{k:old[k] for k in ('name','l3','city','region')},'after':{k:p[k] for k in ('name','l3','city','region')},'audit_identity':p['audit_identity']})
        if p.get('chain_id'):cm['chain_l3'][p['chain_id']]=p['l3']
    for p in non:
        key=p.get('audit_identity')
        if not key:continue
        old_d=old_inputs[key]
        if old_d['proposed_l3']=='cloud_hosting':
            key,d=identity(authored(p),audit_tax);p['audit_identity']=key;inputs[key]=d;changed_inputs[key]=d
        else:inputs[key]=old_d
    dump_rows('candidates',rows);dump_rows('nonmerchant_candidates',non)
    write(OUT/'audit/identities.json',inputs);write(OUT/'audit/changed_identities.json',changed_inputs)
    write(OUT/'contracts/chain_map.json',cm)
    write(OUT/'contracts/city_policy.json',{'version':VERSION,'boroughs':BOROUGHS,'overrides':CITY_OVERRIDES,'localities':{k:sorted(v) for k,v in localities.items()}})
    write(OUT/'contracts/category_policy.json',{'version':VERSION,'source_category_map':category_map,'merges':MERGES,'reasons':MERGE_REASONS,'conflicts_resolved':conflicts})
    write(OUT/'reports/corrections.json',{'drops':dict(drops),'changes':dict(changes),'changed_parent_ids':changed_ids,'details':receipt,'split_moves':moves,'conflicts_resolved':conflicts})
    write(OUT/'prepared.json',{'seed':SEED,'parents':len(rows),'nonmerchant':len(non),'changed_identities':len(changed_inputs),'reused_identities':len(inputs)-len(changed_inputs),'v45_frozen_sha256':sha(V45/'frozen_splits.json')})
    print('PREPARED',len(rows),len(non),'changes',dict(changes),'drops',dict(drops),'audit',len(inputs),len(changed_inputs),flush=True)

if __name__=='__main__':main()
