"""Sequential continuation; never regenerates parents or split assignments."""
import os,subprocess,sys
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='4'
here=Path(__file__).resolve().parent
import hashlib,json
from catv47_patch import OUT,dump
model=Path('/mnt/d/models/qwen35-9b/Qwen3.5-9B-Q4_K_M.gguf')
with model.open('rb') as handle:model_sha=hashlib.file_digest(handle,'sha256').hexdigest()
dump(OUT/'reports/b2b_audit_metadata.json',{'model_path':str(model),'model_sha256':model_sha,'seed':20261028747,'temperature':0,'native_threads':4,'slots':1,'gpu_layers':20,'scope':'B2B-cued identities only; untrusted listing input; local loopback HTTP'})
# Freeze the filtered train merchant denominator before the QC-only replay.
subprocess.run([sys.executable,'-u',str(here/'catv47_city_filter.py')],cwd=here,check=True)
subprocess.run([sys.executable,'-u',str(here/'catv47_patch.py'),'--qc'],cwd=here,check=True)
for stage in ('city_filter','preservation','verify'):
 subprocess.run([sys.executable,'-u',str(here/f'catv47_{stage}.py')],cwd=here,check=True)





