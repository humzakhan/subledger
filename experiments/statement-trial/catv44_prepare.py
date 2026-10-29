"""Source-only v4.4 curation and whole-component chain holdout freeze."""
from catv44_common import *
from catv44_rules import *
from collections import Counter,defaultdict
import shutil

V43=DATA/'synthetic/categorizer-v4.3'
NSI=REF/'raw/chains/v3.1-catpatch3/lookup_brands.json'
NSI_URL='https://github.com/osmlab/name-suggestion-index'
OVERRIDES={
 'maxi':{'include':['ca-qc'],'exclude':[],'url':'https://www.maxi.ca/en/store-locator'},
 'provigo':{'include':['ca-qc'],'exclude':[],'url':'https://www.provigo.ca/en/store-locator'},
 'real canadian superstore':{'include':['ca'],'exclude':[],'url':'https://www.realcanadiansuperstore.ca/en/store-locator'},
}

def region_match(code: str,p: dict) -> bool:
    if not isinstance(code,str):return False
    code=code.lower()
    # These ISO country/subdivision GeoJSON names denote the complete region,
    # not arbitrary geometry. Retain exclusions (QC-localized banners matter).
    if re.fullmatch(r'[a-z]{2}(?:-[a-z0-9]+)?\.geojson',code):code=code[:-8]
    if code=='mainland china':code='cn'
    return code in ('001',p['country'].lower(),(p['country']+'-'+p['region']).lower())

def allowed(spec: dict,p: dict) -> bool:
    if any(not isinstance(x,str) or not (re.fullmatch(r'(?:001|[a-z]{2}(?:-[a-z0-9]+)?)(?:\.geojson)?',x.lower()) or x.lower()=='mainland china') for x in spec.get('exclude',[])):return False
    return any(region_match(x,p) for x in spec.get('include',[])) and not any(region_match(x,p) for x in spec.get('exclude',[]))

def brands(mapping: dict) -> tuple[dict,dict]:
    groups=defaultdict(list);aliases={}
    for b in json.loads(NSI.read_text()):
        gs={mapping['alias_groups'][norm_key(a)] for a in b['aliases'] if norm_key(a) in mapping['alias_groups']}
        gs.update(mapping['qid_groups'][q] for q in b.get('qids',[]) if q in mapping['qid_groups'])
        for g in gs:groups[g].append(b)
        for a in b['aliases']:
            k=norm_key(a)
            if len(k)>=4:aliases.setdefault(k,[]).append(b)
    return dict(groups),aliases

