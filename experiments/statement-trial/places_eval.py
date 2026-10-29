"""Frozen public rendered-descriptor experiment: VAL calibration, one final cut."""
from __future__ import annotations
import argparse
import hashlib
import json
import random
import sqlite3
import sys
import time
from dataclasses import asdict
from pathlib import Path
from collections import Counter
import yaml
from places_sources import ROOT, HERE, WORK, sha, write
from places_lookup import PlacesLookup, norm_key
from places_build import group_hash

def sample(db: sqlite3.Connection, where: str, seed: int, cap: int=2000) -> tuple[list[dict],int]:
    rng=random.Random(seed);result=[];n=0
    db.row_factory=sqlite3.Row
    sql='SELECT id,name,l3,city,region,country,city_group,business_group FROM places WHERE '+where+' ORDER BY id'
    for row in db.execute(sql):
        n+=1;value=dict(row)
        if len(result)<cap:result.append(value)
        elif (j:=rng.randrange(n))<cap:result[j]=value
    return result,n

def rendered(r: dict) -> list[dict]:
    name=r['name'];suffix=' '+r['city']+' '+r['region'] if r['city'] and r['region'] else ''
    variants=[('processor','SQ *'+name.upper()+suffix),('store',name.upper()+' STORE #714'+suffix),
      ('truncate22','TST*'+name.upper()[:22]+suffix),('truncate25','PAYPAL *'+name.upper()[:25]+suffix),
      ('accent_loss',norm_key(name).upper()+suffix),('uppercase',name.upper())]
    return [{**r,'variant':kind,'descriptor':text} for kind,text in variants]

def prepare() -> None:
    out=ROOT/'evaluation';out.mkdir(exist_ok=False)
    with sqlite3.connect(ROOT/'places_v1.sqlite') as db:
        db.create_function('name_fold',1,lambda s:group_hash(s)%10,deterministic=True)
        cohorts={}
        specs={'val':('city_fold=0 AND business_fold=0 AND name_fold(norm_key)=0 AND control_holdout=0',202610270),
               'test':('city_fold=1 AND business_fold=1 AND name_fold(norm_key)=1 AND control_holdout=0',202610271),
               'control':('control_holdout=1',202610272)}
        groups={}
        for name,(where,seed) in specs.items():
            places,total=sample(db,where,seed)
            groups[name]={'cities':set(r['city_group'] for r in places),'businesses':set(r['business_group'] for r in places),
                          'names':set(norm_key(r['name']) for r in places)}
            path=out/(name+'.jsonl')
            with path.open('w',encoding='utf-8') as f:
                for r in places:
                    for v in rendered(r): f.write(json.dumps(v,ensure_ascii=False)+'\n')
            cohorts[name]={'eligible_places':total,'sampled_places':len(places),'descriptors':len(places)*6,
                           'filter':where,'seed':seed,'sha256':sha(path)}
        if any(groups['val'][k]&groups['test'][k] for k in ('cities','businesses','names')):
            raise ValueError('VAL/test group leakage')
    write(out/'splits.json',{'cohorts':cohorts,'city_business_overlap':0,
        'truth':'source_category_and_source_place_identity_not_human_reviewed_real_statements',
        'chain_layer':'not_used_for_exact_place_metrics','render_version':'places-render-1'})
    print(cohorts,flush=True)

def infer(name: str, threshold: float, margin: float) -> list[dict]:
    result=[]
    control=name=='control'
    with PlacesLookup(ROOT/'places_v1.sqlite',threshold,margin,control=control) as lookup:
        for i,line in enumerate((ROOT/'evaluation'/(name+'.jsonl')).open()):
            row=json.loads(line);start=time.perf_counter_ns();hit=lookup.match(row['descriptor'])
            elapsed=(time.perf_counter_ns()-start)/1e6
            result.append({'id':row['id'],'l3':row['l3'],'variant':row['variant'],
                'hit':asdict(hit),'ms':elapsed})
            if (i+1)%2000==0: print(name,i+1,flush=True)
    return result

