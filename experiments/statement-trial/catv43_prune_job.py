"""Bounded final source exclusion, rescore, readback and baseline job."""
from pathlib import Path
import os
import subprocess
import sys

here=Path(__file__).resolve().parent
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
with Path('/home/humza/tickmark-train/catv43-prune-final.log').open('ab',buffering=0) as output:
    for script in ('catv43_prune','catv43_preflight','catv43_local_pipeline'):
        command=[sys.executable,'-u',str(here/(script+'.py'))]
        if script=='catv43_prune':command+=sys.argv[1:]
        subprocess.run(command,cwd=here,stdin=subprocess.DEVNULL,
          stdout=output,stderr=subprocess.STDOUT,check=True)
