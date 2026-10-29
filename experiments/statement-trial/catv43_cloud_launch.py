"""Detach the complete bounded job from the Windows command console."""
from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
log=Path('/home/humza/tickmark-train/catv43-cloud-final.log')
with log.open('ab',buffering=0) as output:
    job=subprocess.Popen([sys.executable,'-u',str(here/'catv43_cloud_pipeline.py')],cwd=here,
      stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
print('Detached full controller PID',job.pid,'log',log,flush=True)
