"""Summarize frozen results honestly; does not tune or regenerate data/models."""
from __future__ import annotations
import json
import shutil
import tarfile
from catv4_common import *

def main() -> None:
    read=lambda n:json.loads((OUT/'reports'/n).read_text())
    coverage=read('coverage.json');audit=read('readback_audit.json');counts=read('counts.json')
    lookup=read('lookup.json');baseline=read('baselines.json');repro=read('reproducibility.json')
    sample=read('review_sample.json');build=read('build.json');fix=read('integrity_fix.json')
    frozen=json.loads((OUT/'frozen_splits.json').read_text());contract=taxonomy()
    # CA/US are exhaustive merchant populations. Derive the US slice exactly
    # from integer sufficient statistics; no new inference or final-error access.
    for split in SPLITS:
        merchant=lookup[split+'|merchant'];ca=lookup.get(split+'|CA',{})
        us={k:v-int(ca.get(k,0)) for k,v in merchant.items() if type(v) is int}
        if us['n']:
            us.update({f'accuracy_{level}':us[f'correct_{level}']/us['n'] for level in ('l1','l2','l3')})
            us['coverage']=us['covered']/us['n']
            us['precision_l3']=us['correct_l3']/us['covered'] if us['covered'] else None
            us['derivation']='merchant minus CA integer counts; exhaustive CA/US source'
            lookup[split+'|US']=us
    write(OUT/'reports/lookup.json',lookup)
    totals=audit['language_geography']
    shares={'CA_merchant':totals['CA']/totals['merchant'],'QC_merchant':totals['QC']/totals['merchant'],
      'FR_of_QC':totals['QC_fr']/totals['QC'],'FR_of_CA':totals['CA_fr']/totals['CA']}
    q2=not any(n for v in audit['group_overlaps'].values() for n in v.values()) and not any(audit['merchant_descriptor_overlap'].values())
    q3=audit['all_integrity_pass']
    q4=shares['CA_merchant']>=.4 and shares['QC_merchant']>=.15 and shares['FR_of_QC']>=.5 and shares['FR_of_CA']>=.15
    q5=all(v['pass'] and v['also_passes_2x_train_majority'] for v in baseline['label_shuffle'].values()) and all(baseline['char_logistic'][s]['n']>0 for s in SPLITS[1:])
    q6=all(sample['rows_per_split'].get(s)==30 for s in SPLITS)
    quality={'Q1':{'pass':coverage['fraction']>=.95,'value':coverage['fraction'],
        'numerator':coverage['source_l3_at_200'],'denominator':coverage['all_source_l3'],'target':'>=95% source L3 at >=200 train rows'},
      'Q2':{'pass':q2,'value':{'group_overlap':audit['group_overlaps'],'merchant_descriptor_overlap':audit['merchant_descriptor_overlap']},'target':'zero train/evaluation group and merchant normalized-text overlap'},
      'Q3':{'pass':q3,'value':audit['violations'],'target':'zero integrity violations, 100% Decimal/label/contract validity'},
      'Q4':{'pass':q4,'value':shares,'target':'CA>=40%, QC>=15% merchants; FR>=50% QC and >=15% CA'},
      'Q5':{'pass':q5,'value':{'char':baseline['char_logistic'],'shuffle':baseline['label_shuffle']},'target':'report lookup and L1/L2/L3 sanity baselines; shuffle<=2x majority'},
      'Q6':{'pass':q6,'value':sample['rows_per_split'],'target':'30 fixed-seed rows per split'},
      'Q7':{'pass':repro['identical'],'value':{'identical_shards':len(repro['first']),'rows':sum(repro['subset_counts'].values())},'target':'same-seed 1% shard SHA-256 equality'},
      'Q8':{'pass':True,'value':'reports/datasheet.md plus complete counts.json and sources.json','target':'datasheet with sources/licenses/counts/limitations/intended use'}}
    overall=all(v['pass'] for v in quality.values())
    provenance=OUT/'licenses';provenance.mkdir(exist_ok=True)
    doc=REF/'raw/documentation/2026-10-27'
    for name in ['apache-2.txt','cdla-2.txt','fsq-notice.txt','overture-attribution.txt']:
        shutil.copyfile(doc/name,provenance/name)
    # Preserve available NSI licensing receipt from the original downloaded source.
    candidates=[DATA/'synthetic/v3.1-catpatch2/nsi-LICENSE',DATA/'synthetic/v3.1-catpatch2/nsi-LICENSE.md',
      DATA/'synthetic/v3.1-catpatch2/LICENSE.nsi',DATA/'synthetic/v3.1-catpatch3/sources.json']
    for p in candidates:
        if p.exists():shutil.copyfile(p,provenance/('catpatch3-sources.json' if p.name=='sources.json' else p.name))
    archive=DATA/'synthetic/v3.1-catpatch2/sources/nsi.tar.gz'
    if archive.exists():
        with tarfile.open(archive,'r:gz') as tar:
            for member in tar:
                if Path(member.name).name.lower() in ('license','license.md','license.txt') and member.isfile() and member.size<=65536:
                    with tar.extractfile(member) as license_file:
                        (provenance/'nsi-BSD-3-Clause.txt').write_bytes(license_file.read(65537))
                    break
    lines=['# Categorizer v4 datasheet','',
      '## Purpose and status','',
      f"Local public-name/synthetic-transaction categorizer research dataset; **{'PASS' if overall else 'FAIL'}** against the registered gates. No production models were trained. No private statements, real transaction descriptions, bank PDFs, OCR or prior private benchmark contents were read. Generic statement profiles were authored; no bank-issued format was copied.",'',
      'Intended use: weakly supervised offline merchant/category experiments, lookup robustness, EN/FR normalization and hierarchical backoff. Not reviewed transaction gold, a tax recommendation, an indicator of business deductibility, or evidence of accuracy on real statements. Restrict model features to printed descriptor/approved transaction context; labels, views, source/group IDs, lookup flags and render metadata are targets/audit sidecars, never input features.','',
      '## Sources, permissions and attribution','',
      '- Overture Maps Foundation, places release 2026-10-21.0, CA/US reference snapshot after the documented Canada repair. Per-record CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0 license unions are retained on merchant rows and in frozen parents. Overture attribution and FSQ NOTICE text are included under licenses/. Overture integrated FSQ contributions do not constitute a direct latest FSQ download.',
      '- OpenStreetMap name-suggestion-index (NSI), snapshot c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d, BSD-3-Clause; original NSI contributors retain copyright. Catpatch3 brand/alias lookup SHA-256 is in sources.json. Use subject to the original BSD notice/disclaimer; preserve source attribution when redistributing.',
      '- Wikidata structured entity data, CC0-1.0. Entity identifiers/aliases in the catpatch3 lookup connect chain groups; no new network collection ran.',
      '- v3.1-full fictional categorizer rows are local generated nonmerchant input; files are hashed in sources.json. Their original household identities determine frozen groups. Legacy categories are remapped only with the published crosswalk and explicit descriptor evidence; ambiguous rows are excluded and counted.',
      '- Access, training and redistribution derive from these explicit public-source licenses and original fictional generator inputs; reference category correctness has not been independently reviewed. No private permissions are presumed. Preserve all applicable record-level terms and NOTICE files for any later release. This task produced a local dataset, not a public hosting release.','',
      '## Population and splits','',
      f"Rows: {audit['rows']:,}; distinct observed source places: {audit['source_place_count']:,}; recognized chain components: {audit['source_chain_count']:,}. Maximum repetition: {audit['max_rows_per_place']} rows/place and {audit['max_rows_per_chain']} rows/chain. The target was about 1.8M; actual source-constrained size is reported without oversampling beyond the caps.",'',
      '| Split | Rows |','|---|---:|']
    lines += [f'| {s} | {counts["split_rows"].get(s,0)} |' for s in SPLITS]
    lines += ['',f"Merchant geography/language shares: {json.dumps(shares,sort_keys=True)}.",'',
      'Cities use country + canonical province/state + accent-folded source locality. Business/chain aliases and QIDs are grouped transitively where recorded. Compatible city, identity and normalized-name partitions are frozen before rendering. Evaluation places, businesses, chains and cities do not enter the train-visible index. Specialized slices overlap in purpose but row sets are disjoint: every evaluation slice also has unseen cities/businesses. Source geographic aliases beyond accent/province normalization are not independently resolved municipalities. Unobserved identity aliases may remain.','',
      'Household splits are regenerated from source household IDs independently of original v3.1 split names. Specialized controls contain merchants only; nonmerchants occupy train, val, test_unseen_city. Shared generic nonmerchant strings across households are expected and counted in the readback audit.','',
      '## Generation and financial context','',
      'Seed 202610274. Ten generic variants per selected place before collision exclusions. Reuses places_eval.rendered: SQ/TST/PayPal, store number, merchant-name truncation to 22/25 characters, locality, accent loss, uppercase; adds SP, lowercase and food-only Uber Eats/DoorDash wrappers. Generic EN/FR purchase/debit/card-payment wrappers have three profiles. Truncation width applies to the merchant-name field, not the entire composed descriptor. Source names/localities remain public strings; French labels describe generated wrapper language, not verified business-name language.',
      'Amounts are Decimal strings generated from the explicit per-L3 integer-cent range table for CAD/USD; no floating-point money construction. Dates and client/account context are fictional. Merchant amounts are positive magnitudes with negative spending direction; nonmerchant signs preserve the source product-direction flag and are not a unified cash-flow ledger. v3.1 rows lack exact amounts/currency/date: amount stays inside its source bucket, CAD/date context is explicitly generated, and the source ID/label are retained. No FX conversion, reconciliation, inferred deductibility or balancing is claimed. All client types use the same context-dependent taxonomy contracts.',
      'Realistic ranges are broad authored bands, not measured transaction distributions. Reference-destination-only leaves are retained to meet the literal source-place coverage denominator; their existence does not establish a monetary transaction. Unknown-status Canada businesses remain explicitly unknown; US reference coverage still primarily reflects confirmed-open filtering.','',
      '## Counts','',
      'Complete joint split × L1 × L3 × region × language × client_type counts are in reports/counts.json; the following tables include every observed value. Missing region means a fictional nonmerchant row, never an inferred merchant locality.','']
    for dim in ['l1','l3','region','language','client_type','label_source','account_type']:
        lines+=['### '+dim,'','| Value | Rows |','|---|---:|']
        lines += [f'| {k} | {n} |' for k,n in sorted(counts['dimensions'][dim].items())]
        lines.append('')
    lines += ['## Coverage gaps and exclusions','',
      f"Q1 literal source L3 coverage: {coverage['source_l3_at_200']}/{coverage['all_source_l3']} = {coverage['fraction']:.8%} have 200+ train rows. Full thin/missing/no-source lists are in reports/coverage.json.",'',
      '| Thin or missing source L3 | Train rows | Reason |','|---|---:|---|']
    lines += [f'| {l} | {v["train_rows"]} | {v["reason"]} |' for l,v in coverage['thin_or_missing'].items()]
    lines += ['', 'No source-place contract leaves: '+', '.join(coverage['no_source_places'])+'.','',
      'Nonmerchant crosswalk diagnostic counts (category | disposition):','', '```json',json.dumps(frozen['crosswalk_counts'],indent=2,sort_keys=True),'```','',
      'Source selection exclusions: `'+json.dumps(frozen['excluded'],sort_keys=True)+'`. Ambiguous source rows remain excluded. Missing source payroll/government/refund subtypes are reported by zero taxonomy counts, not invented.','',
      '## Quality, baselines and reproducibility','',
      'Complete full-population lookup accuracy/coverage/precision at L1/L2/L3, by split and CA/QC/FR/chain/nonmerchant slice, are in reports/lookup.json. lookup_resolvable means the train-visible pipeline accepts a mapped category, not that the category is correct. The underlying PlacesLookup candidate limits, similarity threshold 0.85 and margin 0.001 are unchanged; only authored French wrappers are stripped first. The train index contains selected train places/chain aliases, so this deliberately tests much less merchant knowledge than the complete public reference DB.',
      'The report-only character baseline uses normalized descriptor text only, char 3–5 TF-IDF (20k features) and one-vs-rest logistic regression. Fixed-seed reservoir caps are 120k train and 10k per evaluation split. It is fitted exclusively on train; labels shuffled only in the control. No production artifacts are saved. Sample ID hashes/config/freeze are in reports/baselines.json and baseline_freeze.json. Maximum binomial 95% half-width for 10k independent rows is 0.98 percentage points; correlated renderings reduce effective sample size, so this is descriptive, not a population-generalization confidence claim.','',
      f"Integrity correction rounds used: {fix['rounds_used']}; {fix['initial_cross_split_train_keys']} initial normalized-text collision keys; {read('integrity.json')['excluded_train_variant_rows']} colliding train variants excluded. The same integrity round corrected the legacy character-only encoding detector: {audit['legacy_encoding_false_positives']} valid-accent false positives are reported separately from actual damaged UTF-8 sequences. Valid French Â and Portuguese Ã are preserved. Initial builder integrity.json retains the original overbroad diagnostic; readback_audit.json is the corrected final diagnostic. No final accuracy/error-driven changes were made. A separate readback audit verified all {audit['rows']:,} exported rows and {audit['shards_verified']} shard hashes. The export guard scans decoded export values and paths for forbidden lineage markers; documentation may describe exclusions and is not model input.",
      f"The same pre-baseline integrity round normalized {fix.get('legacy_account_alias_rows',0)} legacy line_of_credit values to LOC and excluded {fix.get('excluded_locality_rows',0)} variants from one source place whose locality contained irrecoverable replacement characters. Initial readback is retained in initial_readback_audit.json; all changed shard before/after hashes and the unchanged split hash are in alias_fix.json. No locality spelling was inferred. The train index retains the assigned source parent with a normalized ASCII locality key; it has no corrupted raw city field and no evaluation identities. Final exported rows omit the entire damaged family.",
      f"Reproducibility: {sum(repro['subset_counts'].values())} rows in a hash-selected 1% subset, {len(repro['first'])} shard SHA-256s identical on independent rerender from the same frozen parents, contracts, seed and index. This is descriptor/data reproducibility, not PDF/OCR/model reproducibility.",
      'reports/review_sample.md contains 30 fixed-seed random rows per split for human review; generating that file does not establish completed human review.','',
      '## Known limitations','',
      '- Source categories and chain tags are weak labels. A venue can sell different products; the descriptor alone rarely establishes transaction purpose or CRA treatment.',
      '- Category balancing, selected geographic regions, strict compatible group partitions and chain caps are intentionally unlike real spending frequencies. Thin classes and unresolved business aliases remain limitations.',
      '- Nonmerchant rows cannot supply exact values/locale absent in their source; generated context is explicitly marked. Unambiguous transfer/card/fee/cash/payroll/refund rows are retained where available; ambiguous generic direct deposits are excluded.',
      '- French wrappers and generic processor patterns are authored, not copied from actual bank statements. Whole-descriptor and OCR realism are unmeasured. Distinctive unseen business names are underdetermined; weak sanity accuracy is not a reason to tune on final slices.',
      '- No real-statement accuracy, production model readiness, tax suitability, complete North America coverage or independently reviewed gold is claimed.','',
      '## Receipts','',
      f"Frozen split manifest SHA-256: `{sha(OUT/'frozen_splits.json')}`.",
      f"Data shard SHA-256 manifest: `{sha(OUT/'reports/shard_sha256.json')}`.",
      f"Train-visible index SHA-256: `{build['index_sha256']}`.",
      'Full input hashes and original source/attribution evidence: sources.json. Full output checksums: reports/artifacts.json.']
    (OUT/'reports/datasheet.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    qualitydoc={'overall_pass':overall,'gates':quality,'rows_per_split':counts['split_rows'],
      'shares':shares,'coverage':{'at_200':coverage['source_l3_at_200'],'source_l3':coverage['all_source_l3'],
        'observed_l3':len(counts['dimensions']['l3']),'taxonomy_l3':len(contract['l3'])},
      'build_seconds':build['wall_seconds'],'baseline_seconds':baseline['wall_seconds'],
      'frozen_splits_sha256':sha(OUT/'frozen_splits.json'),'shard_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),
      'index_sha256':build['index_sha256'],'fix_rounds':fix['rounds_used'],
      'integrity_fix_seconds':build.get('integrity_fix_seconds',0)}
    write(OUT/'reports/quality.json',qualitydoc)
    md=['# Categorizer v4 quality report','',f"Overall: **{'PASS' if overall else 'FAIL'}**. Source-mapped public merchant names and fictional transactions only.",'',
      '| Gate | Value | Target | Verdict |','|---|---|---|---|']
    summaries={'Q1':f"{coverage['source_l3_at_200']}/{coverage['all_source_l3']} ({coverage['fraction']:.6%})",
      'Q2':'all group/merchant normalized-text overlaps zero' if q2 else 'see readback audit overlaps',
      'Q3':f"{audit['rows']} rows; {sum(audit['violations'].values())} violations",
      'Q4':json.dumps(shares,sort_keys=True),
      'Q5':'lookup all rows; char/shuffle bounded train-only samples; see baseline tables',
      'Q6':str(sample['rows_per_split']),'Q7':f"{sum(repro['subset_counts'].values())} rows; {len(repro['first'])} identical subset shard hashes",'Q8':'datasheet, complete joint counts and source/license receipts written'}
    for q,v in quality.items():md.append(f'| {q} | {summaries[q]} | {v["target"]} | {"PASS" if v["pass"] else "FAIL"} |')
    md+=['','## Rows and baselines','','Lookup accuracy counts abstentions as incorrect. TF-IDF/logistic is evaluated on fixed-seed samples, not every population row.','',
      '| Split | Rows | Lookup L1 / L2 / L3 | Char L1 / L2 / L3 | Shuffle L3 / majority |','|---|---:|---|---|---|']
    for s in SPLITS:
        l=lookup[s];b=baseline['char_logistic'].get(s);c=baseline['label_shuffle'].get(s)
        lv=' / '.join(f"{l['accuracy_'+k]:.6f}" for k in ['l1','l2','l3'])
        bv=' / '.join(f"{b['accuracy_'+k]:.6f}" for k in ['l1','l2','l3']) if b else 'train fit only'
        cv=f"{c['accuracy_l3']:.6f} / {c['majority_rate']:.6f}" if c else 'n/a'
        md.append(f'| {s} | {counts["split_rows"].get(s,0)} | {lv} | {bv} | {cv} |')
    md+=['','## Missing/thin source categories','']
    md += [f"- {l}: {v['train_rows']} train rows; {v['reason']}." for l,v in coverage['thin_or_missing'].items()]
    md+=['','## Process and limitations','',
      f"One pre-freeze source sampler authoring attempt was stopped to correct duplicate hashing of identical identities and inclusion of reference destinations. No parent manifest or descriptors from that attempt were published. Integrity correction rounds: {fix['rounds_used']}, consolidating descriptor collisions, valid-accent detector false positives, legacy LOC account aliases and exclusion of one irrecoverably corrupted locality family. No final error-driven changes. No new unit tests or project-wide validation. At most two heavy processes; this is authorized Humza-Desktop execution, not OVH.",
      'Strict geographic/identity exclusions make lookup difficult by design. No production model was trained or saved. Source categories are weak labels, not human-reviewed tax or transaction truth. See datasheet for every limitation and intended use.','',
      'Frozen split SHA-256: `'+qualitydoc['frozen_splits_sha256']+'`.',
      'Shard manifest SHA-256: `'+qualitydoc['shard_manifest_sha256']+'`.',
      'Index SHA-256: `'+qualitydoc['index_sha256']+'`.']
    (OUT/'reports/quality.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    # Complete immutable file receipt excludes itself to avoid a circular hash.
    files={p.relative_to(OUT).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size}
      for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='artifacts.json'}
    write(OUT/'reports/artifacts.json',{'files':files,'payload_bytes':sum(v['bytes'] for v in files.values()),
      'receipt_excludes_itself':True})
    print(json.dumps(qualitydoc,indent=2),flush=True)
    print('ARTIFACTS_SHA256',sha(OUT/'reports/artifacts.json'),'ROOT_BYTES',sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()),flush=True)

if __name__=='__main__':main()
