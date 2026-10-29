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
    run('catv42_diagnostics')
    run('catv42_audit')

def main() -> None:
    for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        os.environ[name]='4'
    run('catv42_build')
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(measurements),pool.submit(run,'catv42_baselines')]
        for job in jobs:job.result()
    print('BUILD AND MEASUREMENTS COMPLETE; informational self-review and independent parent review remain.',flush=True)

if __name__=='__main__':main()
