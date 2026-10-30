"""Real-dev gate and an atomic once-per-artifact holdout attempt receipt."""
from __future__ import annotations
import argparse
import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone
from finlab.lab.paths import lab_root, check_path
from finlab.lab.data import metadata, canonical
from finlab.lab.train import load_model, work_rows, score_rows, registry_rows, normalized
from finlab.lab.evaluate.io import Inputs
from finlab.lab.evaluate.runner import evaluate

BARS={'categorizer':{'precision':.95,'coverage':.70},'matcher':{'precision':.99,'recall':.95}}

def claim_receipt(candidate_sha: str) -> Path:
    if not re.fullmatch('[0-9a-f]{64}',candidate_sha): raise ValueError('candidate_hash')
    folder=lab_root()/'holdout-receipts';folder.mkdir(parents=True,exist_ok=True)
    path=folder/(candidate_sha+'.json')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(canonical({'candidate_sha':candidate_sha,'status':'started','utc':datetime.now(timezone.utc).isoformat()}))
        stream.flush();os.fsync(stream.fileno())
    return path

def finish_receipt(path: Path, status: str, report: dict | None = None) -> None:
    value=json.loads(path.read_text(encoding='utf-8'));value.update(status=status)
    if report is not None: value['report']=report
    temporary=path.with_suffix('.tmp')
    with temporary.open('xb') as stream:
        stream.write(canonical(value));stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)

def no_regression(candidate: dict, current: dict) -> bool:
    if candidate.get('input_sha256')!=current.get('input_sha256'): return False
    a=candidate['results']['metrics'];b=current['results']['metrics']
    names=[n for n in b if n not in {'brier','coverage_at_95'}]
    return bool(names) and all(n in a and a[n].get('value') is not None and b[n].get('value') is not None and a[n]['value']>=b[n]['value'] for n in names)

