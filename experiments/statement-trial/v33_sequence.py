"""Sequential resumable pilot phases, one active heavy worker and one GPU OCR."""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')
PHASES=[('render','v33_pilot_render.py',['--root',str(ROOT),'--workers','1']),
        ('verify','v33_pilot_phase.py',['verify']),('ocr','v33_pilot_phase.py',['ocr']),
        ('tasks','v33_pilot_phase.py',['tasks']),('matcher_audit','v33_export_audit.py',[]),
        ('export','v33_pilot_phase.py',['export']),('realism','v33_pilot_phase.py',['realism']),
        ('new_gates','v33_new_gates.py',[]),('sample','v33_review_sample.py',[]),('report','v33_report.py',[])]
def main():
    if (ROOT/'reports/v33_results.json').exists() and json.loads((ROOT/'reports/v33_results.json').read_text()).get('all_automated_gates_pass'):raise SystemExit('Passing pilot is frozen; register a new batch.')
    parser=argparse.ArgumentParser();parser.add_argument('--from-stage',default='render');args=parser.parse_args()
    env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1','TOKENIZERS_PARALLELISM':'false','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','PYTHONUNBUFFERED':'1'}
    path=ROOT/'reports/sequence.json';report=json.loads(path.read_text()) if path.exists() else {'schema':'v33-pilot-sequence-1','phases':{}}
    start=[name for name,_,_ in PHASES].index(args.from_stage)
    for name,script,argv in PHASES[start:]:
        report['active_phase']=name;path.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'phase':name,'state':'started'}),flush=True);t=time.monotonic()
        with (ROOT/'reports'/('phase-'+name+'.log')).open('w') as log:
            python='/home/humza/statement-trial/.venv/bin/python' if name=='ocr' else sys.executable
            result=subprocess.run([python,str(HERE/script),*argv],env=env,stdout=log,stderr=subprocess.STDOUT)
        report['phases'][name]={'exit_code':result.returncode,'seconds':round(time.monotonic()-t,2)}
        path.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'phase':name,**report['phases'][name]}),flush=True)
        if result.returncode:raise SystemExit(result.returncode)
    report['active_phase']=None;report['phase_execution_complete']=True;path.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
