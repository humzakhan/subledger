"""Freeze public parent selection and household groups before augmentation."""
from __future__ import annotations
import importlib.metadata as md
import json
import random
import sqlite3
import time
from collections import Counter,defaultdict
from functools import lru_cache
from catv4_common import *

def brands_contract() -> tuple[dict,dict,dict]:
    brands=json.loads((DATA/'synthetic/v3.1-catpatch3/lookup_brands.json').read_text())
    # Connected aliases/QIDs are one brand identity, including catalog duplicates.
    parent={}
    def find(s):
        parent.setdefault(s,s)
        if parent[s]!=s:parent[s]=find(parent[s])
        return parent[s]
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for b in brands:
        keys=['alias:'+norm_key(a) for a in [b['name'],*b['aliases']] if norm_key(a)]
        keys+=['qid:'+q for q in b.get('qids',[])]
        for k in keys:union('brand:'+b['brand_id'],k)
    aliases={};qids={};records=defaultdict(list)
    for k in parent:
        group=find(k)
        if k.startswith('alias:'):aliases[k[6:]]=group
        if k.startswith('qid:'):qids[k[4:]]=group
    tagmap={('amenity','cafe'):'cafe',('amenity','fast_food'):'fast_food_restaurant',
      ('amenity','restaurant'):'restaurant',('amenity','pharmacy'):'pharmacy_and_drug_store',
      ('amenity','fuel'):'gas_station',('amenity','bank'):'bank_or_credit_union',
      ('shop','supermarket'):'food_and_beverage_store',('shop','convenience'):'convenience_store',
      ('shop','car_repair'):'automotive_service',('shop','clothes'):'fashion_and_apparel_store',
      ('shop','hardware'):'hardware_home_and_garden_store',('shop','books'):'books_music_and_video_store',
      ('tourism','hotel'):'hotel',('shop','electronics'):'electronics_store',
      ('leisure','fitness_centre'):'gym',('shop','storage_rental'):'storage_facility'}
    for b in brands:
        g=find('brand:'+b['brand_id'])
        for rec in b.get('records',[]):
            tags=rec.get('tags',{})
            leaves={v for (k,t),v in tagmap.items() if tags.get(k)==t}
            records[g].extend(leaves)
    mapped={g:next(iter(set(v))) for g,v in records.items() if len(set(v))==1}
    write(OUT/'contracts/chain_map.json',{'tag_map':{k+'='+v:l for (k,v),l in tagmap.items()},
      'chain_l3':mapped,'alias_groups':aliases,'qid_groups':qids,'rule':'unambiguous_explicit_NSI_tags_only'})
    return aliases,qids,mapped

