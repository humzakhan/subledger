"""Bounded weighted source reservoirs, frozen before v4.1 augmentation."""
from catv41_common import *
from catv4_prepare import brands_contract
import sqlite3
import time
from collections import Counter,defaultdict

def government_parents() -> list[dict]:
    # Descriptor designs are authored public-agency references, not copied bank data.
    specs=[
      ('CA-federal','CA','', 'income_tax','CRA INCOME TAX INSTALMENT','ARC ACOMPTE IMPÔT REVENU'),
      ('CA-federal','CA','', 'income_tax','CRA TAX BALANCE OWING','ARC SOLDE IMPÔT À PAYER'),
      ('CA-federal','CA','', 'sales_tax_remittance','CRA GST HST REMITTANCE','ARC VERSEMENT TPS TVH'),
      ('CA-QC','CA','QC','income_tax','REVENU QUEBEC INCOME TAX','REVENU QUÉBEC IMPÔT REVENU'),
      ('CA-QC','CA','QC','sales_tax_remittance','REVENU QUEBEC GST QST','REVENU QUÉBEC TPS TVQ'),
      ('CA-QC','CA','QC','government_fee','SAAQ VEHICLE REGISTRATION','SAAQ IMMATRICULATION'),
      ('CA-ON','CA','ON','government_fee','SERVICEONTARIO VEHICLE PERMIT','SERVICEONTARIO PERMIS VÉHICULE'),
      ('CA-BC','CA','BC','government_fee','ICBC VEHICLE LICENCE','ICBC PERMIS VÉHICULE'),
      ('CA-AB','CA','AB','government_fee','ALBERTA REGISTRY VEHICLE REGISTRATION','ALBERTA IMMATRICULATION'),
      ('CA-ON','CA','ON','property_tax','CITY OF TORONTO PROPERTY TAX','VILLE DE TORONTO TAXE FONCIÈRE'),
      ('CA-QC','CA','QC','property_tax','VILLE DE MONTREAL PROPERTY TAX','VILLE DE MONTRÉAL TAXES MUNICIPALES'),
      ('CA-QC','CA','QC','water_utility_provider','VILLE DE LAVAL WATER BILL','VILLE DE LAVAL TAXE EAU'),
      ('CA-BC','CA','BC','water_utility_provider','CITY OF VANCOUVER UTILITIES WATER','VILLE DE VANCOUVER FACTURE EAU'),
      ('US-federal','US','','income_tax','IRS USATAXPYMT ESTIMATED TAX',''),
      ('US-federal','US','','income_tax','IRS USATAXPYMT BALANCE DUE',''),
      ('US-CA','US','CA','income_tax','CA FTB WEBPAY ESTIMATED TAX',''),
      ('US-NY','US','NY','income_tax','NYS DTF PIT TAX PAYMENT',''),
      ('US-MA','US','MA','income_tax','MA DOR TAX PAYMENT',''),
      ('US-CA','US','CA','sales_tax_remittance','CDTFA SALES USE TAX',''),
      ('CA-federal','CA','','payroll_tax_remittance','CRA PAYROLL SOURCE DEDUCTIONS','ARC RETENUES À LA SOURCE'),
    ]
    write(OUT/'contracts/government_payments.json',{'version':'catv41-gov-1','specifications':specs,
      'names':'Public payee identifiers; authored fictional events, references and amounts; no real account numbers.',
      'styles':['BILL PAYMENT / PAIEMENT FACTURE','PREAUTHORIZED DEBIT / PRÉLÈVEMENT AUTORISÉ','ACH DEBIT']})
    result=[]
    for j,(jur,country,reg,leaf,en,fr) in enumerate(specs):
        for i in range(400):
            hh=f'gov41-{j:02d}-{i:04d}';sp=partition('household|'+hh)
            if sp in SPLITS[3:]:sp='test_unseen_city'
            french=bool(fr) and (i%10<7 if reg=='QC' else i%10==0)
            bill=i%2==0;ref=str(10000000+number('govref|'+hh)%90000000)
            prefix=('PAIEMENT FACTURE ' if french else 'BILL PAYMENT ') if bill else ('PRÉLÈVEMENT AUTORISÉ ' if french else 'ACH DEBIT ' if country=='US' else 'PREAUTHORIZED DEBIT ')
            source={'id':hh+'-t0','descriptor':prefix+(fr if french else en)+' REF '+ref,
              'amount_sign':'negative','amount_bucket':'ge1000' if leaf in ('income_tax','property_tax','sales_tax_remittance') else '50_200',
              'account_type':'chequing','label':'government_taxes','flags':{}}
            result.append({'source':source,'l3':leaf,'household':hh,'split':sp,'source_file':'authored_government_payments_v1',
              'country':country,'region':reg,'language':'fr' if french else 'en','jurisdiction':jur,'style':'bill' if bill else 'PAD',
              'client_type':'self_employed' if leaf in ('sales_tax_remittance','payroll_tax_remittance') else 'rental' if leaf=='property_tax' else 'personal'})
    return result

