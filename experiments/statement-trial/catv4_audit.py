"""Read back every emitted shard; independent dataset integrity diagnostics."""
from __future__ import annotations
import json
import sqlite3
import time
from collections import Counter,defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from catv4_common import *

def main() -> None:
    start=time.time();contract=taxonomy();bad=Counter({'invalid_decimal':0});counts=Counter();ids=set()
    groups={s:defaultdict(set) for s in SPLITS};descs={s:set() for s in SPLITS};generic={s:set() for s in SPLITS}
    observed={};totals=Counter();trainleaf=Counter();chaincounts=Counter();placecounts=Counter();legacy_encoding_hits=0
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        if path.is_symlink() or not path.resolve().is_relative_to(OUT.resolve()):raise ValueError('symlink/path guard')
        split=path.parent.name;h=hashlib.sha256()
        with path.open('rb') as f:
            for line in f:
                h.update(line);r=json.loads(line);counts[split]+=1
                if r['id'] in ids:bad['duplicate_id']+=1
                ids.add(r['id']);bad['split_mismatch']+=int(r['split']!=split)
                try:
                    amount=Decimal(r['amount'])
                    if not amount.is_finite() or amount<0 or not isinstance(r['amount'],str):bad['invalid_decimal']+=1
                except (InvalidOperation,ValueError,TypeError):bad['invalid_decimal']+=1
                try:date.fromisoformat(r['date'])
                except ValueError:bad['invalid_date']+=1
                bad['invalid_currency']+=int(r['currency'] not in ('CAD','USD'))
                bad['invalid_account']+=int(r['account_type'] not in ('chequing','savings','credit_card','LOC'))
                bad['invalid_client_type']+=int(r['client_type'] not in ('personal','self_employed','rental'))
                bad['invalid_sign']+=int(r['sign'] not in ('positive','negative'))
                bad['missing_label_source']+=int(not r['label_source'])
                bad['invalid_lookup_bool']+=int(type(r['lookup_resolvable']) is not bool)
                text=line.decode('utf-8')
                bad['export_guard']+=int(bool(FORBIDDEN.search(text)))
                bad['mojibake']+=int(bool(MOJIBAKE.search(r['descriptor'])))
                legacy_encoding_hits+=int(bool(LEGACY_MOJIBAKE.search(r['descriptor'])))
                leaf=contract['l3'].get(r['l3'])
                bad['taxonomy_view_mismatch']+=int(leaf is None or
                  (r['l1'],r['l2'],r['budget_view'],r['bookkeeping_view'],r['needs_context'])!=
                  (leaf['l1'],leaf['l2'],leaf['budget'],leaf['bookkeeping'],leaf['bookkeeping']['status']=='needs_context'))
                bad['descriptor_normalization_mismatch']+=int(normalize(r['descriptor'])!=r['descriptor_norm'])
                for k,v in r['group_ids'].items():
                    if v is not None:groups[split][k].add(str(v))
                if r['place_id'] is None:generic[split].add(r['descriptor_norm']);continue
                descs[split].add(r['descriptor_norm']);totals['merchant']+=1;totals[r['country']]+=1
                placecounts[r['place_id']]+=1
                if r['chain_id']:chaincounts[r['chain_id']]+=1
                if split=='train':trainleaf[r['l3']]+=1
                if r['country']=='CA' and r['region']=='QC':
                    totals['QC']+=1
                    if r['language']=='fr':totals['QC_fr']+=1
                if r['country']=='CA' and r['language']=='fr':totals['CA_fr']+=1
        observed[path.relative_to(OUT/'data').as_posix()]=h.hexdigest()
    expected=json.loads((OUT/'reports/shard_sha256.json').read_text())
    bad['shard_hash_mismatch']+=int(expected!=observed)
    overlaps={s:{k:len(groups['train'][k]&groups[s][k]) for k in ['place','chain','business','city','normalized_name','household']} for s in SPLITS[1:]}
    descriptor_overlaps={s:len(descs['train']&descs[s]) for s in SPLITS[1:]}
    index_bad=Counter();assigned_train_places=set();assigned_train_chains=set()
    for line in (OUT/'merchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line)
        if p['split']=='train':
            assigned_train_places.add(str(p['id']))
            if p['chain_id']:assigned_train_chains.add(p['chain_id'])
    with sqlite3.connect(OUT/'train_visible.sqlite') as db:
        for pid,cid,city,reg in db.execute('SELECT id,chain_id,city_key,region_key FROM places'):
            if str(pid) not in assigned_train_places:index_bad['index_non_train_place']+=1
            if cid and cid not in assigned_train_chains:index_bad['index_non_train_chain']+=1
        for cid, in db.execute('SELECT DISTINCT chain_id FROM chains'):
            if cid not in assigned_train_chains:index_bad['alias_non_train_chain']+=1
    bad.update(index_bad)
    bad['place_cap_exceeded']+=sum(n>10 for n in placecounts.values())
    bad['chain_cap_exceeded']+=sum(n>2000 for n in chaincounts.values())
    # Literal Q1 denominator uses every mapped source place, including those
    # excluded for missing locality or category disagreement in the sampler.
    with sqlite3.connect(SOURCE.as_uri()+'?mode=ro',uri=True) as source:
        all_source=dict(source.execute("SELECT l3,count(*) FROM places WHERE l3<>'unmapped' GROUP BY l3"))
    coverage=json.loads((OUT/'reports/coverage.json').read_text())
    for leaf,n in all_source.items():
        if trainleaf[leaf]<200:
            coverage['thin_or_missing'][leaf]={'train_rows':trainleaf[leaf],'source_places':n,
              'reason':'scarce_sources_after_disjoint_identity_city_partitions_and_caps' if leaf in coverage['thin_or_missing'] else 'no_eligible_source_after_locality_disagreement_and_group_filters'}
    coverage.update(all_source_l3=len(all_source),source_l3_at_200=sum(trainleaf[l]>=200 for l in all_source),
      fraction=sum(trainleaf[l]>=200 for l in all_source)/len(all_source),
      no_source_places=sorted(set(contract['l3'])-set(all_source)),
      full_source_l3_place_counts=all_source,denominator_scope='all mapped source places, including sampler exclusions')
    write(OUT/'reports/coverage.json',coverage)
    result={'rows':sum(counts.values()),'rows_per_split':dict(counts),'violations':dict(bad),
      'all_integrity_pass':not any(bad.values()),'group_overlaps':overlaps,
      'merchant_descriptor_overlap':descriptor_overlaps,
      'generic_nonmerchant_descriptor_overlap':{s:len(generic['train']&generic[s]) for s in SPLITS[1:]},
      'language_geography':dict(totals),'source_place_count':len(placecounts),'source_chain_count':len(chaincounts),
      'max_rows_per_place':max(placecounts.values()),'max_rows_per_chain':max(chaincounts.values(),default=0),
      'encoding_detector':'UTF8 C2/C3 continuation sequences decoded as latin1/cp1252; replacement characters; question-in-word',
      'legacy_character_only_encoding_hits':legacy_encoding_hits,
      'legacy_encoding_false_positives':legacy_encoding_hits-bad['mojibake'],
      'wall_seconds':time.time()-start,'shards_verified':len(observed),
      'export_guard_scope':'all decoded UTF-8 training/evaluation shard rows, paths and source group fields; documentary reports are not model exports'}
    write(OUT/'reports/readback_audit.json',result)
    print('AUDIT',json.dumps(result),flush=True)

if __name__=='__main__':main()
