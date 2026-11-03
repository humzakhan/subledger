"""rc2 matcher M2: LightGBM ranking of rule candidates, compared with the exact-amount rule. Aggregate stdout only.

Candidates = rule candidates (different accounts, opposite sign, equal absolute amount, lag <= 5 days) over all household work rows.
Gold = match-gold.json 'gated' (26 pairs, model-labelled, not human-reviewed). Folds = connected components of the candidate graph
hashed into 6 folds, so each pair is held out exactly once and held components leave the real training set. Holdout pairs unused.
Metrics: (1) preselected TP/FP ("auto" = rule-unique AND p >= t, awaiting confirmation); (2) top-1 on equal-lag tie groups vs rc1
tiebreak and vs show-all-tied; (3) recall@3 over all gold pairs. Order invariance over 20 row shuffles.
Run: uv run --quiet --extra lab-train python experiments/rc2/matcher_m2.py [--save]
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/release'))
sys.path.insert(0, str(ROOT / 'experiments/v5'))
sys.path.insert(0, str(ROOT / 'experiments/statement-trial'))
import matcher_rule as mr  # noqa: E402
import realfull_match as m1  # noqa: E402

DATA = Path('F:/projects/finance-models-data')
HH = DATA / 'private/lab/release/rc1/categorizer/household_rows.jsonl'
GOLD = DATA / 'private/lab/v7/matchgold/match-gold.json'
OTHER = DATA / 'private/lab/release/rc1/matcher/real_other_records.jsonl'
SYN = DATA / 'release/rc1/matcher/v5_synthetic'
OUT = DATA / 'private/lab/rc2/matcher'
VERSION = 'rc2-matcher-m2-1'
N_SYN, REAL_W, T_GRID, K = 20000, 20., (.5, .8, .95), 6
PARAMS = dict(n_estimators=200, learning_rate=.05, num_leaves=15, min_child_samples=20, random_state=42, n_jobs=1, deterministic=True,
              force_row_wise=True, verbose=-1)


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]


def candidates(rows: list[dict]) -> list[dict]:
    out = []
    for lag, d, a, b in mr._candidates(rows, 5):
        out.append({'a': a, 'b': b, 'lag': lag})
    out.sort(key=lambda c: (c['lag'], c['a'], c['b']))
    return out


def comp_features(cands: list[dict]) -> None:
    """Competitor structure per leg: number of candidates, lag rank, count at the minimal lag."""
    by = defaultdict(list)
    for c in cands:
        by[c['a']].append(c); by[c['b']].append(c)
    for leg, cs in by.items():
        lags = sorted(x['lag'] for x in cs)
        for x in cs:
            side = 'a' if x['a'] == leg else 'b'
            x[f'n_{side}'] = len(cs)
            x[f'rank_{side}'] = lags.index(x['lag'])
            x[f'atmin_{side}'] = lags.count(lags[0])
            x[f'ismin_{side}'] = int(x['lag'] == lags[0])


def components(cands: list[dict]) -> dict[str, str]:
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for c in cands:
        parent[find(c['a'])] = find(c['b'])
    comp = defaultdict(list)
    for x in list(parent):
        comp[find(x)].append(x)
    return {x: min(v) for v in comp.values() for x in v}


def feats(rows_by_id: dict, cands: list[dict]) -> list[dict]:
    eps = {i: m1.endpoint({k: v for k, v in r.items() if k != 'sign_convention'}) for i, r in rows_by_id.items()}
    base = m1.featurize([(eps[c['a']], eps[c['b']]) for c in cands])
    extra = ('n_a', 'n_b', 'rank_a', 'rank_b', 'atmin_a', 'atmin_b', 'ismin_a', 'ismin_b')
    return [{**f, **{k: c.get(k, float('nan')) for k in extra}} for f, c in zip(base, cands)]


def fit(xs: list[dict], ys: list[int], w: list[float]):
    import lightgbm as lgb
    X, levels = m1.matrix(xs)
    return lgb.LGBMClassifier(**PARAMS).fit(X, ys, sample_weight=w), X.columns, levels


def proba(model, cols, levels, xs: list[dict]) -> list[float]:
    X = m1.matrix(xs, levels)[0]
    for c in cols:
        if c not in X.columns:
            X[c] = float('nan')
    return [float(p) for p in model.predict_proba(X[cols])[:, 1]]


def greedy(cands: list[dict], score) -> set:
    used, out = set(), set()
    for c in sorted(cands, key=lambda c: (-score(c), c['a'], c['b'])):
        if c['a'] in used or c['b'] in used:
            continue
        used.update((c['a'], c['b'])); out.add((c['a'], c['b']))
    return out


def run(a: argparse.Namespace) -> dict:
    t0 = time.time()
    rows = jl(HH)
    by_id = {r['id']: r for r in rows}
    gold = {tuple(sorted(x[:2])) for x in json.loads(GOLD.read_text(encoding='utf-8'))['gated']}
    one_sided = {r['txn_a'] for r in jl(OTHER) if r['record_type'] == 'one_sided'}
    cands = candidates(rows)
    comp_features(cands)
    key = lambda c: (c['a'], c['b'])
    for c in cands:
        c['y'] = int(key(c) in gold)
    comp = components(cands)
    fold = lambda c: int(hashlib.sha256(comp[c['a']].encode()).hexdigest(), 16) % K
    xs_real = feats(by_id, cands)
    # synthetic pairs (fit-only)
    sp = jl(SYN / 'pairs.jsonl')
    sp = random.Random(7).sample(sp, min(N_SYN, len(sp)))
    need = {p['left'] for p in sp} | {p['right'] for p in sp}
    legs = {r['id']: r for r in jl(SYN / 'leg_rows.jsonl') if r['id'] in need}
    xs_syn = m1.featurize([(m1.endpoint(legs[p['left']]), m1.endpoint(legs[p['right']])) for p in sp])
    y_syn = [p['label'] for p in sp]
    p_cv = [0.] * len(cands)
    for f in range(K):
        tr = [i for i, c in enumerate(cands) if fold(c) != f]
        te = [i for i, c in enumerate(cands) if fold(c) == f]
        if not te:
            continue
        model, cols, lev = fit(xs_syn + [xs_real[i] for i in tr], y_syn + [cands[i]['y'] for i in tr], [1.] * len(xs_syn) + [REAL_W] * len(tr))
        for i, p in zip(te, proba(model, cols, lev, [xs_real[i] for i in te])):
            p_cv[i] = p
    for c, p in zip(cands, p_cv):
        c['p'] = p
    return report(rows, cands, gold, one_sided, comp, t0) | {'_model_inputs': (xs_syn, y_syn, xs_real)}


def report(rows, cands, gold, one_sided, comp, t0) -> dict:
    ties = set()
    atmin = defaultdict(int)
    for c in cands:
        for leg, side in ((c['a'], 'a'), (c['b'], 'b')):
            if c[f'ismin_{side}'] and c[f'atmin_{side}'] >= 2:
                ties.add(comp[leg])
    key = lambda c: (c['a'], c['b'])
    tb, ab = set(mr.match(rows, 'tiebreak')), set(mr.match(rows, 'abstain'))
    rank = greedy(cands, lambda c: c['p'])
    unique = {key(c) for c in cands if not ((c['ismin_a'] and c['atmin_a'] >= 2) or (c['ismin_b'] and c['atmin_b'] >= 2))}
    rule_unique = ab & unique
    cset = {key(c) for c in cands}
    nongold = cset - gold
    sc = lambda P, G: {'pred': len(P), 'tp': len(P & G), 'fp': len(P - G), 'fn': len(G - P)}
    pre = {}
    for t in T_GRID:
        P = {key(c) for c in cands if key(c) in rule_unique and c['p'] >= t}
        pre[str(t)] = sc(P, gold) | {'fp_on_one_sided_leg': sum(1 for x in P if x[0] in one_sided or x[1] in one_sided)}
    pre['rule_unique'] = sc(rule_unique, gold)
    gold_t = {g for g in gold if comp.get(g[0]) in ties}
    cand_t = {key(c) for c in cands if comp[c['a']] in ties}
    tie = {'tie_components': len(ties), 'gold_in_ties': len(gold_t), 'candidates_in_ties': len(cand_t),
           'tiebreak_correct': len(tb & gold_t), 'ranking_correct': len(rank & gold_t), 'abstain_correct': len(ab & gold_t),
           'show_all_tied_contains_gold': len(gold_t & cand_t), 'show_all_mean_candidates_per_component': round(len(cand_t) / max(1, len(ties)), 2)}
    # recall@3 for gold pairs: partner among the leg's top-3 candidates (both legs), by model p and by rule order (lag, id)
    def r3(order):
        hit = 0
        for g in gold:
            ok = True
            for leg, other in ((g[0], g[1]), (g[1], g[0])):
                cs = sorted((c for c in cands if leg in (c['a'], c['b'])), key=order)[:3]
                ok &= any(other in (c['a'], c['b']) for c in cs)
            hit += ok
        return hit
    r = {'candidates': len(cands), 'gold': len(gold), 'gold_candidates': len(gold & cset), 'nongold_candidates': len(nongold), 'one_sided_records': len(one_sided),
         'rule': {'tiebreak': sc(tb, gold), 'abstain': sc(ab, gold)}, 'ranking_greedy': sc(rank, gold),
         'metric1_preselected': pre, 'metric2_tie_groups': tie,
         'metric3_recall_at_3': {'model': r3(lambda c: (-c['p'], c['a'], c['b'])), 'rule_order': r3(lambda c: (c['lag'], c['a'], c['b'])), 'of': len(gold)},
         'runtime_seconds': round(time.time() - t0, 1)}
    return r


def shuffle_check(rows: list[dict]) -> dict:
    ref = (sorted(mr.match(rows, 'tiebreak')), sorted(mr.match(rows, 'abstain')),
           [(c['a'], c['b']) for c in candidates(rows)])
    same = 0
    for s in range(20):
        sh = list(rows)
        random.Random(s).shuffle(sh)
        same += (sorted(mr.match(sh, 'tiebreak')), sorted(mr.match(sh, 'abstain')), [(c['a'], c['b']) for c in candidates(sh)]) == ref
    return {'shuffles': 20, 'identical': same}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--save', action='store_true')
    a = ap.parse_args()
    rep = run(a)
    xs_syn, y_syn, xs_real = rep.pop('_model_inputs')
    rep['version'] = VERSION
    rep['order_invariance'] = shuffle_check(jl(HH))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'm2-cv.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
