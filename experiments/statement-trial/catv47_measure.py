"""Bounded measurement continuation after amount-rule corrections."""
import subprocess,sys,os
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
here=Path(__file__).resolve().parent
for stage in ('preservation','verify','report'):
 subprocess.run([sys.executable,'-u',str(here/f'catv47_{stage}.py')],cwd=here,check=True)
