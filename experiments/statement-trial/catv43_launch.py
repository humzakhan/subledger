"""Launch a bounded detached local job, preserving logs through console closure."""
from pathlib import Path
import os
import subprocess
import sys

here=Path(__file__).resolve().parent
env=os.environ.copy()
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):env[key]='4'
log=Path('/home/humza/tickmark-train/catv43-pipeline-final.log')
with log.open('ab',buffering=0) as output:
    subprocess.run([sys.executable,'-u',str(here/'catv43_restart.py')],cwd=here,env=env,
      stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,check=True)
    job=subprocess.Popen([sys.executable,'-u',str(here/'catv43_local_pipeline.py')],cwd=here,env=env,
      stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
print('Detached categorizer pipeline PID',job.pid,'log',log,flush=True)
