"""Render frozen v4 groups, one integrity correction, train-only lookup, shards."""
from __future__ import annotations
import contextlib
import json
import random
import sqlite3
import time
from collections import Counter,defaultdict
from functools import lru_cache
from catv44_common import *
from places_lookup import PlacesLookup

def load_parents(name: str) -> list[dict]:
    return [json.loads(line) for line in (OUT/(name+'_parents.jsonl')).open(encoding='utf-8')]

class TrainLookup(PlacesLookup):
    """Existing candidate/scoring logic, stripping only authored generic wrappers."""
    def parse(self,descriptor: str) -> tuple[str,str,str]:
        descriptor=re.sub(r'^(?:ACHAT |PAIEMENT CARTE |D[ÉE]BIT )','',descriptor,flags=re.I)
        descriptor=re.sub(r'^(?:BILL PAYMENT |PREAUTHORIZED DEBIT |RECURRING PAYMENT |PAIEMENT FACTURE |PRÉLÈVEMENT AUTORISÉ |PAIEMENT RÉCURRENT )','',descriptor,flags=re.I)
        descriptor=re.sub(r'\bREF\s+\d+\b','',descriptor,flags=re.I)
        descriptor=re.sub(r'CLOVER\s*\*\s*','',descriptor,flags=re.I)
        descriptor=re.sub(r'\bTERM\s+\d+\b','',descriptor,flags=re.I)
        return super().parse(descriptor)

def index(parents: list[dict]) -> Path:
    path=NATIVE/'train_visible.sqlite'
    if path.exists():raise FileExistsError(path)
    with sqlite3.connect(path) as db:
        db.executescript("""PRAGMA journal_mode=OFF;
        CREATE TABLE places(id INTEGER PRIMARY KEY,source_id TEXT,name TEXT,norm_key TEXT,
          alt_norm_keys TEXT,l3 TEXT,category_disagreement INTEGER,city_key TEXT,region_key TEXT,
          control_holdout INTEGER,chain_id TEXT);
        CREATE VIRTUAL TABLE place_fts USING fts5(norm_key,city_key,region_key,content='',
          prefix='3 4 5',tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE localities(city_key TEXT,region_key TEXT);
        CREATE TABLE chains(norm_key TEXT PRIMARY KEY,l3 TEXT,chain_id TEXT);
        """)
        train=[p for p in parents if p['split']=='train']
        db.executemany('INSERT INTO places VALUES(?,?,?,?,?,?,0,?,?,0,?)',
          ((p['id'],p['source_id'],p['name'],p['norm_key'],p['alt_norm_keys'],p['l3'],norm_key(p['city']),norm_key(p['region']),p['chain_id']) for p in train))
        db.executemany('INSERT INTO place_fts(rowid,norm_key,city_key,region_key) VALUES(?,?,?,?)',
          ((p['id'],p['norm_key'],norm_key(p['city']),norm_key(p['region'])) for p in train))
        db.execute('INSERT INTO localities SELECT DISTINCT city_key,region_key FROM places')
        mapping=json.loads((OUT/'contracts/chain_map.json').read_text())
        trainchains={p['chain_id'] for p in train if p['chain_id']}
        db.executemany('INSERT INTO chains VALUES(?,?,?)',
          ((a,mapping['chain_l3'][g],g) for a,g in sorted(mapping['alias_groups'].items())
            if g in trainchains and g in mapping['chain_l3']))
    write(path.with_suffix('.lookup.json'),{'threshold':.85,'margin':.001,'origin':'unchanged_places_VAL_calibration'})
    return path

