"""Matched-label/population diagnosis, with a frozen v4.3 baseline replay.

No model search. Counterfactual labels are v4.6's frozen reviewed-source rules;
local model predictions remain fallible and are never precision gold.
"""
from __future__ import annotations
from catv46_common import *
from collections import Counter,defaultdict
import time

V43=DATA/'synthetic/categorizer-v4.3'
V45=DATA/'synthetic/categorizer-v4.5'

def sample(root: Path, split: str, cap: int, seed: int) -> list[dict]:
    rng=random.Random(seed);pool=[];n=0
    for path in sorted((root/'data'/split).glob('*.jsonl')):
        for line in path.open(buffering=1048576):
            row=json.loads(line);n+=1
            slim={k:row.get(k) for k in ('id','descriptor_norm','l3','place_id','source_row_id','chain_id')}
            if len(pool)<cap:pool.append(slim)
            elif (j:=rng.randrange(n))<cap:pool[j]=slim
    return pool

def main() -> None:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.multiclass import OneVsRestClassifier
    from threadpoolctl import threadpool_limits
    started=time.time();current=json.loads((OUT/'reports/baselines.json').read_text())
    old43=json.loads((V43/'reports/baselines.json').read_text());old45=json.loads((V45/'reports/baselines.json').read_text())
    parents={p['id']:p for p in map(json.loads,(OUT/'merchant_parents.jsonl').open(buffering=1048576))}
    original={p['id']:p for p in map(json.loads,(V43/'merchant_parents.jsonl').open(buffering=1048576))}
    previous={p['id']:p for p in map(json.loads,(V45/'merchant_parents.jsonl').open(buffering=1048576))}
    per=defaultdict(Counter);transitions=Counter()
    for p in parents.values():
        old=original.get(p['id'])
        if old and old['l3']!=p['l3']:transitions[old['l3'],p['l3']]+=1
    for row in map(json.loads,(OUT/'reports/baseline_predictions.jsonl').open(buffering=1048576)):
        c=per[row['split']];c['n']+=1;c['correct']+=row['truth']==row['prediction']
        pid=int(row['id'][1:].split('-')[0]) if row['id'].startswith('p') else None
        old=previous.get(pid)
        if old:
            bucket='label_changed' if old['l3']!=row['truth'] else 'same_label'
            c[bucket+'_n']+=1;c[bucket+'_correct']+=row['truth']==row['prediction']
            origin='same_slice' if old['split']==row['split'] else 'new_identity_pool'
            c[origin+'_n']+=1;c[origin+'_correct']+=row['truth']==row['prediction']
    targets={'test_unseen_chain':.538011,'test_fr_qc':.862600}
    # Replay the v4.3 estimator once. Identical reservoir seeds, model and features
    # allow its historical labels to be compared with corrected labels on the
    # very same source rows, avoiding a population-change explanation by assertion.
    cfg=old43['config'];seed=cfg['seed']
    train=sample(V43,'train',cfg['train_cap'],seed)
    vector=TfidfVectorizer(**{**cfg['tfidf'],'ngram_range':tuple(cfg['tfidf']['ngram_range'])},dtype=np.float32)
    X=vector.fit_transform([r['descriptor_norm'] for r in train]);model=OneVsRestClassifier(LogisticRegression(**cfg['logistic']),n_jobs=1)
    with threadpool_limits(limits=4):model.fit(X,[r['l3'] for r in train])
    matched={}
    for split in targets:
        rows=sample(V43,split,cfg['eval_cap_per_split'],seed+SPLITS.index(split))
        predictions=model.predict(vector.transform([r['descriptor_norm'] for r in rows]))
        counts=Counter();changed=Counter()
        for r,pred in zip(rows,predictions):
            old=r['l3'];counts['original_n']+=1;counts['original_correct']+=int(pred==old)
            v45_parent=previous.get(r['place_id'])
            if v45_parent is not None:
                counts['v45_matched_n']+=1
                counts['v45_matched_original_correct']+=int(pred==old)
                counts['v45_matched_relabelled_correct']+=int(pred==v45_parent['l3'])
                counts['v45_changed_label_n']+=int(old!=v45_parent['l3'])
            parent=parents.get(r['place_id'])
            if parent is None:
                counts['not_retained_n']+=1;counts['not_retained_original_correct']+=int(pred==old);continue
            new=parent['l3'];counts['matched_n']+=1;counts['matched_old_correct']+=int(pred==old);counts['matched_corrected_correct']+=int(pred==new)
            if old!=new:
                counts['changed_label_n']+=1;counts['old_correct_became_wrong']+=int(pred==old);counts['old_wrong_became_correct']+=int(pred==new)
                changed[old+' -> '+new]+=1
        n=counts['matched_n'];full=counts['original_n']
        matched[split]={'counts':dict(counts),'label_transitions':dict(changed),
            'replayed_v43_accuracy':counts['original_correct']/full,
            'historical_v43_accuracy':old43['char_logistic'][split]['accuracy_l3'],
            'matched_old_accuracy':counts['matched_old_correct']/n if n else None,
            'matched_corrected_accuracy':counts['matched_corrected_correct']/n if n else None,
            'label_change_delta':(counts['matched_corrected_correct']-counts['matched_old_correct'])/n if n else None,
            'v45_matched_label_delta':(counts['v45_matched_relabelled_correct']-counts['v45_matched_original_correct'])/counts['v45_matched_n'] if counts['v45_matched_n'] else None,
            'removed_population_original_accuracy':counts['not_retained_original_correct']/counts['not_retained_n'] if counts['not_retained_n'] else None}
        print('MATCHED',split,matched[split],flush=True)
    decisions={}
    for split,target in targets.items():
        actual=current['char_logistic'][split]['accuracy_l3'];m=matched[split]
        met=actual>=target
        # A correctness exception requires an observed historical correctness
        # inflation at least as large as the shortfall and a substantial paired
        # sample. Merely making the population harder is not sufficient.
        inflation=max(0.,-(m['label_change_delta'] or 0.))
        explained=not met and m['counts'].get('matched_n',0)>=500 and inflation>=target-actual
        decisions[split]={'target':target,'actual':actual,'v45_actual':old45['char_logistic'][split]['accuracy_l3'],
            'target_met':met,'correctness_exception_evidenced':explained,'measured_historical_label_inflation':inflation,
            'pass':met or explained,'reason':'target met' if met else 'paired historical label-correction inflation covers shortfall' if explained else 'shortfall not sufficiently explained; FAIL'}
    gate={'pass':all(d['pass'] for d in decisions.values()),'status':'PASS' if all(d['pass'] for d in decisions.values()) else 'FAIL','value':decisions}
    context={s:{'v43_row':old43['char_logistic'][s]['accuracy_l3'],'v45_row':old45['char_logistic'][s]['accuracy_l3'],'v43_macro':old43['char_logistic'][s]['macro_l3'],'v45_macro':old45['char_logistic'][s]['macro_l3'],'v43_majority_rate':old43['majority'][s]['rate'],'v45_majority_rate':old45['majority'][s]['rate']} for s in targets}
    write(OUT/'reports/regression_diagnosis.json',{'v43_replay_configuration':cfg,'v45_regression_context':context,'matched':matched,'v46_strata':{k:dict(v) for k,v in per.items()},
        'parent_label_transitions':[{'old':a,'new':b,'parents':n} for (a,b),n in transitions.items()],
        'limitations':'Corrected labels are public source/rule/local-audit supervision, not independent human gold; no untouched holdout claim. Model settings unchanged. Never reads precision_sample.jsonl.',
        'gate':gate,'wall_seconds':time.time()-started})
    print('REGRESSION',gate,flush=True)

if __name__=='__main__':main()
