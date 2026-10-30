"""Summarize existing predictions only; no inference or remote job operations."""
from pathlib import Path
from finlab.train import together as t
from finlab.bench.score import metrics, interval, headline_interval

RUN=Path('F:/projects/finance-models-data/training/v53-full-20261029')
BENCH=RUN.parent.parent/'bench/bench-v1'
MODEL='qwen3.5-4b-ft-v53-full'

def main():
    core=list(t.rows(BENCH/'core300.jsonl'))
    qa=[r for r in t.rows(BENCH/'full.jsonl') if r['slice']['task']=='qa']
    maps=[r for r in core if isinstance(r['gold']['answer'],dict)]
    cohorts={'core300':core,'qa340':qa,'extraction_maps':maps}
    for task in ('continuation','full_extraction','summary_only'):
        cohorts[task]=[r for r in core if r['slice']['task']==task]
    files={'FT-v53-full':[BENCH/'runs'/f'{MODEL}-{s}.jsonl' for s in ('core300','full')],
           'base':[BENCH/'runs/qwen3.5-4b-instruct-full.jsonl'],
           'pilot-3':[RUN.parent/'together-v53-pilot-20261029/eval.jsonl']}
    arms={a:{r['id']:r for p in paths for r in t.rows(p)} for a,paths in files.items()}
    results={}
    for label,rows in cohorts.items():
        results[label]={}
        for arm,preds in arms.items():
            selected=[r for r in rows if r['id'] in preds]
            entry={'selected_n':len(rows),'covered_n':len(selected)}
            if selected:
                values=[metrics(r,preds[r['id']].get('prediction')) for r in selected]
                entry['field_exact']=interval([m['field_exact'] for m in values],[r['group'] for r in selected])
                entry['strict_json']=interval([float(bool(preds[r['id']].get('strict_json_valid'))) for r in selected],[r['group'] for r in selected])
                entry['length_finish']=interval([float(preds[r['id']].get('finish_reason')=='length') for r in selected],[r['group'] for r in selected])
                for metric in ('row_recall','row_precision'):
                    valid=[(r,m[metric]) for r,m in zip(selected,values) if m.get(metric) is not None]
                    if valid: entry[metric]=interval([v for r,v in valid],[r['group'] for r,v in valid])
                if label=='core300' and len(selected)==len(rows):
                    entry['headline']=headline_interval([(r,preds[r['id']].get('prediction') or {}) for r in rows])
            results[label][arm]=entry
        # Explicit same-ID comparison for partial pilot coverage.
        common=[r for r in rows if all(r['id'] in p for p in arms.values())]
        results[label]['common_n']=len(common)
        results[label]['common_field_exact']={a:interval([metrics(r,p[r['id']].get('prediction'))['field_exact'] for r in common],[r['group'] for r in common]) for a,p in arms.items()} if common else {}
        if label=='extraction_maps' and common:
            row_common=[r for r in common if 'row_recall' in metrics(r,r['gold'])]
            results[label]['common_rows_n']=len(row_common)
            results[label]['common_rows']={a:{k:interval([metrics(r,p[r['id']].get('prediction'))[k] for r in row_common],[r['group'] for r in row_common]) for k in ('row_recall','row_precision')} for a,p in arms.items()}
    t.write(RUN/'comparison.json',results)
    t.write(RUN/'comparison-provenance.json',{'inputs':{str(p):t.digest(p) for paths in files.values() for p in paths},'score_rule':t.digest(Path('src/finlab/bench/score.py')),'bootstrap_draws':400,'seed':20261028})
    print(t.packed(results).decode())

if __name__=='__main__': main()
