import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
import cProfile
import json,pickle,sys
from pathlib import Path
import v32_world
base=Path('/mnt/f/projects/finance-models-data/synthetic')
r=json.loads((base/'v3.3-full/batches/pilot-001/registration.json').read_text())
checkpoint=next((base/'.v3.2-full-checkpoints/world-52e5e4973e-07959d1fbe-366ef9b719-a3285cf92d-abd69af53f-7a245efe6f-fcce521f93').glob('group-*/'+r['households'][0]+'.pickle'))
with checkpoint.open('rb') as f: h=pickle.load(f)
print(json.dumps({'python':sys.version.split()[0],'household':h.hid,'attributes':sorted(h.__dict__),'rows':len(h.rows),'accounts':len(h.accounts)}))
