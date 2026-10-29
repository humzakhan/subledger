"""Match the shuffle control to the VAL-selected final model, without scoring it."""
import json,shutil,joblib
from catpatch3_setup import ROOT
from catpatch3_model import train
fix=json.loads((ROOT/'reports/fix_round.json').read_text())
if fix['status']!='complete':raise ValueError('fix selection is not final')
bundle=joblib.load(ROOT/'models/categorizer-v3.joblib');model=bundle['model']
old=json.loads((ROOT/'reports/train_shuffle.json').read_text())
if old['C']!=model.C:
    shutil.copyfile(ROOT/'models/shuffle.joblib',ROOT/'models/initial-shuffle.joblib')
    shutil.copyfile(ROOT/'reports/train_shuffle.json',ROOT/'reports/initial-train_shuffle.json')
    train(control=True,C=model.C,max_iter=model.max_iter)
else:print('original control already matches chosen C',flush=True)
