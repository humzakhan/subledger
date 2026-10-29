"""Canada-fix rerun; deterministic geographic cohorts, VAL-only calibration."""
import argparse
import json
import sqlite3
import time
import unicodedata
from dataclasses import asdict
from contextlib import closing
from pathlib import Path
from places_sources import ROOT,HERE,sha,write
from places_build import group_hash
from places_lookup import PlacesLookup,norm_key
from places_eval import sample,rendered,stats

OUT=ROOT/'evaluation'
NATIVE=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')

def province(s: str | None) -> str:
    k=norm_key(s or '')
    aliases={'ontario':'ON','on':'ON','quebec':'QC','qc':'QC','pq':'QC','british columbia':'BC','bc':'BC',
      'alberta':'AB','ab':'AB','manitoba':'MB','mb':'MB','saskatchewan':'SK','sk':'SK',
      'nova scotia':'NS','ns':'NS','new brunswick':'NB','nouveau brunswick':'NB','nb':'NB',
      'newfoundland and labrador':'NL','nl':'NL','nf':'NL','prince edward island':'PE','pe':'PE','pei':'PE',
      'northwest territories':'NT','nt':'NT','nunavut':'NU','nu':'NU','yukon':'YT','yt':'YT'}
    return aliases.get(k,'missing' if not k else 'unresolved')

def accented(s: str) -> int:
    # A Unicode-diacritic cohort, not an inferred French-language label.
    return int(any(unicodedata.combining(c) for c in unicodedata.normalize('NFD',s)))

def prepare() -> None:
    if OUT.exists():
        OUT.rename(ROOT/'attempts/pre-canada-evaluation')
    OUT.mkdir()
    cohorts={};groups={}
    with closing(sqlite3.connect(NATIVE)) as db:
        db.create_function('name_fold',1,lambda s:group_hash(s)%10,deterministic=True)
        db.create_function('province',1,province,deterministic=True)
        db.create_function('accented',1,accented,deterministic=True)
        for cohort,extra,cap in [('all','1',2000),('ca',"country='CA'",2000),
          ('qc',"country='CA' AND province(region)='QC'",1000),
          ('qc_accent',"country='CA' AND province(region)='QC' AND accented(name)=1",500)]:
            for split,condition,seed in [('val','city_fold=0 AND business_fold=0 AND name_fold(norm_key)=0 AND control_holdout=0',202610270),
              ('test','city_fold=1 AND business_fold=1 AND name_fold(norm_key)=1 AND control_holdout=0',202610271),
              ('control','control_holdout=1',202610272)]:
                key=cohort+'_'+split
                rows,total=sample(db,'('+condition+') AND ('+extra+')',seed,cap)
                groups[key]={k:{r[k] for r in rows} for k in ('city_group','business_group')}
                groups[key]['names']={norm_key(r['name']) for r in rows}
                path=OUT/(key+'.jsonl')
                with path.open('w',encoding='utf-8') as f:
                    for row in rows:
                        for v in rendered(row):f.write(json.dumps(v,ensure_ascii=False)+'\n')
                cohorts[key]={'eligible':total,'places':len(rows),'n':6*len(rows),'sha256':sha(path),'filter':condition+' AND '+extra,'seed':seed}
        vals={k:set().union(*(v[k] for key,v in groups.items() if key.endswith('_val'))) for k in ('city_group','business_group','names')}
        tests={k:set().union(*(v[k] for key,v in groups.items() if key.endswith('_test'))) for k in vals}
        if any(vals[k]&tests[k] for k in vals):raise ValueError('cross-cohort VAL/test leakage')
    write(OUT/'splits.json',{'cohorts':cohorts,'city_business_name_overlap':0,'cohorts_overlap_within_split':True,
      'qc_accent_definition':'source region QC/Quebec/PQ; source primary name contains Unicode combining mark after NFD; not a language claim',
      'truth':'public source identities/categories, not human-reviewed statement gold'})
    print(cohorts,flush=True)

def infer(key: str, t: float, m: float) -> list[dict]:
    dest=OUT/(key+'_predictions.json')
    if dest.exists():raise FileExistsError('inference already exists')
    rows=[]
    with PlacesLookup(ROOT/'places_v1.sqlite',t,m,control=key.endswith('_control')) as lookup:
        with (OUT/(key+'.jsonl')).open() as f:
            for i,line in enumerate(f):
                r=json.loads(line);start=time.perf_counter_ns();hit=lookup.match(r['descriptor'])
                rows.append({'id':r['id'],'l3':r['l3'],'variant':r['variant'],'country':r['country'],'region':r['region'],
                  'hit':asdict(hit),'ms':(time.perf_counter_ns()-start)/1e6})
                if (i+1)%3000==0:print(key,i+1,flush=True)
    write(dest,rows)
    return rows

def val() -> None:
    rows={c:infer(c+'_val',0.,0.) for c in ('all','ca','qc','qc_accent')}
    t=.85;m=.001
    metrics={c:stats(r,t,m) for c,r in rows.items()}
    valid=all(v['precision']>=.95 and v['covered']>0 for v in metrics.values())
    if not valid:
        options=[]
        for threshold in (.80,.85,.90,.93,.95,.96,.97,.98,1.,1.01):
            for margin in (.001,.02,.04,.06,.08,.10,.15):
                scores={c:stats(r,threshold,margin) for c,r in rows.items()}
                if all(s['precision']>=.95 or s['covered']==0 for s in scores.values()):
                    options.append((scores['all']['covered'],threshold,margin))
        _,t,m=max(options)
        metrics={c:stats(r,t,m) for c,r in rows.items()}
    result={'threshold':t,'margin':m,'original_threshold_still_valid':valid,'metrics':metrics,
      'selection':'retain original threshold if VAL precision >=.95 for all four cohorts; otherwise fixed original grid on VAL only'}
    write(OUT/'validation.json',result)
    write(ROOT/'places_v1.lookup.json',{'threshold':t,'margin':m,'validation_sha256':sha(OUT/'validation.json'),'lookup_version':'places-lookup-1'})
    print(result,flush=True)

def final() -> None:
    cut=OUT/'frozen_final.json'
    if cut.exists():raise FileExistsError('final already frozen')
    val=json.loads((OUT/'validation.json').read_text());t=val['threshold'];m=val['margin']
    write(cut,{'code':{n:sha(HERE/n) for n in ('places_build.py','places_finalize.py','places_ca_merge.py','places_ca_eval.py','places_lookup.py','places_eval.py','normalize.py')},
      'db_sha256':json.loads((ROOT/'reports/canada_fix/merged.json').read_text())['sqlite_sha256'],
      'merge_execution_sha256':json.loads((ROOT/'reports/canada_fix/merge_started.json').read_text())['code_sha256'],
      'taxonomy_sha256':sha(ROOT/'taxonomy_v2.yaml'),'splits_sha256':sha(OUT/'splits.json'),'val':val})
    results={}
    for c in ('all','ca','qc','qc_accent'):
        for split in ('test','control'):
            key=c+'_'+split;rows=infer(key,t,m)
            results[key]=stats(rows,t,m)
            results[key]['variants']={v:stats([r for r in rows if r['variant']==v],t,m) for v in sorted({r['variant'] for r in rows})}
            print(key,results[key],flush=True)
            write(OUT/'results.json',results)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=('prepare','val','final'));a=p.parse_args()
    {'prepare':prepare,'val':val,'final':final}[a.stage]()
