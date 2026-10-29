"""Summarize saved predictions with whole-statement grouped intervals."""
import json
import platform
from pathlib import Path
from statistics import mean
from pilot import RUN
from finlab.train import together as t
from finlab.bench.score import metrics, interval

BENCH=Path('F:/projects/finance-models-data/bench/bench-v1')
OLD=RUN.parent/'together-v51-20261029'

def main() -> None:
    cats={r['id']:r for r in t.rows(BENCH/'cat.jsonl')}
    full={r['id']:r for r in t.rows(BENCH/'full.jsonl')}
    core={r['id']:r for r in t.rows(BENCH/'core300.jsonl')}
    ids=t.read(OLD/'r6-cat-summary.json')['ids']
    maps=sorted((r for r in core.values() if isinstance(r['gold']['answer'],dict)),key=lambda r:t.hashlib.sha256(r['id'].encode()).hexdigest())[:60]
    cohorts={'cat':[cats[i] for i in ids], 'qa':[r for r in full.values() if r['slice']['task']=='qa'], 'field_map':maps}
    cohorts['qa_currency']=[r for r in cohorts['qa'] if r['input'].startswith('What currency')]
    cohorts['qa_closing']=[r for r in cohorts['qa'] if r['input'].startswith('What is the closing balance')]
    t.require(len(cohorts['qa_currency'])+len(cohorts['qa_closing'])==len(cohorts['qa']), 'Unclassified QA question')
    arms={}
    for arm,files in {'base':['qwen3.5-4b-instruct-full.jsonl','qwen3.5-4b-instruct-cat.jsonl'], 'pilot1':['qwen3.5-4b-ft-core300.jsonl','qwen3.5-4b-ft-cat.jsonl']}.items():
        arms[arm]={r['id']:r for name in files for r in t.rows(BENCH/'runs'/name)}
    arms['v53']={r['id']:r for r in t.rows(RUN/'eval.jsonl')} if (RUN/'eval.jsonl').exists() else {}
    arms['v52']={r['id']:r for r in t.rows(RUN.parent/'together-v52-pilot-20261029'/'eval.jsonl')}
    for task in ('continuation','full_extraction','summary_only'):
        cohorts[task]=[r for r in maps if r['slice']['task']==task]
    result={}
    for cohort,rows in cohorts.items():
        result[cohort]={}
        for arm,predictions in arms.items():
            matched=[r for r in rows if r['id'] in predictions]
            if not matched:
                result[cohort][arm]={'n':0}; continue
            scorekey='l3_accuracy' if cohort=='cat' else 'field_exact'
            values=[metrics(r,predictions[r['id']].get('prediction'))[scorekey] for r in matched]
            result[cohort][arm]=dict(interval(values,[str(r['group']) for r in matched]),
                strict_json=mean(bool(predictions[r['id']].get('strict_json_valid')) for r in matched),
                length_finish=mean(predictions[r['id']].get('finish_reason')=='length' for r in matched),
                selected_n=len(rows),metric=scorekey)
        # Separate matched subset prevents partial pilot1 coverage masquerading as full coverage.
        common=[r for r in rows if all(r['id'] in arms[a] for a in ('base','pilot1','v52','v53'))]
        result[cohort]['common_n']=len(common)
        result[cohort]['common']={a:interval([metrics(r,arms[a][r['id']].get('prediction'))['l3_accuracy' if cohort=='cat' else 'field_exact'] for r in common],[str(r['group']) for r in common]) for a in arms} if common else {}
        key='l3_accuracy' if cohort=='cat' else 'field_exact'
        result[cohort]['paired_delta']={a:interval([metrics(r,arms['v53'][r['id']].get('prediction'))[key]-metrics(r,arms[a][r['id']].get('prediction'))[key] for r in common],[str(r['group']) for r in common]) for a in ('base','pilot1','v52')} if common else {}
    t.write(RUN/'eval-summary.json',result)
    inputs=[BENCH/'manifest.json',BENCH/'prompt.json',RUN/'manifest.json',RUN/'eval-selection.json']
    inputs += [BENCH/'runs'/name for name in ('qwen3.5-4b-instruct-full.jsonl','qwen3.5-4b-instruct-cat.jsonl','qwen3.5-4b-ft-core300.jsonl','qwen3.5-4b-ft-cat.jsonl')]
    inputs += [RUN.parent/'together-v52-pilot-20261029/eval.jsonl']
    if (RUN/'eval.jsonl').exists(): inputs.append(RUN/'eval.jsonl')
    t.write(RUN/'summary-provenance.json',dict(version='v53-light-eval-summary-1',python=platform.python_version(),
        input_sha256={str(p):t.digest(p) for p in inputs},summary_sha256=t.digest(RUN/'eval-summary.json'),
        rule_sha256=t.digest(Path('src/finlab/bench/score.py')),bootstrap_draws=400,seed=20261028))
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
