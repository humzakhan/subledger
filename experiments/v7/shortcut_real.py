"""v7 D7 shortcut gap, real side: the check.py cadence/amount-only HGB probe under merchant-grouped CV on real TRAIN rows.

Usage: python experiments/v7/shortcut_real.py [--check-report BUILD/check_report.json] [--out PATH]
Reads real work-split train rows only (real_targets.load_train). Prints aggregates only (accuracies, counts).
Same feature function (observable columns only), same CADENCE columns and HGB settings as check.py. Groups = feature
payee key, so a merchant never sits in both the fit and the scoring fold. The real household is one ledger.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

import real_targets as rt  # noqa: E402
from check import CADENCE  # noqa: E402
from ledger_features import feature_key, features  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check-report', type=Path)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    rows = rt.load_train(rt.DEF_DIR)
    obs = [dict(ledger_id='REAL', account_id=r['account'], account_type=r['atype'].replace('-', '_'), currency='CAD',
                posted_date=r['date'].isoformat(), amount=format(r['amt'], 'f'), raw_description=r['desc']) for r in rows]
    feats = features(obs)
    X = np.array([[float(f[c] or 0) for c in CADENCE] for f in feats])
    y = np.array([r['gold'] for r in rows])
    groups = np.array([feature_key(r['raw_description']) for r in obs])
    k = 5
    pred = np.empty(len(y), dtype=object)
    for tr, te in GroupKFold(n_splits=k).split(X, y, groups):
        m = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=31, early_stopping=False, random_state=0).fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    acc = float((pred == y).mean())
    maj = Counter(y).most_common(1)[0][1] / len(y)
    res = dict(real_rows=len(y), classes=len(set(y)), groups=len(set(groups)), folds=k,
               real_cv_accuracy=round(acc, 4), real_majority_baseline=round(maj, 4))
    if a.check_report:
        rep = json.loads(a.check_report.read_text(encoding='utf-8'))['shortcut_probe']['results']
        for name in ('category/test_vendor', 'category/test_archetype'):
            s = rep.get(name)
            if s:
                res[name] = dict(synthetic_accuracy=s['accuracy'], synthetic_majority=s['majority_baseline'],
                                 abs_gap=round(s['accuracy'] - acc, 4), relative_gap=round((s['accuracy'] - acc) / acc, 4),
                                 lift_over_majority_gap=round((s['accuracy'] - s['majority_baseline']) - (acc - maj), 4))
    print(json.dumps(res, indent=1))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
