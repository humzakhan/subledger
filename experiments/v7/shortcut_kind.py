"""v7 D7 like-for-like shortcut probe: cadence/amount-only HGB on guide categories, split by ledger kind.

Usage: python experiments/v7/shortcut_kind.py BUILD [--max-train 200000] [--out PATH]
Primary (comparable with the real household): train on individual-profile train ledgers, score on individual
test_vendor ledgers; also reported: train on all train ledgers scored on individual test_vendor, and the business
ledgers separately (information only). Reads only the fictional build; the real side is shortcut_real.py.
Only lines of the needed ledgers are parsed (kind/split come from ledgers.jsonl).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402

from check import CADENCE  # noqa: E402

LID = re.compile(r'"ledger_id":"([^"]+)"')


def fit_score(x, y, tr, te, max_train, seed=0):
    rng = np.random.default_rng(seed)
    if len(tr) > max_train:
        tr = rng.choice(tr, max_train, replace=False)
    if len(tr) < 50 or len(te) < 20:
        return None
    m = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=31, early_stopping=False, random_state=0).fit(x[tr], y[tr])
    maj = Counter(y[tr]).most_common(1)[0][0]
    return dict(accuracy=round(float(m.score(x[te], y[te])), 4), majority_baseline=round(float((y[te] == maj).mean()), 4),
                train_rows=int(len(tr)), test_rows=int(len(te)), classes=int(len(set(y[tr]))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('--max-train', type=int, default=200_000)
    ap.add_argument('--individual-only', action='store_true', help='skip business ledgers (fast tuning runs)')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    meta = {}
    for line in (a.build / 'ledgers.jsonl').read_text(encoding='utf-8').splitlines():
        m = json.loads(line)
        meta[m['ledger_id']] = (m['kind'], m['split'])
    xs, ys, kinds, splits, mapped = [], [], [], [], []
    feats = sorted((a.build / 'ledger_features').glob('*.jsonl'))
    for fr, ff in zip(sorted((a.build / 'rows').glob('*.jsonl')), feats):
        with fr.open(encoding='utf-8') as rf, ff.open(encoding='utf-8') as fh:
            for rl, fl in zip(rf, fh):
                kind, split = meta[LID.search(rl).group(1)]
                if split == 'val' or (a.individual_only and kind != 'individual'):
                    continue
                r, f = json.loads(rl), json.loads(fl)
                assert r['row_id'] == f['row_id']
                xs.append([float(f[c] or 0) for c in CADENCE])
                ys.append(r['category'] or '')
                kinds.append(kind)
                splits.append(split)
                mapped.append(bool(r['guide_mappable']))
    x, y = np.array(xs), np.array(ys)
    kinds, splits, mapped = np.array(kinds), np.array(splits), np.array(mapped)
    res = dict(build=str(a.build))
    ind_tr = np.where((kinds == 'individual') & (splits == 'train') & mapped)[0]
    ind_te = np.where((kinds == 'individual') & (splits == 'test_vendor') & mapped)[0]
    all_tr = np.where((splits == 'train') & mapped)[0]
    res['individual_trained_individual__test_vendor_individual'] = fit_score(x, y, ind_tr, ind_te, a.max_train)
    res['all_trained__test_vendor_individual'] = fit_score(x, y, all_tr, ind_te, a.max_train)
    if a.individual_only:
        print(json.dumps(res, indent=1))
        return
    biz_tr = np.where((kinds == 'business') & (splits == 'train') & mapped)[0]
    for sp in ('test_vendor', 'test_archetype'):
        res[f'business_trained_business__{sp}_business'] = fit_score(x, y, biz_tr, np.where((kinds == 'business') & (splits == sp) & mapped)[0], a.max_train)
    real = Path('F:/projects/finance-models-data/private/lab/v7/shortcut-real.json')
    if real.exists():
        racc = json.loads(real.read_text(encoding='utf-8'))['real_cv_accuracy']
        for k, v in list(res.items()):
            if isinstance(v, dict):
                v['relative_gap_vs_real'] = round((v['accuracy'] - racc) / racc, 4)
                v['abs_gap_vs_real'] = round(v['accuracy'] - racc, 4)
        res['real_cv_accuracy'] = racc
    print(json.dumps(res, indent=1))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
