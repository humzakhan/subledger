"""Aggregate-only report/handoff; does not inspect or tune final error rows."""
from __future__ import annotations
import ast
import json
import subprocess
from pathlib import Path
import yaml
from places_sources import ROOT, WORK, HERE, sha, write

PLAN='planning/plans/2026-10-27-places-reference-taxonomy.md'
REGISTRATION='4af4c2b477474d31e34818eb2a302feb33f0c740'

def main() -> None:
    build=json.loads((ROOT/'reports/build.json').read_text())
    final=json.loads((ROOT/'evaluation/results.json').read_text())
    val=json.loads((ROOT/'evaluation/validation.json').read_text())
    storage=json.loads((ROOT/'evaluation/storage_fix.json').read_text())
    tax=json.loads((ROOT/'reports/taxonomy.json').read_text())
    generation=json.loads((ROOT/'reports/generation.json').read_text())
    acquisition=json.loads((ROOT/'raw/overture'/build['version']/'acquisition.json').read_text())
    test=final['test'];control=final['control']
    verdicts={
      'T1':False, # Direct latest FSQ place files/version unavailable behind login.
      'T2':build['dedup_candidate_overflows']==0 and sum(build['countries'].values())==build['retained_places'],
      'T3':build['l3_coverage']>=.95,
      'T4':test['top1_accuracy']>=.80 and test['precision']>=.95 and test['coverage']>=.70 and test['l1_accuracy_matched']>=.97,
      'T5':control['same_l3_or_abstain']>=.90,
      'T6':max(test['p95_ms'],control['p95_ms'])<=20,
    }
    targets={
      'T1':'all requested source provenance, releases, SHA-256, licenses, counts and NOTICE',
      'T2':'CA/US open only; closed removed; dedup applied',
      'T3':'>=95% L3 mapping; all leaves have parents and both views',
      'T4':'top1 >=.80; precision >=.95 at coverage >=.70; matched L1 >=.97',
      'T5':'>=.90 same-L3 or abstain after removing 10%',
      'T6':'p95 <=20 ms; disk size reported'}
    actual={
      'T1':'Overture and chain provenance recorded; direct latest FSQ gated and not fetched (FAIL)',
      'T2':f"{build['retained_places']:,} places; {build['countries']}; removed closed {build['status_counts_before_filtering'].get('permanently_closed',0)+build['status_counts_before_filtering'].get('temporarily_closed',0):,}, unknown {build['status_counts_before_filtering'].get('None',0):,}, invalid {build['invalid_or_empty_name_or_geometry']:,}; dedup removed {build['dedup_removed']:,}",
      'T3':f"L3 {build['l3_coverage']:.6%}; unmapped {build['unmapped_places']:,}; hierarchy/views {tax['l1']}/{tax['l2']}/{tax['l3']}",
      'T4':f"top1 {test['top1_accuracy']:.6f}; precision {test['precision']:.6f}; coverage {test['coverage']:.6f}; L1 {test['l1_accuracy_matched']:.6f}",
      'T5':f"same-L3 or abstain {control['same_l3_or_abstain']:.6f}; cross-L3 false-match rate {control['false_match_rate']:.6f}; accepted match rate {control['coverage']:.6f}; removed {build['control_removed']:,} ({build['control_fraction']:.6%})",
      'T6':f"p95 TEST {test['p95_ms']:.3f} / control {control['p95_ms']:.3f} ms on verified native WSL replica; canonical DB {build['sqlite_bytes']:,} bytes ({build['sqlite_bytes']/1024**3:.3f} GiB), plus same-size native cache"}
    artifacts=['sources.json','raw/overture/'+build['version']+'/ca_us.parquet','places_v1.sqlite','places_v1.lookup.json','places_v1.cache.json','taxonomy_v2.yaml',
      'reports/build.json','reports/taxonomy.json','reports/dependency_changes.json','reports/generation.json',
      'evaluation/splits.json','evaluation/storage_fix.json','evaluation/validation.json','evaluation/frozen_final.json','evaluation/results.json',
      'categorizer_reference_train.jsonl']
    hashes={n:sha(ROOT/n) for n in artifacts}
    frozen=json.loads((ROOT/'evaluation/frozen_final.json').read_text())
    for name,digest in frozen['code'].items():
        if sha(HERE/name)!=digest:raise ValueError('final evaluator code changed: '+name)
    if hashes['places_v1.sqlite']!=frozen['db_sha256'] or hashes['taxonomy_v2.yaml']!=frozen['taxonomy_sha256']:
        raise ValueError('final data/contract changed')
    code={p.name:sha(p) for p in HERE.glob('places_*.py')}
    for name in code:ast.parse((HERE/name).read_text(encoding='utf-8'),filename=name)
    write(ROOT/'reports/handoff.json',{'verdicts':verdicts,'actual':actual,'artifacts':hashes,'code':code,
      'authoring_check':'AST parsing only, not runtime validation; explicit local lookup experiment is separately measured',
      'private_data_accessed':False,'project_tests_run':False})
    table=['| Target | Expected | Actual | Verdict |','|---|---|---|---|']
    table += [f"| {k} | {targets[k]} | {actual[k]} | {'PASS' if verdicts[k] else 'FAIL'} |" for k in verdicts]
    body=['## 9. Results (filled after execution)','',
      '**Overall FAIL** against the registered conjunction. '+ '; '.join(k+' '+('PASS' if v else 'FAIL') for k,v in verdicts.items())+'.','',
      f'Registration `{REGISTRATION}` was pushed before acquisition/build/evaluation. Output root:',
      '`F:/projects/finance-models-data/reference/places/`. Code and PLACES_NOTES.md remain uncommitted',
      'in the original experiment checkout. No private roots were accessed; no unit tests, project-wide',
      'validation, model training, PDF rendering, OCR or bank statement processing ran. Public MCC PDFs',
      'were parsed as text references only. This is an explicitly',
      'authorized local public-reference lookup experiment on Humza-Desktop, not OVH execution.', '',
      '### Sources and normalization', '',
      f"Overture **{build['version']}**, latest per live STAC catalog; {88418121:,} world rows from footer metadata,",
      f"20,083,362 CA/US rows materialized into a {2475504026:,}-byte filtered parquet, not world objects.",
      'Remote URLs/ETags, query predicates, fetched-file SHA-256, source/version fields, license records',
      'and attribution/NOTICE text are in sources.json. Remote ETags are not SHA-256.',
      'Per-record `sources[].license` unions are retained, with full source records in SQLite provenance;',
      'the source theme includes CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0 contributions.',
      'Direct FSQ OS Places requires a Places Portal account/token: stopped without login, terms acceptance,',
      'legacy-bucket access or substitute download. Public official FSQ category metadata was available.',
      'FSQ-derived records already distributed by Overture carry their original licenses and NOTICE;',
      'they are not claimed as a direct latest FSQ release.', '',
      actual['T2']+'.',
      'CA/US raw status counts before open-only filtering: '+str(acquisition['filtered_counts'])+'.',
      f"L3 disagreement pairs: {build['category_disagreement_pairs']:,}; additional dedup-member original-category disagreements: {build.get('dedup_primary_category_disagreements',0):,}; dedup candidate overflows: {build['dedup_candidate_overflows']:,}.",
      'Canonical names must agree after normalization, lie within 100 m, and have compatible mapped',
      'categories. Mapped-L3 disagreements remain separate and flagged; differing original category',
      'labels within a compatible L3 merge with a disagreement flag. Direct cross-source FSQ/Overture matching',
      'could not run because FSQ was gated; this run deduplicates Overture rows with upstream provenance.',
      'Unknown operating status is excluded, producing a severe Canada coverage gap; absent evidence is',
      'not interpreted as open. Counts are an acquired slice, not all CA/US businesses.', '',
      f"Catpatch3 chain layer: 3,551 brands, {build['chain_alias_rows']:,} alias rows; NSI snapshot",
      '`c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d` (BSD-3-Clause) and Wikidata structured data (CC0-1.0).',
      'Chain hits are coarse legacy category knowledge; they are never exact physical-place hits.', '',
      '### Taxonomy and views', '',
      f"[Taxonomy contract](../../docs/taxonomy/taxonomy_v2.md): {tax['l1']} L1 / {tax['l2']} L2 / {tax['l3']} L3.",
      f"{tax['overture_mapped']} Overture primary categories have pinned mappings. FSQ metadata mapping:",
      f"{tax['fsq_methods']}; all {tax['fsq_total']} source category IDs recorded.",
      'Official Overture September 2026 CSVs were the latest category downloads linked by the October docs.',
      'Broad basic categories are explicit unspecified-detail leaves; mapping coverage is not fine-category',
      'accuracy. Source labels are not human-reviewed transaction gold. Unknown labels stay unmapped.',
      'Visa October 2026 and IRS Rev. Proc. 2004-43 were downloaded and hashed. Mastercard April 2024',
      'booklet was readable through official web retrieval, while local download returned HTTP 403.',
      'MCCs are compatible examples, not observed merchant assignments. All 23 current v3.1 categories',
      'have crosswalk entries; merchant classes split by evidence, with parent rollup merges and no forced',
      'conversion for `other`. Budget and CRA T2125/T776 views are present for every leaf; context flags',
      'identify business purpose, allocation, current/capital status and invoice contents. T776 excludes',
      'board/lodging; meals have a usual T2125 50% flag with exceptions. No tax arithmetic or filing decisions.', '',
      '### Frozen evaluation', '',
      'City and business groups were assigned before rendering. VAL and TEST have zero assigned group',
      'overlap; reference entries stay in the T4 index. Six correlated variants per sampled source place:',
      'processor, store number, 22/25-character truncation, accent loss and uppercase. Five include available',
      'city/region suffixes; uppercase omits location. These are controlled rendered public names, not real',
      'statement descriptors or a test of merchant label truth. Grouping uses source brand Wikidata IDs',
      'when present, otherwise normalized source brand/name. An additional normalized-name fold guard',
      'keeps identical normalized names apart even when some rows omit brand IDs. Its intersection with',
      'source-brand folds restricts cohort eligibility and can underweight chains. Unobserved real-world',
      'alias links remain a limit. Reported accuracy applies to these explicit sampled cohorts.',
      f"VAL threshold {val['threshold']}, margin {val['margin']}; metrics {val['metrics']}.",
      f"Validation-only fix rounds used: {val['fix_rounds_used']}. Code, DB, taxonomy, split and calibration hashes froze before final inference.",
      'The initial full F: VAL run was interrupted after at least 4,000 descriptors because of slow lookup',
      'throughput; it produced no calibration threshold. One VAL-only storage/cancellation fix followed.',
      f"On the same 128 VAL descriptors: direct F: {storage['direct_f_drive']}; native WSL {storage['native_wsl_replica']}.",
      'The native replica and canonical F: file have identical full-file SHA-256 hashes; diagnostic predictions',
      'are identical. Reads now use the verified replica through an explicit cache manifest checked against',
      'both file identities. Scoring, labels, descriptor splits and targets did not change. Full final VAL',
      'calibration then ran before a single TEST/control evaluation. No further fix rounds were used.',
      'Final TEST/control predictions were scored once. No final error rows were inspected or used for tuning.',
      'The control index excludes held-out IDs with a SQL predicate before candidate LIMIT/scoring, while',
      'retaining immutable truth/provenance and FTS postings in the reference DB. It uses no BM25 corpus',
      'statistics for scoring; locality vocabulary remains public metadata, including held-out cities.',
      final['latency_method']+'.', '',
      actual['T4']+'.', actual['T5']+'.', actual['T6']+'.', '',
      'A bounded 60,000-row public categorizer reference export is also generated using separate training',
      'city/business groups, preserving source licenses and label origins. No categorizer model was trained.', '',
      f"The export covers all {len(generation['l3_place_counts'])} eligible observed L3 place classes; {len(generation['unrepresented_contract_leaves'])} contract leaves have no exported rows (including transaction-only and excluded reference-destination classes).",
      'Every unrepresented leaf and excluded reference-only class is listed in reports/generation.json.', '',
      '### Artifacts and resources', '',
      f"Acquisition: 121.434 s. Final build: {build['elapsed_seconds']:.3f} s (publication copy/hash time excluded).",
      'DuckDB: four threads, 6 GB memory limit, 40 GB spill limit. At most two heavy processes;',
      'build/latency phases ran alone, while the descriptor sampler and reference exporter ran concurrently.',
      'The initial NTFS SQLite writer was interrupted for throughput and preserved under attempts/initial-ntfs.',
      'Final SQLite was built on WSL local storage, then copied to F: with matching SHA-256 before publication.',
      'The final view-contract metadata stamp on F: checked exact source-to-L3 mapping equality and updated',
      'the contract reference before calibration. Final hashes include that stamp. The VAL storage fix',
      'upgraded WSL staging to an identical stamped snapshot, verified by full SHA-256 equality.',
      'Large F: artifacts are hashed once with Windows Get-FileHash after their last write; subsequent stages',
      'reuse that digest only under unchanged size/mtime/ctime/inode/device metadata, recorded in reports/checksums.json.',
      'This is an immutable-artifact workflow assumption, not protection against adversarial metadata-preserving mutation.',
      'Installed into the authorized venv with uv pip (pip module absent): DuckDB 2.0.0, RapidFuzz 3.14.6,',
      'pypdf 6.21.3. PyArrow 26.0.0 and PyYAML 6.0.3 were already present. Package inventories are local.', '',
      '| Artifact under output root | SHA-256 |','|---|---|']
    body += [f'| `{n}` | `{h}` |' for n,h in hashes.items()]
    body += ['', '## 10. Expected vs actual','']+table+['',
      'T1 fails because the direct latest FSQ source could not be acquired without a gated login/token.',
      'Any other failing row remains a failed registered gate; no target was revised.', '',
      '## 11. Deviations and follow-ups','',
      '- Direct FSQ source stopped at its documented gate; no alternate route was used. Direct cross-source dedup is therefore unmeasured.',
      '- Unknown-status places excluded; this sacrifices most Canadian source coverage to preserve the open-only contract.',
      '- Public Overture category CSV snapshot is September 2026; October places use its mapped labels or explicitly remain unmapped.',
      '- Local Mastercard download returned 403; CRA direct downloads timed out. Their official pages were read through web retrieval; no gated access was bypassed.',
      '- Group-based control removal may overshoot exactly 10% by the indivisible final group; the actual fraction is reported.',
      '- The slow initial SQLite attempt was preserved, then rebuilt on WSL storage from the same materialized source/prepared rows. Native staging also remains local.',
      '- A completed native build was recovered from committed SQLite metadata after interrupting only its slow DrvFS publication copy. Windows-native copying/hash verification replaced that transport; no row construction reran.',
      '- The control removes places from the searchable candidate set rather than deleting immutable truth records or physical FTS postings; its predicate precedes LIMIT and scoring.',
      '- One VAL-only fix uses a byte-identical native WSL replica to avoid measured DrvFS query overhead. T6 is measured on that replica, not direct F: I/O; its additional disk cost equals the canonical DB size. The 128-row direct-F: diagnostic is reported separately.',
      '- Future work requires source permissions/access decisions and new preregistration. These public rendered metrics do not establish private-statement accuracy or tax suitability.', '']
    plan=WORK/PLAN
    old=plan.read_text(encoding='utf-8')
    prefix=old.split('## 9. Results (filled after execution)')[0].replace('- Status: ready','- Status: failed')
    new=prefix+'\n'.join(body)
    def section5(s: str) -> str:return s.split('## 5.')[1].split('## 6.')[0]
    baseline=subprocess.check_output(['/mnt/c/Program Files/Git/cmd/git.exe','-C',
      'F:/projects/finance-models-places-work','show',REGISTRATION+':'+PLAN]).decode()
    if section5(new)!=section5(baseline):raise ValueError('section 5 changed')
    plan.write_text(new,encoding='utf-8')
    index=WORK/'planning/plans/README.md'
    line='| 2026-10-27 | [Places reference database and taxonomy v2](2026-10-27-places-reference-taxonomy.md) | failed |'
    if line not in index.read_text():index.write_text(index.read_text().rstrip()+'\n'+line+'\n',encoding='utf-8')
    models=WORK/'docs/models.md'
    text=models.read_text()
    status='\n\nPlaces reference experiment status (2026-10-27): '+ '; '.join(k+' '+('PASS' if v else 'FAIL') for k,v in verdicts.items())+'. '+actual['T3']+'. '+actual['T4']+'. '+actual['T6']+'. Direct latest FSQ remains gated; Canadian coverage is limited by unknown operating status. See the linked plan for frozen metrics, hashes and limitations. No new categorizer model was trained.\n'
    if 'Places reference experiment status' not in text:models.write_text(text.rstrip()+status,encoding='utf-8')
    notes=['# Places reference handoff','',f'Registration: {REGISTRATION}; results commit recorded by final handoff.',
      'Output root: F:/projects/finance-models-data/reference/places/.','']+table+['',
      'Source versions/licenses: Overture '+build['version']+' (record-level CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0); direct FSQ gated; catpatch3 NSI BSD-3-Clause + Wikidata CC0-1.0.',
      f"Taxonomy {tax['l1']}/{tax['l2']}/{tax['l3']}; VAL threshold {val['threshold']}, margin {val['margin']}.",
      'Lookup: places_lookup.py DATABASE DESCRIPTOR. Default lookup reads adjacent places_v1.lookup.json calibration.',
      'places_v1.cache.json binds a byte-identical native WSL replica; T6 uses it and requires the extra same-size disk copy. Direct F: diagnostic p95 was '+str(storage['direct_f_drive']['p95_ms'])+' ms on 128 VAL rows.',
      'If either file identity changes, cache loading fails closed. Reverify/rebind the cache, or explicitly remove the cache sidecar to use direct F: reads; the latter has no <=20 ms claim.',
      'Chain layer is available as PlacesLookup.chain(), separately from exact place identity.',
      'Raw, SQLite, generated categorizer reference and evaluation files stay outside the code repository.',
      'All places_*.py files remain uncommitted. No private files, full-project checks or unit tests were used.',
      'Construction fixes: DuckDB 2.0 relation view binding/lambda syntax; tax context corrections; native SQLite staging after measured NTFS throughput.',
      'No changes were made based on final errors. Full report and deviations are in the preregistered plan.', '',
      'Artifact SHA-256 values:', '']+[f'- {n}: `{h}`' for n,h in hashes.items()]
    (HERE/'PLACES_NOTES.md').write_text('\n'.join(notes)+'\n',encoding='utf-8')
    print(json.dumps({'verdicts':verdicts,'actual':actual,'hashes':hashes},indent=2),flush=True)

if __name__=='__main__':main()
