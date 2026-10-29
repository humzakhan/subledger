"""Requested dataset-only readback, frequency, token and realism measurements."""
from catv46_common import *
from collections import Counter,defaultdict
import time

def token_stats(root: Path, names: dict[int,set[str]] | None=None) -> dict:
    words=Counter();identifiers=Counter();n=0
    for path in sorted((root/'data').glob('*/*.jsonl')):
        with path.open(encoding='utf-8',buffering=1048576) as f:
            for line in f:
                r=json.loads(line);n+=1
                own=names.get(r['place_id'],set()) if names else set()
                if r.get('digital_service') or r.get('transit_service') or r.get('biller'):
                    from catv46_direct_identity import direct_key
                    own=set(direct_key(r['descriptor']).split())
                # Term/store expressions counted as complete identifiers, words
                # as occurrence-per-row excluding public place-name tokens.
                words.update(set(norm_key(r['descriptor']).split())-own)
                raw=re.findall(r'\b(?:STORE\s*#?\s*\d+|TERM(?:INAL)?\s*#?\s*\d+)',r['descriptor'],re.I)
                identifiers.update({('STORE #' if t.upper().startswith('STORE') else 'TERM ')+re.search(r'\d+',t)[0] for t in raw})
    return {'rows':n,'top20_non_name_tokens':words.most_common(20),
      'top20_store_terminal_tokens':identifiers.most_common(20),
      'max_identifier_rows':max(identifiers.values(),default=0),
      'max_identifier_share':max(identifiers.values(),default=0)/max(1,n),
      'definition':'per-row case-folded non-name word occurrence; per-row complete store/terminal expression. Structural bank words/localities retained; public name tokens removed.'}

