"""Source-only market correction, resolved category cohorts and operator cap."""
from catv46_common import *
from catv46_prepare import dump_rows
from catv46_llm import identity,SYSTEM,compact_grammar,valid
from collections import Counter
import subprocess,time,urllib.request,signal,shutil,copy
def main() -> None:
    if (OUT/'reports/baselines.json').exists():raise ValueError('source repairs before fitting only')
    ps=[json.loads(x) for x in (OUT/'merchant_parents.jsonl').open()];ns=[json.loads(x) for x in (OUT/'nonmerchant_parents.jsonl').open()]
    audit_tax=yaml.safe_load((OUT/'contracts/taxonomy_audit_v2.yaml').read_text());inputs=json.loads((OUT/'audit/identities.json').read_text());model=json.loads((OUT/'audit/model.json').read_text())
    changes=[];removed=set();modified=set();needed=[]
    for p in ps:
        if p['category_cohort']=='source:event_venue':p['category_cohort']='purpose:'+p['l3'];modified.add(p['id'])
        if p['l3']!='market':continue
        if not re.search(r'\b(?:food|liquor|halal|grocery)\b',norm_key(p['name'])):removed.add(p['id']);continue
        old=p['audit_identity'];p['l3']='food_and_beverage_store';p['proposed_l3']=p['l3'];p['category_cohort']='purpose:food_and_beverage_store'
        key,data=identity(p,audit_tax);inputs[key]=data;p['audit_identity']=key;p['acceptance_evidence']['audit_identity']=key
        needed.append((p,key,data));modified.add(p['id']);changes.append({'id':p['id'],'old_leaf':'market','new_leaf':p['l3'],'previous_audit':old,'new_audit':key})
    server=subprocess.Popen([__import__('sys').executable,str(HERE/'catv46_server.py')])
    try:
        deadline=time.monotonic()+180
        while True:
            try:
                with urllib.request.urlopen('http://127.0.0.1:8145/health',timeout=2) as h:
                    if h.status==200:break
            except OSError:
                if time.monotonic()>deadline:raise TimeoutError('local server startup')
                time.sleep(1)
        for p,key,data in needed:
            path=OUT/'audit/cache'/(key+'.json')
            if path.exists():verdict=json.loads(path.read_text())['verdict']
            else:
                body={'messages':[{'role':'system','content':SYSTEM+'\nAllowed siblings for this L2: '+json.dumps(data['allowed_siblings'],ensure_ascii=False)},{'role':'user','content':json.dumps({k:v for k,v in data.items() if k!='allowed_siblings'},ensure_ascii=False)}],
                    'temperature':0,'seed':SEED,'max_tokens':180,'grammar':compact_grammar(data),'chat_template_kwargs':{'enable_thinking':False}}
                req=urllib.request.Request('http://127.0.0.1:8145/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(req,timeout=180) as h:response=json.load(h)
                verdict=json.loads(response['choices'][0]['message']['content'])
                if not valid(verdict,data):raise ValueError('invalid changed market verdict')
                write(path,{'identity':key,'input':data,'verdict':verdict,'model_sha256':model['sha256'],'prompt_version':model['prompt_version'],'usage':response.get('usage',{}),'attempts':1,'layout_version':'compact-grammar-3','decoder':'ordinary','request_sha256':hashlib.sha256(encode(body)).hexdigest()})
            if not verdict['consumer_payable'] or verdict['l3']!=p['l3']:removed.add(p['id'])
    finally:
        pid=json.loads((OUT/'audit/server_pid.json').read_text())['pid'];os_module=__import__('os')
        try:os_module.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass
        server.wait(timeout=30)
    ps=[p for p in ps if p['id'] not in removed]
    # The final displayed operator, not an inherited alias-family ID, owns caps.
    pool=[p for p in ns if p['split']=='test_unseen_city' and p.get('fare_operator')=='PRESTO']
    keep={p['source']['id'] for p in sorted(pool,key=lambda p:number('operator46|'+p['source']['id']))[:1250]}
    pool_ids={p['source']['id'] for p in pool}
    ns=[p for p in ns if p['source']['id'] not in pool_ids or p['source']['id'] in keep]
    dump_rows('merchant_parents',ps);dump_rows('nonmerchant_parents',ns);write(OUT/'audit/identities.json',inputs)
    # Regenerate only changed parents' visible rows from the corrected recipe.
    tax=taxonomy();ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());replacements={r['id']:r for p in ps if p['id'] in modified for r in merchant_rows(p,tax,ranges)}
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        stage=path.with_suffix('.tmp');changed=False
        with path.open(buffering=1048576) as src,stage.open('wb',buffering=1048576) as dst:
            for line in src:
                r=json.loads(line)
                if r['id'] in replacements:
                    fresh=replacements[r['id']];fresh['lookup_resolvable']=r['lookup_resolvable'];r=fresh;changed=True
                    dst.write(encode(r))
                else:dst.write(line.encode('utf-8'))
        stage.replace(path)
    write(OUT/'reports/shard_sha256.json',{p.relative_to(OUT/'data').as_posix():sha(p) for p in sorted((OUT/'data').glob('*/*.jsonl'))})
    archive=OUT/'attempts/final-contracts-1';(archive/'reports').mkdir(parents=True,exist_ok=False)
    for name in ('data','reproducibility','train_visible.sqlite'):
        path=OUT/name
        if path.exists():shutil.move(str(path),str(archive/name))
    for path in list((OUT/'reports').iterdir()):shutil.copyfile(path,archive/'reports'/path.name)
    native=NATIVE/'train_visible.sqlite'
    if native.exists():shutil.move(str(native),str(archive/'native_train_visible.sqlite'))
    native.with_suffix('.lookup.json').unlink(missing_ok=True);(OUT/'reports/build.json').unlink()
    # Reused shards must exclude pruned authored source IDs as well as places.
    write(OUT/'contracts/nonmerchant_source_exclusions.json',[p['source']['id'] for p in pool if p['source']['id'] not in keep])
    frozen=json.loads((OUT/'frozen_splits.json').read_text());accepted=Counter(p['l3'] for p in ps)
    for p in ns:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]+=1
    frozen.update(parents={n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},source_l3_place_counts=dict(accepted),reuse_rendered_shards={'root':str(archive),'manifest_sha256':sha(archive/'reports/shard_sha256.json')},code_sha256={p.name:sha(p) for p in HERE.glob('catv46*.py')})
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/final_contract_repairs.json',{'market_changes':changes,'market_rejected_ids':sorted(removed),'presto_before':len(pool),'presto_after':len(keep),'cohort_policy':'source:event_venue resolves into independently audited hotel versus standalone event-venue purpose; raw categories retained','before_any_baseline':True})
    print('FINAL CONTRACT FIX',len(changes),len(removed),len(pool),len(keep),flush=True)
if __name__=='__main__':main()
