"""Aggregate-only handoff; never reads final predictions/errors."""
import json
from pathlib import Path
from catpatch3_setup import sha, write
from llm_fallback_setup import ROOT

PLANROOT=Path('/mnt/f/projects/finance-models-llm-plan/planning/plans')
NAME='2026-10-27-categorizer-llm-fallback.md'
HERE=Path(__file__).resolve().parent

def main():
    r=json.loads((ROOT/'eval.json').read_text())
    m=json.loads((ROOT/'model_manifest.json').read_text())
    f=json.loads((ROOT/'frozen.json').read_text())
    v=json.loads((ROOT/'validation.json').read_text())
    src=ROOT.parent/'v3.1-catpatch3'
    checks={}
    for group,base in [('code',HERE),('inputs',src)]:
        for name,expected in f[group].items():
            actual=sha(base/name)
            if actual!=expected:raise ValueError(f'frozen {group} changed: {name}')
            checks[f'{group}/{name}']=actual
    if sha(ROOT/'prompt.json')!=f['prompt_sha256']:raise ValueError('prompt changed')
    recovery=json.loads((ROOT/'recovery.json').read_text())
    for name,expected in recovery['saved_predictions'].items():
        if sha(ROOT/f'{name}_predictions.jsonl')!=expected:raise ValueError('saved cohort changed')
    write(ROOT/'postrun_integrity.json',{'frozen_artifacts_match':True,'hashes':checks,'prediction_sha256':{n:sha(ROOT/f'{n}_predictions.jsonl') for n in ('L1','L2','L3','L4')},'eval_sha256':sha(ROOT/'eval.json')})
    status='done' if all(r['gates'].values()) else 'failed'
    table='| Metric | Expected | Actual | Verdict |\n| --- | --- | --- | --- |\n'
    for name,target in [('L1',.75),('L2',.75),('L3',.80),('L4',.85)]:
        x=r[name]
        table+=f"| {name} | accuracy >= {target:.2f} | {x['accuracy']:.6f} ({x['correct']}/{x['n']}); lookup hits {x['lookup_hits']} | {'PASS' if r['gates'][name] else 'FAIL'} |\n"
    table+=f"| L5 | mean <=300 ms/row | {r['L5']['warm_single_ms_mean']:.3f} ms/row | {'PASS' if r['gates']['L5'] else 'FAIL'} |\n"
    results=f'''## 9. Results (filled after execution)

Overall **{'PASS' if status=='done' else 'FAIL'}** against the registered conjunction.
Registration `156eacb` was pushed before inference. No training, prompt revisions,
final error inspection, private data, unit tests, PDF/OCR or project validation.

Model `{m['model_id']}`, revision `{m['revision']}`, license `{m['license']}`.
Official source: https://huggingface.co/Qwen/Qwen3.5-4B . All downloaded file
hashes and license text are local in `model_manifest.json` and `model/LICENSE`.
GPU: {m['gpu']}; BF16, Transformers {f['versions']['transformers']}, Torch {f['versions']['torch']}.
The official post-trained repository has no -Instruct suffix.

One prompt candidate on {v['n']} sampled VAL heldout-brand rows: accuracy {v['accuracy']:.6f}.
23 taxonomy categories, sorted, each assigned a single-token option letter;
next-token full-vocabulary logprobs restricted to those letters determine rank.
Confidence is conditional softmax over labels, uncalibrated. Thinking disabled.
Prompt/source/code hashes froze before final cohort reads. Batch size 8;
{r['unique_scored_contexts']} unique descriptor/sign/account contexts including VAL.
Repeated rows retain their original scoring weights; reuse only saves compute.

Warm uncached batch-one mean {r['L5']['warm_single_ms_mean']:.3f} ms/row,
median {r['L5']['warm_single_ms_median']:.3f}, p95 {r['L5']['warm_single_ms_p95']:.3f};
32 VAL timings, CUDA synchronized, includes normalization/template/tokenization/scoring.
Original model loading {r['L5']['load_seconds']:.3f}s excluded. Recovery run {r['wall_seconds']:.3f}s.
Original logged inference: VAL 12.57s, L1 44.32s, L2/L3 285.96s, L4 13.57s;
original end-to-end wall was not saved before a reporting crash (see section 11).
Recovery-process peak RSS {r['peak_rss_bytes']:,} bytes; GPU allocated peak
{r['peak_gpu_allocated_bytes']:,} bytes; GPU reserved peak {r['peak_gpu_reserved_bytes']:,} bytes.
RSS includes native allocations; GPU numbers are PyTorch allocator peaks, not whole-system peaks.
Original-process peaks were not saved. These measured peaks cover the identical
model and batch-eight probe recovery, rather than the whole original evaluation.

Local root: `F:/projects/finance-models-data/synthetic/v3.1-llm-fallback/`.
Per-row predictions include label logprobs. `l2_selection.json` records the exact
1,000-row random-seed-20261027 sample; mapping/defaults are unchanged from catpatch3.
Full L3 population and lookup misses are scored once with the frozen prompt.

| Local artifact | SHA-256 |
| --- | --- |
'''
    for name in ('eval.json','frozen.json','recovery.json','postrun_integrity.json','prompt.json','validation.json','val_selection.json','l2_selection.json','model_manifest.json','llm_fallback_run.py','llm_fallback_recover.py'):
        path=HERE/name if name.endswith('.py') else ROOT/name
        results+=f'| `{name}` | `{sha(path)}` |\n'
    for name,meta in m['files'].items():
        if name.endswith('.safetensors'):results+=f"| `model/{name}` | `{meta['sha256']}` |\n"
    results+='\nReport-only confidence curves (headline accuracy always uses all rows):\n\n'
    results+='| Cohort | Threshold | Coverage | Covered precision | Correct / total |\n| --- | --- | --- | --- | --- |\n'
    for name in ('L1','L2','L3','L4'):
        for p in r[name]['abstention_curve']:
            precision=f"{p['precision']:.6f}" if p['precision'] is not None else 'undefined'
            results+=f"| {name} | {p['threshold']:.2f} | {p['coverage']:.6f} | {precision} | {p['correct_over_total']:.6f} |\n"
    results+='\n## 10. Expected vs actual\n\n'+table+'\n'
    results+='Compared with catpatch3 aggregates, F3 model-only raw accuracy rose\nfrom .480967 to .538323 (+5.74 percentage points), and F4 pipeline raw\naccuracy rose from .402800 to .712100 (+30.93 points). This is improvement\non these fixed synthetic cohorts, while all four registered accuracy targets\nremain unmet. The single prompt/scored-output setup does not establish that\na different zero-shot setup would necessarily fail.\n\n'
    for name in ('L1','L2','L3','L4'):
        if not r['gates'][name]:
            results+=f"- {name} misses its frozen accuracy target. This prompt/model does not establish the registered performance claim on that cohort; no final-row diagnostics or tuning were performed.\n"
    if not r['gates']['L5']:
        results+='- L5 exceeds the registered latency budget on this installed runtime. No post-final kernel/model/prompt change was made to rescue the cost gate.\n'
    results+='''
## 11. Deviations and follow-ups

- Exact model ID is Qwen/Qwen3.5-4B, the official post-trained ~4B release;
  the requested -Instruct-suffixed ID is not needed. No optional smaller comparison.
- PowerShell invoked WSL directly; the supplied MSYS_NO_PATHCONV setting is only
  needed from Git Bash. The requested WSL venv and /mnt/f paths were used.
- No prompt search or repair round. Fixed-prompt single-token letter scoring
  implements the allowed constrained/scored output; invalid scores count wrong.
- Original inference completed, but result construction failed on the probe's
  absent id field. Saved L1-L3 predictions were aggregated unchanged. The 187
  probe lookup misses were re-inferred with the original
  frozen model/prompt/scorer, assigning stable probe:<file-row-index> IDs for
  serialization only. No VAL/L1/L2/L3 inference was repeated, and no errors were
  inspected or used for tuning. Original code remains byte-identical to frozen
  hashes; recovery code and saved-cohort hashes are in recovery.json.
- Peak memory is measured in the recovery process; the original peak and total
  wall time were lost at reporting failure. Original L5 timings are retained.
- Historical probe exposure and unknown pretrained corpus overlap remain.
  L4 is report-only evidence. Public external data is synthetic, and its inherited
  category mapping is an implementation convention, not independently reviewed gold.
- No new dependencies were installed. No internet inference or private reads.
  Only public model weights were downloaded; local source inputs were reused.
- Transformers reported the reference PyTorch causal convolution path because
  causal_conv1d is absent; no kernel installation or post-final optimization.
- Only plan/index are committed. Experiment code, notes, model and result artifacts
  stay local. Any follow-up requires new preregistration; section 5 is unchanged.
'''
    old=(PLANROOT/NAME).read_text()
    updated=old.split('## 9. Results (filled after execution)')[0]+results
    updated=updated.replace('- Status: ready',f'- Status: {status}')
    def section5(s):return s.split('## 5.')[1].split('## 6.')[0]
    if section5(updated)!=section5(old):raise ValueError('section 5 changed')
    (PLANROOT/NAME).write_text(updated,encoding='utf-8')
    index=PLANROOT/'README.md'
    text=index.read_text()
    if NAME not in text:
        index.write_text(text.rstrip()+f'\n| 2026-10-27 | [Zero-shot local LLM categorizer fallback]({NAME}) | {status} |\n',encoding='utf-8')
    (HERE/'LLM_FALLBACK_NOTES.md').write_text('# Zero-shot local LLM categorizer fallback\n\n'+results,encoding='utf-8')
    write(ROOT/'report_manifest.json',{'plan_sha256':sha(PLANROOT/NAME),'notes_sha256':sha(HERE/'LLM_FALLBACK_NOTES.md'),'section5_preserved':True,'eval_sha256':sha(ROOT/'eval.json')})
    print(table)

if __name__=='__main__':main()