def predict_nonmerchant(r: dict) -> str|None:
    # No labels, views, group IDs or source_legacy_label enter the predictor.
    from catv44_direct_identity import direct_key,train_direct_rules
    text=norm_key(r['descriptor'])
    direct=train_direct_rules().get(direct_key(r['descriptor']))
    if direct:return direct
    if re.search(r'payment thank you|payment received|bill payment visa|amex payment|payment.*(?:mastercard|mc|visa)|paiement.*(?:visa|carte)',text):return 'card_payment'
    fake={'descriptor':r['descriptor'],'amount_sign':r['sign']}
    candidates=set()
    for label in ('internal_transfer','income','cash_atm','government_taxes','fees_interest'):
        leaf,_=crosswalk({**fake,'label':label})
        if leaf:candidates.add(leaf)
    if re.search(r'\b(refund|remboursement|return)\b',text):candidates.add('merchant_refund')
    return next(iter(candidates)) if len(candidates)==1 else None

class Predictor:
    def __init__(self,path: Path):
        self.lookup=TrainLookup(path,use_native_cache=False)
        self.chain={r['norm_key']:r['l3'] for r in self.lookup.db.execute('SELECT * FROM chains')}

    @lru_cache(maxsize=200000)
    def merchant(self,text: str) -> tuple[str|None,str]:
        hit=self.lookup.match(text)
        if hit.l3:return hit.l3,'place'
        key,_,_=self.lookup.parse(text)
        if key in self.chain:return self.chain[key],'chain'
        return None,'abstain'

    def predict(self,r: dict) -> tuple[str|None,str]:
        return self.merchant(r['descriptor']) if r['place_id'] is not None else (predict_nonmerchant(r),'nonmerchant_rule')

class Shards:
    def __init__(self,root: Path,cap: int=25000):
        self.root=root;self.cap=cap;self.count=Counter();self.files={};self.hashes={}
    def put(self,r: dict) -> None:
        split=r['split'];n=self.count[split]
        if n%self.cap==0:
            if split in self.files:self.files[split].close()
            p=self.root/split/f'{n//self.cap:05d}.jsonl';p.parent.mkdir(parents=True,exist_ok=True)
            self.files[split]=p.open('wb')
        self.files[split].write(encode(r));self.count[split]+=1
    def close(self) -> dict:
        for f in self.files.values():f.close()
        return {p.relative_to(self.root).as_posix():sha(p) for p in sorted(self.root.glob('*/*.jsonl'))}

