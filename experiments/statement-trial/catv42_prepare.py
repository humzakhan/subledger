"""Precision-filter inherited candidates; freeze contracts and bounded event counts."""
from catv42_common import *
from catv42_rules import *
from collections import Counter,defaultdict
import shutil
import time

def accept(p: dict, tax: dict, chains: dict, mapping: dict) -> tuple[str,object]:
    reason=veto(p['name'],p['l3'],tax)
    if reason:return '',reason
    if p['l3'] in BILL_LEAVES:return '','consumer_biller_list_only'
    if p.get('chain_id') and chains.get(p['chain_id'])==p['l3']:
        return 'brand_identity',{'group':p['chain_id'],'mapping':'inherited explicit NSI tags agree with L3'}
    if phrase(fold(p['name']),LEXICON.get(p['l3'],'')):
        return 'confirming_keyword',{'lexicon':p['l3'],'matching_phrases':[w for w in LEXICON[p['l3']].split('|') if phrase(fold(p['name']),w)]}
    cats=json.loads(p['source_category_labels']) if p.get('source_category_labels') else {}
    primary=cats.get('primary');alt=cats.get('alternates') or []
    if not isinstance(alt,list):return '','unknown_alternate_schema'
    ids=[primary,*alt]
    if p.get('confidence',0)>=HIGH_CONFIDENCE and primary and all(isinstance(c,str) and c in mapping and mapping[c] in tax['l3'] and tax['l3'][mapping[c]]['l2']==tax['l3'][p['l3']]['l2'] for c in ids):
        return 'high_confidence_same_l2',{'confidence':p['confidence'],'threshold':HIGH_CONFIDENCE,'categories':ids,'l2':tax['l3'][p['l3']]['l2']}
    return '','no_positive_evidence'

