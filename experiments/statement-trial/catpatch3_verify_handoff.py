"""Read-only freeze/hash/publication checks; no inference or model changes."""
import json,subprocess
from pathlib import Path
from catpatch3_setup import ROOT,HERE,sha,write
frozen=json.loads((ROOT/'reports/frozen_evaluation.json').read_text())
changed={n:{'frozen':h,'current':sha(HERE/n)} for n,h in frozen['code'].items() if sha(HERE/n)!=h}
if set(changed)!={'catpatch3_handoff.py'}:raise ValueError('unexpected post-score code changes: '+str(changed))
write(ROOT/'reports/reporting_deviation.json',{'reporting_only_change':changed,'reason':'Read main Git log from primary checkout instead of Windows-created worktree metadata under WSL; add disclosure to handoff. No inference/model/tuning changes.'})
for n,h in frozen['models'].items():
    if sha(ROOT/'models'/n)!=h:raise ValueError('frozen model changed: '+n)
for n,h in frozen['inputs'].items():
    if sha(ROOT/n)!=h:raise ValueError('frozen input changed: '+n)
for s,h in frozen['row_hashes'].items():
    if sha(ROOT/'tasks/categorizer'/f'{s}.jsonl')!=h:raise ValueError('frozen rows changed: '+s)
registration=subprocess.check_output(['git','log','main','--format=%H','--grep=^plans: pre-register categorizer patch 3','-1'],cwd=HERE).decode().strip()
committed=subprocess.check_output(['git','show',registration+':planning/plans/2026-10-27-categorizer-patch-3.md'],cwd=HERE).decode('utf-8-sig')
plan=Path('/mnt/f/projects/fml-catpatch3-main/planning/plans/2026-10-27-categorizer-patch-3.md').read_text()
if committed.split('## 5.')[1].split('## 6.')[0]!=plan.split('## 5.')[1].split('## 6.')[0]:raise ValueError('section5 changed')
r=json.loads((ROOT/'reports/eval.json').read_text())
print(json.dumps({'frozen_model_inputs_unchanged':True,'section5_unchanged':True,'reporting_only_change':changed,'gates':r['gates'],'lookup_hits':r['F1']['lookup_hits'],'new_miss':r['F1']['lookup_misses'],'inference_cost':r['inference_cost'],'model_weights_sha':sha(ROOT/'models/multilingual-e5-small/model.safetensors'),'model_sha':sha(ROOT/'models/categorizer-v3.joblib'),'eval_sha':sha(ROOT/'reports/eval.json'),'F5_raw_buckets':{k:v['raw_accuracy'] for k,v in r['F5']['buckets'].items()}},indent=2),flush=True)