def digital_parents(physical_count: int,weights: dict,target_event_total: int|None=None) -> list[dict]:
    """Explicit remote subscriptions, no invented physical POI or source location."""
    specs={'streaming_subscription':['NETFLIX.COM','SPOTIFY'],
      'software_subscription':['MICROSOFT*365','ADOBE CREATIVE CLOUD'],
      'cloud_hosting':['AWS AMAZON WEB SERVICES','DIGITALOCEAN'],
      'digital_content':['AUDIBLE MEMBERSHIP','KINDLE UNLIMITED']}
    total=sum(weights.get(k,0) for k in specs)
    result=[]
    for leaf,brands in specs.items():
        target=round(target_event_total*weights.get(leaf,0)) if target_event_total is not None else round(physical_count*10*weights.get(leaf,0)/max(.01,1-total))
        for i in range(target):
            hh=f'digital41-{leaf}-{i:06d}';sp=partition('household|'+hh)
            if sp in SPLITS[3:]:sp='test_unseen_city'
            brand=brands[i%len(brands)];country='CA' if i%2 else 'US';fr=country=='CA' and i%10==1
            # Specific public product/payee names; no taxonomy words appended.
            text=('PAIEMENT RÉCURRENT ' if fr else 'RECURRING PAYMENT ')+brand
            source={'id':hh+'-t0','descriptor':text,'amount_sign':'negative','amount_bucket':'10_50',
              'account_type':'credit_card','label':'digital_services','flags':{}}
            result.append({'source':source,'l3':leaf,'household':hh,'split':sp,
              'source_file':'authored_explicit_digital_subscription','digital_service':True,
              'country':country,'language':'fr' if fr else 'en'})
    write(OUT/'contracts/digital_payments.json',{'specifications':specs,
      'policy':'Fictional remote billed events with specific public product/payee names, no label words appended and no physical place/location claim. Household-disjoint generic templates may repeat, as other nonmerchant descriptors.',
      'target_rows':len(result),'amounts':'Authored service-dependent amount ranges, not current prices.'})
    return result

