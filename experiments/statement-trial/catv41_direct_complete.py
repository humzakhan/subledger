"""Complete direct-provider isolation; reuse unchanged scored physical population.

Only direct events change. Exact counter replacement rescoring covers all changed
rows; unchanged physical scores retain the full native-index pass. Public-transit
physical rows are rescored to recover the affected L3 macro components. A fresh
independent 1% rerender verifies the complete final export, not just changed rows.
"""
from catv41_common import *
from catv41_build import Shards,Predictor
from catv41_direct_identity import identities,direct_key
from catv4_build import predict_nonmerchant as financial_predict
from collections import Counter,defaultdict
import copy
import shutil
import time

def old_nonmerchant(r: dict) -> str|None:
    text=norm_key(r['descriptor'])
    if re.search(r'\b(stm opus|presto transit|compass transit|mta nyct|ventra transit|clipper transit)\b',text):return 'public_transit_facility_or_service'
    for pattern,leaf in [(r'netflix|spotify','streaming_subscription'),(r'microsoft.*365|adobe creative cloud','software_subscription'),(r'aws amazon web services|digitalocean','cloud_hosting'),(r'audible membership|kindle unlimited','digital_content')]:
        if re.search(pattern,text) and re.search(r'payment|paiement',text):return leaf
    return financial_predict(r)

def event_slices(r: dict) -> list[str]:
    return [r['split'],r['split']+'|nonmerchant',r['split']+'|'+r['language']]

def score(r: dict,p: str|None,tax: dict) -> Counter:
    c=Counter(n=1,covered=int(p is not None),correct_l3=int(p==r['l3']),method_nonmerchant_rule=1)
    for lev in ('l1','l2'):c['correct_'+lev]=int(p in tax['l3'] and tax['l3'][p][lev]==r[lev])
    return c

