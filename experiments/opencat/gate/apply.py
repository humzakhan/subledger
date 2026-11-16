"""Apply trusted local calibrators without refitting; emit harness predictions."""
import argparse
import json
import pickle
from pathlib import Path
from experiments.opencat.baselines.common import guard
from experiments.opencat.eval.manifest import verify, sha256
from experiments.opencat.eval.score import load_episodes, load_predictions
from experiments.opencat.gate.fit import features

def main():
    p=argparse.ArgumentParser(); p.add_argument('--set',type=Path,required=True);p.add_argument('--pred',type=Path,required=True)
    p.add_argument('--calibrator',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    folder=guard(a.set); man=verify(folder)
    if man['sealed']: raise ValueError('Use ticketed release workflow for sealed sets')
    calibrated=guard(a.calibrator); thresholds=json.loads((calibrated/'thresholds.json').read_text())
    if sha256(folder/'manifest.json')==thresholds['logistic']['calibration_set_sha']: raise ValueError('Separate evaluation set required')
    # Pickle must be a trusted artifact authored by gate.fit, never an external upload.
    with (calibrated/'calibrators.pkl').open('rb') as f: models=pickle.load(f)
    episodes=load_episodes(folder/'episodes.jsonl'); systems=load_predictions([guard(a.pred)],episodes)
    out=guard(a.out)
    if out.is_relative_to(folder): raise ValueError('Output inside frozen set')
    with out.open('x',encoding='utf-8') as f:
        for system,predictions in systems.items():
            for e in episodes:
                pred=predictions[e['episode_id']]; probability=float(models['logistic'].predict_proba([features(e,pred)])[0,1])
                for arm,value in [('logistic',probability),('isotonic',float(models['isotonic'].predict([probability])[0]))]:
                    f.write(json.dumps(dict(pred,system=system+'-'+arm,p_correct=value))+'\n')

if __name__=='__main__':main()
