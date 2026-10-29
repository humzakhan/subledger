import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
from pathlib import Path
import json
import v33_pilot_render as r
root=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')
r.setup_fonts();plan=json.loads((root/'plan.json').read_text());plan['_render_pdf_set']=set(plan['render_pdf_ids']);plan['_ocr_noise_ids']=r.capture_ocr_noise_ids(plan)
paths=sorted((root/'statements').glob('*/*.truth.json'))[:730]
path=next(p for p in paths if not (root/'docs'/p.parent.name/p.name.split('-a')[0]/p.name.replace('.truth.json','.json')).exists())
result=r.render_one(str(root),path.relative_to(root).as_posix(),r.provenance(),plan)
print(json.dumps({k:v for k,v in result.items() if k!='record'}))
