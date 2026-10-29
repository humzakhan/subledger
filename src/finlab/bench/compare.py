"""Matched paired statement-clustered comparisons of saved Tier A outputs."""
import argparse
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from .common import guard, read, sha, verify, select_rows, prediction_rows, SEED
from .score import metrics, transaction_rows


def evidence(path: Path, key: str) -> tuple:
    root=guard(path).parent
    verify(root)
    result=read(path)[key]
    source=result.get('source_run',key)
    meta=read(guard(root/'runs'/f'{source}.meta.json'))
    if meta.get('stub') or meta['manifest_sha256']!=sha(root/'manifest.json'): raise ValueError('invalid provenance')
    data,_=select_rows(root,result['set'],meta['config'] if result['set']=='cat' else {})
    records={r['id']:r for r in prediction_rows(guard(root/'runs'/f'{source}.jsonl'))}
    return result,data,records


def compare(base: Path, candidate: Path, base_key: str, candidate_key: str, size: str) -> str:
    a,ar,ap=evidence(base,base_key)
    b,br,bp=evidence(candidate,candidate_key)
    if ar!=br or a['set']!=b['set']: raise ValueError('identical frozen selected rows required')
    cat=b['set']=='cat'
    expected={'core300':300,'full':1000,'cat':1000}[b['set']]
    complete=len(br)==expected and all(result['completed']==expected and result['errors']==0 and all(r['id'] in records and not records[r['id']].get('error') for r in br) for result,records in ((a,ap),(b,bp)))
    groups=defaultdict(list)
    for r in br: groups[r['group']].append(r)
    keys=sorted(groups)
    rng=random.Random(SEED)
    draws=[rng.choices(keys,k=len(keys)) for _ in range(400)]
    cached=[]
    for records in (ap,bp):
        arm={}
        for r in br:
            pred=records.get(r['id'],{}).get('prediction',{})
            m=metrics(r,pred)
            if not m['json_valid']: m=metrics(r,{})
            arm[r['id']]={**m,'strict_json_valid':float(records.get(r['id'],{}).get('strict_json_valid',False))}
        cached.append(arm)
    def measure(selected: list[dict], arm: dict, metric: str, split: str | None) -> float | None:
        if metric=='headline':
            vals=[measure(selected,arm,'field_exact',s) for s in ('test','test_unseen_layout')]
            return mean(vals) if all(v is not None for v in vals) else None
        eligible=[r for r in selected if split is None or r['slice'].get('split')==split]
        if metric in ('row_recall','row_precision'):
            eligible=[r for r in eligible if isinstance(r['gold'].get('answer'),dict) and transaction_rows(r['gold']['answer'])]
        if metric=='hallucination_rate':
            eligible=[r for r in eligible if isinstance(r['gold'].get('answer'),dict)]
        vals=[arm[r['id']].get(metric) for r in eligible]
        return mean(vals) if vals and all(v is not None for v in vals) else None
    target=(.71,.77) if cat and size=='4b' else (.79,.86) if cat else (.81,.83) if size=='4b' else (.86,.87)
    specs=[('l3_accuracy' if cat else 'headline',None,t,True,label) for t,label in zip(target,('must','stretch'))]
    if not cat:
        specs += [(m,s,t,lo,m) for m,t,lo in [('row_recall',.98,True),('row_precision',.98,True),('hallucination_rate',.001,False)] for s in (None,'test','test_unseen_layout')]
    specs += [('strict_json_valid',s,.99,True,'strict JSON') for s in ((None,) if cat else (None,'test','test_unseen_layout'))]
    lines=['| Metric | Base | Candidate | Delta [paired clustered 95% CI] | Target | Status |','| --- | --- | --- | --- | --- | --- |']
    for m,s,t,lo,label in specs:
        av,bv=[measure(br,arm,m,s) for arm in cached]
        ci=[]
        if av is not None and bv is not None:
            for draw in draws:
                selected=[r for k in draw for r in groups[k]]
                x,y=[measure(selected,arm,m,s) for arm in cached]
                if x is not None and y is not None: ci.append(y-x)
        ci.sort()
        delta=f'{bv-av:+.6f} [{ci[10]:+.6f}, {ci[390]:+.6f}]' if len(ci)==400 else 'unresolved'
        ok=complete and av is not None and bv is not None and len(ci)==400 and (bv>=t if lo else bv<=t)
        lines.append(f'| {label} {s or "all"} | {av} | {bv} | {delta} | {">=" if lo else "<="}{t} | {"PASS" if ok else "FAIL"} |')
    if not cat:
        vals=[measure(br,cached[1],'field_exact',s) for s in ('test','test_unseen_layout')]
        gap=abs(vals[0]-vals[1]) if all(v is not None for v in vals) else None
        lines.append(f'| layout gap | | {gap} | | <=0.03 | {"PASS" if complete and gap is not None and gap<=.03 else "FAIL"} |')
    lines.append(f'\nCoverage {b["completed"]}/{expected}; errors={b["errors"]}: {"PASS" if complete else "FAIL"}. Final Tier A requires all three cohorts and operator provenance/contamination review.')
    lines.append(f'Inputs: base score SHA256={sha(base)}; candidate score SHA256={sha(candidate)}; seed={SEED}; draws=400.')
    return '\n'.join(lines)


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True); p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--base-key',required=True); p.add_argument('--candidate-key',required=True)
    p.add_argument('--size',choices=('4b','9b'),required=True)
    args=p.parse_args()
    print(compare(args.base,args.candidate,args.base_key,args.candidate_key,args.size))

if __name__=='__main__': main()
