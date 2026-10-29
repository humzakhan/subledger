"""Apply validated audit decisions and freeze final bounded parents/contracts."""
from catv45_common import *
from catv45_rules import *
from catv45_llm import identity,authored,valid,subsequence
from catv45_fares import FARES
from catv45_ticket_ranges import RANGES
from catv45_capacity import restore
from catv45_repetition import group as repetition_group,french_quota
from collections import Counter,defaultdict
import shutil

V43=DATA/'synthetic/categorizer-v4.3'
FARE_REGIONS={'STM':('CA','QC'),'RTC':('CA','QC'),'TTC':('CA','ON'),'GO':('CA','ON'),'PRESTO':('CA','ON'),'TRANSLINK':('CA','BC'),'COMPASS':('CA','BC'),'MTA':('US','NY'),'CTA':('US','IL'),'VENTRA':('US','IL'),'BART':('US','CA'),'CLIPPER':('US','CA'),'WMATA':('US','DC')}

def main() -> None:
    if (OUT/'frozen_splits.json').exists():raise FileExistsError('final freeze exists')
    tax=taxonomy();audit_tax=yaml.safe_load((OUT/'contracts/taxonomy_audit_v2.yaml').read_text())
    leaves=valid_leaves(tax);cm=json.loads((OUT/'contracts/chain_map.json').read_text());drops=Counter();counts=Counter();changes=Counter();used=set();missing=set();model=json.loads((OUT/'audit/model.json').read_text())
    write(OUT/'contracts/active_l3_leaves.json',{'version':'catv45-active-leaves-1','leaves':sorted(leaves),
      'excluded_ancestor_entries':sorted(set(tax['l3'])-leaves),
      'policy':'Inherited 338 bookkeeping rules retained for provenance; L1/L2 ancestor names are inactive as output labels and absent from audit sibling enums.'})
    decisions={}
    def decision(p):
        key,d=identity(p,audit_tax);path=OUT/'audit/cache'/(key+'.json')
        if key in decisions:return decisions[key],key
        if not path.exists():missing.add(key);return None,key
        r=json.loads(path.read_text())
        if r['identity']!=key or r['input']!=d or r['model_sha256']!=model['sha256'] or r['prompt_version']!=model['prompt_version'] or not valid(r['verdict'],d):raise ValueError('invalid cache entry')
        if key not in used:
            v=r['verdict'];counts['l3:'+v['l3']]+=1;counts['consumer_payable:'+str(v['consumer_payable'])]+=1;counts['typical_ticket:'+v['typical_ticket']]+=1
        used.add(key);decisions[key]=r['verdict'];return r['verdict'],key
    parents=[]
    for p in map(json.loads,(OUT/'candidates.jsonl').open()):
        v,key=decision(p)
        if v is None:drops['llm_invalid']+=1;continue
        if not v['consumer_payable'] or v['l3']=='DROP':drops['llm_drop']+=1;continue
        original_leaf=p['l3'];p['proposed_l3']=original_leaf;p['l3']=v['l3'];p['audit_identity']=key;p['typical_ticket']=v['typical_ticket']
        if original_leaf!=p['l3']:changes['sibling_relabel']+=1
        name=v['clean_name']
        if name and '|' in name:changes['unsafe_delimiter_edit_rejected']+=1
        elif name and subsequence(name,p['source_name_v43']):p['name']=name;changes['llm_clean_name']+=1
        elif name:changes['invented_clean_name_rejected']+=1
        p['norm_key']=norm_key(p['name'])
        if artifact(p['city']+' '+p['region']) or re.search(r'\s+[NSEW]$',p['city']):p['render_city']=''
        reason=source_veto(p,tax,cm['alias_groups'])
        if reason:drops[reason]+=1;continue
        p['acceptance_evidence']={'v43_path':p['acceptance_path'],'v43_evidence':p['acceptance_evidence'],'audit_identity':key,'prompt_version':model['prompt_version'],'model_sha256':model['sha256'],'proposed_l3':original_leaf}
        p['acceptance_path']='local_llm_audited_v43'
        parents.append(p)
    non=[];fare_counts=Counter()
    for p in map(json.loads,(V43/'nonmerchant_parents.jsonl').open()):
        if p['l3'] not in leaves:drops['nonleaf_nonmerchant']+=1;continue
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
            v,key=decision(authored(p))
            if v is None:drops['llm_invalid_authored']+=1;continue
            if not v['consumer_payable'] or v['l3']=='DROP':drops['llm_drop_authored']+=1;continue
            # A new sibling is valid but incompatible with a frozen provider product;
            # omit it rather than invent a new price/fare contract.
            if v['l3']!=p['l3']:drops['authored_product_category_conflict']+=1;continue
            p['audit_identity']=key;p['typical_ticket']=v['typical_ticket'];p['audit_prompt_version']=model['prompt_version'];p['audit_model_sha256']=model['sha256']
        if p.get('transit_service') and p['l3']=='public_transit_facility_or_service':
            text=p.get('transport_name',p['source']['descriptor']).upper()
            token=next((k for k in FARES if re.search(r'\b'+k+r'\b',text)),None)
            if token is None:drops['unverified_fare_product']+=1;continue
            amount,product,url=FARES[token];country,region=FARE_REGIONS[token]
            # Region is operator provenance, not a random fictional residence.
            p.update(country=country,region=region,fare_amount=amount,fare_product=product,fare_operator=token,fare_source_url=url,transport_amounts=[amount],transport_source=url)
            base=re.sub(r'\s+REF\s+\d+$','',p['source']['descriptor'])
            base=re.sub(r'\s+(?:PASS PURCHASE|ACHAT PASSE)$','',base)
            if token=='MTA':base=base.replace('NYCT PAYGO','OMNY')
            p['source']['descriptor']=base+' '+product+' REF '+str(10000000+number(p['source']['id'])%90000000)
            fare_counts[token]+=1
        non.append(p)
    if missing:
        write(OUT/'audit/missing.json',sorted(missing));raise ValueError(f'{len(missing)} identities missing valid audit; not freezing')
    # Re-evaluate connected identity components after name edits; no label votes.
    link={}
    def find(k):
        link.setdefault(k,k)
        while link[k]!=k:link[k]=link[link[k]];k=link[k]
        return k
    def keys(p):return [k for k in (p.get('chain_id'),p['business_group'],p['norm_key']) if k]
    for p in parents:
        ks=keys(p)
        for k in ks[1:]:link[find(k)]=find(ks[0])
    comps=defaultdict(list)
    for p in parents:comps[find(keys(p)[0])].append(p)
    owners=defaultdict(set)
    for p in non:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):
            for k in (p.get('direct_group'),p.get('direct_normalized_provider')):
                if k:owners[k].add((p['split'],p['l3']))
    original_splits={p['id']:p['split'] for p in map(json.loads,(V43/'merchant_parents.jsonl').open())}
    parents=[]
    for pool in comps.values():
        if len({p['split'] for p in pool})>1 or len({p['l3'] for p in pool})>1:drops['identity_conflict_after_audit']+=len(pool);continue
        direct=set().union(*(owners[k] for p in pool for k in keys(p)))
        if direct:
            if len(direct)!=1:drops['authored_identity_conflict']+=len(pool);continue
            owner,leaf=next(iter(direct))
            if leaf!=pool[0]['l3'] or any(original_splits[p['id']]!=owner for p in pool):
                drops['authored_identity_conflict']+=len(pool);continue
            for p in pool:
                if p['split']!=owner:changes['direct_provider_partition_restored']+=1;p['split']=owner
        parents.extend(pool)
    # Added chain holdouts must also respect the inherited train-city boundary.
    # Drop shared-city branches; never move training cities or relabel them.
    train_cities={p['city_group'] for p in parents if p['split']=='train'}
    removed=[p for p in parents if p['split']=='test_unseen_chain' and p['city_group'] in train_cities]
    drops['held_chain_shared_train_city']+=len(removed)
    parents=[p for p in parents if not (p['split']=='test_unseen_chain' and p['city_group'] in train_cities)]
    held={p['chain_id'] for p in parents if p['split']=='test_unseen_chain' and p.get('chain_id')}
    pools=defaultdict(list)
    for p in parents:pools[find(keys(p)[0])].append(p)
    moved=[]
    for component,pool in sorted(pools.items(),key=lambda item:number('hold-city-safe45|'+item[0])):
        if len(held)>=65:break
        gs={p['chain_id'] for p in pool if p.get('chain_id')}
        if len(gs)!=1 or gs & held:continue
        if any(p['split'] not in ('val','test_unseen_city','not_in_db_control') or p['city_group'] in train_cities for p in pool):continue
        if any(owners[k] for p in pool for k in keys(p)):continue
        g=next(iter(gs));old_split=pool[0]['split']
        for p in pool:p['split']='test_unseen_chain'
        held.add(g);moved.append({'chain':g,'from_split':old_split,'source_parents':len(pool)})
    # Equal source budgets per held identity component, before exact final caps.
    for pool in pools.values():
        if pool[0]['split']!='test_unseen_chain':continue
        if not any(p.get('chain_id') for p in pool):continue
        q,r=divmod(200,len(pool))
        for i,p in enumerate(sorted(pool,key=lambda p:p['id'])):p['event_count']=q+(i<r)
    write(OUT/'reports/chain_city_isolation.json',{'dropped_shared_city_parents':len(removed),'added_eval_components':moved,
      'held_chains_before_final_caps':len(held),'basis':'Source metadata only; no labels, names, amounts or baseline scores used. Training identities/cities are unchanged; complete evaluation identity components move together.'})
    # Nonmerchant providers carry direct_group; keep their source partitions fixed.
    def ngroup(p):return p.get('direct_group') or p.get('biller_group') or p.get('chain_id')
    # Conservative cap convergence: use 0.9% and 2.8%, leaving exclusion margin.
    for iteration in range(30):
        changed=False
        for split in SPLITS[1:]:
            if split in ('test_fr_qc','test_unseen_chain'):continue
            pool=[p for p in parents if p['split']==split];nons=[p for p in non if p['split']==split]
            total=sum(p['event_count'] for p in pool)+len(nons);placecap=max(1,int(total*.009));chaincap=max(1,int(total*.028))
            for p in pool:
                if p['event_count']>placecap:p['event_count']=placecap;changed=True
            groups=defaultdict(list)
            for p in pool:
                groups[repetition_group(p)].append(p)
            for p in nons:
                if ngroup(p):groups['chain:'+ngroup(p)].append(p)
            remove=set()
            for g,items in groups.items():
                n=sum(p.get('event_count',1) if 'id' in p else 1 for p in items)
                if n<=chaincap:continue
                # Stable proportional physical allocation and hashed authored thinning.
                left=chaincap;cumulative=0
                for p in sorted(items,key=lambda p:number('cap45|'+str(p.get('id',p.get('source',{}).get('id'))))):
                    old=p.get('event_count',1) if 'id' in p else 1
                    take=min(left,(cumulative+old)*chaincap//n-cumulative*chaincap//n)
                    cumulative+=old;left-=take
                    if 'id' in p:p['event_count']=take
                    elif take==0:remove.add(p['source']['id'])
                changed=True
            if remove:non=[p for p in non if p['source']['id'] not in remove]
        parents=[p for p in parents if p['event_count']>0]
        if not changed:break
    else:raise ValueError('repetition allocation did not converge')
    fr=[p for p in parents if p['split']=='test_fr_qc']
    if any(p['split']=='test_fr_qc' for p in non):raise ValueError('French quota requires inherited physical-only slice')
    fr,fr_receipt=french_quota(fr)
    parents=[p for p in parents if p['split']!='test_fr_qc']+fr
    write(OUT/'reports/french_quota.json',fr_receipt)
    hc=[p for p in parents if p['split']=='test_unseen_chain']
    if any(p['split']=='test_unseen_chain' for p in non):raise ValueError('Chain quota requires inherited physical-only slice')
    hc,hc_receipt=french_quota(hc)
    parents=[p for p in parents if p['split']!='test_unseen_chain']+hc
    write(OUT/'reports/chain_quota.json',hc_receipt)
    write(OUT/'contracts/repetition_limits.json',{'version':'catv45-repetition-2','evaluation_place_share_max':'.01','evaluation_chain_or_payee_share_max':'.03',
      'group':'Known chain id, otherwise exact normalized payee identity; fallback is a conservative correlation proxy, not verified corporate affiliation.',
      'french_physical_quota':fr_receipt,'held_chain_physical_quota':hc_receipt})
    capacity=restore(parents,non,tax);write(OUT/'reports/capacity_restoration.json',capacity)
    # Explicit L3 ranges, starting from inherited per-leaf contracts, with tiers.
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text());ticket={k:{'min':v['min'],'max':v['max'],'basis':'inherited v4.3 per-leaf fictional range'} for k,v in ranges.items()}
    overrides=RANGES
    for k,(low,high) in overrides.items():
        if k in ticket:ticket[k]={'min':low,'max':high,'basis':'v4.5 individually authored leaf ticket, not measured spending'}
    tiers={'luxury':{'min':'180.00','max':'6500.00'},'furniture':{'min':'120.00','max':'4500.00'}}
    for p in parents:
        if re.search(r'\b(?:herm[eè]s|louis vuitton|chanel|gucci|prada|dior|cartier|tiffany)\b',p['name'],re.I):p['ticket_tier']='luxury'
        elif re.search(r'\b(?:furniture|meubles|ikea)\b',p['name'],re.I):p['ticket_tier']='furniture'
        spec=tiers[p['ticket_tier']] if p.get('ticket_tier') else ticket[p['l3']]
        r=ranges[p['l3']];r['min']=str(min(Decimal(r['min']),Decimal(spec['min'])));r['max']=str(max(Decimal(r['max']),Decimal(spec['max'])))
        if p.get('chain_id'):cm['chain_l3'][p['chain_id']]=p['l3']
    write(OUT/'contracts/tickets.json',{'version':'catv45-ticket-1','leaves':ticket,'tiers':tiers,'scales':{'low':['0','.25'],'med':['.15','.55'],'high':['.45','1']},'basis':'fictional authored intervals, not live prices; currencies preserved, no FX; delivery/chauffeur minima take precedence'})
    write(OUT/'contracts/amount_ranges.json',ranges);write(OUT/'contracts/chain_map.json',cm)
    write(OUT/'contracts/fare_products_v45.json',{'entries':FARES,'regions':FARE_REGIONS,'counts':dict(fare_counts),'retrieved':'2026-10-28',
      'source_receipt_sha256':sha(DATA/'synthetic/categorizer-v4.4/contracts/fare_products_v44.json'),
      'basis':'Reused v4.4 frozen public-source receipt, no new fetch. Explicit pass/reload distinct from ride fare.'})
    sources=json.loads((OUT/'sources.json').read_text());sources['v45_fare_public_urls']=sorted({v[2] for v in FARES.values()});write(OUT/'sources.json',sources)
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    selection=json.loads((OUT/'reports/selection_source.json').read_text());selection['v45_audit_drops']=dict(drops);selection['v45_audit_changes']=dict(changes)
    for rule in NEW_RULES:selection['veto_rules'].setdefault(rule,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})
    for k,n in drops.items():selection['dropped'][k]=selection['dropped'].get(k,0)+n;selection['veto_rules'].setdefault(k,{'dropped_parents':0,'relabelled_parents':0,'cleaned_parents':0})['dropped_parents']+=n
    write(OUT/'reports/selection.json',selection)
    shutil.copyfile(V43/'reports/before_tokens.json',OUT/'reports/before_tokens.json')
    allocation=json.loads((V43/'reports/event_allocation.json').read_text());actual=Counter();source_counts=Counter()
    for p in parents:
        key=p['split']+'|'+('QC' if p['country']=='CA' and p['region']=='QC' else p['country'])+'|'+p['l3']
        actual[key]+=p['event_count'];source_counts[key]+=1
    allocation.update(v45_final_allocated={k:{'actual':n,'source_places':source_counts[k]} for k,n in actual.items()},
      v45_physical_events=sum(actual.values()),v45_note='Inherited allocated/source_shortfalls fields describe the v4.3 input recipe; v45_final_allocated is the final source budget after audit/caps, before train collision exclusions. Frequency targets unchanged.')
    write(OUT/'reports/event_allocation.json',allocation)
    l2=Counter()
    for p in parents:l2[tax['l3'][p['l3']]['l2']]+=p['event_count']
    for p in non:
        if p.get('biller') or p.get('digital_service') or p.get('transit_service'):l2[tax['l3'][p['l3']]['l2']]+=1
    weights=defaultdict(float)
    for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open()):weights[r['l2']]+=float(r['frequency_weight'])
    forecast={k:{'target':weights[k],'actual':l2[k]/sum(l2.values()),'relative_deviation':l2[k]/sum(l2.values())/weights[k]-1} for k in sorted(weights,key=lambda k:-weights[k])[:10]}
    write(OUT/'reports/frequency_forecast.json',forecast)
    held={p['chain_id'] for p in parents if p['split']=='test_unseen_chain' and p.get('chain_id')}
    train_cities={p['city_group'] for p in parents if p['split']=='train'}
    city_overlap={s:len(train_cities & {p['city_group'] for p in parents if p['split']==s}) for s in SPLITS[1:]}
    write(OUT/'reports/source_preflight.json',{'held_chains':len(held),'frequency_outside_tolerance':[k for k,v in forecast.items() if abs(v['relative_deviation'])>.30],
      'train_eval_city_overlaps':city_overlap,'nonleaf_parents':sum(p['l3'] not in leaves for p in [*parents,*non]),'basis':'final source budgets only, before any rendered row or scoring'})
    if len(held)<40 or any(city_overlap.values()) or any(abs(v['relative_deviation'])>.30 for v in forecast.values()):
        raise ValueError('source capacity/diversity forecast failed; no frozen publication or rendering')
    accepted=Counter(p['l3'] for p in parents);accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    frozen={'seed':SEED,'assignment_seed':202610274,'frozen_before_rendering':True,'parents':{n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},'source_l3_place_counts':dict(accepted),'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},'code_sha256':{p.name:sha(p) for p in HERE.glob('catv45*.py')},'parent_v43_sha256':sha(V43/'frozen_splits.json'),'audit_model':model,'audit_identities_sha256':sha(OUT/'audit/identities.json'),'candidate_sha256':sha(OUT/'candidates.jsonl'),'cache_manifest_sha256':hashlib.sha256(encode({k:sha(OUT/'audit/cache'/(k+'.json')) for k in sorted(used)})).hexdigest()}
    write(OUT/'frozen_splits.json',frozen)
    write(OUT/'reports/llm_audit.json',{'identities_audited':len(used),'missing':len(missing),'verdict_counts':dict(counts),'changes':dict(changes),'drops':dict(drops),'model':model,'exemptions':[],'retained_merchant_parents':len(parents),'retained_nonmerchant_parents':len(non)})
    print('FROZEN45',len(parents),len(non),'drops',dict(drops),flush=True)

if __name__=='__main__':main()
