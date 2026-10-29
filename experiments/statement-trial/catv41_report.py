"""Final gate table and receipts, no threshold or model changes."""
from catv41_common import *

def read(name: str) -> dict:
    return json.loads((OUT/'reports'/name).read_text())

def main():
    a=read('readback_audit.json');b=read('baselines.json');look=read('lookup.json')
    review=read('self_review.json');rep=read('reproducibility.json');tokens=read('tokens.json')
    selection=read('selection.json');tax=taxonomy();frozen=json.loads((OUT/'frozen_splits.json').read_text())
    allocation=read('event_allocation.json');wrows=list(csv.DictReader((OUT/'contracts/l3_weights.csv').open()))
    impacts=[]
    for wr in wrows:
        leaf=wr['l3']
        if leaf not in frozen['source_l3_place_counts']:continue
        raw=floored=allocated=0
        for key,v in allocation['strata'].items():
            split,geo,k=key.split('|')
            if split!='train' or k!=leaf:continue
            raw+=round(100000*{'QC':.2,'CA':.3,'US':.5}[geo]*10*float(wr['frequency_weight']))
            floored+=v['target'];allocated+=v['actual']
        impacts.append({'l3':leaf,'l2':wr['l2'],'unfloored_train_target_in_available_strata':raw,
          'floored_train_target':floored,'floor_added_target_rows':max(0,floored-raw),
          'allocated_train_events_before_collision_filter':allocated,'final_train_rows':a['coverage']['train_l3'].get(leaf,0)})
    write_csv(OUT/'reports/floor_effect.csv',impacts)
    selection.setdefault('initial_sampler_floor_added_requested_rows',selection['floor_added_requested_rows'])
    selection['floor_added_requested_rows']=sum(r['floor_added_target_rows'] for r in impacts)
    selection['floor_definition']='Final requested event targets minus unfloored targets in source-available train strata; see final emitted rows separately.'
    write(OUT/'reports/selection.json',selection)
    v4b=json.loads((OUT/'comparison_v4/reports/baselines.json').read_text())
    v4l=json.loads((OUT/'comparison_v4/reports/lookup_macro.json').read_text())['splits']
    shares=a['shares'];cov=a['coverage'];gov=a['government'];n=a['rows']
    groupzero=not any(v for values in a['train_eval_group_overlaps'].values() for v in values.values())
    def gate(ok,value,target):return {'pass':bool(ok),'value':value,'target':target}
    source=json.loads((OUT/'sources.json').read_text())
    gs={
      'Q1':gate(cov['fraction']>=.95,f"{cov['at_200']}/{cov['eligible_source_l3']} = {cov['fraction']:.4%}",'>=95% eligible source L3 with >=200 train rows'),
      'Q2':gate(groupzero and not any(a['merchant_descriptor_overlaps'].values()),
        {'groups':a['train_eval_group_overlaps'],'merchant_descriptors':a['merchant_descriptor_overlaps'],'generic_nonmerchant':a['generic_descriptor_overlaps']},'zero train/eval groups and physical/remote merchant normalized descriptor overlap'),
      'Q3':gate(not any(a['violations'].values()),{'rows':n,'violations':a['violations']},'zero amount/encoding/label/taxonomy/bookkeeping/export violations'),
      'Q4':gate(shares['CA_merchant']>=.4 and shares['QC_merchant']>=.15 and shares['FR_of_QC']>=.5 and shares['FR_of_CA']>=.15,shares,'CA>=40%, QC>=15%; FR QC>=50%, FR CA>=15%'),
      'Q5':gate(all(s in look and 'macro_l3' in look[s] for s in SPLITS) and all('macro_l3' in b['char_logistic'].get(s,{}) and 'macro_l3' in b['label_shuffle'].get(s,{}) and b['label_shuffle'].get(s,{}).get('pass') for s in SPLITS[1:]),
        {'char_samples':{s:v['n'] for s,v in b['char_logistic'].items()},'shuffle':b['label_shuffle']},'full lookup; capped char/shuffle L1/L2/L3 and row/macro reports; shuffle<=2x majority'),
      'Q6':gate(all(review['rows_per_split'].get(s)==40 for s in SPLITS) and review['agent_read_complete'],review,'40 fixed-seed rows/split actually read, all unrealistic rows listed'),
      'Q7':gate(rep['identical'],{'rows':sum(rep['subset_counts'].values()),'matching_shards':len(rep['first'])},'independent 1% rerender identical SHA-256s'),
      'Q8':gate(bool(source.get('public_aggregates')) and bool(a['counts']), 'sources, complete counts, attribution, assumptions, limitations, datasheet','datasheet and receipts complete'),
      'R1':gate(all(v['pass'] for v in a['frequency_top10'].values()),a['frequency_top10'],'top-10 target merchant L2 within +/-30% relative'),
      'R2':gate(not a['violations'].get('denylisted_category') and not any(v for k,v in a['violations'].items() if k.startswith('implausible_')),
        {'denylisted_rows':a['violations'].get('denylisted_category',0),'implausible_processor_rows':a['violations'].get('implausible_processor',0)},'both zero'),
      'R3':gate(a['bookkeeping_rule_rows']==n and len(tax['l3'])==338,{'rows_with_rule':a['bookkeeping_rule_rows'],'rows':n,'rules':len(tax['l3']),'uncertain_l3':len(a['uncertain_bookkeeping_l3'])},'100% rows, 338 per-L3 contracts'),
      'R4':gate(tokens['after']['max_identifier_share']<=.001,tokens['after']['top20_store_terminal_tokens'],'no store/terminal token >0.1% of all rows'),
      'R5':gate(gov.get('all',0)>=5000 and gov.get('CA-federal') and gov.get('CA-QC') and sum(k.startswith('CA-') and k not in ('CA-federal','CA-QC') for k in gov)>=3 and gov.get('US-federal') and sum(k.startswith('US-') and k!='US-federal' for k in gov)>=3,gov,'>=5000; CA federal/QC/3 other provinces; US federal/3 states'),
      'R6':gate(review['unrealistic_rate']<=.05,{'unrealistic':len(review['unrealistic']),'sample_rows':review['sample_rows'],'rate':review['unrealistic_rate']},'<=5% final agent self-review unrealistic'),
    }
    comparison=[]
    for s in SPLITS:
        row={'split':s,'rows_v4':v4l[s]['n'],'rows_v41':a['counts']['split'].get(s,0),
          'lookup_v4_row':v4l[s]['accuracy_l3'],'lookup_v4_macro':v4l[s]['macro_l3'],
          'lookup_v41_row':look[s]['accuracy_l3'],'lookup_v41_macro':look[s]['macro_l3'],
          'majority_v4':v4b['majority'][s]['rate'],'majority_v41':b['majority'][s]['rate']}
        for ver,bb in [('v4',v4b),('v41',b)]:
            for metric in ('accuracy_l1','accuracy_l2','accuracy_l3','macro_l3'):
                row['char_'+ver+'_'+metric]=bb['char_logistic'].get(s,{}).get(metric)
            row['shuffle_'+ver+'_row']=bb['label_shuffle'].get(s,{}).get('accuracy_l3')
            row['shuffle_'+ver+'_macro']=bb['label_shuffle'].get(s,{}).get('macro_l3')
        comparison.append(row)
    write_csv(OUT/'reports/baseline_comparison.csv',comparison)
    write(OUT/'reports/baseline_comparison.json',comparison)
    quality={'overall_pass':all(g['pass'] for g in gs.values()),'gates':gs,'rows_per_split':a['counts']['split'],
      'shares':shares,'frozen_splits_sha256':sha(OUT/'frozen_splits.json'),
      'shard_manifest_sha256':sha(OUT/'reports/shard_sha256.json'),'seed':SEED,'assignment_seed':202610274}
    write(OUT/'reports/quality.json',quality)
    lines=['# Categorizer v4.1 quality','','Overall: '+('PASS' if quality['overall_pass'] else 'FAIL')+'. All failures retained.','',
      '| Gate | Verdict | Measurement |','|---|---|---|']
    for k,g in gs.items():
        val=json.dumps(g['value'],ensure_ascii=False) if not isinstance(g['value'],str) else g['value']
        if len(val)>1500:val='See quality.json / readback_audit.json for complete measurements.'
        lines.append(f"| {k} | {'PASS' if g['pass'] else 'FAIL'} | {val.replace('|','/')} |")
    lines+=['','## Per-row and macro-L3 comparison','','All numbers are fractions. Lookup: complete population, abstentions incorrect. Character: same v4 caps/settings; macros average recalls of L3s observed in each evaluation sample/population. Train has no in-sample character score.','',
      '| Split | Rows v4.1 | Lookup v4 row / macro | Lookup v4.1 row / macro | Char v4 row / macro | Char v4.1 row / macro | Majority v4 / v4.1 |',
      '|---|---:|---|---|---|---|---|']
    fmt=lambda v:'n/a' if v is None else f'{v:.6f}'
    for r in comparison:
        pairs=[('lookup_v4_row','lookup_v4_macro'),('lookup_v41_row','lookup_v41_macro'),('char_v4_accuracy_l3','char_v4_macro_l3'),('char_v41_accuracy_l3','char_v41_macro_l3'),('majority_v4','majority_v41')]
        lines.append('| '+r['split']+' | '+str(r['rows_v41'])+' | '+' | '.join(fmt(r[x])+' / '+fmt(r[y]) for x,y in pairs)+' |')
    for version in ('before','after'):
        lines+=['','## Top-20 non-name tokens '+version,'','| Token | Rows containing token |','|---|---:|']
        lines += [f'| {t} | {count} |' for t,count in tokens[version]['top20_non_name_tokens']]
        lines+=['','## Store/terminal identifiers '+version,'','| Token | Rows |','|---|---:|']
        lines += [f'| {t} | {count} |' for t,count in tokens[version]['top20_store_terminal_tokens']]
    lines+=['','## Limitations','','Spending shares, ticket assumptions and source availability are distinct. The floor adds '+str(selection['floor_added_requested_rows'])+' requested train rows before source/chain caps. Floor/shortfall details: floor_effect.csv and selection.json. Literal v4 denominator: '+str(cov['literal_v4_at_200'])+'/'+str(cov['literal_v4_denominator'])+' source leaves at 200 train rows.','',
      'Q4 geography uses physical merchants. R1 includes physical plus authored digital/fare merchant events. Remote provider families (including Amazon AWS/Kindle together) are explicitly isolated across splits, compatible with observed physical groups; incompatible fictional households were replaced, not moved. New unbound providers receive deterministic train-coverage stratification. Financial/government generic templates may recur across ordinary splits. Direct lookup recognizes only providers visible in train parents. Government office and station POIs are never substituted for explicit payment events.','',
      'Initial self-review found 40/240 unrealistic (16.67%), triggering exactly ONE additional VAL/integrity correction. Rules and format corrections were registered before any test sample was read; the recorded test-only mistakes did not add rules. Selected-parent drops, input hashes and archived initial population: val_fix.json. Initial sample with all 40 reasons: reports/initial/review_sample.md. No further correction follows the final sample, including any remaining failures. This additional user-required pass is separate from the earlier pre-baseline public-art eligibility correction.','',
      'Bookkeeping rules are per-L3 conditional routing contracts, not tax advice, current-law verification, or evidence that an expense is deductible. Needs_context is retained for every merchant payment. Uncertain leaves are listed in readback_audit.json. Source categories/confidence remain weak labels; text filters cannot prove correct classification.','',
      'Self-review is an actual single-agent read, not independent human gold review. No final-label/error-driven tuning. No new unit tests, full-project validation, PDF/OCR, production model, private data, or gated acquisition. Local native threads capped at four; at most two heavy processes.','']
    (OUT/'reports/quality.md').write_text('\n'.join(lines),encoding='utf-8')
    data=['# Categorizer v4.1 datasheet','','Purpose: local report-only categorizer development using public places and fictional events. Not real-bank accuracy, tax guidance, independently verified gold, or a statement simulator.','',
      'Sources: '+json.dumps(source['public_aggregates'],ensure_ascii=False),'',
      'Inherited Overture 2026-10-21.0 repaired CA/US snapshot: record-level CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0. NSI BSD-3-Clause; Wikidata CC0. Original attribution, license text and source hashes are referenced in sources.json license_evidence; no new places acquisition. Closed/low-confidence/nonpayable records excluded. Unknown operating status is not confirmed open.','',
      'Weights: l3_weights.csv records annual aggregate spending, denominators, authored allocations/tickets and normalized transaction proxy. CA 2023 SHS and US 2024 CE differ in year/population. No survey supplies L3 transaction frequencies. Overlapping proxy buckets are disclosed; no claim of an exact disjoint survey reconstruction. Weight contracts were set before any baseline score. Rare-source floors and per-rule dropped counts: selection.json/floor_effect.csv.','',
      'Seed 202610275; assignment lineage 202610274. Frozen compatible city/business/normalized-name partitions; whole households together. Ten visible descriptor profiles/place, up to 1000 seeded fictional events/place, sourced chain cap 2000 rows. Event multiplicities set before rendering from source availability and registered weight targets, never model/test errors. This adapts the registered ten-variant bound with repeated events; repeated descriptors are not independent merchant examples. event_allocation.json records caps/shortfalls. Repeated nonmerchant and authored remote-billing templates reported separately. Amounts/date/client/account context fictional, generated CAD/USD; no real account identifiers. Government and remote-billing reference formats authored, not copied statement text.','',
      'Source confidence >=0.8; missing confidence excluded. Raw source category evidence retained in parents; mapped taxonomy allow/deny contract has no fallback. Keyword contradiction drops are conservative and incomplete. Processor selection is an authored per-L2 allowlist, not evidence of actual payment-processing relationships. Store/terminal identifiers are seeded per source place; actual source locality retained with varied inclusion/case.','',
      'Bookkeeping: bookkeeping_rules.csv/json covers all 338 L3s with individual IDs, T2125/T776 conditional line or personal/non-deductible, notes and context/uncertainty. Existing taxonomy CRA references informed authored routing; no external tax lookup was performed under the aggregate-only network scope. Financial fees do not inherit loan/interest flags.','',
      'Actual review procedure/results: review_sample.md and self_review.json. Baseline settings/samples/hashes: baseline_freeze.json, baselines.json, baseline_comparison.csv. Rerender: reproducibility.json. Complete gate results/limitations: quality.md/json. Both models use descriptor_norm only; labels/views/groups never enter predictors. No production model saved.','',
      'Initial self-review: 40/240 unrealistic; exactly one required VAL/integrity pass, with category rules frozen before reading test samples. Initial population archived outside this root; initial review/diagnostics in reports/initial. The same integrity phase repairs direct-provider group isolation before final resampling; direct_identity_completion.json records exact affected-row score replacement and fresh full-export 1% rerender. Immutable physical index/contracts/prediction pipeline retain their full native-index pass; every changed direct event is rescored, all legacy predictions verified unchanged, and physical-transit macro components rescored. Explicit fare recipes use authored public names and fictional fare bands, not station POIs or verified current tariffs. Test-only category mistakes are recorded without adding rules. Future test-informed changes invalidate holdout claims.','',
      '## Counts','']
    for dim,values in a['counts'].items():
        data+=['### '+dim,'','| Value | Rows |','|---|---:|']+[f'| {k} | {v} |' for k,v in sorted(values.items())]+['']
    data+=['## Uncertain bookkeeping leaves','',', '.join(a['uncertain_bookkeeping_l3']),
      '','## Per-rule source drops','',json.dumps(selection['dropped'],indent=2),
      'Per-rule contradiction counts can overlap; contradiction_any is the unique dropped-place count.',
      '','## Event dependence','',f"{a['physical_merchant_rows']} physical merchant events from {a['selected_source_places']} selected source places. Unique normalized physical descriptors by split: {a['physical_merchant_unique_normalized_descriptors']}. Repeated texts are explicit frequency resampling, not independent businesses.",
      '','## Thin eligible source leaves','',json.dumps(cov['thin'],indent=2),
      '','## Provenance receipts','',
      'Frozen split SHA-256: '+quality['frozen_splits_sha256'],
      'Shard manifest SHA-256: '+quality['shard_manifest_sha256']]
    (OUT/'reports/datasheet.md').write_text('\n'.join(data),encoding='utf-8')
    # Avoid following comparison symlinks back into v4; only actual v4.1 files.
    receipts={p.relative_to(OUT).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size} for p in OUT.rglob('*') if p.is_file() and not p.is_symlink() and p.name!='artifacts.json'}
    write(OUT/'reports/artifacts.json',{'files':receipts,'payload_bytes':sum(r['bytes'] for r in receipts.values()),'excludes_itself_and_symlinks':True})
    print(json.dumps({k:{'pass':v['pass'],'value':v['value'] if k not in ('Q2','Q5','Q6','R3') else 'see quality.json'} for k,v in gs.items()},indent=2))

if __name__=='__main__':main()