def stats(rows: list[dict], threshold: float, margin: float) -> dict:
    covered=[]
    for r in rows:
        h=r['hit']
        if h['top1_id'] is not None and h['top1_l3']!='unmapped' and h['reason']!='source_category_disagreement' and h['confidence']>=threshold and h['margin']>=margin:
            covered.append(r)
    leaf=yaml.safe_load((ROOT/'taxonomy_v2.yaml').read_text())['l3']
    l1=lambda s:leaf.get(s,{}).get('l1')
    n=len(rows);c=len(covered)
    return {'n':n,'top1_correct':sum(r['hit']['top1_id']==r['id'] for r in rows),
      'top1_accuracy':sum(r['hit']['top1_id']==r['id'] for r in rows)/max(1,n),
      'covered':c,'precision':sum(r['hit']['top1_id']==r['id'] for r in covered)/max(1,c),
      'coverage':c/max(1,n),
      'l1_accuracy_matched':sum(l1(r['hit']['top1_l3'])==l1(r['l3']) and l1(r['l3']) is not None for r in covered)/max(1,c),
      'p95_ms':sorted(r['ms'] for r in rows)[max(0,int(n*.95)-1)] if n else None,
      'mean_ms':sum(r['ms'] for r in rows)/max(1,n),
      'same_l3_or_abstain':sum(r['hit']['top1_l3']==r['l3'] and r['l3']!='unmapped' for r in covered)/max(1,n)+(n-c)/max(1,n),
      'false_match_rate':sum(r['hit']['top1_l3']!=r['l3'] or r['l3']=='unmapped' for r in covered)/max(1,n)}

def calibrate() -> None:
    destination=ROOT/'evaluation/validation.json'
    if destination.exists():raise FileExistsError('VAL calibration already recorded')
    rows=infer('val',0.,0.)
    write(ROOT/'evaluation/val_predictions.json',rows)
    # Optimize score and ambiguity margin jointly using VAL only. Threshold
    # grid is fixed before observing predictions; include reject-all fallback.
    options=[]
    for threshold in (.80,.85,.90,.93,.95,.96,.97,.98,1.,1.01):
        for margin in (.001,.02,.04,.06,.08,.10,.15):
            c=[r for r in rows if r['hit']['top1_id'] is not None and r['hit']['top1_l3']!='unmapped' and r['hit']['reason']!='source_category_disagreement' and r['hit']['confidence']>=threshold and r['hit']['margin']>=margin]
            precision=sum(r['hit']['top1_id']==r['id'] for r in c)/max(1,len(c))
            if precision>=.95 or not c:options.append((len(c),precision,threshold,margin))
    best=max(options)
    result={'threshold':best[2],'margin':best[3],'metrics':stats(rows,best[2],best[3]),
      'selection':'maximize VAL coverage subject to exact-place precision >=.95; zero coverage fallback',
      'fix_rounds_used':1,'prediction_sha256':sha(ROOT/'evaluation/val_predictions.json')}
    write(destination,result)
    write(ROOT/'places_v1.lookup.json',{'threshold':best[2],'margin':best[3],
        'validation_sha256':sha(destination),'lookup_version':'places-lookup-1'})
    print(result,flush=True)

def final() -> None:
    started=time.monotonic()
    cut=ROOT/'evaluation/frozen_final.json'
    if cut.exists():raise FileExistsError('final inference already started; no test tuning')
    val=json.loads((ROOT/'evaluation/validation.json').read_text())
    files=['places_lookup.py','places_eval.py','places_sources.py','places_build.py','places_finalize.py',
           'places_contract_stamp.py','places_val_storage_fix.py','places_taxonomy.py','normalize.py']
    freeze={'code':{n:sha(HERE/n) for n in files},'db_sha256':sha(ROOT/'places_v1.sqlite'),
      'taxonomy_sha256':sha(ROOT/'taxonomy_v2.yaml'),
      'split_sha256':sha(ROOT/'evaluation/splits.json'),'val':val}
    freeze['native_cache']=json.loads((ROOT/'places_v1.cache.json').read_text())
    freeze['storage_fix_sha256']=sha(ROOT/'evaluation/storage_fix.json')
    write(cut,freeze)
    results={}
    for name in ('test','control'):
        rows=infer(name,val['threshold'],val['margin'])
        write(ROOT/'evaluation'/(name+'_predictions.json'),rows)
        results[name]=stats(rows,val['threshold'],val['margin'])
        results[name]['variants']={v:stats([r for r in rows if r['variant']==v],val['threshold'],val['margin']) for v in sorted({r['variant'] for r in rows})}
    results['latency_method']='warm single-query SQLite on verified byte-identical native WSL replica of canonical F: DB; includes descriptor parsing and SQL/scoring, excludes database/locality load; 12,000 TEST queries, no concurrency; direct F: baseline measured separately on 128 VAL rows'
    results['db_bytes']=(ROOT/'places_v1.sqlite').stat().st_size
    results['runtime']={'python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,
                        'elapsed_seconds':time.monotonic()-started}
    write(ROOT/'evaluation/results.json',results)
    print(results,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','val','final']);args=parser.parse_args()
    {'prepare':prepare,'val':calibrate,'final':final}[args.stage]()
