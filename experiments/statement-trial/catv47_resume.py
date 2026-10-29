"""Resume unchanged-shard checks from their durable stage receipts."""
import subprocess,sys,os
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
here=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-u',str(here/'catv47_verify.py'),'--resume'],cwd=here,check=True)
subprocess.run([sys.executable,'-u',str(here/'catv47_report.py')],cwd=here,check=True)