def main() -> None:
    start=time.time();tax=taxonomy();pay=json.loads((OUT/'contracts/transactable_categories.json').read_text())
    procs=processors();parents={}
    for line in (OUT/'merchant_parents.jsonl').open(buffering=1048576):
        p=json.loads(line);parents[p['id']]=p
    rules=json.loads((OUT/'contracts/contradictions.json').read_text())
    patterns=[(r,re.compile(r['pattern'],re.I)) for r in rules]
    parent_rule_violations=Counter()
    for p in parents.values():
        name=norm_key(p['name'])
        for rule,pat in patterns:
            if rule['l3']!='*' and p['l3'] not in rule['l3']:continue
            hit=bool(pat.search(name))
            if not hit if rule.get('require') else hit:parent_rule_violations[rule['id']]+=1
    names={k:set(norm_key(p['name']).split()) for k,p in parents.items()}
    before=json.loads((OUT/'reports/before_tokens.json').read_text())
    if before['v4_shards_manifest_sha256']!=sha(V4/'reports/shard_sha256.json') or before['v4_parents_sha256']!=sha(V4/'merchant_parents.jsonl'):raise ValueError('v4 input changed')
    stats={'before':before['stats'],'after':token_stats(OUT,names)}
    write(OUT/'reports/tokens.json',stats)
    print('tokens complete',round(time.time()-start),flush=True)
    violations=Counter();counts={k:Counter() for k in ('split','l1','l2','l3','region','language','client_type','account_type','label_source')}
    if parent_rule_violations:violations['name_category_contradiction_parent']=sum(parent_rule_violations.values())
    merchant=Counter();gov=Counter();l2=Counter();frequency_n=0;train=Counter();group={s:defaultdict(set) for s in SPLITS};desc={s:set() for s in SPLITS};physical_desc={s:set() for s in SPLITS};generic={s:set() for s in SPLITS}
    n=0;rule_rows=0
    manifest=json.loads((OUT/'reports/shard_sha256.json').read_text())
    hashes_verified=0
    for rel,digest in manifest.items():
        path=OUT/'data'/rel
        if sha(path)!=digest:violations['shard_hash']+=1
        else:hashes_verified+=1
        for line in path.open(encoding='utf-8',buffering=1048576):
            r=json.loads(line);n+=1;s=r['split'];leaf=tax['l3'].get(r['l3']);bk=leaf['bookkeeping'] if leaf else None
            for dim in counts:counts[dim][str(r[dim])]+=1
            try:
                d=Decimal(r['amount'])
                if not isinstance(r['amount'],str) or not d.is_finite() or d<0:violations['amount']+=1
            except (ValueError,ArithmeticError,TypeError):violations['amount']+=1
            if MOJIBAKE.search(r['descriptor']):violations['mojibake']+=1
            if FORBIDDEN.search(line):violations['export_guard']+=1
            if not r.get('label_source'):violations['label_source']+=1
            if not leaf or r['l1']!=leaf['l1'] or r['l2']!=leaf['l2'] or r['budget_view']!=leaf['budget']:violations['taxonomy']+=1
            if r['bookkeeping_view']!=bk or r.get('bookkeeping_rule_id')!=(bk or {}).get('rule_id') or r['needs_context']!=(bk or {}).get('needs_context'):violations['bookkeeping']+=1
            else:rule_rows+=1
            if r['account_type'] not in ('chequing','savings','credit_card','LOC'):violations['account_type']+=1
            if r.get('processor','') not in procs[r['l2']]['allowed']:violations['implausible_processor']+=1
            for k,v in r['group_ids'].items():
                if v is not None:group[s][k].add(v)
            if r['place_id'] is not None:
                p=parents[r['place_id']]
                pc=procs[r['l2']]
                if p['chain_id'] and r.get('processor','') not in pc['chain_allowed']:violations['implausible_chain_processor']+=1
                if r['l3'] in pc['direct_only_l3'] and r.get('processor',''):violations['implausible_large_store_processor']+=1
                if r['l3'] in pc.get('l3_allowed',{}) and r.get('processor','') not in pc['l3_allowed'][r['l3']]:violations['implausible_l3_processor']+=1
                if r['l2'].endswith(('utilities','communications')) and r['descriptor'].startswith(('BILL PAYMENT ','PREAUTHORIZED DEBIT ','PAIEMENT FACTURE ','PRÉLÈVEMENT AUTORISÉ ')) and r['account_type']!='chequing':violations['bank_bill_PAD_account']+=1
                if not pay['taxonomy_leaves'][r['l3']]['allowed']:violations['denylisted_category']+=1
                if p['confidence'] is None or p['confidence']<.8:violations['source_confidence']+=1
                merchant['all']+=1;merchant[r['country']]+=1
                if r['country']=='CA':
                    merchant['CA_fr']+=r['language']=='fr'
                    if r['region']=='QC':merchant['QC']+=1;merchant['QC_fr']+=r['language']=='fr'
                if s=='train':train[r['l3']]+=1
                desc[s].add(r['descriptor_norm'])
                physical_desc[s].add(r['descriptor_norm'])
            elif r.get('digital_service') or r.get('transit_service') or r.get('biller'):desc[s].add(r['descriptor_norm'])
            else:generic[s].add(r['descriptor_norm'])
            if s=='train' and r['place_id'] is None and (r.get('digital_service') or r.get('transit_service') or r.get('biller')):train[r['l3']]+=1
            if r['place_id'] is not None or r.get('digital_service') or r.get('transit_service') or r.get('biller'):
                frequency_n+=1;l2[r['l2']]+=1
            if r.get('government_payment'):gov['all']+=1;gov[r['jurisdiction']]+=1
    overlaps={s:{k:len(group['train'][k]&group[s][k]) for k in ('place','chain','business','city','normalized_name','household')} for s in SPLITS[1:]}
    overlaps_desc={s:len(desc['train']&desc[s]) for s in SPLITS[1:]}
    generic_desc={s:len(generic['train']&generic[s]) for s in SPLITS[1:]}
    weights=defaultdict(float)
    for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open(buffering=1048576)):weights[r['l2']]+=float(r['frequency_weight'])
    top=sorted(weights,key=lambda k:(-weights[k],k))[:10]
    frequency={k:{'target_share':weights[k],'actual_share':l2[k]/frequency_n,
      'relative_deviation':(l2[k]/frequency_n)/weights[k]-1,
      'pass':abs((l2[k]/frequency_n)/weights[k]-1)<=.30} for k in top}
    frozen=json.loads((OUT/'frozen_splits.json').read_text());source=set(frozen['source_l3_place_counts'])
    coverage={'eligible_source_l3':len(source),'at_200':sum(train[k]>=200 for k in source),
      'fraction':sum(train[k]>=200 for k in source)/max(1,len(source)),
      'train_l3':dict(train),'thin':{k:{'train_rows':train[k],'eligible_source_places':frozen['source_l3_place_counts'][k],
        'reason':'compatible identity/city/geography source scarcity or chain cap'} for k in sorted(source) if train[k]<200},
      'literal_v4_denominator':len(json.loads((V4/'frozen_splits.json').read_text())['source_l3_place_counts']),
      'literal_v4_at_200':sum(train[k]>=200 for k in json.loads((V4/'frozen_splits.json').read_text())['source_l3_place_counts'])}
    shares={'CA_merchant':merchant['CA']/merchant['all'],'QC_merchant':merchant['QC']/merchant['all'],
      'FR_of_CA':merchant['CA_fr']/merchant['CA'],'FR_of_QC':merchant['QC_fr']/merchant['QC']}
    uncertain=[k for k,v in tax['l3'].items() if v['bookkeeping']['uncertain']]
    write(OUT/'reports/integrity.json',{'rows':n,'violations':dict(violations),'hashes_verified':hashes_verified,
      'train_eval_group_overlaps':overlaps,'merchant_normalized_descriptor_overlaps':overlaps_desc,
      'generic_nonmerchant_overlap':generic_desc,'scope':'full final population, including direct provider groups'})
    write(OUT/'reports/readback_audit.json',{'rows':n,'violations':dict(violations),'hashes_verified':hashes_verified,
      'train_eval_group_overlaps':overlaps,'merchant_descriptor_overlaps':overlaps_desc,'generic_descriptor_overlaps':generic_desc,
      'bookkeeping_rule_rows':rule_rows,'government':dict(gov),'shares':shares,
      'physical_merchant_rows':merchant['all'],'selected_source_places':len(parents),
      'contradiction_parent_violations':dict(parent_rule_violations),
      'merchant_unique_normalized_descriptors':{s:len(desc[s]) for s in SPLITS},
      'physical_merchant_unique_normalized_descriptors':{s:len(physical_desc[s]) for s in SPLITS},
      'generic_unique_normalized_descriptors':{s:len(generic[s]) for s in SPLITS},
      'frequency_merchant_events':frequency_n,
      'frequency_top10':frequency,'coverage':coverage,'uncertain_bookkeeping_l3':uncertain,
      'counts':{k:dict(v) for k,v in counts.items()},'wall_seconds':time.time()-start})
    print('AUDIT',n,dict(violations),'frequency',frequency,'coverage',coverage['fraction'],'shares',shares,flush=True)

if __name__=='__main__':main()
