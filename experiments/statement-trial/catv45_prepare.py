"""Source-only curation from v4.3; no v4.4 label contracts."""
from catv45_common import *
from catv45_rules import *
from catv45_regions import brands,allowed,OVERRIDES,NSI_URL
from collections import Counter,defaultdict
import shutil

V43=DATA/'synthetic/categorizer-v4.3'

def accept(p: dict,tax: dict,chains: dict,mapping: dict) -> tuple[str,object]:
    """Readback verifies audit evidence; the old positive path is preserved inside it."""
    if p.get('audit_identity') and p.get('acceptance_path')=='local_llm_audited_v43':
        return p['acceptance_path'],p['acceptance_evidence']
    return '', 'missing_local_audit'

def main() -> None:
    if (OUT/'candidates.jsonl').exists():raise FileExistsError('candidate freeze exists')
    OUT.mkdir(exist_ok=True);NATIVE.mkdir(exist_ok=True);(OUT/'reports').mkdir(exist_ok=True)
    shutil.copytree(V43/'contracts',OUT/'contracts',dirs_exist_ok=True)
    (OUT/'contracts/train_descriptor_exclusions.json').unlink(missing_ok=True)
    shutil.copyfile(Path('/mnt/f/projects/fml-catv45-publication/docs/taxonomy/taxonomy_v2.yaml'),OUT/'contracts/taxonomy_audit_v2.yaml')
    tax=taxonomy();leaves=valid_leaves(tax);cm=json.loads((OUT/'contracts/chain_map.json').read_text());bg,ba=brands(cm)
    regions={};drop=Counter();changes=Counter();parents=[]
    for p in map(json.loads,(V43/'merchant_parents.jsonl').open()):
        if p['l3'] not in leaves:drop['nonleaf']+=1;continue
        original=p['name'];p['source_name_v43']=original
        p['name']=display_clean(original,p['city'])
        changes['listing_cleanup']+=p['name']!=original
        candidates=bg.get(p.get('chain_id'),[]) or ba.get(norm_key(p['name']),[])
        if candidates:
            supported=[(b,rec,OVERRIDES.get(norm_key(b['name']),rec.get('locationSet',{}))) for b in candidates for rec in b.get('records',[]) if allowed(OVERRIDES.get(norm_key(b['name']),rec.get('locationSet',{})),p)]
            if not supported:drop['brand_region']+=1;continue
            b,rec,spec=min(supported,key=lambda x:(not any(norm_key(original).startswith(norm_key(a)) for a in x[0]['aliases']),len(x[0]['name']),x[0]['name']))
            # Use localized record names rather than the merged brand family.
            name=rec.get('tags',{}).get('name') or rec.get('name') or b['name']
            if rec.get('tags',{}).get('brand:wikidata')=='Q1820137':
                name='Pharmaprix' if p['region']=='QC' else 'Shoppers Drug Mart'
                spec={'include':['ca-qc'] if p['region']=='QC' else ['ca'],'exclude':[] if p['region']=='QC' else ['ca-qc']}
            p['name']=display_clean(name);rid=hashlib.sha256(encode({'group':p['chain_id'],'spec':spec})).hexdigest()
            p['brand_region_id']=rid;regions[rid]={'group':p['chain_id'],'name':p['name'],**spec,'url':spec.get('url',NSI_URL),'retrieved':'2026-10-28'}
        elif p.get('chain_id'):
            # Missing operating region evidence is not an acceptance exemption.
            drop['brand_region']+=1;continue
        p['norm_key']=norm_key(p['name'])
        if not p['norm_key']:drop['empty_name']+=1;continue
        reason=source_veto(p,tax,cm['alias_groups'])
        if reason:drop[reason]+=1;continue
        # Suspect street-like city values are omitted from rendering, not repaired.
        if re.search(r'\b(?:street|st|road|rd|avenue|ave|boulevard|blvd)\b',p['city'],re.I):p['render_city']=''
        parents.append(p)
    # Keep whole connected components, dropping conflicts rather than splitting.
    link={}
    def find(k):
        link.setdefault(k,k)
        while link[k]!=k:link[k]=link[link[k]];k=link[k]
        return k
    for p in parents:
        ks=[k for k in (p.get('chain_id'),p['business_group'],p['norm_key']) if k]
        for k in ks[1:]:link[find(k)]=find(ks[0])
    comps=defaultdict(list)
    for p in parents:comps[find(p.get('chain_id') or p['business_group'] or p['norm_key'])].append(p)
    parents=[]
    for pool in comps.values():
        if len({p['split'] for p in pool})>1 or len({p['l3'] for p in pool})>1:drop['identity_conflict']+=len(pool);continue
        parents.extend(pool)
    # Preliminary metadata-selected chain components. Freeze subsequently drops
    # shared-train-city branches and adds only city-safe evaluation components.
    chains=defaultdict(list);kept_ids={p['id'] for p in parents}
    for pool in comps.values():
        if any(p['id'] not in kept_ids for p in pool):continue
        gs={p['chain_id'] for p in pool if p['chain_id']}
        if len(gs)==1:chains[next(iter(gs))].extend(pool)
    held={g for g,pool in chains.items() if pool[0]['split']=='test_unseen_chain'}
    train=Counter(p['l3'] for p in parents if p['split']=='train')
    for g,pool in sorted(chains.items(),key=lambda x:number('hold45|'+x[0])):
        if len(held)>=65:break
        if g in held or any(p['split']!='train' for p in pool):continue
        take=Counter(p['l3'] for p in pool)
        if any(train[k]-n<3 for k,n in take.items()):continue
        for p in pool:p['split']='test_unseen_chain'
        held.add(g);train.subtract(take)
    # Equal total held-chain budgets; final repetition caps follow audit.
    for g in held:
        pool=chains[g];q,r=divmod(200,len(pool))
        for i,p in enumerate(pool):p['event_count']=q+(i<r)
    with (OUT/'candidates.jsonl').open('wb') as f:
        for p in parents:f.write(encode(p))
    write(OUT/'contracts/brand_regions.json',{'entries':regions})
    selection=json.loads((V43/'reports/selection.json').read_text());selection.update(v45_dropped=dict(drop),v45_changes=dict(changes))
    selection['dropped'].update(drop)
    for k in NEW_RULES:selection['veto_rules'].setdefault(k,{'dropped_parents':drop[k],'relabelled_parents':0,'cleaned_parents':0})
    write(OUT/'reports/selection.json',selection)
    write(OUT/'reports/selection_source.json',selection)
    sources=json.loads((V43/'sources.json').read_text());sources.update(parent_v42_manifest_sha256=sha(V43/'frozen_splits.json'),parent_v42_shards_sha256=sha(V43/'reports/shard_sha256.json'),v45_basis='v4.3 frozen parents; local per-identity audit')
    write(OUT/'sources.json',sources)
    write(OUT/'reports/input_receipt.json',{'v43_frozen':sha(V43/'frozen_splits.json'),'v43_merchant':sha(V43/'merchant_parents.jsonl'),'v43_nonmerchant':sha(V43/'nonmerchant_parents.jsonl'),'v44_preserved':sha(DATA/'synthetic/categorizer-v4.4/frozen_splits.json'),'candidates':len(parents),'drops':dict(drop)})
    print('CANDIDATES',len(parents),'drops',dict(drop),flush=True)

if __name__=='__main__':main()