def main() -> None:
    start=time.time()
    if (OUT/'frozen_splits.json').exists():raise FileExistsError('already frozen')
    OUT.mkdir(parents=True,exist_ok=True);NATIVE.mkdir(parents=True,exist_ok=True)
    contract=taxonomy();write(OUT/'contracts/amount_ranges.json',amount_ranges(contract))
    write(OUT/'contracts/taxonomy_v2.json',contract)
    aliases,qids,chainmap=brands_contract()
    db=sqlite3.connect(SOURCE.as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    # Confirm the current cache receipt without re-reading 25GB across DrvFS.
    cache=json.loads((REF/'places_v1.cache.json').read_text())
    s=SOURCE.stat();identity=[s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino,s.st_dev]
    if cache['native_identity']!=identity:raise ValueError('source cache identity changed')
    if cache['canonical_sha256']!=cache['native_sha256']:raise ValueError('source receipt mismatch')
    source_files=[TAX,DATA/'synthetic/v3.1-catpatch3/lookup_brands.json',REF/'sources.json']
    source_files+=sorted((DATA/'synthetic/v3.1-full/tasks/categorizer').glob('*.jsonl'))
    write(OUT/'sources.json',{'source_places_sha256':cache['native_sha256'],
      'files':{str(p):sha(p) for p in source_files},
      'packages':{k:md.version(k) for k in ['scikit-learn','numpy','scipy','pyyaml','rapidfuzz']},
      'license_evidence':json.loads((REF/'sources.json').read_text()),'seed':SEED})
    rng=random.Random(SEED);pools=defaultdict(list);seen=Counter();excluded=Counter();source_l3=Counter()
    @lru_cache(maxsize=200000)
    def part(key):return partition(key)
    rows=db.execute("""SELECT id,source_id,name,norm_key,city,region,country,l3,business_group,
      license,source_version,operating_status,alt_norm_keys,confidence FROM places
      WHERE l3<>'unmapped' AND category_disagreement=0 AND city IS NOT NULL AND city<>''
      AND region IS NOT NULL AND region<>'' AND license<>'[]' ORDER BY id""")
    for i,r in enumerate(rows):
        p=dict(r);l3=p['l3'];source_l3[l3]+=1
        reg=region(p['region'],p['country']);city=city_group(p['city'],reg,p['country'])
        cid=aliases.get(p['norm_key'])
        # Overture business groups use QIDs when available; preserve that identity
        # even when the name has no catalog alias.
        bg=p['business_group'] or p['norm_key']
        for token in re.findall(r'Q\d+',bg):cid=qids.get(token,cid or 'qid:'+token)
        business=cid or bg
        split=part('city|'+city)
        if part('identity|'+business)!=split or part('identity|'+p['norm_key'])!=split:
            excluded['incompatible_split_groups']+=1;continue
        if split=='test_fr_qc' and not (p['country']=='CA' and reg=='QC'):
            excluded['fr_slice_non_qc']+=1;continue
        if split=='test_unseen_chain' and not cid:
            excluded['chain_slice_independent']+=1;continue
        if MOJIBAKE.search(repair(p['name'])) or FORBIDDEN.search(p['name']+' '+p['city']):
            excluded['encoding_or_export_guard']+=1;continue
        geo='QC' if p['country']=='CA' and reg=='QC' else 'CA' if p['country']=='CA' else 'US'
        # Other Canada prioritizes ON/BC/AB; avoid pretending missing regions known.
        if geo=='CA' and reg not in ('ON','BC','AB'):excluded['outside_priority_provinces']+=1;continue
        p.update(region=reg,city_group=city,chain_id=cid,business_group=business,split=split,
          label_source='place_category_map',map_confidence='source_category_mapping_not_human_gold')
        if cid in chainmap and chainmap[cid]==l3:
            p['label_source']='chain_map';p['map_confidence']='explicit_NSI_tag_agrees_source_category'
        key=(split,geo,l3);seen[key]+=1;cap=1500 if split=='train' else 300
        pool=pools[key]
        if len(pool)<cap:pool.append(p)
        elif (j:=rng.randrange(seen[key]))<cap:pool[j]=p
        if (i+1)%2000000==0:print('scanned',i+1,'pool',sum(map(len,pools.values())),flush=True)
    db.close()
    targets={'train':100000,'val':15000,'test_unseen_city':15000,'test_unseen_chain':5000,
      'not_in_db_control':10000,'test_fr_qc':5000}
    selected=[];chaincounts=Counter();caps=Counter();available=Counter()
    for split in SPLITS:
        for geo in ('QC','CA','US'):
            target=(targets[split] if geo=='QC' else 0) if split=='test_fr_qc' else int(targets[split]*{'QC':.2,'CA':.3,'US':.5}[geo])
            byleaf={k[2]:v for k,v in pools.items() if k[:2]==(split,geo)}
            for v in byleaf.values():rng.shuffle(v)
            n=0
            while n<target and byleaf:
                for leaf in sorted(list(byleaf)):
                    pool=byleaf[leaf]
                    if not pool:del byleaf[leaf];continue
                    p=pool.pop();cid=p['chain_id']
                    if cid and chaincounts[cid]>=200:caps['chain_cap_rejected_parents']+=1;continue
                    if cid:chaincounts[cid]+=1
                    selected.append(p);n+=1
                    if n>=target:break
            available[split+'|'+geo]=n
    # Freeze originals and deterministic assignment. Original split labels are
    # irrelevant; households receive a new assignment before descriptor copying.
    non=[];counts=Counter();cross_counts=Counter();input_rows=0
    for path in sorted((DATA/'synthetic/v3.1-full/tasks/categorizer').glob('*.jsonl')):
        for line in path.open(encoding='utf-8'):
            r=json.loads(line);input_rows+=1
            candidate=r['label'] in {'income','internal_transfer','credit_card_payment','cash_atm','government_taxes','fees_interest'} or r.get('flags',{}).get('refund')
            if not candidate:continue
            leaf,reason=crosswalk(r);cross_counts[r['label']+'|'+reason]+=1
            if leaf is None:continue
            if leaf!='merchant_refund' and leaf not in contract['v31_crosswalk'][r['label']]['l3_candidates']:
                raise ValueError('crosswalk outside contract')
            if MOJIBAKE.search(repair(r['descriptor'])) or FORBIDDEN.search(r['descriptor']):
                counts['nonmerchant_encoding_guard_excluded']+=1;continue
            hh=r['id'].split('-t')[0];split=partition('household|'+hh)
            # Household partitions use three ordinary splits; specialized merchant
            # slices stay merchant-only for interpretable controls.
            if split in SPLITS[3:]:split='test_unseen_city'
            clean={k:r[k] for k in ('id','descriptor','amount_sign','amount_bucket','account_type','label','flags')}
            if len(non)<300000:non.append({'source':clean,'l3':leaf,'household':hh,'split':split,'source_file':path.name})
            else:counts['nonmerchant_size_cap']+=1
    selected.sort(key=lambda p:(SPLITS.index(p['split']),p['id']))
    non.sort(key=lambda p:(SPLITS.index(p['split']),p['source']['id']))
    for key,values in [('merchant_parents',selected),('nonmerchant_parents',non)]:
        with (OUT/(key+'.jsonl')).open('wb') as f:
            for p in values:f.write(encode(p))
    manifest={'version':'catv4-splits-1','seed':SEED,'frozen_before_rendering':True,
      'rule':'compatible independent city/business/normalized-name partitions; household source groups',
      'parents':{k:sha(OUT/(k+'.jsonl')) for k in ['merchant_parents','nonmerchant_parents']},
      'merchant_parent_counts':dict(Counter(p['split'] for p in selected)),
      'nonmerchant_parent_counts':dict(Counter(p['split'] for p in non)),
      'source_l3_place_counts':dict(source_l3),'excluded':dict(excluded),'caps':dict(caps),
      'selected_geo':dict(available),'source_rows':input_rows,'crosswalk_counts':dict(cross_counts),
      'nonmerchant_excluded':dict(counts),'wall_seconds':time.time()-start}
    write(OUT/'frozen_splits.json',manifest)
    write(OUT/'frozen_splits.sha256.json',{'sha256':sha(OUT/'frozen_splits.json')})
    print('FROZEN',manifest['merchant_parent_counts'],manifest['nonmerchant_parent_counts'],sha(OUT/'frozen_splits.json'),flush=True)

if __name__=='__main__':main()
