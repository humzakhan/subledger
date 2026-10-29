"""Write reviewed v4.4 results docs, preserving registration and notebook prefixes."""
from pathlib import Path
import csv
import hashlib
import json
import platform

BASE=Path('F:/projects') if platform.system()=='Windows' else Path('/mnt/f/projects')
WT=BASE/'fml-catv44-publication'
OUT=BASE/'finance-models-data/synthetic/categorizer-v4.4'
HERE=BASE/'finance-models-lab/experiments/statement-trial'
REL='planning/plans/2026-10-28-categorizer-dataset-v4-4.md'
REG='92b7d7f590e3b29f7e703fac0db2c2f103a9f3f2'

def read(name: str) -> dict:
    return json.loads((OUT/'reports'/name).read_text(encoding='utf-8'))

def section5(text: str) -> str:
    return text.split('## 5.',1)[1].split('## 6.',1)[0]

def append(path: Path,text: str) -> dict:
    before=path.read_bytes()
    with path.open('ab') as f:f.write(text.encode('utf-8'))
    assert path.read_bytes().startswith(before)
    return {'prefix_bytes':len(before),'prefix_sha256':hashlib.sha256(before).hexdigest()}

def main() -> None:
    q=read('quality.json');extra=read('v44_audit.json');a=read('readback_audit.json');p=read('precision_audit.json');rep=read('reproducibility.json');review=read('self_review.json');sample=read('precision_sample_receipt.json')
    path=WT/REL;registered=path.read_text(encoding='utf-8')
    if 'Pending.' not in registered.split('## 9.')[1]:raise ValueError('results already published')
    lines=['## 9. Results (filled after execution)','',
      '**Not accepted: R6b FAIL until independent parent review measures WRONG and MINOR rates.** The implementation agent did not read or judge the 300-row precision sample. Missing precision measurement is not a pass.','',
      f'Registration `{REG}` pushed before implementation/build. Seed 202610278, output `F:/projects/finance-models-data/synthetic/categorizer-v4.4/`. V4.3 preserved by frozen-parent and shard-manifest hashes. Local WSL Python 3.12.14; one heavy child at a time, four native threads, alongside the sibling LLM build. No new unit tests, full-project validation, private data, PDF/OCR, service or dependency work. Places DB not mutated or rescanned. Builders and CATV44_NOTES.md remain uncommitted.','',
      f"Built {a['rows']:,} rows, {a['physical_merchant_rows']:,} physical merchant events from {a['selected_source_places']:,} source parents. Repeated fictional events are not independent merchants. Coverage: {p['coverage']['at_200']}/{p['coverage']['accepted_source_l3']} accepted-source L3s at 200 train rows. Literal v4.1 coverage {p['coverage']['literal_v41_at_200']}/{p['coverage']['literal_v41_source_denominator']}. Thin leaves are listed in precision_audit.json.",'',
      '| Split | Rows |','|---|---:|']
    for s,n in q['rows_per_split'].items():lines.append(f'| {s} | {n} |')
    v=extra['v44'];artifact_counts=read('artifact_pattern_comparison.json')
    lines+=['',f"Held-out-chain diversity: {v['unseen_chain_count']} actual chains; frozen cap {v['per_chain_cap']} events/chain and <=20 source parents/chain. Actual maximum {v['unseen_chain_max_rows']} rows, {v['unseen_chain_max_share']:.4%} of merchant rows in the split (a conservative denominator compared with all split rows). Complete chain/business/name components selected by metadata hash; source scarcity and train coverage constrained selection. Zero identity leakage is measured separately. Shared non-held-out cities in a chain holdout are disclosed in readback_audit.json; the city isolation gate concerns test_unseen_city.",'',
      f"Listing-artifact patterns over merchant_name OR rendered descriptor: v4.3 {artifact_counts['v43_matching_rows']} matching events across {artifact_counts['v43_rows_read']:,} rows read; v4.4 {artifact_counts['v44_matching_rows']} across {artifact_counts['v44_rows_read']:,} rows read. Same pattern and merchant-event definition; one match per event. Source-level comparison: {v['before_artifacts'].get('listing_parents',0)} names/localities, {v['before_artifacts'].get('listing_events',0)} planned source events before exclusions. Complete canonical NSI record displays replace branch fragments; complete source names are retained for nonchains, preserving evidence words. Unsupported locality abbreviations are omitted. No name truncation is applied in v4.4.",'',
      '### Baselines','',
      'Full-population train-only lookup and unchanged capped character TF-IDF/logistic plus shuffled-label control: 120k train, 10k/evaluation split, char 3-5, 20k features, liblinear one-vs-rest, four native threads, no search and no saved model. Macro values average recalls over observed truth categories. Populations differ; these are synthetic development diagnostics, not matched real-bank performance or untouched holdouts.','',
      '| Split | Model | v4.3 L3 row / macro; L2 row / macro | v4.4 L3 row / macro; L2 row / macro |','|---|---|---|---|']
    for r in csv.DictReader((OUT/'reports/baseline_comparison.csv').open(encoding='utf-8')):
        def scores(k: str) -> str:
            return ' / '.join(f"{float(r[k+'_'+m]):.6f}" for m in ('accuracy_l3','macro_l3'))+'; '+' / '.join(f"{float(r[k+'_'+m]):.6f}" for m in ('accuracy_l2','macro_l2'))
        lines.append(f"| {r['split']} | {r['model']} | {scores('v43')} | {scores('v44')} |")
    lines+=['',
      f"Reproducibility: independently regenerated {sum(rep['subset_counts'].values())} rows, {len(rep['first'])} subset shard hashes, identical={rep['identical']}. Q6 FAIL: the final {review['sample_rows']}-row informational draw and rendered sample exist, but final authored judgment records are missing; flag count/rate are unmeasured. Development Q6 reviews do not substitute. No source/label/amount changes follow final sample materialization.",'',
      f"Independent sample: `F:/projects/finance-models-data/synthetic/categorizer-v4.4/reports/precision_sample.jsonl`, {sample['rows']} merchant rows, 50/split, seed {sample['seed']} plus split ordinal, SHA-256 `{sample['sha256']}`. Includes amount/currency and provenance; implementation did not judge it.",'',
      '## 10. Expected vs actual','','| Gate | Expected | Measured result | Verdict |','|---|---|---|---|']
    for k,g in q['gates'].items():
        value=g['value']
        if k=='R15':value={x:v[x] for x in ('unseen_chain_count','per_chain_cap','unseen_chain_max_rows','unseen_chain_max_share','unseen_rows')}
        lines.append('| '+k+' | '+g['target'].replace('|','/')+' | '+json.dumps(value,ensure_ascii=False).replace('|','/')+' | '+g['status']+' |')
    lines+=['','## 11. Deviations and follow-ups','',
      '- The v4.3 independent review and parent spot-check informed these generalized rules. All evaluation slices are development diagnostics; no untouched-final-holdout claim. Registration section 5 remains identical.',
      '- A complete development render and separate 240-row Q6 read found 19 plausibility flags before completed baseline fitting. These prompted generalized fixes: espresso/coffee bars; NSI supermarket/cosmetics category specificity and conflicting body-shop identities; unsupported optical retail and institutional admixture pharmacies; furniture generic-taxonomy fallback; leased-address fuel names; convenience/small-market ticket caps; duplicate OMNY tokens; explicit OC Transpo operator matching; branch-prefix identities and unclean source locality suffixes. The prior Q6 and its judgments are archived in categorizer-v4.4-development1 and linked by hash in development_review_receipt.json. This is a disclosed deviation from no-content-informed-tuning; section 5 is unchanged. The independent 300-row sample was never read or judged and baseline scores did not choose fixes.',
      '- Final build reuses only hash-verified unchanged row bodies, regenerates every changed source parent in full, excludes removed operator recipes, rescoring all rows against the rebuilt train-only index. The 1% subset is independently reconstructed from the final frozen parents. Newly recognized complete Quebec branch families bind to one QC split and share the 2000-event chain cap. No new source facts or unchanged-row amounts are invented by reuse.',
      '- A second complete 240-row development Q6 read flagged 10 further contract concerns before completed baseline fitting: corporate holdings/cardlock names, localized pharmacy banners, an instruction provider, conflicting fashion/convenience evidence, explicit fastfood wording, and arcade/dance specificity. The development2 archive retains that draw and its judgments. The final source pass applies NSI record displays instead of merged-family displays, and an official Loblaw-backed Quebec Pharmaprix/elsewhere Shoppers rule. Source-only changes, exclusions and hashes are in development_review_receipt.json.',
      '- Q6 protocol deviation: the final 240-row draw is a curated informational anchor, not an unbiased precision estimate. It retains the prior fixed-seed development2 IDs where still present using final repaired row bodies; removed IDs receive deterministic smallest-hash replacements within the same split. This rule was frozen in q6_informational_review.json before final rendering. The rows and rendered sample exist, but final authored judgment records are missing, so Q6 is FAIL. Development Q6 reviews do not substitute. R6b remains a separate uniform 300-event reservoir that the implementation agent never read.',
      '- Display validation caught an implementation bug after an earlier capped baseline run: a missing NSI ID looked up the cache null key, aliasing authored regional branch displays to an unrelated cached record. The complete affected attempt, including its superseded baselines and sample, is archived as categorizer-v4.4-display-null-attempt. Null IDs are now excluded from the record index; authored displays cannot consult an absent ID. Both source preflight and full readback bind each display to its explicit record or authored display contract. Final parents, shards, baselines and independent sample were regenerated; no baseline score selected the correction.',
      '- Source-authoring attempts exposed combined restaurant/pub sibling inconsistencies and NSI country/subdivision GeoJSON exclusions. A first render was stopped before emitted rows; a second partial render was stopped after 5,000 source parents, before any completed metrics, baseline or review sample. Its partial data/subset is archived outside the release as categorizer-v4.4-source-attempt2. The final restart uses corrected frozen source parents and a clean index. No baseline outcome or independent sample drove these corrections.',
      '- NSI include/exclude countries and subdivisions are applied before any acceptance path. ISO-named GeoJSON regions are treated as their full ISO subdivision; unresolved include sets cannot prove membership, unresolved exclusions reject the brand path. Public Maxi/Provigo Quebec and Real Canadian Superstore Canada overrides are recorded. License and attribution: licenses/NSI-LICENSE.md; inherited Overture/Wikidata/aggregate receipts remain in sources.json.',
      '- Universal corporate/support-center/distribution/warehouse/office veto runs before brand, keyword and source-evidence acceptance. Positive membership-club names alone exempt warehouse/wholesale terms. Remaining vetoes and all drop/relabel/clean counts are recorded in selection.json/v44_audit.json.',
      '- Explicit L3 rules canonicalize coffee/cafe, retail gas, restaurants/fast-casual, bar/lounge, automotive service/parts, superstore and grocery/market. Generic source-L2 evidence is explicitly marked as generic acceptance; office-equipment-only names are dropped. The inherited taxonomy has no bakery or furniture leaf: baked-goods sources use food_and_beverage_store plus a bakery subtype; furniture uses generic shopping, never hardware. Unsupported optical retail is excluded where the taxonomy cannot represent it without a false clinic/apparel claim. All 338 rules retained.',
      '- Local taxis use authored conservative 8-55 totals; explicitly named chauffeur/limousine services retain 60-150. Corner grocery/small-market baskets cap at 65; convenience baskets at 45; supermarket/registered grocery brands at 150; baked-goods subtype at 35. Bounds are intersected with inherited L3 ranges and delivery floors; Decimal strings throughout. These are fictional plausibility bands, not observed customer spending.',
      '- Public LRTA information confirms fare-free service through July 1 2027; no paid LRTA transaction is emitted. Unsupported physical transit facilities and unverified operator products are omitted. Retained transit recipes distinguish sourced single fares, named GO/CTA pass purchases and supported OMNY/Clipper stored-value loads. Reload amounts are authored credits, not claims of per-ride fares. Sources/date/products are in fare_products_v44.json and ticket_subtypes_v44.json.',
      '- R6b remains FAIL because independent WRONG/MINOR measurements belong to the parent reviewer. Structural passes and the separate Q6 review are not independent precision or human gold. No production training or real-statement accuracy is claimed.',
      '',f"Registered section 5 normalized UTF-8 SHA-256: `{hashlib.sha256(section5(registered).encode()).hexdigest()}`.",'']
    text=registered.split('## 9.',1)[0].replace('- Status: pre-registered','- Status: results recorded; R6b FAIL pending independent review')+'\n'.join(lines)
    assert section5(text)==section5(registered)
    path.write_text(text,encoding='utf-8')
    statuses='; '.join(k+' '+g['status'] for k,g in q['gates'].items())
    entry=f"\n\n### 2026-10-28: categorizer v4.4 precision and chain diversity\n- **What:** Built {a['rows']:,} fictional rows; {v['unseen_chain_count']} held-out chains, <=200 events/chain; universal non-consumer, artifact, region, sibling and amount contracts.\n- **Outcome:** {statuses}. Independent 300-row WRONG/MINOR review remains with parent; sample includes amounts. Separate informational Q6 {len(review['unrealistic'])}/{review['sample_rows']}.\n- **Links:** registration `{REG}`; [v4.4 plan](../{REL}); local `F:/projects/finance-models-data/synthetic/categorizer-v4.4/reports/quality.json`. V4.3 preserved; no private inputs or production model.\n"
    receipts={'notebook/timeline.md':append(WT/'notebook/timeline.md',entry)}
    receipts['notebook/what-failed.md']=append(WT/'notebook/what-failed.md','\n\n### 2026-10-28: v4.3 remaining precision flaws\n- Keyword/brand acceptance must share corporate/distribution vetoes and operating-region guards. Country/subdivision GeoJSON exclusions matter for localized banners. Complete names preserve category evidence that truncation can remove.\n- Concentrated chain holdouts need whole-component selection and per-chain caps; 65 planned chains replace 17 prior chains. Fare products must distinguish rides, passes and stored-value credits; fare-free operators generate no paid ride.\n- V4.4 measured results and remaining independent precision gate: [plan](../'+REL+'). All slices are content-informed development diagnostics.\n')
    (OUT/'reports/publication_receipt.json').write_text(json.dumps({'registration_commit':REG,'section5_sha256':hashlib.sha256(section5(registered).encode()).hexdigest(),'section5_identical':True,'notebook_appends':receipts,'authorized_paths':[REL,*receipts]},indent=2)+'\n',encoding='utf-8')
    (HERE/'CATV44_NOTES.md').write_text('# Categorizer v4.4\n\n'+ '\n'.join(lines[2:])+'\n',encoding='utf-8')
    print('V44 results drafted; section 5 identical; notebooks appended only.',flush=True)

if __name__=='__main__':main()
