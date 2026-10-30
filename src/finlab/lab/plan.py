"""One bounded next decision, never an autonomous execution loop."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from finlab.lab.data import metadata
from finlab.lab.ledger import read

def load_card(path: Path) -> dict:
    c=metadata(path)
    if not isinstance(c,dict) or not all(k in c for k in ('plan_id','hypothesis','metric','bar','baseline','max_runs','max_minutes')): raise ValueError('plan_contract')
    c.setdefault('patience',2); c.setdefault('size_ladder',['tiny','pilot','full'])
    for k in ('max_runs','patience'):
        if type(c[k]) is not int or c[k]<1: raise ValueError('plan_budget')
    for k in ('bar','max_minutes'):
        if type(c[k]) not in (int,float) or not math.isfinite(c[k]) or c[k]<=0: raise ValueError('plan_numeric')
    if c['metric'] not in {'accuracy','precision','coverage','recall','f1','macro_f1'}: raise ValueError('higher_is_better_metric_required')
    b=c['baseline']
    if not isinstance(b,dict) or not isinstance(b.get('ci95'),list) or len(b['ci95'])!=2 or not 0<=b['ci95'][0]<=b['ci95'][1]<=1: raise ValueError('baseline_ci')
    if c['size_ladder']!=['tiny','pilot','full']: raise ValueError('size_ladder')
    return c

def next_decision(c: dict, runs: list[dict]) -> dict:
    def decision(value: str, reason: str) -> dict: return {'decision':value,'reason':reason}
    if len(runs)>=c['max_runs']: return decision('stop:runs','Maximum run count reached, including failed attempts.')
    if sum(r['wall_seconds'] for r in runs)>=60*c['max_minutes']: return decision('stop:budget','Wall-time budget exhausted.')
    good=[r for r in runs if r['status']=='completed' and r.get('metrics',{}).get(c['metric'],{}).get('ci95')]
    if not good: return decision('scale_up','Start at tiny; no successful metric estimate yet.')
    best=None; stale=0
    for r in runs:
        if r not in good:
            if best is not None: stale+=1
            continue
        m=r['metrics'][c['metric']]
        if best is None or m['ci95'][0]>best['ci95'][1]: best=m; stale=0
        else:
            stale+=1
            if m['value']>best['value']: best=m
    if stale>=c['patience']: return decision('stop:patience','No CI-separated gain over the incumbent within patience.')
    last=good[-1]; m=last['metrics'][c['metric']]; size=last['sample_size']
    if size=='full' and m['ci95'][0]>=c['bar']: return decision('stop:bar','Full run meets the pre-registered bar.')
    if size=='pilot' and m['ci95'][0]>=c['bar']: return decision('full_run','Pilot lower confidence bound already reaches the bar.')
    if size in ('tiny','pilot') and m['ci95'][0]>c['baseline']['ci95'][1]: return decision('scale_up','Gain over baseline has separated CIs; advance one ladder rung.')
    shapes=last.get('error_shapes',[])
    if not shapes: return decision('stop:insufficient_shapes','No privacy-safe error shape supports a patch.')
    # Public category names and fixed shape keys only; never echo raw identifiers.
    worst=max(shapes,key=lambda s:s['count'])
    return decision('patch_slice:'+str(worst.get('gold','unknown')),'Largest published error shape by count.')

def main() -> int:
    p=argparse.ArgumentParser();p.add_argument('command',choices=['next']);p.add_argument('card',type=Path);a=p.parse_args()
    try:
        c=load_card(a.card);print(json.dumps(next_decision(c,read(c['plan_id']))));return 0
    except (ValueError,KeyError,TypeError,OSError):
        print(json.dumps({'decision':'stop:invalid_card_or_ledger','reason':'Plan or ledger contract refused.'}));return 2

if __name__=='__main__': raise SystemExit(main())