def gate(candidate: Path, current: Path, *, smoke_candidate: Path | None = None,
         smoke_current: Path | None = None, replay_candidate: Path | None = None,
         replay_current: Path | None = None, allow_holdout: bool = False,
         holdout_root: Path | None = None) -> dict:
    m,model=load_model(candidate);old,baseline=load_model(current)
    component=m['component']; reasons=[]
    if old['component']!=component: raise ValueError('component_mismatch')
    if m['fictional_eval'] or old['fictional_eval'] or m['eval_target']!='real-dev' or old['eval_target']!='real-dev':
        return {'status':'blocked','reasons':['real_dev_required'],'status_row':'| '+component+' | blocked: real-dev evidence required |'}
    from finlab.lab.paths import real_root
    if component=='categorizer':
        from finlab.lab.train.real import dev_rows
        data,hashes=dev_rows(m['recipe'].get('real_dataset', {'name':'real-gold-split','version':'v1'}))
        data=[r for r in data if r['tier']=='gold' and r['eval_eligible'] is True]
    else:
        data,hashes=work_rows(component,check_path(real_root()))
    if hashes!=m['eval_data_hashes'] or hashes!=old['eval_data_hashes']: raise ValueError('frozen_eval_inputs_changed')
    report=score_rows(component,data,model,baseline)
    if report['groups']<20: reasons.append('insufficient_independent_groups')
    for name,bar in BARS[component].items():
        ci=report['metrics'][name]['ci95']
        if not ci or ci[0]<bar: reasons.append('bar:'+name)
    primary='accuracy' if component=='categorizer' else 'f1'
    ci=report['candidate_minus_baseline'][primary]['ci95']
    if not ci or ci[0]<=0: reasons.append('paired_gain_required')
    for name in BARS[component]:
        ci=report['candidate_minus_baseline'][name]['ci95']
        if not ci or ci[0]<0: reasons.append('paired_regression:'+name)
    if not smoke_candidate or not smoke_current: reasons.append('fictional_smoke_required')
    else:
        smoke=metadata(smoke_candidate);oldsmoke=metadata(smoke_current)
        metric='accuracy' if component=='categorizer' else 'f1'
        # smoke provenance must be explicitly fictional and tied to each artifact.
        if component=='categorizer' and smoke.get('population')!='cat-1k': reasons.append('cat_1k_l3_smoke_required')
        if smoke.get('fictional') is not True or oldsmoke.get('fictional') is not True or smoke.get('candidate_sha')!=m['candidate_sha'] or oldsmoke.get('candidate_sha')!=old['candidate_sha'] or not no_regression(smoke,oldsmoke): reasons.append('smoke_regression_or_provenance')
        value=smoke['results']['metrics'].get(metric,{}).get('value')
        if value is None or value < (.79 if component=='categorizer' else .99): reasons.append('smoke_floor')
    if replay_candidate or replay_current:
        if not replay_candidate or not replay_current:
            reasons.append('replay_regression_or_missing')
        else:
            replay=metadata(replay_candidate);previous=metadata(replay_current)
            if replay.get('candidate_sha')!=m['candidate_sha'] or previous.get('candidate_sha')!=old['candidate_sha'] or not no_regression(replay,previous): reasons.append('replay_regression_or_provenance')
    result={'status':'blocked' if reasons else 'dev_pass','reasons':reasons,'paired':report['candidate_minus_baseline']}
    if not reasons and allow_holdout:
        if holdout_root is None: raise ValueError('explicit_frozen_holdout_export_required')
        # Receipt precedes every holdout read, including failed/partial loading.
        receipt=claim_receipt(m['candidate_sha'])
        try:
            if component=='categorizer':
                held=evaluate(component,model,root=holdout_root,out=lab_root()/'runs'/m['run_id']/'confirmation',predictor_version=m['candidate_sha'],gate=True,current=baseline)
            else:
                inputs=Inputs(gate=True);heldrows,_=work_rows(component,holdout_root,inputs=inputs)
                predictions=lab_root()/'models'/m['run_id']/'confirmation-predictions.jsonl'
                predictions.write_bytes(b''.join(canonical(p)+b'\n' for p in model.predict(heldrows)))
                def old_predictions(root,source,inputs): return baseline.predict(heldrows)
                held=evaluate(component,predictions,root=holdout_root,out=lab_root()/'runs'/m['run_id']/'confirmation',gate=True,current=old_predictions)
            passed=all(held['results']['metrics'][name]['ci95'] and held['results']['metrics'][name]['ci95'][0]>=bar for name,bar in BARS[component].items())
            paired=held['results']['candidate_minus_baseline']
            passed=passed and all(paired[name]['ci95'] and paired[name]['ci95'][0]>=0 for name in BARS[component])
            result['status']='confirmed' if passed else 'holdout_failed'
            finish_receipt(receipt,result['status'],held)
        except Exception:
            finish_receipt(receipt,'failed_or_partial');raise
    result['status_row']='| '+component+' | '+result['status']+' | candidate '+m['candidate_sha'][:12]+' |'
    return result

def main() -> int:
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('--current',type=Path,required=True)
    for name in ('smoke-candidate','smoke-current','replay-candidate','replay-current','holdout-root'): p.add_argument('--'+name,type=Path)
    p.add_argument('--allow-holdout',action='store_true');a=p.parse_args()
    try:
        result=gate(a.candidate,a.current,smoke_candidate=a.smoke_candidate,smoke_current=a.smoke_current,replay_candidate=a.replay_candidate,replay_current=a.replay_current,allow_holdout=a.allow_holdout,holdout_root=a.holdout_root)
        print(json.dumps(result));return 0 if result['status'] in {'dev_pass','confirmed'} else 1
    except FileExistsError:
        print('{"status":"blocked","reason":"holdout_receipt_exists"}');return 2
    except Exception:
        print('{"status":"blocked","reason":"gate_refused_or_failed"}');return 2

if __name__=='__main__': raise SystemExit(main())
