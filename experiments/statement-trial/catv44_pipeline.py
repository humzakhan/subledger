"""Serial local dataset build/diagnostics/baselines; one heavy child, four threads."""
from pathlib import Path
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
OUT=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.4')

def main() -> None:
    for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
    from catv44_common import sha,write,NATIVE
    NATIVE.mkdir(exist_ok=True)
    frozen=json.loads((OUT/'frozen_splits.json').read_text())
    frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv44*.py')}
    write(OUT/'frozen_splits.json',frozen)
    for name in ('preflight','build','diagnostics','audit','extra_audit','baselines'):
        print('START44',name,flush=True)
        subprocess.run([sys.executable,'-u',str(HERE/f'catv44_{name}.py')],check=True,cwd=HERE)
        print('DONE44',name,flush=True)
        if name=='extra_audit':
            for file in ('readback_audit.json','precision_audit.json'):
                r=json.loads((OUT/'reports'/file).read_text())
                if any(r.get('violations',{}).values()) or any(r.get('parent_violations',{}).values()):raise ValueError('no baseline on structural errors: '+file)
    print('V44 BUILD DIAGNOSTICS BASELINES COMPLETE',flush=True)

if __name__=='__main__':main()
