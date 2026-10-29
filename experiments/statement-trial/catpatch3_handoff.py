"""Publish aggregate results into preregistered plan without changing section 5."""
from __future__ import annotations
import json,subprocess
from pathlib import Path
from catpatch3_setup import ROOT,HERE,write,sha

MAIN=Path('/mnt/f/projects/fml-catpatch3-main')
PLAN=MAIN/'planning/plans/2026-10-27-categorizer-patch-3.md'

def fmt(m: dict) -> str:
    def f(v):return 'NA' if v is None else f'{v:.6f}'
    return 'raw accuracy '+f(m['raw_accuracy'])+'; covered precision '+f(m['precision'])+'; coverage '+f(m['coverage'])+'; answered-correct accuracy '+f(m['accuracy'])+'; macro-F1 '+f(m['macro_f1'])

def main() -> None:
    r=json.loads((ROOT/'reports/eval.json').read_text());lookup=r['lookup_build'];model=r['frozen']['encoder'];cost=r['inference_cost']
    val=r['validation'];f6=r['F6'];f7=r['F7'];g=r['gates']
    rows=[('F1','coverage >=.85; covered precision >=.92',fmt(r['F1']['all'])),('F2','accuracy >=.75; covered precision >=.85',fmt(r['F2'])),('F3','raw accuracy >=.60 OR precision >=.90 at coverage >=.50',fmt(r['F3'])),('F4','precision >=.85 at coverage >=.60; macro-F1 reported',fmt(r['F4']['all'])),('F5','opaque abstention >=.60; covered precision >=.96; nonmerchant accuracy >=.97',fmt(r['F5']['all'])+f"; opaque abstention {r['F5']['buckets']['opaque']['abstention']:.6f}; nonmerchant "+fmt(r['F5']['buckets']['none'])),('F6','zero integrity diffs/leaks/mojibake; shuffle raw accuracy <=.50',f"label/feature diffs {f6['label_feature_differences']}; nonmerchant byte diffs {f6['nonmerchant_byte_differences']}; effective train brand/alias overlap {f6['effective_train_heldout_brand_overlap']}/{f6['effective_train_heldout_alias_overlap']}; lookup QID/alias overlap {f6['lookup_holdout_qid_overlap']}/{f6['lookup_holdout_extended_alias_overlap']}; train/test merchant ID/name/descriptor overlap {f6['train_test_merchant_id_overlap']}/{f6['train_test_canonical_name_overlap']}/{f6['train_test_normalized_descriptor_overlap']}; mojibake {f6['mojibake_rows']}; shuffle raw accuracy {f6['shuffle_control']['raw_accuracy']:.6f}"),('F7','each tier improves; miss/F3/F4 raw gains >=10pp',json.dumps(f7,ensure_ascii=False))]
    table='| Metric | Expected | Actual | Verdict |\n|---|---|---|---|\n'+'\n'.join('| '+name+' | '+target+' | '+actual+' | '+('PASS' if g[name] else 'FAIL')+' |' for name,target,actual in rows)
    artifacts=['reports/eval.json','reports/validation.json','reports/frozen_evaluation.json','reports/input_copies.json','reports/registration_check.json','reports/train_categorizer-v3.json','reports/train_shuffle.json','lookup_brands.json','brands.json','holdout_exclusions.json','sources.json','manifest.json','models/categorizer-v3.joblib','models/shuffle.joblib','models/multilingual-e5-small/model.safetensors','cache/training-selection.json']
    hashes={n:sha(ROOT/n) for n in artifacts}
    tr=json.loads((ROOT/'reports/train_categorizer-v3.json').read_text());control=json.loads((ROOT/'reports/train_shuffle.json').read_text());prep=json.loads((ROOT/'reports/preparation.json').read_text())
    registration=subprocess.check_output(['git','log','main','--format=%H','--grep=^plans: pre-register categorizer patch 3','-1'],cwd=HERE).decode().strip()
    results=f'''## 9. Results (filled after execution)

**{r['status']}: {', '.join(k+' '+('PASS' if v else 'FAIL') for k,v in g.items())}.**

Local root: `F:/projects/finance-models-data/synthetic/v3.1-catpatch3/`.
Registration commit `{registration}` was pushed before source/model execution.
The probe has been viewed twice; it is not untouched evidence. No F4 error rows
or catpatch2 eval.md/errors.json were read. No private roots were accessed.

Lookup: {lookup['before_brands']} -> {lookup['after_brands']} brands,
{lookup['alias_keys']} alias keys, {lookup['conflicting_keys']} conflicting keys blocked;
{lookup['new_wikidata_brands']} new Wikidata entities; {lookup['nsi_alias_inputs'].get('matchNames',0)} NSI matchNames inputs.
{lookup['excluded_connected_train_brands']} existing training brand groups were removed
through shared holdout aliases/operator QIDs. Frozen closure: {lookup['heldout_qids']}
QIDs and {lookup['heldout_alias_keys']} alias keys. All {len(json.loads((ROOT/'sources/wikidata_queries.json').read_text())['queries'])}
final SPARQL batches succeeded; polite single-stream requests, User-Agent, bounded
responses and 1.1s minimum delay. Wikidata structured data CC0-1.0; NSI BSD-3-Clause.
Class queries use direct P31/P452 and CA/US country/headquarters; broader NSI records
also include global locationSet. The broad retail-chain class was rejected as
ambiguous. Per-class 250-result caps and missing labels limit lookup coverage.

Probe lookup: {r['F1']['lookup_hits']['n']}/300 hits
({r['F1']['lookup_hits']['n']/300:.6f}), {fmt(r['F1']['lookup_hits'])}.
New lookup misses: {fmt(r['F1']['lookup_misses'])}.
Fixed catpatch2-miss cohort: {fmt(r['F1']['fixed_catpatch2_miss_cohort'])}.

Encoder: `{model['model']}`, revision `{model['revision']}`, MIT.
Weights {cost['encoder_weights_bytes']:,} bytes; complete local snapshot
{cost['encoder_snapshot_bytes']:,} bytes (<500,000,000). Offline AutoModel and
AutoTokenizer with local_files_only, no remote code. Masked mean/L2 pooling,
`query: ` prefix and max length 64; normalized descriptor embedding scaled by 10
plus existing sign/bucket/account features. No encoder fine-tuning. Pretraining
corpus overlap is unknown; F3 excludes downstream fitting/lookup only.

All {prep['source_rows']:,} copied train rows were considered; deduplication yielded
{prep['unique_feature_label_records']:,} weighted records and {prep['unique_descriptors']:,}
descriptor embeddings. Effective training used {tr['weighted_rows']:,} weighted rows
({tr['records']:,} records), excluding {tr['excluded_holdout_closure_rows']:,} rows
connected to the extended holdout. These excluded rows remain inert in the copied
exports for source invariance, and do not contribute to model fitting. Selection
indices/input/exclusion hashes are saved and bound into the fitted bundle.
Shuffle control used the same full effective population with exact row-level
merchant descriptor permutation, original context/labels and the same logistic settings.

Validation-only threshold **{r['threshold']:.9f}**, selected over exact confidence
order statistics to maximize coverage at precision >=.92; no test opaque/precision
constraint added. Validation {fmt(val['buckets']['all'])}. No char ensemble.
One permitted validation-only fix round: see deviations below.

Warm CPU ({cost['cpu_threads']} threads): encoder batch32 {cost['encoder_batch32_ms_per_row']:.3f}
ms/row; encoder single row {cost['encoder_single_row_ms']:.3f} ms;
head/context/lookup {cost['head_context_lookup_ms_per_row']:.3f} ms/row;
batch pipeline {cost['batch_pipeline_ms_per_row']:.3f} ms/row; estimated single-row
pipeline {cost['single_pipeline_estimated_ms_per_row']:.3f} ms/row. Cache bypassed,
512 public VAL rows, 32 single-row timings; warm measurements omit model load.
Logistic artifact {cost['logistic_model_bytes']:,} bytes. Encoder preprocessing used
local CUDA, while downstream logistic fitting and the reported cost use CPU.
Preparation {prep['wall_seconds']:.3f}s; train {tr['wall_seconds']:.3f}s;
control {control['wall_seconds']:.3f}s; final scoring/hash checks/cost {r['wall_seconds']:.3f}s.
Peak RSS bytes: train {tr['peak_rss_bytes']:,}; control {control['peak_rss_bytes']:,};
evaluation {r['peak_rss_bytes']:,}. Training warnings: {tr['warnings']}.
Control warnings: {control['warnings']}. Versions: `{json.dumps(tr['versions'])}`.
No packages were installed/changed; before/after inventories are in reports/dependencies.json.

All {sum(f6['split_counts'].values()):,} frozen rows audited against v3.1-full;
{f6['nonmerchant_rows']:,} nonmerchant rows are byte-identical. Raw exported train
aliases overlapping the extended holdout: {f6['raw_export_heldout_alias_overlap']};
effective fitted selection overlap is zero as required. No unit tests, PDF/OCR,
world rebuild or full project validation. These are measured local categorizer
experiments, not evidence of performance on private/real bank statements.

| Local artifact | SHA-256 |
|---|---|
'''+ '\n'.join(f'| `{n}` | `{v}` |' for n,v in hashes.items())+'\n'
    misses=[]
    for name,_,actual in rows:
        if not g[name]:misses.append(f'- {name} failed its original gate. {actual}.')
    expected='## 10. Expected vs actual\n\n'+table+'\n\n'+'\n'.join(misses)+'\n'
    fixes=json.loads((ROOT/'reports/fix_round.json').read_text()) if (ROOT/'reports/fix_round.json').exists() else {'rounds_used':0,'decision':'No fix round used; no model or threshold changes after initial VAL calibration.'}
    deviations=f'''## 11. Deviations and follow-ups

- Fix budget: `{json.dumps(fixes,ensure_ascii=False)}`. No final test/probe/F4 diagnostics
  were used to modify the model, lookup or threshold; no post-final tuning.
- Initial broad subclass SPARQL acquisition was cancelled before metrics because
  of query cost; final source queries use bounded direct instance/industry classes.
  The final query manifest includes all successful responses and source hashes.
- The setup's verbatim checker initially flagged one missing blank line after the
  section heading. F1-F6 text was verified byte-identical after line-ending normalization;
  section 5 was never edited after registration. The discrepancy is formatting only.
- A pre-metric preparation authoring attempt hit null brand IDs during sorting;
  nulls were made explicit empty IDs and preparation was rerun before fitting.
- After scoring, the reporting-only handoff helper was corrected to read main's
  Git log from the primary checkout: WSL Git cannot interpret the temporary
  Windows worktree's absolute .git link. This changed only reporting code; model,
  lookup, evaluator, data and threshold stayed frozen. Its prior hash is retained
  in reports/frozen_evaluation.json and the new hash in reporting_deviation.json.
- The model and source licenses are recorded from their public metadata; mapping
  is one implementation agent's semantic review, not independently reviewed human gold.
- Known historical probe exposure and unknown pretrained corpus overlap prevent
  claims of an untouched benchmark. F4 remains external synthetic, test-only, with
  unchanged catpatch2 mapping and fixed missing-context defaults. No F4 errors read.
- F7 is reported conservatively on both original and new lookup-miss cohorts, and
  requires strict raw improvement in every other reported tier. No targets moved.
- Only plan/index are committed and pushed. New model/code/notes/reports stay local.
  Stop after the final report; any further experiment needs new preregistration.
'''
    original=PLAN.read_text();section5=original.split('## 5.')[1].split('## 6.')[0]
    text=original.split('## 9. Results')[0]+results+'\n'+expected+'\n'+deviations
    text=text.replace('- Status: ready','- Status: done' if r['status']=='PASS' else '- Status: failed',1)
    assert text.split('## 5.')[1].split('## 6.')[0]==section5
    PLAN.write_text(text,encoding='utf-8')
    index=MAIN/'planning/plans/README.md';s=index.read_text();s=s.replace('[Categorizer patch 3](2026-10-27-categorizer-patch-3.md) | ready |','[Categorizer patch 3](2026-10-27-categorizer-patch-3.md) | '+('done' if r['status']=='PASS' else 'failed')+' |');index.write_text(s,encoding='utf-8')
    notes='# Categorizer patch 3\n\n'+results+'\n'+expected+'\n'+deviations
    (HERE/'CATPATCH3_NOTES.md').write_text(notes,encoding='utf-8')
    write(ROOT/'reports/handoff_hashes.json',hashes)
    print(table,flush=True)

if __name__=='__main__':main()