def main():
    start=time.time();archive=NATIVE/'before-direct-identity'
    if archive.exists() or (OUT/'reports/baselines.json').exists():raise RuntimeError('identity completion already attempted/final scoring started')
    oldbuild=json.loads((OUT/'reports/build.json').read_text());frozen=json.loads((OUT/'frozen_splits.json').read_text())
    if sha(NATIVE/'train_visible.sqlite')!=oldbuild['index_sha256']:raise ValueError('physical train index changed')
    if sha(HERE/'places_lookup.py')!=oldbuild['source_lookup_code_sha256']:raise ValueError('physical lookup implementation changed')
    for key,digest in frozen['parents'].items():
        if sha(OUT/(key+'.jsonl'))!=digest:raise ValueError('parent snapshot changed')
    for name in ('taxonomy_v2.json','amount_ranges.json','processor_plausibility.json'):
        if sha(OUT/'contracts'/name)!=frozen['contracts_sha256'][name]:raise ValueError('physical rendering/scoring contract changed')
    archive.mkdir();(archive/'reports').mkdir()
    for name in ('frozen_splits.json','nonmerchant_parents.jsonl'):shutil.copyfile(OUT/name,archive/name)
    for name in ('build.json','counts.json','coverage.json','integrity.json','lookup.json','reproducibility.json','review_rows.json','review_sample.md','review_sample.json','shard_sha256.json'):
        shutil.copyfile(OUT/'reports'/name,archive/'reports'/name)
    oldlookup=json.loads((OUT/'reports/lookup.json').read_text());idmap=identities()
    write(OUT/'contracts/direct_provider_groups.json',{'version':'catv41-direct-1','seed':SEED,'assignment_seed':202610274,
      'groups':idmap,'policy':'honor observed physical group splits; otherwise legacy identity hash with deterministic train-coverage stratification for new unbound providers; preserve compatible household assignments, replace incompatible fictional households before augmentation'})
    oldnon=[json.loads(line) for line in (OUT/'nonmerchant_parents.jsonl').open()]
    keep=[];newdirect=[];replaced=Counter();candidates=Counter();existing={p['household'] for p in oldnon}
    for p in oldnon:
        if not(p.get('digital_service') or p.get('transit_service')):keep.append(p);continue
        key=direct_key(p['source']['descriptor']);identity=idmap[key];owner=identity['split']
        if owner not in ('train','val','test_unseen_city'):raise ValueError('direct provider bound to incompatible special physical slice')
        q=copy.deepcopy(p)
        if p['split']!=owner:
            while True:
                candidates[key]+=1;hh='direct41r2-'+hashlib.sha256(key.encode()).hexdigest()[:12]+f'-{candidates[key]:07d}'
                part=partition('household|'+hh)
                if part in SPLITS[3:]:part='test_unseen_city'
                if part==owner and hh not in existing:break
            q['household']=hh;q['source']['id']=hh+'-t0';q['split']=owner;existing.add(hh);replaced[key]+=1
        q.update(direct_group=identity['group'],direct_normalized_provider=identity['normalized_provider'])
        newdirect.append(q)
    newdirect.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
    non=keep+newdirect
    with (OUT/'nonmerchant_parents.jsonl').open('wb') as f:
        for p in non:f.write(encode(p))
    frozen['parents']['nonmerchant_parents']=sha(OUT/'nonmerchant_parents.jsonl')
    frozen['nonmerchant_parent_counts']=dict(Counter(p['split'] for p in non))
    frozen['direct_provider_identity_version']='catv41-direct-1'
    frozen['contracts_sha256']={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()}
    write(OUT/'frozen_splits.json',frozen)
    for name in ('data','reproducibility'):
        src=OUT/name;dest=archive/name
        if not src.resolve().is_relative_to(OUT.resolve()) or not dest.resolve().is_relative_to(archive.resolve()):raise ValueError('task archive boundary')
        shutil.move(str(src),str(dest))
    print('PROVIDER GROUPS FROZEN',dict(replaced),flush=True)
    tax=taxonomy();pred=Predictor(NATIVE/'train_visible.sqlite')
    shard=Shards(OUT/'data');first=Shards(OUT/'reproducibility/first',250)
    subtract=defaultdict(Counter);add=defaultdict(Counter)
    oldaf=defaultdict(lambda:defaultdict(Counter));newaf=defaultdict(lambda:defaultdict(Counter))
    dims={k:Counter() for k in ('split','l1','l2','l3','region','language','client_type','account_type','label_source')};joint=Counter()
    sample={s:[] for s in SPLITS};seen=Counter();srng=random.Random(SEED+9)
    def take_sample(r: dict):
        s=r['split'];seen[s]+=1;n=seen[s]
        if len(sample[s])<40:sample[s].append(r)
        elif (j:=srng.randrange(n))<40:sample[s][j]=r
    def emit(r: dict):
        shard.put(r)
        if number('subset|'+r['id'])%100==0:first.put(r)
        for dim in dims:dims[dim][str(r[dim])]+=1
        joint[(r['split'],r['l1'],r['l3'],str(r['region']),r['language'],r['client_type'])]+=1
    olddirect_count=0;phys_pub=0;legacy_checked=0
    for s in SPLITS:
        for path in sorted((archive/'data'/s).glob('*.jsonl')):
            for line in path.open():
                r=json.loads(line)
                if r.get('digital_service') or r.get('transit_service'):
                    p=old_nonmerchant(r)
                    if p!=r['l3'] or not r['lookup_resolvable']:raise ValueError('old direct prediction assumption failed')
                    for key in event_slices(r):
                        subtract[key].update(score(r,p,tax));oldaf[key][r['l3']].update(n=1,correct=1)
                    olddirect_count+=1;continue
                if r['place_id'] is not None:
                    take_sample(r)
                    if r['l3']=='public_transit_facility_or_service':
                        p=pred.predict(r)[0]
                        if r['lookup_resolvable']!=(p is not None):raise ValueError('unchanged physical coverage differed')
                        for key in (s,s+'|'+r['language']):
                            for target in (oldaf,newaf):target[key][r['l3']].update(n=1,correct=int(p==r['l3']))
                        phys_pub+=1
                else:
                    if old_nonmerchant(r)!=pred.predict(r)[0]:raise ValueError('non-direct rule changed; cannot reuse full counters')
                    legacy_checked+=1
                emit(r)
        print('REPACK',s,shard.count[s],flush=True)
    if olddirect_count!=len(newdirect):raise ValueError('direct population size changed')
    for p in newdirect:
        r=nonmerchant_row(p,tax);guess=pred.predict(r)[0];r['lookup_resolvable']=guess is not None
        for key in event_slices(r):
            add[key].update(score(r,guess,tax));newaf[key][r['l3']].update(n=1,correct=int(guess==r['l3']))
        emit(r)
    # Same reservoir RNG/emission order as the v4-derived builder: all physical
    # parents first, then the frozen nonmerchant parent-file order.
    for p in non:
        s=p['split'];seen[s]+=1;n=seen[s]
        j=len(sample[s]) if len(sample[s])<40 else srng.randrange(n)
        if j<40:
            r=nonmerchant_row(p,tax);r['lookup_resolvable']=pred.predict(r)[0] is not None
            if len(sample[s])<40:sample[s].append(r)
            else:sample[s][j]=r
    hashes=shard.close();first_hashes=first.close()
    lookup=copy.deepcopy(oldlookup)
    for key in set(subtract)|set(add):
        previous=oldlookup.get(key,{})
        c=Counter({k:v for k,v in previous.items() if k in ('n','covered','correct_l1','correct_l2','correct_l3') or k.startswith('method_')})
        c.subtract(subtract[key]);c.update(add[key])
        if any(v<0 for v in c.values()):raise ValueError('negative updated lookup counter')
        oldsum=sum(v['correct']/v['n'] for v in oldaf[key].values());newsum=sum(v['correct']/v['n'] for v in newaf[key].values())
        oldk=previous.get('macro_l3_leaves',0);newk=oldk-len(oldaf[key])+len(newaf[key])
        n=c['n'];covered=c['covered']
        lookup[key]={**c,'accuracy_l1':c['correct_l1']/n,'accuracy_l2':c['correct_l2']/n,'accuracy_l3':c['correct_l3']/n,
          'coverage':covered/n,'precision_l3':c['correct_l3']/covered if covered else None,
          'macro_l3':(previous.get('macro_l3',0)*oldk-oldsum+newsum)/newk,'macro_l3_leaves':newk}
    for s in SPLITS:
        if lookup[s]['n']!=shard.count[s]:raise ValueError('updated lookup population count differs')
    write(OUT/'reports/lookup.json',lookup)
    write(OUT/'reports/counts.json',{'dimensions':{k:dict(v) for k,v in dims.items()},'split_rows':dict(shard.count),
      'joint':[{'split':k[0],'l1':k[1],'l3':k[2],'region':k[3],'language':k[4],'client_type':k[5],'n':v} for k,v in sorted(joint.items())]})
    write(OUT/'reports/shard_sha256.json',hashes)
    write(OUT/'reports/review_rows.json',sample)
    write(OUT/'reports/review_sample.json',{'seed':SEED+9,'rows_per_split':{s:len(v) for s,v in sample.items()}})
    lines=['# Final fixed-seed review sample','',f'Seed {SEED+9}; 40 uniform reservoir rows per split; v4 builder physical-then-frozen-nonmerchant order. Actual agent review pending.','']
    for s in SPLITS:
        lines+=['## '+s,'','| Row ID | Descriptor | L3 | Budget | Bookkeeping | Render ops |','|---|---|---|---|---|---|']
        for r in sample[s]:lines.append('| '+' | '.join(v.replace('|','/') for v in (r['id'],r['descriptor'],r['l3'],r['budget_view'],json.dumps(r['bookkeeping_view'],ensure_ascii=False),', '.join(r['render_ops'])))+' |')
    (OUT/'reports/review_sample.md').write_text('\n'.join(lines),encoding='utf-8')
    repeat=Shards(OUT/'reproducibility/repeat',250);ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    exclusions=set(json.loads((OUT/'contracts/train_descriptor_exclusions.json').read_text()))
    for line in (OUT/'merchant_parents.jsonl').open():
        p=json.loads(line)
        for r in merchant_rows(p,tax,ranges):
            if number('subset|'+r['id'])%100 or r['split']=='train' and r['descriptor_norm'] in exclusions:continue
            r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    for p in non:
        # row id is authored n- + source id, independent of row values.
        if number('subset|n-'+p['source']['id'])%100:continue
        r=nonmerchant_row(p,tax);r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    repeat_hashes=repeat.close();pred.lookup.close()
    write(OUT/'reports/reproducibility.json',{'fraction_rule':'SHA256(seed|subset|row_id) mod 100 = 0','subset_counts':dict(first.count),
      'first':first_hashes,'repeat':repeat_hashes,'identical':first_hashes==repeat_hashes})
    receipt={'within_additional_VAL_integrity_pass':True,'basis':'source identity/knowledge integrity only; no new category rules or test-specific keywords',
      'provider_groups':idmap,'replaced_incompatible_households':dict(replaced),'retained_household_split_changes':0,
      'physical_parent_sha256_unchanged':sha(OUT/'merchant_parents.jsonl')==frozen['parents']['merchant_parents'],
      'physical_index_sha256_unchanged':sha(NATIVE/'train_visible.sqlite')==oldbuild['index_sha256'],
      'old_full_lookup_archive':str(archive/'reports/lookup.json'),'full_population_method':'exact affected-row counter replacement on prior full native-index pass; unchanged physical pipeline/index/contracts verified; all legacy financial predictions checked unchanged; affected physical-transit L3 macro components rescored',
      'old_direct_rows_rescored':olddirect_count,'new_direct_rows_rescored':len(newdirect),'physical_transit_rows_rescored':phys_pub,
      'legacy_rows_checked':legacy_checked,'macro_update':'replace affected per-L3 recall sums and class counts; unaffected recall sums retained from full pass',
      'wall_seconds':time.time()-start,'final_frozen_sha256':sha(OUT/'frozen_splits.json')}
    write(OUT/'reports/direct_identity_completion.json',receipt)
    write(OUT/'reports/build.json',{**oldbuild,'rows':sum(shard.count.values()),'direct_identity_completion_seconds':time.time()-start,
      'frozen_splits_sha256':sha(OUT/'frozen_splits.json'),'data_shards_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv41*.py')}})
    print('DIRECT COMPLETE',dict(shard.count),'REPRO',first_hashes==repeat_hashes,'seconds',time.time()-start,flush=True)

if __name__=='__main__':main()
