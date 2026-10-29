"""Complete source correction, metadata freeze and serial bounded final build."""
from pathlib import Path
import os
import subprocess
import sys

here=Path(__file__).resolve().parent
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
for script in ('catv43_cloud_freeze','catv43_preflight','catv43_restart','catv43_local_pipeline'):
    print('CONTROLLER START',script,flush=True)
    subprocess.run([sys.executable,'-u',str(here/(script+'.py'))],cwd=here,check=True)
    print('CONTROLLER DONE',script,flush=True)
