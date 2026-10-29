from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
import json,runpy
from pathlib import Path
import v33_pilot_render as render
import v33_render_verify as verify
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')
render.setup_fonts();plan=json.loads((ROOT/'plan.json').read_text());plan['_render_pdf_set']=set(plan['render_pdf_ids']);plan['_ocr_noise_ids']=render.capture_ocr_noise_ids(plan)
extract=runpy.run_path(str(Path(__file__).with_name('v33_extract.py')))
validate=runpy.run_path(str(Path(__file__).parent.parent/'real-extract/validate.py'))
compare=runpy.run_path(str(Path(__file__).with_name('reallike_trial.py')))['compare']
results={}
for probe in [*sorted(render.REAL),'tangerine_chq_single']:
    family='tangerine_chq' if probe=='tangerine_chq_single' else probe
    doc=next(d for d in plan['documents'] if d['layout_family']==family and d['id'] in plan['_render_pdf_set'] and (probe!='tangerine_chq_single' or d['household']=='h00088'))
    truth_path=ROOT/'statements'/doc['split']/(doc['id']+'.truth.json')
    result=render.render_one(str(ROOT),truth_path.relative_to(ROOT).as_posix(),render.provenance(),plan)
    if result['status']=='failed':results[probe]=result;continue
    artifact=next(a for a in result['record']['artifacts'] if a['kind']=='pdf')
    result=verify.gate5(json.loads(truth_path.read_text()),json.loads((ROOT/artifact['sidecar']).read_text()),ROOT/artifact['path'],extract,validate,compare)
    results[probe]=result
(ROOT/'reports/native_probe.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({k:{'pass':v.get('pass'),'rows':v.get('rows'),'projection_mismatches':v.get('projection_mismatches')} for k,v in results.items()}))
raise SystemExit(any(not v.get('pass') for v in results.values()))
