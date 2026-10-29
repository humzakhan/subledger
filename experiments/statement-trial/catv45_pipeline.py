"""Authorized local pipeline; one GPU server plus one sequential CPU workload."""
from pathlib import Path
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE=Path(__file__).resolve().parent
OUT=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.5')

def main() -> None:
    for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
    audit_args=['--prefix']+[k for k in ('--mtp','--compact') if k in sys.argv]
    stages=[('llm',audit_args),('freeze',[]),('build',[]),('diagnostics',[]),('audit',[]),('extra_audit',[]),('new_gates',[]),('metadata',[]),('baselines',[])]
    if '--from-build' in sys.argv:stages=stages[2:]
    def run(stage: tuple[str,list[str]]) -> None:
        name,args=stage
        print('START45',name,flush=True)
        subprocess.run([sys.executable,'-u',str(HERE/f'catv45_{name}.py'),*args],check=True,cwd=HERE)
        print('DONE45',name,flush=True)
    if '--cpu-pairs' in sys.argv:
        if '--from-build' not in sys.argv:raise ValueError('CPU pairs require completed audit/freeze and released GPU server')
        probe=subprocess.run(['pgrep','-f','/mnt/d/models/llama.cpp/build/bin/llama-server.*--port 8145'],stdout=subprocess.DEVNULL)
        if probe.returncode!=1:raise ValueError('release own audit server before two CPU workloads')
        batches=[stages[:1],stages[1:3],stages[3:5],stages[5:7]]
    else:batches=[[stage] for stage in stages]
    for batch in batches:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(run,stage) for stage in batch]
            for f in futures:f.result()
        if any(name=='new_gates' for name,_ in batch):
            for file in ('readback_audit.json','precision_audit.json'):
                r=json.loads((OUT/'reports'/file).read_text())
                if any(r.get('violations',{}).values()) or any(r.get('parent_violations',{}).values()):raise ValueError('structural failure; no baseline fit: '+file)
                if any(n for groups in r.get('train_eval_group_overlaps',{}).values() for n in groups.values()) or any(r.get('merchant_descriptor_overlaps',{}).values()):raise ValueError('leakage failure; no baseline fit: '+file)
            r=json.loads((OUT/'reports/v45_new_gates.json').read_text())
            if any(r['violations'].values()):raise ValueError('new structural contract failure; no baseline fit')
    print('BUILD/MEASUREMENTS COMPLETE; separate actual Q6 read and final report remain.',flush=True)

if __name__=='__main__':main()