def main() -> None:
    start=time.time();frozen=json.loads((OUT/'frozen_splits.json').read_text())
    for k,digest in frozen['parents'].items():
        if sha(OUT/(k+'.jsonl'))!=digest:raise ValueError('frozen parent changed')
    if (OUT/'reports/build.json').exists():raise FileExistsError('build already complete')
    parents=load_parents('merchant');non=load_parents('nonmerchant')
    contract=taxonomy();ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    print('parents',len(parents),len(non),flush=True)
    path=index(parents)
    # Initial integrity diagnostics contain only keys and group identities. No
    # model/test accuracy or final error content is examined for this correction.
    reuse=frozen.get('reuse_rendered_shards')
    keys=defaultdict(set);evalkeys=set()
    if reuse:
        archive=Path(reuse['root'])
        if sha(archive/'reports/shard_sha256.json')!=reuse['manifest_sha256']:raise ValueError('input shard manifest changed')
        collisions=set(json.loads((OUT/'contracts/train_descriptor_exclusions.json').read_text()))
    else:
        for p in parents:
            for r in merchant_rows(p,contract,ranges):keys[p['split']].add(r['descriptor_norm'])
        evalkeys=set().union(*(keys[s] for s in SPLITS[1:]))
        collisions=keys['train'] & evalkeys
    write(OUT/'reports/integrity_fix.json',{'rounds_used':int(bool(collisions)),
      'basis':'retained safe exclusion superset from hashed source-only-pruned input' if reuse else 'normalized merchant descriptor collisions only; no model diagnostics',
      'initial_cross_split_train_keys':len(collisions),'action':'exclude colliding train variants',
      'excluded_normalized_keys_sha256':hashlib.sha256(encode(sorted(collisions))).hexdigest()})
    write(OUT/'contracts/train_descriptor_exclusions.json',sorted(collisions))
    del keys,evalkeys
    print('integrity collision keys',len(collisions),flush=True)
    pred=Predictor(path);shards=Shards(OUT/'data');subset=Shards(OUT/'reproducibility/first',250)
    counts=Counter();dimensions={k:Counter() for k in ['split','l1','l3','region','language','client_type','label_source','account_type']}
    joint=Counter();lookup=defaultdict(Counter);macro=defaultdict(lambda:defaultdict(Counter));sample={s:[] for s in SPLITS};srng=random.Random(SEED+9)
    sample_counts=Counter();integrity=Counter();train_l3=Counter();merchant_n=Counter();encoding_excluded=0
    groups={s:defaultdict(set) for s in SPLITS};desc={s:set() for s in SPLITS};generic={s:set() for s in SPLITS}
    exclusion_n=0;subset_parent_ids=set()
    def emit(r: dict) -> None:
        nonlocal exclusion_n
        if r['place_id'] is not None and r['split']=='train' and r['descriptor_norm'] in collisions:
            exclusion_n+=1;return
        p,method=pred.predict(r);r['lookup_resolvable']=bool(p is not None)
        split=r['split'];merchant=r['place_id'] is not None
        for dimension in dimensions:dimensions[dimension][str(r[dimension])]+=1
        counts[split]+=1;joint[(split,r['l1'],r['l3'],str(r['region']),r['language'],r['client_type'])]+=1
        slices=[split,split+'|merchant' if merchant else split+'|nonmerchant',split+'|'+r['language']]
        if merchant:
            merchant_n['all']+=1;merchant_n[r['country']]+=1
            if r['country']=='CA':slices.append(split+'|CA')
            if r['region']=='QC' and r['country']=='CA':
                merchant_n['QC']+=1;slices.append(split+'|QC')
                if r['language']=='fr':merchant_n['QC_fr']+=1
            if r['country']=='CA' and r['language']=='fr':merchant_n['CA_fr']+=1
            if r['chain_id']:merchant_n['chain']+=1;slices.append(split+'|chain')
            else:merchant_n['independent']+=1
            if split=='train':train_l3[r['l3']]+=1
            for k,v in r['group_ids'].items():
                if v is not None:groups[split][k].add(v)
            desc[split].add(r['descriptor_norm'])
        else:
            groups[split]['household'].add(r['group_ids']['household']);generic[split].add(r['descriptor_norm'])
        for s in slices:
            c=lookup[s];c['n']+=1;macro[s][r['l3']]['n']+=1;macro[s][r['l3']]['correct']+=int(p==r['l3']);c['covered']+=int(p is not None);c['correct_l3']+=int(p==r['l3'])
            c['correct_l2']+=int(p in contract['l3'] and contract['l3'][p]['l2']==r['l2']);macro[s][r['l3']]['correct_l2']+=int(p in contract['l3'] and contract['l3'][p]['l2']==r['l2'])
            c['correct_l1']+=int(p in contract['l3'] and contract['l3'][p]['l1']==r['l1'])
            c['method_'+method]+=1
        try:
            value=Decimal(r['amount']);assert value.is_finite() and value>=0
        except Exception:integrity['invalid_amount']+=1
        leaf=contract['l3'].get(r['l3'])
        integrity['mojibake']+=int(bool(MOJIBAKE.search(r['descriptor'])))
        integrity['missing_label_source']+=int(not r['label_source'])
        integrity['taxonomy_view_mismatch']+=int(leaf is None or any([
          r['l1']!=leaf['l1'],r['l2']!=leaf['l2'],r['budget_view']!=leaf['budget'],
          r['bookkeeping_view']!=leaf['bookkeeping'],r['needs_context']!=(leaf['bookkeeping']['status']=='needs_context')]))
        integrity['export_guard']+=int(bool(FORBIDDEN.search(encode(r).decode())))
        integrity['invalid_account']+=int(r['account_type'] not in ('chequing','savings','credit_card','LOC'))
        shards.put(r)
        if number('subset|'+r['id'])%100==0:
            subset.put(r)
            if r['place_id'] is not None:subset_parent_ids.add(r['place_id'])
        sample_counts[split]+=1;n=sample_counts[split]
        if len(sample[split])<40:sample[split].append(r)
        elif (j:=srng.randrange(n))<40:sample[split][j]=r
    if reuse:
        allowed={p['id'] for p in parents};manifest=json.loads((archive/'reports/shard_sha256.json').read_text())
        changed=set(frozen.get('rerender_parent_ids',[]));by_id={p['id']:p for p in parents};seen_changed=set()
        non_ids={'n-'+p['source']['id'] for p in non}
        for split in SPLITS:
            for rel,digest in sorted(manifest.items()):
                if not rel.startswith(split+'/'):continue
                source=archive/'data'/rel
                if sha(source)!=digest:raise ValueError('input shard changed: '+rel)
                for line in source.open(encoding='utf-8'):
                    row=json.loads(line)
                    if row['place_id'] is not None and row['place_id'] not in allowed:continue
                    if row['place_id'] in changed:
                        pid=row['place_id']
                        if pid not in seen_changed:
                            for revised in merchant_rows(by_id[pid],contract,ranges):emit(revised)
                            seen_changed.add(pid)
                        continue
                    if row['place_id'] is None:
                        if row['id'] not in non_ids:continue
                        if 'OMNY OMNY' in row['descriptor']:
                            row['descriptor']=row['descriptor'].replace('OMNY OMNY','OMNY')
                            row['descriptor_norm']=normalize(row['descriptor'])
                            row['merchant_name']=row.get('merchant_name','').replace('OMNY OMNY','OMNY')
                    emit(row)
            print('pruned/rescored split',split,counts[split],flush=True)
    else:
        for i,p in enumerate(parents):
            for r in merchant_rows(p,contract,ranges):emit(r)
            if (i+1)%5000==0:print('rendered parents',i+1,'rows',sum(counts.values()),'seconds',round(time.time()-start),flush=True)
        for p in non:emit(nonmerchant_row(p,contract))
    hashes=shards.close();subset_hashes=subset.close()
    overlaps={s:{k:len(groups['train'][k]&groups[s][k]) for k in ['place','chain','business','city','normalized_name','household']} for s in SPLITS[1:]}
    descriptor_overlap={s:len(desc['train']&desc[s]) for s in SPLITS[1:]}
    generic_overlap={s:len(generic['train']&generic[s]) for s in SPLITS[1:]}
    covered_leaves=set(frozen['source_l3_place_counts'])
    # The literal registered denominator includes reference destinations.
    all_source=set(frozen['source_l3_place_counts'])
    thin={l:{'train_rows':train_l3[l],'source_places':frozen['source_l3_place_counts'][l],
      'reason':'reference_destination_excluded' if l not in covered_leaves else 'scarce_sources_after_disjoint_identity_city_partitions_and_caps'}
      for l in sorted(all_source) if train_l3[l]<200}
    write(OUT/'reports/coverage.json',{'all_source_l3':len(all_source),'source_l3_at_200':sum(train_l3[l]>=200 for l in all_source),
      'fraction':sum(train_l3[l]>=200 for l in all_source)/len(all_source),'train_l3_rows':dict(train_l3),
      'thin_or_missing':thin,'no_source_places':sorted(set(contract['l3'])-all_source),
      'eligible_source_l3':len(covered_leaves),'eligible_fraction':sum(train_l3[l]>=200 for l in covered_leaves)/len(covered_leaves)})
    # Independent regenerated 1% subset, using the frozen parent records, range
    # contract and unchanged index. Query calls are repeated after clearing cache.
    pred.merchant.cache_clear();repeat=Shards(OUT/'reproducibility/repeat',250)
    for p in parents:
        if reuse and p['id'] not in subset_parent_ids:continue
        for r in merchant_rows(p,contract,ranges):
            if number('subset|'+r['id'])%100:continue
            if r['split']=='train' and r['descriptor_norm'] in collisions:continue
            r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    for p in non:
        if reuse and number('subset|n-'+p['source']['id'])%100:continue
        r=nonmerchant_row(p,contract)
        if number('subset|'+r['id'])%100==0:
            r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    repeated=repeat.close()
    write(OUT/'reports/reproducibility.json',{'fraction_rule':'SHA256(seed|subset|row_id) mod 100 = 0',
      'subset_counts':dict(subset.count),'first':subset_hashes,'repeat':repeated,'identical':subset_hashes==repeated})
    pred.lookup.close()
    write(OUT/'reports/counts.json',{'dimensions':{k:dict(v) for k,v in dimensions.items()},
      'joint':[{'split':k[0],'l1':k[1],'l3':k[2],'region':k[3],'language':k[4],'client_type':k[5],'n':n} for k,n in sorted(joint.items())],
      'merchant':dict(merchant_n),'split_rows':dict(counts)})
    write(OUT/'reports/integrity.json',{'violations':dict(integrity),'train_eval_group_overlaps':overlaps,
      'merchant_normalized_descriptor_overlaps':descriptor_overlap,'generic_nonmerchant_overlap':generic_overlap,
      'excluded_train_variant_rows':exclusion_n,'rows':sum(counts.values()),
      'scope':'every emitted JSONL row; decoded JSON values and line bytes; no private source access'})
    result={}
    for k,v in lookup.items():
        n=v['n'];c=v['covered'];by_l2=defaultdict(Counter)
        for leaf,values in macro[k].items():by_l2[contract['l3'][leaf]['l2']].update(values)
        result[k]={**v,'macro_l3':sum(c['correct']/c['n'] for c in macro[k].values())/len(macro[k]),'macro_l3_leaves':len(macro[k]),'macro_l2':sum(c['correct_l2']/c['n'] for c in by_l2.values())/len(by_l2),'accuracy_l3':v['correct_l3']/n,'accuracy_l2':v['correct_l2']/n,
          'accuracy_l1':v['correct_l1']/n,'coverage':c/n,'precision_l3':v['correct_l3']/c if c else None}
    write(OUT/'reports/lookup.json',result)
    write(OUT/'reports/review_rows.json',sample)
    lines=['# Fixed-seed review sample','',f'Seed {SEED+9}; reservoir sample, 40 rows per split. Public names and fictional transactions; no human approval implied.','']
    for s in SPLITS:
        lines+=['## '+s,'','| Row ID | Descriptor | L3 | Budget | Bookkeeping | Render operations |','|---|---|---|---|---|---|']
        for r in sample[s]:
            vals=[r['id'],r['descriptor'],r['l3'],r['budget_view'],json.dumps(r['bookkeeping_view'],ensure_ascii=False),', '.join(r['render_ops'])]
            lines.append('| '+' | '.join(v.replace('|','\\|').replace('\n',' ') for v in vals)+' |')
        lines.append('')
    (OUT/'reports/review_sample.md').write_text('\n'.join(lines),encoding='utf-8')
    write(OUT/'reports/review_sample.json',{'seed':SEED+9,'rows_per_split':{s:len(v) for s,v in sample.items()}})
    write(OUT/'reports/shard_sha256.json',hashes)
    # Keep canonical index on F:, identical to the native index used for queries.
    import shutil
    shutil.copyfile(path,OUT/'train_visible.sqlite')
    write(OUT/'reports/build.json',{'wall_seconds':time.time()-start,'rows':sum(counts.values()),
      'index_sha256':sha(path),'canonical_index_sha256':sha(OUT/'train_visible.sqlite'),
      'frozen_splits_sha256':sha(OUT/'frozen_splits.json'),'data_shards_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),
      'code_sha256':{p.name:sha(p) for p in HERE.glob('catv44*.py')},
      'source_lookup_code_sha256':sha(HERE/'places_lookup.py')})
    print('BUILD COMPLETE',dict(counts),'seconds',time.time()-start,flush=True)

if __name__=='__main__':main()
