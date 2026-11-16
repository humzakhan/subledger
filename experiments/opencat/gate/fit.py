"""Fit calibration-only logistic and isotonic arms, with frozen thresholds."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import pickle
from experiments.opencat.baselines.common import guard
from experiments.opencat.eval.manifest import verify, sha256
from experiments.opencat.eval.score import load_episodes, load_predictions
from experiments.opencat.eval.gate import fit_threshold

def features(e: dict,p: dict) -> list[float]:
    scores=sorted(p['scores'].values(),reverse=True); m=e.get('memory',{})
    return [scores[0],scores[0]-scores[1] if len(scores)>1 else 0.0]+[float(m.get(k,0)) for k in ('memory_hit','memory_agreement','vendor_seen_count','amount_zscore')]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--set',type=Path,required=True); p.add_argument('--pred',type=Path,required=True); p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    from sklearn.linear_model import LogisticRegression
    from sklearn.isotonic import IsotonicRegression
    folder=guard(a.set); man=verify(folder); episodes=load_episodes(folder/'episodes.jsonl')
    if man['sealed'] or any(e.get('split')!='calib' for e in episodes): raise ValueError('Calibration split only')
    systems=load_predictions([guard(a.pred)],episodes)
    if len(systems)!=1: raise ValueError('One system per fit')
    predictions=next(iter(systems.values()))
    if len(predictions)!=len(episodes): raise ValueError('Complete outcomes required')
    x=[features(e,predictions[e['episode_id']]) for e in episodes]
    y=[max(predictions[e['episode_id']]['scores'],key=predictions[e['episode_id']]['scores'].get)==e['gold_cat_id'] for e in episodes]
    logistic=LogisticRegression(max_iter=1000).fit(x,y)
    logistic_p=logistic.predict_proba(x)[:,1]
    isotonic=IsotonicRegression(out_of_bounds='clip').fit(logistic_p,y)
    digest=sha256(folder/'manifest.json'); out=guard(a.out); out.mkdir(parents=True,exist_ok=False)
    with (out/'calibrators.pkl').open('xb') as f: pickle.dump(dict(logistic=logistic,isotonic=isotonic),f)
    thresholds={name:asdict(fit_threshold(probs,y,calibration_set_sha=digest)) for name,probs in [('logistic',logistic_p),('isotonic',isotonic.predict(logistic_p))]}
    (out/'thresholds.json').write_text(json.dumps(thresholds,indent=2),encoding='utf-8')

if __name__=='__main__': main()