def main() -> None:
    if (OUT/'frozen_splits.json').exists() or (OUT/'merchant_parents.jsonl').exists():raise FileExistsError('v4.4 frozen output exists')
    OUT.mkdir(exist_ok=True);NATIVE.mkdir(exist_ok=True);(OUT/'reports').mkdir(exist_ok=True);shutil.copytree(V43/'contracts',OUT/'contracts',dirs_exist_ok=True)
    (OUT/'contracts/train_descriptor_exclusions.json').unlink(missing_ok=True)
    tax=taxonomy();mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    chainmap=json.loads((OUT/'contracts/chain_map.json').read_text());bg,ba=brands(chainmap)
    raw=[json.loads(l) for l in (V43/'merchant_parents.jsonl').open()]
    non=[json.loads(l) for l in (V43/'nonmerchant_parents.jsonl').open()]
    dropped=Counter();changes=Counter();parents=[];region_contract={};before=Counter()
    # Existing direct identities cannot be selected into the new chain holdout.
    direct={k for p in non for k in (p.get('direct_group'),p.get('direct_normalized_provider')) if k}
    for p in raw:
        original=p['name'];before['listing_parents']+=artifact(original);before['listing_events']+=p['event_count']*artifact(original)
        if nonconsumer(original):dropped['universal_nonconsumer']+=1;continue
        p['source_name_v43']=original;p['name']=display_clean(original)
        if p['name']!=original:changes['listing_label_cleanup']+=1
        key=norm_key(p['name']);candidates=bg.get(p.get('chain_id'),[])
        # Recover recognizable NSI aliases which had no chain on the broad map path.
        matches=ba.get(key,[])
        if not matches:
            for prefix in ('real canadian superstore','provigo','chipotle mexican grill'):
                if key.startswith(prefix):matches=ba.get(prefix,[]);break
        if matches and not candidates:candidates=matches
        if candidates:
            supported=[]
            for b in candidates:
                for rec in b.get('records',[]):
                    spec=OVERRIDES.get(norm_key(b['name']),rec.get('locationSet',{}))
                    if allowed(spec,p):supported.append((b,rec,spec))
            if not supported:dropped['brand_region']+=1;continue
            # Prefer names supported by the original lexeme; use clean NSI name,
            # never a branch listing fragment. Region excludes remain per record.
            b,rec,spec=min(supported,key=lambda x:(not any(key==norm_key(a) or key.startswith(norm_key(a)+' ') for a in x[0]['aliases']),len(x[0]['name']),x[0]['name']))
            group=next((chainmap['alias_groups'][norm_key(a)] for a in b['aliases'] if norm_key(a) in chainmap['alias_groups']),p.get('chain_id'))
            if not group:dropped['unresolved_brand_identity']+=1;continue
            p['chain_id']=group;p['name']=display_clean(b['name']);p['brand_display']=True
            rid='region44:'+group+':'+str(len(region_contract))
            # A stable hash avoids path-dependent contract IDs.
            rid='region44:'+hashlib.sha256(encode({'group':group,'spec':spec})).hexdigest()[:20]
            region_contract[rid]={'group':group,'name':p['name'],**spec,'url':spec.get('url',NSI_URL),'retrieved':'2026-10-28','nsi_id':rec.get('nsi_id')}
            p['brand_region_id']=rid
            if p['name']!=original:changes['brand_display_cleanup']+=1
        elif p.get('chain_id'):
            # No geographic evidence: do not use an unbounded brand path.
            p['chain_id']=None;p.pop('authored_brand',None)
            changes['unverified_brand_path_removed']+=1
        if artifact(p['name']):dropped['listing_artifact']+=1;continue
        if p['name'].casefold()!=original.casefold():p['norm_key']=norm_key(p['name'])
        # Retain original business identity in addition to canonical name and chain.
        leaf,rule=disambiguate(p,tax)
        if rule:
            if leaf!=p['l3']:changes['l3:'+rule]+=1
            p.update(l3=leaf,l3_contract=rule,l3_evidence=original)
            if rule=='bakery':p['name_subtype']='bakery_no_dedicated_taxonomy_leaf'
        if p['l3']=='office_supply_store' and not phrase(fold(p['name']),LEXICON['office_supply_store']):
            dropped['l3_contradiction']+=1;continue
        # Generic source L2 is explicitly recorded instead of conferring an
        # unsupported specific name-only label. Specific source categories remain
        # distinguishable from generic L2 evidence.
        cats=json.loads(p['source_category_labels']) if p.get('source_category_labels') else {};primary=cats.get('primary')
        generic=mapping.get(primary)
        if p['acceptance_path']=='high_confidence_same_l2' and generic in ('food_and_drink','shopping','sport_or_fitness_facility','medical_service','lodging','arts_and_entertainment','food_and_beverage_store') and not phrase(fold(p['name']),LEXICON.get(p['l3'],'')) and not p.get('brand_region_id'):
            p.update(l3=generic,l3_contract='generic',l3_evidence={'primary':primary,'mapped_generic':generic,'confidence':p['confidence']})
        # Physical transit facilities lack a ticket product; retain only the
        # explicitly sourced LRTA fare product. Other service recipes below have
        # fare provenance; bus depots/stops/offices are not retail fare evidence.
        if p['l3']=='public_transit_facility_or_service':
            dropped['unsupported_transit_fare']+=1;continue
        reason=source_veto(p,tax,chainmap['alias_groups'])
        if reason:dropped[reason]+=1;continue
        parents.append(p)
    # Connected identity components, including direct providers. Components with
    # incompatible preexisting source splits are dropped, never partially moved.
    link={}
    def find(x: str) -> str:
        link.setdefault(x,x)
        while link[x]!=x:link[x]=link[link[x]];x=link[x]
        return x
    def keys(p: dict) -> list[str]:
        return [k for k in (p.get('chain_id'),p.get('business_group'),p['norm_key']) if k]
    for p in parents:
        ks=keys(p)
        for k in ks[1:]:link[find(k)]=find(ks[0])
    components=defaultdict(list)
    for p in parents:components[find(keys(p)[0])].append(p)
    kept=[]
    for pool in components.values():
        if len({p['split'] for p in pool})>1:
            dropped['cross_split_brand_identity']+=len(pool);continue
        specific={p['l3'] for p in pool if p.get('l3_contract') and p['l3_contract']!='generic'}
        if len(specific)>1:
            dropped['l3_contradiction']+=len(pool);continue
        votes=Counter(p['l3'] for p in pool);leaf=next(iter(specific)) if specific else min(votes,key=lambda x:(-votes[x],x))
        for p in pool:
            # Never override a locally evidenced sibling with an identity vote.
            if disambiguate({**p,'l3':leaf},tax)[0]!=leaf:
                dropped['l3_contradiction']+=1;continue
            p['l3']=leaf
            if p.get('chain_id'):chainmap['chain_l3'][p['chain_id']]=leaf
            kept.append(p)
    parents=kept
    # Choose >=60 whole existing chain components by stable metadata hash. Train
    # coverage is protected, and held-out city membership remains untouched.
    pools=defaultdict(list)
    for p in parents:
        if p.get('chain_id'):pools[p['chain_id']].append(p)
    hold={g for g,pool in pools.items() if pool[0]['split']=='test_unseen_chain'}
    train_sources=Counter(p['l3'] for p in parents if p['split']=='train')
    for g,pool in sorted(pools.items(),key=lambda x:number('holdout44|'+x[0])):
        if len(hold)>=65:break
        if g in hold or any(p['split']!='train' or any(k in direct for k in keys(p)) for p in pool):continue
        take=Counter(p['l3'] for p in pool)
        if any(train_sources[l]-n<3 for l,n in take.items()):continue
        hold.add(g);train_sources.subtract(take)
        for p in pool:p['split']='test_unseen_chain'
    # Exact equal event budgets remove eight-brand concentration. At most 20
    # deterministic source parents per chain, each ten visible designs; 200 total.
    remove=set();hold_rows={}
    for g in hold:
        pool=sorted(pools[g],key=lambda p:number('chain_source44|'+str(p['id'])))
        for p in pool[20:]:remove.add(p['id'])
        chosen=pool[:20];q,r=divmod(200,len(chosen))
        for i,p in enumerate(chosen):p['event_count']=q+(i<r)
        hold_rows[g]=200
    parents=[p for p in parents if p['id'] not in remove]
    dropped['chain_source_cap']+=len(remove)
    # Brand recovery may join formerly separate source groups; enforce one shared
    # 2000-event cap before any rendering, preserving ten designs/place.
    by_chain=defaultdict(list)
    for p in parents:
        if p.get('chain_id'):by_chain[p['chain_id']].append(p)
    removed=set()
    for g,pool in by_chain.items():
        pool.sort(key=lambda p:number('cap44|'+str(p['id'])))
        for p in pool[200:]:removed.add(p['id'])
        pool=pool[:200];total=sum(p['event_count'] for p in pool)
        if total>2000:
            extra=2000-len(pool)*10;old=sum(p['event_count']-10 for p in pool)
            for p in pool:
                n=p['event_count']-10;add=min(extra,int(n*extra/old)) if old else 0
                p['event_count']=10+add;extra-=add;old-=n
    parents=[p for p in parents if p['id'] not in removed]
    dropped['chain_source_cap']+=len(removed)
    for p in parents:
        path,evidence=accept(p,tax,chainmap['chain_l3'],mapping)
        if not path:
            p['drop_no_acceptance']=True;dropped[str(evidence)]+=1;continue
        p.update(acceptance_path=path,acceptance_evidence=evidence)
    parents=[p for p in parents if not p.get('drop_no_acceptance')]
    for p in non:
        # Existing priced provider products are retained. Explicitly distinguish
        # pass products wherever inherited tickets cost more than a local ride.
        if p.get('transit_service') and not p.get('transport_provider') and Decimal(p['fare_amount'])>Decimal('8.00'):
            label=' PASS PURCHASE' if p['language']=='en' else ' ACHAT PASSE'
            p['source']['descriptor']+=label;p['fare_product']='pass_purchase'
    accepted=Counter(p['l3'] for p in parents)
    accepted.update(p['l3'] for p in non if p.get('biller') or p.get('digital_service') or p.get('transit_service'))
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    ranges['public_transit_facility_or_service']['min']='1.00'
    write(OUT/'contracts/amount_ranges.json',ranges)
    write(OUT/'contracts/chain_map.json',chainmap)
    write(OUT/'contracts/brand_regions.json',{'version':'catv44-region-1','source':NSI_URL,'input_sha256':sha(NSI),'license':'NSI BSD-3-Clause/CC0 as inherited source receipt','entries':region_contract,'unsupported_geometry':'unresolved geographic sets reject brand path; countries/subdivisions and global 001 only'})
    write(OUT/'contracts/l3_disambiguation.json',{'version':'catv44-l3-1','rules':CONTRACT,'taxonomy_unchanged':338,'code_sha256':sha(HERE/'catv44_rules.py')})
    write(OUT/'contracts/ticket_subtypes_v44.json',{'version':'catv44-ticket-1','retrieved':'2026-10-28','taxi_local':{'min':'8.00','max':'55.00','rationale':'authored conservative ordinary local ride; no invented small-town airport/long-distance fare'},'taxi_chauffeur':{'min':'60.00','max':'150.00','rationale':'explicit chauffeur/limousine name required'},'corner_grocery':{'min':'4.00','max':'65.00','rationale':'authored small basket, not supermarket weekly shop'},'bakery':{'min':'3.00','max':'35.00','rationale':'authored ordinary baked-goods basket'},'grocery':{'min':'8.00','max':'150.00','rationale':'authored supermarket basket, source name or brand evidence required'},'transit_policy':'physical facilities omitted without sourced fare product; LRTA is fare-free and omitted, inherited explicit operator tickets retained, high ticket marked PASS PURCHASE','fare_sources':[{'name':'LRTA','url':'https://lrta.com/category/news/','amount':'0.00','product':'fare-free through July 1 2027; no paid transaction emitted'},{'name':'GATRA','url':'https://www.gatra.org/quick-answers-for-bus-riders/','amount':'1.50','product':'public reference only; no GATRA physical source retained'}]})
    for name in ('before_tokens.json','event_allocation.json','development_review_receipt.json'):
        shutil.copyfile(V43/'reports'/name,OUT/'reports'/name)
    rules={k:{'dropped_parents':dropped[k],'relabelled_parents':changes['l3:'+k],'cleaned_parents':changes[k]} for k in set(NEW_RULES)|set(dropped)|set(changes)}
    write(OUT/'reports/selection.json',{'candidate_scope':'v4.3 frozen public parents; no private inputs or places DB mutations','dropped':dict(dropped),'changes':dict(changes),'veto_rules':rules,'accepted_source_l3':dict(accepted),'before_artifacts':dict(before),'physical_parent_acceptance_paths':dict(Counter(p['acceptance_path'] for p in parents))})
    write(OUT/'reports/chain_holdout.json',{'chains':len(hold),'per_chain_cap':200,'source_parent_cap':20,'rows_by_chain':hold_rows,'policy':'whole chain/business/name components; stable hash metadata selection, no scores; minimum three remaining train source parents/leaf'})
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        rows.sort(key=lambda p:(SPLITS.index(p['split']),str(p.get('id',p.get('source',{}).get('id')))))
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    sources=json.loads((V43/'sources.json').read_text());sources.update(seed=SEED,parent_v43_manifest_sha256=sha(V43/'frozen_splits.json'),parent_v43_shards_sha256=sha(V43/'reports/shard_sha256.json'),parent_v42_manifest_sha256=sha(V43/'frozen_splits.json'),parent_v42_shards_sha256=sha(V43/'reports/shard_sha256.json'),v44_nsi_sha256=sha(NSI),v44_public_urls=[NSI_URL,*[v['url'] for v in OVERRIDES.values()],'https://lrta.com/fares/'])
    write(OUT/'sources.json',sources)
    write(OUT/'frozen_splits.json',{'version':'catv44-1','seed':SEED,'assignment_seed':202610274,'frozen_before_rendering':True,'parents':{n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},'source_l3_place_counts':dict(accepted),'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},'code_sha256':{p.name:sha(p) for p in HERE.glob('catv44*.py')},'parent_v43_sha256':sha(V43/'frozen_splits.json')})
    print('FROZEN44',len(parents),len(non),'holdout chains',len(hold),'drops',dict(dropped),'changes',dict(changes),flush=True)

if __name__=='__main__':main()