def main() -> None:
    start=time.time()
    if OUT.exists():raise FileExistsError(OUT)
    OUT.mkdir();NATIVE.mkdir(parents=True,exist_ok=False)
    shutil.copytree(V41/'contracts',OUT/'contracts')
    (OUT/'reports').mkdir()
    # Inherited receipts are historical evidence, not reports of this build.
    for stale in ('train_descriptor_exclusions.json','val_fix_applied.json','direct_provider_groups.json'):
        (OUT/'contracts'/stale).unlink(missing_ok=True)
    tax=taxonomy();mapping=json.loads((REF/'taxonomy_mapping.json').read_text())['overture']
    chains=json.loads((OUT/'contracts/chain_map.json').read_text())['chain_l3']
    write(OUT/'contracts/label_acceptance.json',{'version':'catv42-1','high_confidence':HIGH_CONFIDENCE,
      'category_mapping_sha256':sha(REF/'taxonomy_mapping.json'),'unknown_alternates':'reject',
      'lexicon':{k:{'en_fr_literal_phrases':LEXICON.get(k,''),'empty_policy':'no keyword acceptance'} for k in tax['l3']},
      'veto_source_sha256':sha(HERE/'catv42_rules.py'),'paths':['brand_identity','confirming_keyword','high_confidence_same_l2'],
      'scope':'frozen v4.1 source candidates; no fresh database collection; both EN and FR phrases authored where supported'})
    write(OUT/'contracts/consumer_billers.json',{'version':'catv42-1','retrieved':'2026-10-27','entries':BILLERS,
      'basis':'public consumer-service and payment pages read by implementation agent; public identity facts only, no copied site text or tariffs',
      'permissions':'inherited source licenses unchanged; biller names factual attribution, no site content redistribution',
      'omitted':'Duke Energy and belairdirect unavailable; Hydro-Quebec payment page confirmed via public search index; no access restriction bypass',
      'recurring_plausible_l3':sorted(RECURRING),'generic_public_utility':'no ambiguous combined biller events'})
    ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    overrides={'taxi_or_ride_share_service':('8.00','250.00'),'water_taxi_service':('8.00','80.00'),
      'food_and_beverage_store':('5.00','250.00'),'market':('5.00','180.00'),'warehouse_club_store':('25.00','400.00'),
      'electric_utility_provider':('35.00','350.00'),'natural_gas_utility_provider':('25.00','280.00'),
      'water_utility_provider':('25.00','350.00'),'insurance':('40.00','300.00'),
      'telecommunications_service':('25.00','180.00'),'streaming_subscription':('8.00','25.00'),
      'software_subscription':('7.00','85.00'),'cloud_hosting':('5.00','200.00'),'digital_content':('1.00','25.00')}
    for k,(lo,hi) in overrides.items():ranges[k].update(min=lo,max=hi,rationale='v4.2 authored consumer ticket sanity; fictional, not current price evidence')
    write(OUT/'contracts/amount_ranges.json',ranges)
    write(OUT/'contracts/amount_subtypes.json',{'chauffeured_vehicle':{'pattern':'town ?car|limo|chauffeur','l3':'taxi_or_ride_share_service','min':'60.00','max':'250.00'}})
    parents=[];dropped=Counter();paths=Counter();leaves=Counter();path_l3=Counter()
    for line in (V41/'merchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line);path,evidence=accept(p,tax,chains,mapping)
        if not path:dropped[str(evidence)]+=1;continue
        p.update(acceptance_path=path,acceptance_evidence=evidence,event_count=10)
        parents.append(p);paths[path]+=1;leaves[p['l3']]+=1;path_l3[path,p['l3']]+=1
    # Keep the inherited targets unchanged; scarcity remains measurable.
    weights={r['l3']:float(r['frequency_weight']) for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open())}
    by=defaultdict(list);chain_counts=Counter()
    for p in parents:
        geo='QC' if p['country']=='CA' and p['region']=='QC' else 'CA' if p['country']=='CA' else 'US'
        by[p['split'],geo,p['l3']].append(p)
        if p['chain_id']:chain_counts[p['chain_id']]+=10
    targets={'train':100000,'val':15000,'test_unseen_city':15000,'test_unseen_chain':5000,'not_in_db_control':10000,'test_fr_qc':5000}
    shortages={};allocated={}
    for key,pool in sorted(by.items()):
        split,geo,leaf=key;n=targets[split] if split=='test_fr_qc' else targets[split]*{'QC':.2,'CA':.3,'US':.5}[geo]
        desired=max(200 if split=='train' else 20,round(n*10*weights[leaf]));remaining=max(0,desired-len(pool)*10)
        while remaining:
            free=[p for p in pool if p['event_count']<1000 and (not p['chain_id'] or chain_counts[p['chain_id']]<2000)]
            if not free:break
            increment=max(1,remaining//len(free))
            for p in free:
                cid=p['chain_id'];add=min(increment,remaining,1000-p['event_count'],2000-chain_counts[cid] if cid else 1000)
                p['event_count']+=add;remaining-=add
                if cid:chain_counts[cid]+=add
        actual=sum(p['event_count'] for p in pool)
        allocated['|'.join(key)]={'target':desired,'actual':actual,'source_places':len(pool)}
        if remaining:shortages['|'.join(key)]=remaining
    non=[]
    for line in (V41/'nonmerchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line)
        if p['l3'] in BILL_LEAVES:continue
        non.append(p)
    # A whole biller family has exactly one partition, including combined gas/electric.
    # Group against inherited physical/direct names before assigning free families.
    owners=defaultdict(set)
    for p in parents:
        for k in (p['norm_key'],p['business_group'],p.get('chain_id')):
            if k:owners[k].add(p['split'])
    alias=json.loads((OUT/'contracts/chain_map.json').read_text())['alias_groups']
    family_counts=Counter(family(x[0]) for x in BILLERS)
    family_groups={};biller_n=Counter();group_owners={}
    for name,leaf,country,reg,url in BILLERS:
        aliases=provider_aliases(name);group=next((alias[norm_key(a)] for a in aliases if norm_key(a) in alias),family(name))
        seen=set(owners[group])
        for a in aliases:seen.update(owners[norm_key(a)])
        if len(seen)>1:raise ValueError('biller aliases already cross source splits')
        owner=next(iter(seen)) if seen else partition('identity|'+group)
        if not seen and owner in SPLITS[3:]:owner='test_unseen_city'
        if group in group_owners and group_owners[group]!=owner:raise ValueError('provider alias grouping conflict')
        group_owners[group]=owner
        family_groups[family(name)]=(group,owner)
    group_specs=Counter(family_groups[family(name)][0] for name,leaf,country,reg,url in BILLERS)
    group_budget={group:max(0,2000-chain_counts[group]) for group in group_specs}
    write(OUT/'contracts/biller_identity_groups.json',{'families':{k:{'group':g,'split':s} for k,(g,s) in family_groups.items()},
      'aliases':{name:provider_aliases(name) for name,leaf,country,reg,url in BILLERS},
      'remaining_event_budget_after_physical':group_budget,'group_cap':2000})
    for j,(name,leaf,country,reg,url) in enumerate(BILLERS):
        fam=family(name);key=norm_key(provider_aliases(name)[0]);group,sp=family_groups[fam]
        n=group_budget[group]//group_specs[group]
        for i in range(n):
            hh=f'biller42-{j:02d}-{i:05d}';fr=country=='CA' and (i%10<7 if reg=='QC' else i%10==0)
            style=('PAIEMENT FACTURE ' if fr else 'BILL PAYMENT ') if i%2==0 else ('PRÉLÈVEMENT AUTORISÉ ' if fr else 'PREAUTHORIZED DEBIT ')
            source={'id':hh+'-t0','descriptor':style+name+' REF '+str(10000000+number(hh)%90000000),
              'amount_sign':'negative','amount_bucket':'50_200','account_type':'chequing','label':'government_taxes','flags':{}}
            non.append({'source':source,'l3':leaf,'household':hh,'split':sp,'country':country,'region':reg,'language':'fr' if fr else 'en',
              'source_file':'authored_sourced_consumer_billers_v1','biller':True,'biller_name':name,'biller_source':url,
              'direct_group':group,'direct_normalized_provider':key})
        leaves[leaf]+=1;biller_n[leaf]+=n
    non.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
    parents.sort(key=lambda p:(SPLITS.index(p['split']),p['id']))
    for name,rows in [('merchant',parents),('nonmerchant',non)]:
        with (OUT/(name+'_parents.jsonl')).open('wb') as f:
            for p in rows:f.write(encode(p))
    accepted=dict(leaves)
    for p in non:
        if p.get('digital_service') or p.get('transit_service'):accepted[p['l3']]=accepted.get(p['l3'],0)+1
    write(OUT/'reports/selection.json',{'candidate_scope':'v4.1 frozen selected source parents only','dropped':dict(dropped),
      'accepted_source_l3':accepted,'physical_parent_acceptance_paths':dict(paths),
      'physical_parent_path_l3':[{'path':p,'l3':l,'n':n} for (p,l),n in sorted(path_l3.items())],
      'source_shortfalls':shortages,'biller_events':dict(biller_n),'wall_seconds':time.time()-start})
    write(OUT/'reports/event_allocation.json',{'allocated':allocated,'source_shortfalls':shortages,
      'physical_events':sum(p['event_count'] for p in parents),'unique_source_places':len(parents),
      'max_events_per_place':max(p['event_count'] for p in parents),'max_events_per_chain':max(chain_counts.values(),default=0)})
    # Inherited before-token measurement is read only and hashes v4, unchanged.
    shutil.copyfile(V41/'reports/before_tokens.json',OUT/'reports/before_tokens.json')
    sources=json.loads((V41/'sources.json').read_text(encoding='utf-8'))
    sources.update(seed=SEED,parent_v41_manifest_sha256=sha(V41/'frozen_splits.json'),
      parent_merchant_sha256=sha(V41/'merchant_parents.jsonl'),parent_nonmerchant_sha256=sha(V41/'nonmerchant_parents.jsonl'),
      consumer_billers_sha256=sha(OUT/'contracts/consumer_billers.json'))
    write(OUT/'sources.json',sources)
    write(OUT/'frozen_splits.json',{'version':'catv42-1','seed':SEED,'assignment_seed':202610274,'frozen_before_rendering':True,
      'parents':{n:sha(OUT/(n+'.jsonl')) for n in ('merchant_parents','nonmerchant_parents')},
      'source_l3_place_counts':accepted,'merchant_parent_counts':dict(Counter(p['split'] for p in parents)),
      'nonmerchant_parent_counts':dict(Counter(p['split'] for p in non)),
      'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()},
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv42*.py')},'parent_v41_sha256':sha(V41/'frozen_splits.json')})
    print('FROZEN',len(parents),dict(paths),len(non),'thin sources',len(accepted),flush=True)

if __name__=='__main__':main()
