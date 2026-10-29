"""Authorized local build and dataset-only diagnostics; two heavy children maximum."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent

def run(name: str) -> None:
    print('START',name,flush=True)
    subprocess.run([sys.executable,'-u',str(HERE/(name+'.py'))],check=True)
    print('DONE',name,flush=True)

def measurements() -> None:
    run('catv43_diagnostics')
    run('catv43_audit')
    run('catv43_extra_audit')
    import json
    root=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.3/reports')
    for name in ('readback_audit.json','precision_audit.json'):
        audit=json.loads((root/name).read_text())
        if any(audit.get('violations',{}).values()) or any(audit.get('parent_violations',{}).values()):
            raise ValueError('structural readback failed; no baseline fit: '+name)

def main() -> None:
    for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        os.environ[name]='4'
    run('catv43_build')
    measurements()
    run('catv43_baselines')
    print('BUILD AND MEASUREMENTS COMPLETE; informational self-review and independent parent review remain.',flush=True)

if __name__=='__main__':main()