def main() -> None:
    start=time.time()
    if (OUT/'frozen_splits.json').exists():raise FileExistsError('already frozen')
    tax=taxonomy();pay=json.loads((OUT/'contracts/transactable_categories.json').read_text())
    contradictions=json.loads((OUT/'contracts/contradictions.json').read_text())
    patterns=[(r,re.compile(r['pattern'],re.I)) for r in contradictions]
    weights={r['l3']:float(r['frequency_weight']) for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open()) if r['eligible_merchant']=='True'}
    aliases,qids,chainmap=brands_contract()
    targets={'train':100000,'val':15000,'test_unseen_city':15000,'test_unseen_chain':5000,'not_in_db_control':10000,'test_fr_qc':5000}
    quotas={};pools=defaultdict(list);seen=Counter();drops=Counter();eligible=Counter();literal=Counter()
    rng=random.Random(SEED)
    for split,target in targets.items():
        for geo,share in (('QC',.2),('CA',.3),('US',.5)):
            n=target if split=='test_fr_qc' and geo=='QC' else 0 if split=='test_fr_qc' else int(target*share)
            for leaf,w in weights.items():
                quotas[split,geo,leaf]=max(20 if split=='train' else 2,int(round(n*w))) if n else 0
    db=sqlite3.connect(SOURCE.as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    rows=db.execute("""SELECT id,source_id,name,norm_key,city,region,country,l3,business_group,
      license,source_version,operating_status,alt_norm_keys,confidence,closed,category_disagreement,
      source_category_ids,source_category_labels FROM places WHERE l3<>'unmapped' ORDER BY id""")
    for i,row in enumerate(rows):
        if (i+1)%1000000==0:print('scan',i+1,'reservoir',sum(map(len,pools.values())),'seconds',round(time.time()-start),flush=True)
        p=dict(row);leaf=p['l3'];literal[leaf]+=1
        if leaf not in weights:drops['denylisted_category']+=1;continue
        if p['confidence'] is None or p['confidence']<pay['confidence_threshold']:drops['low_or_missing_confidence']+=1;continue
        if p['closed'] or p['operating_status']=='closed':drops['closed']+=1;continue
        if p['category_disagreement']:drops['category_disagreement']+=1;continue
        matched=[]
        for rule,pat in patterns:
            hit=bool(pat.search(norm_key(p['name'])))
            if (rule['l3']=='*' or leaf in rule['l3']) and (not hit if rule.get('require') else hit):matched.append(rule['id'])
        if matched:
            for rid in matched:drops['contradiction:'+rid]+=1
            drops['contradiction_any']+=1;continue
        if not p['city'] or not p['region'] or p['license']=='[]':drops['missing_locality_or_license']+=1;continue
        if MOJIBAKE.search(repair(p['name'])+' '+p['city']) or FORBIDDEN.search(p['name']+' '+p['city']):drops['encoding_or_export_guard']+=1;continue
        eligible[leaf]+=1
        reg=region(p['region'],p['country']);city=city_group(p['city'],reg,p['country'])
        cid=aliases.get(p['norm_key']);bg=p['business_group'] or p['norm_key']
        for token in re.findall(r'Q\d+',bg):cid=qids.get(token,cid or 'qid:'+token)
        business=cid or bg;split=partition('city|'+city)
        if partition('identity|'+business)!=split or partition('identity|'+p['norm_key'])!=split:drops['incompatible_split_groups']+=1;continue
        if split=='test_fr_qc' and not(p['country']=='CA' and reg=='QC'):drops['fr_slice_non_qc']+=1;continue
        if split=='test_unseen_chain' and not cid:drops['chain_slice_independent']+=1;continue
        geo='QC' if p['country']=='CA' and reg=='QC' else 'CA' if p['country']=='CA' else 'US'
        if geo=='CA' and reg not in ('ON','BC','AB'):drops['outside_priority_provinces']+=1;continue
        p.update(region=reg,city_group=city,chain_id=cid,business_group=business,split=split,
          label_source='place_category_map',map_confidence='source_category_mapping_not_human_gold',variants=10)
        if cid in chainmap and chainmap[cid]==leaf:p.update(label_source='chain_map',map_confidence='explicit_NSI_tag_agrees_source_category')
        key=(split,geo,leaf);seen[key]+=1;cap=quotas[key]
        # Small overflow pool permits avoiding duplicates/chain cap without re-scan.
        cap=max(cap+20,int(cap*1.3)) if cap else 0
        pool=pools[key]
        if len(pool)<cap:pool.append(p)
        elif cap and (j:=rng.randrange(seen[key]))<cap:pool[j]=p
    db.close()
    selected=[];chains=Counter();ids=set();floor=Counter();short={}
    for key in sorted(pools):
        pool=pools[key];rng.shuffle(pool);n=0;target=quotas[key]
        for p in pool:
            if n>=target:break
            if p['id'] in ids:continue
            cid=p['chain_id']
            if cid and chains[cid]>=200:drops['chain_cap']+=1;continue
            selected.append(p);ids.add(p['id']);n+=1
            if cid:chains[cid]+=1
        if n<target:short['|'.join(key)]={'target_parents':target,'actual':n,'compatible_sources':seen[key]}
        if key[0]=='train':floor[key[2]]+=n*10
    non=[json.loads(line) for line in (V4/'nonmerchant_parents.jsonl').open()]
    non+=government_parents()
    non+=digital_parents(len(selected),weights)
    selected.sort(key=lambda p:(SPLITS.index(p['split']),p['id']))
    non.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
    for name,parents in [('merchant_parents',selected),('nonmerchant_parents',non)]:
        with (OUT/(name+'.jsonl')).open('wb') as f:
            for p in parents:f.write(encode(p))
    # Requested floor effect, before source caps: signed impact per leaf and L2.
    impacts=[]
    for leaf,w in weights.items():
        unfloored=sum(round(100000*g*w) for g in (.2,.3,.5))*10
        requested=sum(quotas['train',g,leaf] for g in ('QC','CA','US'))*10
        impacts.append({'l3':leaf,'l2':tax['l3'][leaf]['l2'],'unfloored_train_target':unfloored,
          'floored_train_target':requested,'floor_added_target_rows':requested-unfloored,'actual_train_rows':floor[leaf]})
    write_csv(OUT/'reports/floor_effect.csv',impacts)
    write(OUT/'reports/selection.json',{'dropped':dict(drops),'source_l3_counts':dict(eligible),
      'literal_v4_source_l3_counts':dict(literal),'source_shortfalls':short,
      'floor_added_requested_rows':sum(r['floor_added_target_rows'] for r in impacts),
      'floor_unfloored_train_rows':sum(r['unfloored_train_target'] for r in impacts),
      'wall_seconds':time.time()-start})
    manifest={'version':'catv41-splits-1','seed':SEED,'assignment_seed':202610274,
      'parent_v4_split_sha256':sha(V4/'frozen_splits.json'),'frozen_before_rendering':True,
      'rule':'v4 compatible city/business/name partition lineage; v4 nonmerchant households preserved; new government households partitioned with same assignment seed',
      'parents':{name:sha(OUT/(name+'.jsonl')) for name in ('merchant_parents','nonmerchant_parents')},
      'merchant_parent_counts':dict(Counter(p['split'] for p in selected)),
      'nonmerchant_parent_counts':dict(Counter(p['split'] for p in non)),
      'source_l3_place_counts':dict(eligible),'excluded':dict(drops),
      'contracts_sha256':{p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()}}
    write(OUT/'frozen_splits.json',manifest)
    print('FROZEN',manifest['merchant_parent_counts'],manifest['nonmerchant_parent_counts'],'seconds',time.time()-start,flush=True)

if __name__=='__main__':main()
