"""Author only the authorized main plan results and append-only notebook entries."""
from catv41_common import *
import subprocess

WT=Path('/mnt/f/projects/fml-catv41-publication')
REL='planning/plans/2026-10-27-categorizer-dataset-v4-1.md'
REG='f5a7046'

def section5(raw: bytes) -> bytes:
    return raw.split(b'## 5.',1)[1].split(b'## 6.',1)[0]

def append(path: Path,text: str) -> dict:
    before=path.read_bytes()
    with path.open('ab') as f:f.write(text.encode('utf-8'))
    after=path.read_bytes()
    if not after.startswith(before):raise ValueError('append-only violation')
    return {'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':sha(path),'preserved_prefix_bytes':len(before)}

def main():
    q=json.loads((OUT/'reports/quality.json').read_text());a=json.loads((OUT/'reports/readback_audit.json').read_text())
    b=json.loads((OUT/'reports/baselines.json').read_text());sample=json.loads((OUT/'reports/self_review.json').read_text())
    tokens=json.loads((OUT/'reports/tokens.json').read_text());rep=json.loads((OUT/'reports/reproducibility.json').read_text())
    selection=json.loads((OUT/'reports/selection.json').read_text());allocation=json.loads((OUT/'reports/event_allocation.json').read_text())
    registered=subprocess.check_output(['git','-C',str(HERE.parent.parent),'show',REG+':'+REL])
    path=WT/REL
    text=path.read_text(encoding='utf-8')
    if '## 9.' in text:raise RuntimeError('results already authored')
    # Read raw Git bytes and compare normalized working-tree text to avoid PS decoding.
    if section5(text.encode())!=section5(registered):raise ValueError('section 5 differs before results')
    summaries={
      'Q1':q['gates']['Q1']['value'],
      'Q2':f"Keyed train/eval group overlap {sum(v for d in a['train_eval_group_overlaps'].values() for v in d.values())}; physical/remote merchant normalized overlap {sum(a['merchant_descriptor_overlaps'].values())}; generic financial overlaps reported separately",
      'Q3':f"{a['rows']} rows; {sum(a['violations'].values())} violations",
      'Q4':json.dumps(a['shares'],sort_keys=True),
      'Q5':'Full-population lookup; char 120k train/10k eval caps, all row/macro L3 reported; shuffle passes '+str(sum(v['pass'] for v in b['label_shuffle'].values()))+'/5',
      'Q6':f"{sample['sample_rows']} rows actually read, 40 per split; every unrealistic row listed",
      'Q7':f"{sum(rep['subset_counts'].values())} subset rows; {len(rep['first'])} identical shard hashes",
      'Q8':'Datasheet, marginal/joint counts, two aggregate sources with retrieval/licenses, inherited source attribution, floor/drop/token reports',
      'R1':'Maximum absolute relative top-10 L2 deviation '+f"{max(abs(v['relative_deviation']) for v in a['frequency_top10'].values()):.4%}",
      'R2':json.dumps(q['gates']['R2']['value']),
      'R3':f"{a['bookkeeping_rule_rows']}/{a['rows']} rows with rule; 338 contracts; {len(a['uncertain_bookkeeping_l3'])} uncertain leaves listed",
      'R4':f"Maximum {tokens['after']['max_identifier_rows']}/{a['rows']} = {tokens['after']['max_identifier_share']:.6%}; v4 STORE #714 {tokens['before']['max_identifier_rows']} rows ({tokens['before']['max_identifier_share']:.6%})",
      'R5':json.dumps(a['government'],sort_keys=True),
      'R6':f"{len(sample['unrealistic'])}/{sample['sample_rows']} = {sample['unrealistic_rate']:.4%} judged unrealistic",
    }
    lines=['','---','','## 9. Results (filled after execution)','',
      '**Overall '+('PASS' if q['overall_pass'] else 'FAIL')+'.** '+ '; '.join(k+' '+('PASS' if v['pass'] else 'FAIL') for k,v in q['gates'].items())+'.','',
      'Registration `f5a7046` pushed before implementation/build. Output: `F:/projects/finance-models-data/synthetic/categorizer-v4.1/`. Original experiment branch has no new commits; v4 payloads unchanged. Local Python 3.12.14; no new dependencies, unit tests, full-project checks, private data, PDF/OCR or production model. At most two heavy processes, four native threads each.','',
      f"Emitted {a['rows']:,} rows. Physical merchant events {a['physical_merchant_rows']:,} from {a['selected_source_places']:,} selected source places. Unique physical normalized descriptors: `{json.dumps(a['physical_merchant_unique_normalized_descriptors'],sort_keys=True)}`. Event caps: {allocation['max_events_per_place']}/place and {allocation['max_events_per_chain']}/chain. Repeated texts are frequency resampling, not independent businesses.",'',
      '| Split | Rows |','|---|---:|']
    for s in SPLITS:lines.append(f"| {s} | {q['rows_per_split'][s]} |")
    lines+=['','### Frequency targets and actuals','','| L2 | Target share | Actual share | Relative deviation |','|---|---:|---:|---:|']
    for l2,v in a['frequency_top10'].items():lines.append(f"| {l2} | {v['target_share']:.6%} | {v['actual_share']:.6%} | {v['relative_deviation']:+.4%} |")
    lines+=['',f"Floor effect: {selection['floor_added_requested_rows']:,} additional requested train events in source-available strata; allocated and final emitted rows per L3 in `reports/floor_effect.csv`. Thin/missing eligible source leaves: `{json.dumps(a['coverage']['thin'],sort_keys=True)}`. Literal v4 denominator retained for comparison: {a['coverage']['literal_v4_at_200']}/{a['coverage']['literal_v4_denominator']} source leaves at 200 train rows.",'',
      '### Baseline comparison','']
    quality=(OUT/'reports/quality.md').read_text()
    lines.append(quality.split('## Per-row and macro-L3 comparison',1)[1].split('## Top-20',1)[0].strip())
    lines+=['','V4 row scores reproduced exactly with unchanged caps/configuration; new macro measurements saved under v4.1/comparison_v4, with no v4 writes. Character sample seed follows each dataset seed. Macro-L3 averages recalls of truth leaves present in the evaluation sample/population, including zero recalls. Different weighted majority rates and repeated descriptors change per-row denominators; no real-statement accuracy claim. Full L1/L2/L3, shuffle and sample hash reports are local.','',
      '### Source and review receipts','',
      'StatCan SHS 2023: https://www150.statcan.gc.ca/n1/daily-quotidien/250521/dq250521a-eng.htm (retrieved 2026-10-27, Statistics Canada Open Licence). BLS CE 2024 Table A/B: https://www.bls.gov/news.release/cesan.nr0.htm (retrieved 2026-10-27, U.S. government public domain). Spending shares are public aggregates; tickets, fine allocations and context priors are authored assumptions. Periods/populations differ and proxy buckets overlap; not measured L3 transaction counts. Inherited Overture/NSI/Wikidata licenses and hashes remain in sources.json.','',
      f"Per-rule drops: `{json.dumps(selection['dropped'],sort_keys=True)}`. Contradiction rules can overlap; contradiction_any is unique. Confidence >=0.8; missing confidence excluded. Per-L2 processors narrow further for recognized chains/large stores. All 338 bookkeeping contracts have individual IDs; conditional CRA lines/default personal treatment and context/uncertainty notes, not tax advice or independent gold.",'',
      f"Self-review: all 240 sampled rows read by the implementation agent; {len(sample['unrealistic'])} judged unrealistic. See reports/review_sample.md and self_review.json for every row ID/reason. Independent human review is not claimed. {sample['notes']}",'',
      '| Artifact | SHA-256 |','|---|---|']
    for rel in ('frozen_splits.json','sources.json','contracts/l3_weights.csv','contracts/bookkeeping_rules.json','reports/shard_sha256.json','reports/quality.json','reports/baselines.json','reports/baseline_comparison.csv','reports/readback_audit.json','reports/reproducibility.json','reports/self_review.json'):
        lines.append('| '+rel+' | `'+sha(OUT/rel)+'` |')
    lines+=['','## 10. Expected vs actual','','| Gate | Expected | Actual | Verdict |','|---|---|---|---|']
    for k,g in q['gates'].items():lines.append('| '+k+' | '+g['target'].replace('|','/')+' | '+summaries[k].replace('|','/')+' | '+('PASS' if g['pass'] else 'FAIL')+' |')
    lines+=['','## 11. Deviations and follow-ups','',
      '- Source-availability-only preparation added bounded repeated fictional events to the ten visible descriptor profiles (up to 1000 events/place, 2000/chain), rather than pretending additional independent POIs exist. Multiplicities were frozen before rendering or v4.1 scoring. Frequency/floor/source shortfalls are recorded.','- Added explicit remote digital subscription recipes because physical POIs do not represent online billing. These are household-disjoint generic event templates, with no unseen-brand claim; their repeated text is reported separately. R1 includes physical plus remote merchant events; Q4 physical-place geography remains comparable to v4.','- One consolidated pre-baseline integrity correction: broadened denylist to public art/outdoor fields/park-and-ride, removed 640 selected parents, zeroed their weights and renormalized unchanged spending/ticket assumptions; no retained group moved splits. An interrupted partial attempt is retained outside the release root in native WSL staging. A cross-device metadata rename failed and resumed from its checkpoint using copy/move; no additional sampling/tuning pass. Train merchant normalized-text collisions are excluded and counted.','- The registered section 5 is byte-identical to registration. No targets changed. Bookkeeping contracts remain uncertain/context-dependent for many leaves; source labels, municipal/brand aliases and aggregate-to-frequency assumptions need independent human evidence. No real bank statement was opened.','- Final failures remain failures; no final-test error tuning. User review remains necessary before accepting realism or training a production model.','',
      '- Initial actual self-review judged 40/240 unrealistic (16.67%), so the user-required ONE additional VAL/integrity pass followed. Its rules were frozen and hashed before any test sample was read; no test-specific additions. It removes unsupported transit sites/charters, refuge/civic sites, clear supplier/retail/category contradictions, and corrects utility bank-format account types/processors. Explicit public-operator fare events backfill missing payable transit evidence; fictional amount bands are not verified current tariffs. Initial sample/all reasons and diagnostics remain under reports/initial; full initial population is in native staging. This extra pass follows the explicit R6 trigger; no final-sample-driven second pass.','',
      '- The same pre-final-resample integrity phase explicitly groups direct subscription/fare provider families, including AWS/Kindle under Amazon, and honors observed physical group splits. Compatible existing households remain; incompatible fictional households are replaced before augmentation. Unbound provider groups are deterministically stratified for train L3 coverage. Direct lookup knowledge is built from train parents only. Thus remote merchant recipes do not exploit the generic financial-descriptor overlap exception. The earlier generic-template description in section 3 is narrowed by this stricter identity contract.','- Direct identity completion preserves the verified physical index, physical parent/amount/tax/processor contracts and physical prediction pipeline. Full-population lookup counters are updated by exact replacement of every affected direct prediction, checking every legacy financial prediction unchanged and rescoring physical-transit macro components; source full-pass counters and proof are archived. A fresh independent 1% rerender covers the entire final export. See direct_identity_completion.json; this is not a claim that every unchanged physical descriptor was queried a second time after metadata grouping.','',
      'Section 5 raw UTF-8 SHA-256: `'+hashlib.sha256(section5(registered)).hexdigest()+'`.']
    final=text.replace('- Status: registered','- Status: done')+'\n'.join(lines)+'\n'
    final=final.replace('These are household-disjoint generic event templates, with no unseen-brand claim; their repeated text is reported separately.',
      'These use whole provider-family and household groups; all derivatives of a provider stay together, and direct lookup knowledge is train-only.')
    final=final.replace('The earlier generic-template description in section 3 is narrowed by this stricter identity contract.',
      'The initial implementation generic-template treatment is replaced by this stricter identity contract before final resampling.')
    if section5(final.encode())!=section5(registered):raise ValueError('section 5 changed')
    path.write_text(final,encoding='utf-8')
    status='; '.join(k+' '+('PASS' if v['pass'] else 'FAIL') for k,v in q['gates'].items())
    entry=f"\n\n### 2026-10-27: categorizer v4.1 realism repair\n- **What:** Built {a['rows']:,} public-name/fictional rows in a new root; spending/ticket frequency proxy, payable/confidence/contradiction guards, per-L3 bookkeeping, seeded identifiers and {a['government']['all']:,} government payments.\n- **Why:** V4 automatic gates passed despite human realism objections.\n- **Outcome:** {status}. Agent self-review {len(sample['unrealistic'])}/240 unrealistic; not independent human gold. No private data or production training.\n- **Links:** registration `f5a7046`; [v4.1 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-1.md); `F:/projects/finance-models-data/synthetic/categorizer-v4.1/reports/quality.json` (local).\n"
    receipts={'notebook/timeline.md':append(WT/'notebook/timeline.md',entry)}
    which='what-worked.md' if q['overall_pass'] else 'what-failed.md'
    lesson=f"\n- **2026-10-27 v4.1 realism.** {a['rows']:,} rows; {a['government']['all']:,} government payments; self-review {len(sample['unrealistic'])}/240 unrealistic; max store/terminal share {tokens['after']['max_identifier_share']:.6%} versus v4 {tokens['before']['max_identifier_share']:.6%}. Gates: {status}. Source: [v4.1 plan](../planning/plans/2026-10-27-categorizer-dataset-v4-1.md), local quality.json. Lesson: explicit source/payability contracts and actual row review are needed alongside integrity; spending proxies and synthetic scores remain assumptions, not real-statement evidence.\n"
    receipts['notebook/'+which]=append(WT/'notebook'/which,lesson)
    write(OUT/'reports/plan_registration.json',{'registration':REG,'section5_sha256':hashlib.sha256(section5(registered)).hexdigest(),
      'section5_identical':True,'notebook_append_receipts':receipts,'authorized_paths':[REL,*receipts]})
    print('PUBLICATION PATHS',REL,*receipts,flush=True)

if __name__=='__main__':main()
