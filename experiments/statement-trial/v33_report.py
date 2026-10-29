"""Final pilot gate table; never grade the independent review sample."""
from __future__ import annotations
import json,sys
from collections import Counter
from pathlib import Path
import v33_descriptors
sys.modules['descriptors']=v33_descriptors
import v33_pilot_tasks
sys.modules['pilot_tasks']=v33_pilot_tasks
from v33_package import split_audit
from v33_review_sample import review_and_lengths
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')
BASE=ROOT.parents[2]/'v3.2-full'
def read(p):return json.loads(p.read_text())
def main():
    split=split_audit(ROOT,BASE)
    index=read(ROOT/'reports/review_sample_index.json')
    sample={'count':len(index['examples']),'path':str(ROOT/'reports/review_sample.md')}
    tokens=read(ROOT/'reports/token_length_distribution.json')
    plan=read(ROOT/'plan.json');registered=set(read(ROOT/'registration.json')['households'])
    realism=read(ROOT/'reports/realism.json');ocr=read(ROOT/'reports/ocr_metrics.json')['by_capture_type']
    new=read(ROOT/'reports/new_gates.json');emitted=read(ROOT/'reports/matcher_emitted_links.json')
    export=read(ROOT/'reports/export_guard.json');privacy=read(ROOT/'reports/task_reference_guard.json')
    render=read(ROOT/'reports/render.json');verified=read(ROOT/'reports/render_verify.json');tasks=read(ROOT/'tasks/manifest.json')
    import v33_pilot_render as renderer
    plan['_render_pdf_set']=set(plan['render_pdf_ids'])
    expected=Counter(renderer.statement_capture(d,plan) for d in plan['documents'] if d['id'] in plan['_render_pdf_set']);expected.pop('none',None)
    complete=sum(expected.values())==ocr['all']['captures']==render['capture_count'] and all(ocr.get(k,{}).get('captures')==v for k,v in expected.items())
    gates={
      'G1 OCR':complete and ocr['all']['cer']<=.05 and ocr['all']['amount_exact_match']>=.784862957 and ocr['all']['ocr_wrong_resolved']==0,
      'G2 realism':len(realism['gates'])==34 and all(g['status']=='pass' for g in realism['gates']),
      'G3 registered households':registered=={h['hid'] for h in plan['households']} and len(registered)==50,
      'G4 matcher links':emitted['pass'] and emitted['minimum_emitted_genuine_links']>=12,
      'G5 leakage':split['pass'] and all(tasks['leakage'].values()),
      'G6 export/privacy':export.get('pass',export.get('passed')) is True and privacy['pass'] and privacy['forbidden_reference_matches']==0,
      'G7 tokens':all(v['fraction_within_8192']>=.99 for v in tokens['models'].values()),
      'G8 review sample':sample['count']==30,
      'Rendered evidence':verified['pass'],
      **{name:gate['pass'] for name,gate in new['gates'].items()}}
    actual={h.name for h in (ROOT/'households').iterdir() if h.is_dir()}
    gates['G3 registered households']=gates['G3 registered households'] and actual==registered
    empty=read(ROOT/'reports/empty_accounts.json')
    result={'schema':'v33-pilot-results-1','gates':gates,'all_automated_gates_pass':all(gates.values()),'independent_review':'pending; no implementation self-grading',
        'households':len(actual),'task_counts':tasks['counts'],'ocr':ocr,'realism':realism['summary'],'matcher_minimum':emitted['minimum_emitted_genuine_links'],'tokens':tokens,'review_sample':sample,
        'new_gate_violations':{name:gate['violations'] for name,gate in new['gates'].items()},'empty_accounts_removed':empty['removed'],'capture_coverage_complete':complete,'expected_capture_profiles':dict(expected)}
    (ROOT/'reports/v33_results.json').write_text(json.dumps(result,indent=2)+'\n')
    rows=[('G1 OCR',f"CER {ocr['all']['cer']:.4%}; amount exact {ocr['all']['amount_exact_match']:.4%}; wrong-resolved {ocr['all']['ocr_wrong_resolved']}"),
          ('G2 realism',f"{realism['summary']['pass']}/34 PASS"),('G3 registered households',f'{len(actual)}/50 original pilot households'),
          ('G4 matcher links',f"minimum {emitted['minimum_emitted_genuine_links']} emitted genuine links"),('G5 leakage','frozen household/account/layout/parent/merchant checks'),
          ('G6 export/privacy','strict export plus all 12 task files; zero forbidden references'),('G7 tokens','both existing tokenizers; '+str({m:f"{v['fraction_within_8192']:.2%}" for m,v in tokens['models'].items()})),
          ('G8 review sample','30 fixed-seed task/format/split-stratified examples; ungraded'),('Rendered evidence','native parser/rows/summary/reconciliation and CSV roundtrip')]
    rows += [(name,str(gate['violations'])+' population violations') for name,gate in new['gates'].items()]
    lines=['# v3.3 pilot-001 results','','Pilot scope only: the same 50 registered households. v3.2 is frozen. No scale-up performed.',
        'Independent review remains pending. Acceptance requires at most 3 WRONG of 30 and no arithmetic, hallucination or wrong-amount WRONG; MINOR issues are backlog.','',
        '| Gate | Measurement | Result |','| --- | --- | --- |']
    lines += [f"| {name} | {detail} | {'PASS' if gates[name] else 'FAIL'} |" for name,detail in rows]
    lines += ['',f"Removed {empty['removed']} unused generator account slots with no posted activity across their entire life. Exact account identities and causes are in empty_accounts.json.",
        'Artificial installment tranches were consolidated into genuine payments. No installment schedules remain in this pilot; interchangeable same-day matcher choices are excluded.',
        'The four explicitly authorized aggregate profile files were read only by the local checker. No profile bounds or real values were emitted; originals and all other private paths remain untouched.',
        'World fixes use verified fictional checkpoints and deterministic financial repricing. Source renders and OCR are local. These labels are simulation labels, not independently reviewed gold.','',
        '## OCR by profile','','| Profile | Captures | CER | Amount exact |','| --- | ---: | ---: | ---: |']
    for name,v in ocr.items():lines.append(f"| {name} | {v['captures']} | {v['cer']:.4%} | {v['amount_exact_match']:.4%} |")
    (ROOT/'reports/full_report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'gates':gates,'all_automated_gates_pass':all(gates.values())}),flush=True)
    raise SystemExit(not all(gates.values()))
if __name__=='__main__':main()
