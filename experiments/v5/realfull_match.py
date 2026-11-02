"""v5 realfull matcher: LightGBM on synthetic + real-train pairs vs the exact-amount rule, scored on real dev.

Usage: python realfull_match.py --real-dir DIR --synth-dir DIR --out REPORT.json
DIR (private) holds pair-rows.jsonl, pair-candidates.jsonl, pairs-final.jsonl. Stdout is aggregate only.
Amounts are bank-perspective (card amounts negated) so both sources share one feature contract.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'statement-trial'))
if sys.platform == 'win32':  # realism_gates imports fcntl only for its file lock; holidays need no lock.
    import types
    sys.modules.setdefault('fcntl', types.ModuleType('fcntl'))
import matcher_contract as contract  # noqa: E402

def jl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def endpoint(r: dict) -> dict:
    amount = Decimal(str(r['amount']))
    if r.get('sign_convention', '').startswith('card-debit-positive'):
        amount = -amount
    return {'source': r['account'], 'row_id': r['id'], 'account': r['account'], 'account_type': r['account_type'].replace('credit_card', 'credit-card'),
            'amount': str(amount), 'currency': r.get('currency') or 'CAD', 'descriptor': r['raw_description'],
            'posting_date': r.get('posted_date') or r.get('date') or r.get('txn_date'), 'transaction_date': r.get('txn_date') or r.get('date')}


def featurize(pairs: list[tuple[dict, dict]]) -> list[dict]:
    return [contract.features({'left': a, 'right': b}) for a, b in pairs]


DROP = {'source_pair'}  # account names differ between synthetic and real people; not transferable.


def matrix(feats: list[dict], levels: dict | None = None):
    """Numeric frame; string columns become categoricals with levels frozen from training."""
    import pandas as pd
    df = pd.DataFrame(feats).drop(columns=[c for c in DROP if c in feats[0]])
    fit = levels is None
    levels = {} if fit else levels
    for c in list(df.columns):
        if df[c].dtype == bool:
            df[c] = df[c].astype(int)
        elif not pd.api.types.is_numeric_dtype(df[c]):
            if fit:
                levels[c] = sorted(set(df[c].astype(str)))
            df[c] = pd.Categorical(df[c].astype(str), categories=levels[c])
    return df, levels


def rule(f: dict) -> bool:
    return f['opposite_direction'] and not f['same_account'] and f['absolute_amount_difference'] == 0 and abs(f['calendar_day_lag']) <= 5


def metrics(gold: list[int], pred: list[bool]) -> dict:
    tp = sum(g and p for g, p in zip(gold, pred)); fp = sum(p and not g for g, p in zip(gold, pred)); fn = sum(g and not p for g, p in zip(gold, pred))
    return {'pairs': len(gold), 'positives': sum(gold), 'tp': tp, 'fp': fp, 'fn': fn,
            'precision': tp / (tp + fp) if tp + fp else None, 'recall': tp / (tp + fn) if tp + fn else None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--real-dir', type=Path, required=True); ap.add_argument('--synth-dir', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--n-synth', type=int, default=69040)
    args = ap.parse_args()
    import lightgbm as lgb
    # Synthetic pairs and their endpoint rows.
    syn_pairs = jl(args.synth_dir / 'matcher/pairs.jsonl')
    need = {p['left'] for p in syn_pairs} | {p['right'] for p in syn_pairs}
    syn_rows = {}
    for f in ('train.jsonl', 'val.jsonl'):
        for line in (args.synth_dir / 'categorizer' / f).open(encoding='utf-8'):
            r = json.loads(line)
            if r['id'] in need:
                syn_rows[r['id']] = endpoint(r)
    syn_pairs = random.Random(7).sample(syn_pairs, min(args.n_synth, len(syn_pairs)))
    xs = featurize([(syn_rows[p['left']], syn_rows[p['right']]) for p in syn_pairs]); ys = [p['label'] for p in syn_pairs]
    # Real pairs (already bank-perspective amounts; no sign_convention key so endpoint does not negate).
    real_rows = {r['id']: endpoint({k: v for k, v in r.items() if k != 'sign_convention'}) for r in jl(args.real_dir / 'pair-rows.jsonl')}
    final = {p['pair_id']: p for p in jl(args.real_dir / 'pairs-final.jsonl')}
    cands = jl(args.real_dir / 'pair-candidates.jsonl')
    assert set(final) == {c['pair_id'] for c in cands}, 'pair_label_coverage'
    real = [{**c, 'label': final[c['pair_id']]['label'], 'tier': final[c['pair_id']]['tier']} for c in cands]
    rf = featurize([(real_rows[c['txn_a']], real_rows[c['txn_b']]) for c in real])
    train_i = [i for i, c in enumerate(real) if c['split'] == 'train']; dev_i = [i for i, c in enumerate(real) if c['split'] == 'dev']
    report = {'synthetic_pairs': len(xs), 'real': Counter(f"{c['split']}:{c['kind']}:{c['label']}" for c in real), 'arms': {}}
    for arm, (fx, fy, w) in {
        'lgb_synth': (xs, ys, [1.] * len(xs)),
        'lgb_synth_real': (xs + [rf[i] for i in train_i], ys + [real[i]['label'] for i in train_i], [1.] * len(xs) + [20.] * len(train_i)),
    }.items():
        X, levels = matrix(fx)
        model = lgb.LGBMClassifier(n_estimators=300, learning_rate=.05, num_leaves=31, min_child_samples=20, random_state=42, verbose=-1)
        model.fit(X, fy, sample_weight=w)
        prob = model.predict_proba(matrix([rf[i] for i in dev_i], levels)[0][X.columns])[:, 1]
        report['arms'][arm] = {t: metrics([real[i]['label'] for i in dev_i], [p >= t for p in prob]) for t in (.5, .8, .95)}
    gold = [real[i]['label'] for i in dev_i]
    report['arms']['rule'] = {'-': metrics(gold, [rule(rf[i]) for i in dev_i])}
    nontrivial = [k for k, i in enumerate(dev_i) if real[i]['kind'] != 'hard_same_account']
    report['rule_excluding_same_account'] = metrics([gold[k] for k in nontrivial], [rule(rf[dev_i[k]]) for k in nontrivial])
    report['dev_positives'] = sum(gold)
    report['estimable'] = sum(gold) >= 20
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else dict(o)), encoding='utf-8')
    print(json.dumps(report, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else dict(o)))


if __name__ == '__main__':
    main()
