"""Run from a separate hidden Windows WSL process, not the shared tool console."""
from pathlib import Path
import os
import subprocess
import sys

here=Path(__file__).resolve().parent
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
log=Path('/home/humza/tickmark-train/catv43-windows-final.log')
with log.open('ab',buffering=0) as output:
    for script in ('catv43_restart','catv43_local_pipeline'):
        subprocess.run([sys.executable,'-u',str(here/(script+'.py'))],cwd=here,stdin=subprocess.DEVNULL,
          stdout=output,stderr=subprocess.STDOUT,check=True)
