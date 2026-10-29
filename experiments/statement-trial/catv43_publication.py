"""Draft authorized results docs; Git commit/push uses the Windows publication worktree."""
from pathlib import Path
import csv
import hashlib
import json
import platform
import sys

BASE=Path('F:/projects') if platform.system()=='Windows' else Path('/mnt/f/projects')
WT=BASE/'fml-catv43-publication'
DATA=BASE/'finance-models-data/synthetic/categorizer-v4.3'
REL='planning/plans/2026-10-28-categorizer-dataset-v4-3.md'
REG='457b5158f18679b5466f1baee09a5355778a831d'

def read(name: str) -> dict:
    return json.loads((DATA/'reports'/name).read_text(encoding='utf-8'))

def section5(raw: bytes) -> bytes:
    return raw.split(b'## 5.',1)[1].split(b'## 6.',1)[0]

def append(path: Path,text: str) -> dict:
    before=path.read_bytes()
    with path.open('ab') as f:f.write(text.encode('utf-8'))
    assert path.read_bytes().startswith(before)
    return {'preserved_prefix_bytes':len(before),'prefix_sha256':hashlib.sha256(before).hexdigest()}

def main() -> None:
    q=read('quality.json');a=read('readback_audit.json');p=read('precision_audit.json');extra=read('v43_audit.json')
    sample=read('precision_sample_receipt.json');review=read('self_review.json');rep=read('reproducibility.json');b=read('baselines.json')
    path=WT/REL;text=path.read_text(encoding='utf-8');registered=text.encode()
    if 'Pending.' not in text.split('## 9.')[1]:raise ValueError('results already drafted')
    cov=p['coverage'];statuses='; '.join(k+' '+v['status'] for k,v in q['gates'].items())
    lines=['## 9. Results (filled after execution)','',
      '**Not accepted: R6b pending independent review.** '+statuses+'.','',
      f'Registration `{REG}` pushed before implementation/build. Output: `F:/projects/finance-models-data/synthetic/categorizer-v4.3/`. Seed 202610277; identity-assignment lineage 202610274. V4.2 untouched; experiment scripts and notes uncommitted. Python 3.12.14 in existing WSL venv, four native threads. Our heavy jobs ran serially alongside the sibling LLM build, keeping the two-heavy-process cap. No new tests, full-project validation, private data, PDF/OCR, services, dependency changes or production model.','',
      f"Built {a['rows']:,} rows; physical merchant rows {a['physical_merchant_rows']:,} from {a['selected_source_places']:,} accepted source parents. Explicit digital, sourced biller/transport and government/financial events are counted separately in local reports. Ten physical descriptor designs, max emitted {extra['max_emitted_per_place']}/place and {extra['max_emitted_per_physical_chain']}/physical chain. New provider families share a 2000-event cap; inherited v4.2 digital/fare provider populations above that cap are preserved and receive no additions. Repeated events are not independent merchants.",'',
      '| Split | Rows |','|---|---:|']
    for s,n in q['rows_per_split'].items():lines.append(f'| {s} | {n} |')
    lines+=['','| Acceptance path | Merchant rows |','|---|---:|']
    for k,n in p['acceptance_path_rows'].items():lines.append(f'| {k} | {n} |')
    lines+=['',f"Accepted-source L3s at >=200 train rows: {cov['at_200']}/{cov['accepted_source_l3']} ({cov['fraction']:.4%}); thin `{json.dumps(cov['thin'],sort_keys=True)}`. Literal v4.1 denominator: {cov['literal_v41_at_200']}/{cov['literal_v41_source_denominator']}. Full retained/absent lists: `reports/precision_audit.json`. Formerly empty leaves now have train counts `{json.dumps(extra['thin_recovery_train_rows'],sort_keys=True)}`.",'',
      '### Baselines','',
      'Full-population train-only lookup; unchanged capped character TF-IDF/logistic and shuffled-label control: 120k train/10k per evaluation split, char 3-5, 20k features, liblinear one-vs-rest, no search and no saved model. Macro values average recalls over observed truth categories, including zero recall. These differing synthetic populations are not matched real-bank performance. All five evaluation slices are content-informed development diagnostics after a prior Q6 review; untouched-final-holdout status is invalidated.','',
      '| Split | Model | v4.2 L3 row / macro; L2 row / macro | v4.3 L3 row / macro; L2 row / macro |','|---|---|---|---|']
    for r in csv.DictReader((DATA/'reports/baseline_comparison.csv').open(encoding='utf-8')):
        def scores(v: str) -> str:
            return ' / '.join(f"{float(r[v+'_'+m]):.6f}" for m in ('accuracy_l3','macro_l3'))+'; '+' / '.join(f"{float(r[v+'_'+m]):.6f}" for m in ('accuracy_l2','macro_l2'))
        lines.append(f"| {r['split']} | {r['model']} | {scores('v42')} | {scores('v43')} |")
    lines+=['',f"Train majority {b['majority']['train']['rate']:.6f}. Split population majorities, sample hashes, shuffle results, warnings and resource measurements are in `reports/baselines.json`.",'',
      '### Review and provenance','',
      f"Independent precision sample: {sample['rows']} merchant events, 50/split, seed {sample['seed']} plus split ordinal; `F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/precision_sample.jsonl`, SHA-256 `{sample['sha256']}`. Includes amount/currency and provenance. Implementation agent did not read or judge it. Parent independent reviewer must measure <=3% wrong; pending is not PASS.",'',
      f"Final separate Q6 informational self-review: {len(review['unrealistic'])}/{review['sample_rows']} ({review['unrealistic_rate']:.4%}) flagged; all 240 separate rows actually read, reasons recorded in `reports/self_review.json`. No changes follow this final draw. A prior Q6 draw prompted disclosed policy corrections and invalidated untouched holdout status; neither self-review is independent label precision.",'',
      f"Independent deterministic 1% rerender: {sum(rep['subset_counts'].values())} rows, {len(rep['first'])} shard hashes, identical={rep['identical']}. New transport and price URLs/retrieval date (2026-10-28) are in `contracts/transport_providers.json` and `contracts/merchant_amounts.json`. Biller sources/attribution and inherited Overture/NSI/Wikidata/aggregate receipts remain in `sources.json` and the inherited contracts. Only public identity facts and numeric prices recorded; no website prose or private content redistributed.",'',
      '## 10. Expected vs actual','','| Gate | Expected | Actual | Verdict |','|---|---|---|---|']
    for k,v in q['gates'].items():lines.append('| '+k+' | '+v['target'].replace('|','/')+' | '+json.dumps(v['value'],ensure_ascii=False).replace('|','/')+' | '+v['status']+' |')
    lines+=['','## 11. Deviations and follow-ups','',
      '- Source-only preflight attempt 1 found a Rogers retail/biller identity conflict and utility dilution below R1 tolerance. Before any emitted shard or scoring, incompatible Rogers retail sources were dropped and repeat allocations compressed to 0.90 with source/coverage floors. This preserves target weights, source partitions and price/label evidence. Attempt 1 is archived outside the release; final preflight had no identity/group/veto errors and all frequency forecasts within tolerance.',
      '- A partial render was interrupted by KeyboardInterrupt after 25,000 source parents. The interrupted output/index are archived outside the release; no completed build, baseline or review sample existed. The clean restart preserves exact frozen parents and source selection. Before restarting, source review clarified subscription billing geography against the recorded tax scenario and changed new taxi/parking/toll provenance from the inherited public-fare marker to an explicit sourced-transport marker. Code hashes were resnapshotted before the clean render; these metadata corrections were not prompted by final scores or sample content.',
      '- A further source-only coverage check found that omitting AWS for the one-L3 Amazon policy left cloud_hosting with DigitalOcean in evaluation only. The partial restart was stopped before completed metrics/samples. Added 2000 sourced Akamai/Linode Nanode full-month USD 5.00 recipes in a previously unbound whole provider identity, using free-provider train-coverage stratification; existing physical/DigitalOcean owners were not moved. Public price source and cap are recorded in subscription_providers.json and merchant_amounts.json. A console interruption during this metadata-only freeze was recovered from the intact archived parents; final writes use staging and atomic replacement. Final source preflight and all rendering then restarted in a detached bounded controller. No baseline or review-sample outcome prompted the correction.',
      '- The detached Linux controller was also interrupted with KeyboardInterrupt. Its partial artifacts were archived as categorizer-v4.3-shared-console-interruption. The final run used a separate hidden Windows wsl.exe process with the same frozen parents/contracts and serial four-thread jobs; no data policy changed for that restart. Console isolation is an operational workaround, not a new permission or application-validation claim.',
      '- Protocol deviation: the prior 240-row Q6 review (10 plausibility flags) prompted corrections to known flaw families rather than leaving them unresolved. Generalized FOODS-only retail vetoes, compound generic/ambiguous brand names, retailer repair tenants, print/packaging specificity, major-city/province contradictions and authored name-only fast-food identities were frozen for the final rebuild. Shared brand components with incompatible inherited split owners are dropped, not migrated. A recovered brand had a minimum ten-design budget above 2000; deterministic source-parent selection caps each chain at 200 parents before repeat allocation. The registered section 5 is unchanged, but the earlier no-content-informed-tuning procedure was not followed: all five evaluation slices are development diagnostics and cannot be claimed as untouched final holdouts. Parent independent R6b sample remains unjudged. See development_review_receipt.json and archived prior self_review.json.',
      '- Prior full readback found 16773 out-of-range transport/delivery rows before a completed baseline fit. Final L3 tables explicitly cover parking/fare/toll ticket and delivery-total unions; smoothie/juice tickets also cover the delivery minimum. A final amount guard runs after all overrides. Bounded constructor diagnostics and full readback enforce these contracts before final baselines; this is a material correction, not a waived gate.',
      '- A second Q6 development draw (240 actually read, seven flags) prompted 316 source-only exclusions: generic farmer-market names, street/cardinal forms, city-only names, unidentified compound locations without keyword/registered-alias evidence, and instruction providers mislabeled as attractions. A third draw flagged three concerns and prompted another 52 exclusions through all-338-leaf generic-name checks, Bitcoin/crypto ATM tenant vetoes, and positive warehouse-membership evidence. Total across these two passes: 368 source parents. Retained labels and event counts are unchanged. Retained row bodies are read from hash-verified provisional shards; every row is rescored against a rebuilt train-only index, and the 1% subset is independently reconstructed from the final frozen parents. No baseline scores were used to choose exclusions. No independent precision draw was read or judged. The final self-review is a separate draw after this curation.',
      '- The inherited 338-leaf taxonomy has no dedicated jewellery-store, liquor-store or billiards leaf. Specific evidence is retained; supported destinations are specialty_store for jewellery/liquor and gaming_venue for billiards. This removes apparel/groceries/fitness collapses without inventing taxonomy support. Chain identity canonicalization uses specific brand evidence, then brand-map evidence, then unweighted parent majority before augmentation.',
      '- Vehicle dealers are dropped. FOODS corporate/wholesale, landmark/generic/institutional pharmacy/custom-printing and additional known keyword ambiguities have ordered veto/relabel counts, including zero counts. Resto lounges become restaurant; burger bars become bar. `reports/v43_audit.json` has per-rule counts and full-population surviving-pattern results.',
      '- Exact subscription points use provider/plan/currency and explicit fictional tax scenarios, Decimal rounding and the 2026-10-28 snapshot transaction date. No historical price or universal tax assertion. CAD Kindle could not be confirmed on the public Canadian page; Kindle recipes use confirmed USD, and DigitalOcean bills USD without invented conversion. AWS is omitted to give Amazon one L3. Adobe CAD Photography price came from the official indexed public pricing page. Delivery floors are authored plausible order totals, not claimed mandatory platform policies; other ticket bands and transport fares remain explicitly fictional.',
      '- PG&E/Con Edison gas bills are omitted to give each provider one L3. Equivalent explicitly ELECTRIC events replace them within the inherited family budget and split; no gas-labelled electric events. All utility/telecom/insurance rows still require the sourced authored biller list. Legacy authored digital/fare populations above 2000 events/provider are inherited exceptions to the new-family cap; no such provider is augmented.',
      '- Descriptors truncate on whitespace boundaries while retaining complete hyphenated tokens; a visible separator distinguishes name from locality. Trademark junk removed. Former informational review concerns about ATM denominations, coffee-equipment rental and guitar-build workshops were also addressed before final data generation.',
      '- Precision remains weak supervision; no automatic invariant or self-review makes it human gold. R6b remains pending with the parent. Any Q6 concerns are reported without retuning final data. No claimed real-bank accuracy or approved production training.',
      '',f"Registered section 5 UTF-8 SHA-256: `{hashlib.sha256(section5(registered)).hexdigest()}`."]
    final=text.split('## 9.')[0]+'\n'.join(lines)+'\n'
    final=final.replace('- Status: registered','- Status: results recorded; R6b pending independent review')
    assert section5(final.encode())==section5(registered)
    path.write_text(final,encoding='utf-8',newline='\n')
    entry=f"\n\n### 2026-10-28: categorizer v4.3 known-flaw corrections\n- **What:** Built {a['rows']:,} fictional transaction rows; {cov['at_200']}/{cov['accepted_source_l3']} accepted-source L3s reach 200 train rows. Added sourced transport, consistent chain L3s, specificity/veto rules, exact subscription points and safe truncation.\n- **Outcome:** {statuses}. Independent 300-row precision verdict pending (<=3% wrong required); separate self-review {len(review['unrealistic'])}/240.\n- **Links:** registration `{REG}`; [v4.3 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-3.md); local `F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/quality.json`. V4.2 untouched; no private content or production model.\n"
    receipts={'notebook/timeline.md':append(WT/'notebook/timeline.md',entry)}
    lesson=f"\n- **2026-10-28 v4.3 source capacity and merchant semantics.** Source-only identity/frequency preflight caught conflicting Rogers retail/biller labels and utility dilution before rendering. Whole-identity labels, source/coverage-floor-aware repeat compression, sourced transport and exact subscription scenarios give measured automatic gates; former empty leaves now have `{json.dumps(extra['thin_recovery_train_rows'],sort_keys=True)}` train rows. Independent R6b is still pending; repeated synthetic rows and automated checks do not prove label precision. See [v4.3 results](../planning/plans/2026-10-28-categorizer-dataset-v4-3.md).\n"
    lesson+='\n  Prior Q6 content informed universal source fixes, invalidating untouched-final-holdout status for all five evaluation slices. Final comparisons are development diagnostics; independent R6b precision remains pending.\n'
    receipts['notebook/what-failed.md']=append(WT/'notebook/what-failed.md',lesson)
    (DATA/'reports/publication_draft.json').write_text(json.dumps({'registration':REG,'section5_sha256':hashlib.sha256(section5(registered)).hexdigest(),
      'notebook_append_receipts':receipts,'authorized_paths':[REL,*receipts]},indent=2)+'\n',encoding='utf-8')
    print('Drafted plan sections 9-11 and append-only notebook entries; section 5 identical.',flush=True)

if __name__=='__main__':main()
