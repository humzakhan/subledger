"""v5 realfull matcher, round 2: auto-match = exact rule AND LightGBM >= t; suggest = rule OR LightGBM >= 0.5.

Usage:
  python realfull_match2.py --real-dir DIR --synth-dir DIR --out REPORT.json [--model-dir DIR]
t is chosen by leave-one-statement-month-out CV over real TRAIN pairs only (LightGBM refit per fold on synthetic +
other train months), requiring 0 false positives; dev is scored once with t frozen. With --model-dir the model is
refit on synthetic + all real pairs and saved (private, D-009). Stdout/report are aggregate only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import pickle
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import realfull_match as m1  # noqa: E402  (stubs fcntl on win32, provides featurize/matrix/rule/metrics/endpoint)

T_GRID = (None, .5, .8, .9, .95, .98)  # None = rule-only (simplest; preferred on ties)
VERSION = 'realfull-match2-v1'
REAL_W = 20.


def fit(xs: list[dict], ys: list[int], w: list[float]):
    import lightgbm as lgb
    X, levels = m1.matrix(xs)
    model = lgb.LGBMClassifier(n_estimators=300, learning_rate=.05, num_leaves=31, min_child_samples=20, random_state=42, verbose=-1)
    model.fit(X, ys, sample_weight=w)
    return model, levels, list(X.columns)


def prob(bundle, feats: list[dict]) -> list[float]:
    model, levels, cols = bundle
    return list(model.predict_proba(m1.matrix(feats, levels)[0][cols])[:, 1]) if feats else []


def tiers(pairs: list[dict], feats: list[dict], ps: list[float], t: float | None) -> tuple[list[bool], list[bool]]:
    """auto: rule (AND p >= t unless t is None), then one-to-one assignment by (|lag|, -p, pair_id); suggest: rule OR p >= .5."""
    rule = [m1.rule(f) for f in feats]
    cand = [k for k in range(len(feats)) if rule[k] and (t is None or ps[k] >= t)]
    cand.sort(key=lambda k: (abs(feats[k]['calendar_day_lag']), -ps[k], pairs[k]['pair_id']))
    used, auto = set(), [False] * len(feats)
    for k in cand:
        ends = {pairs[k]['txn_a'], pairs[k]['txn_b']}
        if not ends & used:
            used |= ends; auto[k] = True
    return auto, [r or p >= .5 for r, p in zip(rule, ps)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--real-dir', type=Path, required=True); ap.add_argument('--synth-dir', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--model-dir', type=Path); ap.add_argument('--n-synth', type=int, default=69040)
    a = ap.parse_args()
    syn_pairs = m1.jl(a.synth_dir / 'matcher/pairs.jsonl')
    need = {p['left'] for p in syn_pairs} | {p['right'] for p in syn_pairs}
    syn_rows = {}
    for f in ('train.jsonl', 'val.jsonl'):
        for line in (a.synth_dir / 'categorizer' / f).open(encoding='utf-8'):
            r = json.loads(line)
            if r['id'] in need:
                syn_rows[r['id']] = m1.endpoint(r)
    syn_pairs = random.Random(7).sample(syn_pairs, min(a.n_synth, len(syn_pairs)))
    sx = m1.featurize([(syn_rows[p['left']], syn_rows[p['right']]) for p in syn_pairs]); sy = [p['label'] for p in syn_pairs]
    rows = {r['id']: r for r in m1.jl(a.real_dir / 'pair-rows.jsonl')}
    ends = {k: m1.endpoint({x: v for x, v in r.items() if x != 'sign_convention'}) for k, r in rows.items()}
    final = {p['pair_id']: p for p in m1.jl(a.real_dir / 'pairs-final-v2.jsonl')}
    cands = m1.jl(a.real_dir / 'pair-candidates.jsonl')
    assert set(final) == {c['pair_id'] for c in cands}, 'pair_label_coverage'
    real = [{**c, 'label': final[c['pair_id']]['label'], 'month': min(rows[c['txn_a']]['date'], rows[c['txn_b']]['date'])[:7]} for c in cands]
    rf = m1.featurize([(ends[c['txn_a']], ends[c['txn_b']]) for c in real])
    tr = [i for i, c in enumerate(real) if c['split'] == 'train']; dv = [i for i, c in enumerate(real) if c['split'] == 'dev']
    rep = {'version': VERSION, 'synthetic_pairs': len(sx), 'real_pairs': {'train': len(tr), 'dev': len(dv)},
           'positives': {'train': sum(real[i]['label'] for i in tr), 'dev': sum(real[i]['label'] for i in dv)},
           'pairs_final_sha256': hashlib.sha256((a.real_dir / 'pairs-final-v2.jsonl').read_bytes()).hexdigest()}
    # Leave-one-statement-month-out CV on train pairs.
    cvp = {}
    for mo in sorted({real[i]['month'] for i in tr}):
        keep = [i for i in tr if real[i]['month'] != mo]; held = [i for i in tr if real[i]['month'] == mo]
        b = fit(sx + [rf[i] for i in keep], sy + [real[i]['label'] for i in keep], [1.] * len(sx) + [REAL_W] * len(keep))
        cvp.update(zip(held, prob(b, [rf[i] for i in held])))
    gold_tr = [real[i]['label'] for i in tr]
    rep['cv'] = {}
    for t in T_GRID:
        auto, sug = tiers([real[i] for i in tr], [rf[i] for i in tr], [cvp[i] for i in tr], t)
        rep['cv'][str(t)] = {'auto': m1.metrics(gold_tr, auto), 'suggest': m1.metrics(gold_tr, sug)}
    rep['cv']['rule'] = m1.metrics(gold_tr, [m1.rule(rf[i]) for i in tr])
    ok = [t for t in T_GRID if rep['cv'][str(t)]['auto']['fp'] == 0]
    t = max(ok, key=lambda t: (rep['cv'][str(t)]['auto']['tp'], t is None, -(t or 0))) if ok else None
    rep['frozen_t'] = t
    rep['gate_zero_fp_cv'] = bool(ok)  # no zero-FP setting -> plan fallback: rule-only auto (still 1:1), LightGBM suggest-only
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1, default=m1_default), encoding='utf-8')  # frozen before dev
    b = fit(sx + [rf[i] for i in tr], sy + gold_tr, [1.] * len(sx) + [REAL_W] * len(tr))
    pd = prob(b, [rf[i] for i in dv]); gd = [real[i]['label'] for i in dv]
    auto, sug = tiers([real[i] for i in dv], [rf[i] for i in dv], pd, t)
    rep['dev'] = {'auto': m1.metrics(gd, auto), 'suggest': m1.metrics(gd, sug), 'rule': m1.metrics(gd, [m1.rule(rf[i]) for i in dv])}
    if a.model_dir:
        allx = [rf[i] for i in tr + dv]; ally = [real[i]['label'] for i in tr + dv]
        bundle = fit(sx + allx, sy + ally, [1.] * len(sx) + [REAL_W] * len(allx))
        a.model_dir.mkdir(parents=True, exist_ok=True)
        with open(a.model_dir / 'model.pkl', 'wb') as fh:
            pickle.dump({'bundle': bundle, 't_auto': t, 't_suggest': .5, 'version': VERSION}, fh)
        rep['model_sha256'] = hashlib.sha256((a.model_dir / 'model.pkl').read_bytes()).hexdigest()
        card = {k: rep[k] for k in ('version', 'synthetic_pairs', 'real_pairs', 'positives', 'pairs_final_sha256', 'frozen_t', 'model_sha256')}
        card['policy'] = 'auto = exact rule (AND p>=t_auto unless null), one-to-one by (|lag|, -p, pair_id); suggest = rule OR p>=0.5'
        card['note'] = 'Fit on synthetic + train+dev real pairs; dev numbers describe the train-only model. Private (D-009).'
        (a.model_dir / 'card.json').write_text(json.dumps(card, indent=1), encoding='utf-8')
    a.out.write_text(json.dumps(rep, indent=1, default=m1_default), encoding='utf-8')
    print(json.dumps({k: v for k, v in rep.items() if k != 'cv'}, default=m1_default), '\ncv', json.dumps(rep['cv'], default=m1_default))


def m1_default(o):
    return o.item() if hasattr(o, 'item') else dict(o)


if __name__ == '__main__':
    main()
