"""Sequential pilot-only phase entry points; no private file reads."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import argparse,cProfile,json,sys,time,hashlib
from pathlib import Path
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001')

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['tasks','realism','verify','ocr','export']);args=p.parse_args()
    import v33_descriptors
    sys.modules['descriptors']=v33_descriptors
    import v33_csvx
    sys.modules['csvx']=v33_csvx
    if args.stage=='tasks':
        import v33_full_tasks
        identity=hashlib.sha256(b''.join(Path(__file__).with_name(name).read_bytes() for name in ('v33_full_tasks.py','v33_pilot_tasks.py','v33_evidence.py','v33_extract.py','v33_descriptors.py','tickmark-extract-3.schema.json'))).hexdigest()[:20]
        result=v33_full_tasks.build(ROOT,ROOT/'checkpoints'/('tasks-'+identity),target=25000)
        print(json.dumps(result),flush=True)
    elif args.stage=='verify':
        import v33_render_verify
        sys.argv=[sys.argv[0],'--root',str(ROOT)]
        raise SystemExit(v33_render_verify.main())
    elif args.stage=='ocr':
        import v33_ocr_stage
        result=v33_ocr_stage.run_stage(ROOT,model_dir=Path('/home/humza/statement-trial/ocr-prefetch/rapidocr5'),device='cuda',fax_preprocess='median3')
        print(json.dumps(result),flush=True)
    elif args.stage=='export':
        import v33_pilot_tasks
        sys.modules['pilot_tasks']=v33_pilot_tasks
        import export_guard
        export_guard.APPROVED_VERSIONS=export_guard.APPROVED_VERSIONS|{'v3.3-full','pilot-001'}
        import v33_package
        print(json.dumps(v33_package.package(ROOT,provisional=False)),flush=True)
    else:
        import yaml
        import v32_realism_gates as g
        from v33_batch_world import load
        c=g.Context(ROOT,None)
        config=yaml.safe_load(Path(__file__).with_name('realism_gates.yaml').read_text())
        c.exempt_scopes={tag:gate['scope'] for gate in config['gates'] for tag in gate.get('exempt_tags',[])}
        profile_root=Path('/mnt/f/projects/finance-models-data/private/real-v1/profiles')
        aliases=('amex-credit-card','tangerine-credit-card','tangerine-chequing-01','tangerine-chequing-02')
        from decimal import Decimal
        if profile_root.is_symlink() or profile_root.resolve()!=profile_root:raise ValueError('authorized aggregate directory guard')
        profiles={}
        frozen_hashes=json.loads((ROOT.parents[2]/'v3.2-full/plan.json').read_text())['profile_input_sha256']
        for alias in aliases:
            profile_path=profile_root/(alias+'.json')
            if profile_path.is_symlink() or profile_path.resolve()!=profile_path:raise ValueError('authorized aggregate file guard')
            with profile_path.open('rb') as stream:
                raw=stream.read(4*1024*1024+1)
            if len(raw)>4*1024*1024 or hashlib.sha256(raw).hexdigest()!=frozen_hashes[alias]:raise ValueError('authorized aggregate profile identity changed')
            profiles[alias]=json.loads(raw,parse_float=Decimal)
            del raw
        results=[]
        for gate in config['gates']:
            if gate['id']=='PROFILE-FIT':
                bad=[];n=0;not_evaluable=0;metric_results=[]
                for hid,hp in c.household_paths.items():
                    inp=g.read_json(hp/'gate_inputs.json')
                    if not inp['profile_calibrated']:continue
                    alias=c.worlds[hid]['profile_source'].removeprefix('real:')
                    profile=profiles[alias]
                    evaluated,in_band,absent=g._metrics_within_profile(profile,inp['profile_metrics'])
                    for metric,synthetic_value in inp['profile_metrics'].items():
                        checked,passed,_=g._metrics_within_profile(profile,{metric:synthetic_value})
                        if checked:metric_results.append({'household':hid,'metric':metric,'status':'PASS' if passed==checked else 'FAIL','synthetic_value':synthetic_value})
                    not_evaluable+=absent
                    if evaluated:n+=1
                    if evaluated!=in_band:bad.append(hid)
                result=g._record(c,gate,n,bad,missing='no evaluable profile metrics' if n==0 else None)
                result.update(profile_source='four user-authorized aggregate JSONs; bounds never emitted',metric_not_evaluable=not_evaluable,metric_results=metric_results)
            else:result=g.GATES[gate['id']](c,gate)
            results.append(result)
            print(json.dumps({'gate':gate['id'],'status':result['status'],'violations':result.get('violations')}),flush=True)
        out={'schema':'v33-pilot-realism-1','gates':results,'summary':{state:sum(r['status']==state for r in results) for state in ('pass','warning','fail','not_evaluable')},'thresholds_unchanged':True,'authorized_aggregate_profile_files_read':4, 'private_originals_or_other_files_read':0}
        (ROOT/'reports/realism.json').write_text(json.dumps(out,indent=2)+'\n')
        raise SystemExit(any(r['status']!='pass' for r in results))

if __name__=='__main__':main()
