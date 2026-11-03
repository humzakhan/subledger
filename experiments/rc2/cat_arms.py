"""rc2 household categorizer arms on frozen merchant-grouped folds; aggregate stdout only. Real-derived outputs are private.

Modes: cv   nested/cross-fitted CV on household TRAIN only (5 outer x 4 inner folds by mk2, fold_of hashes from v5/v6)
       dev  freeze every arm from inner-full CV on train, then score dev once per arm (dev is not fresh)
       fit  fit the chosen arm on train+dev with the frozen train-only thresholds and save a private artifact
Arms: A0 (lookup+TF-IDF aG), A0p (v6 PM), A0p_nl (PM, no-lexicon synthetic lookup), A1 (A0 + places tier), A1p (PM + places tier),
      A3 (PM + deduplicated v7 text rows). Thresholds/gates/weights come only from inner CV within each outer training set.
Usage: uv run --quiet --extra lab-train python experiments/rc2/cat_arms.py --mode cv
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v5'))
sys.path.insert(0, str(ROOT / 'experiments/v6'))
import realfull_cat2 as c2  # noqa: E402
import train_v6 as v6  # noqa: E402

DATA = Path('F:/projects/finance-models-data')
RC2 = DATA / 'private/lab/release/rc2'
OUTDIR = DATA / 'private/lab/rc2/cv'
ROWS = DATA / 'private/lab/release/rc1/categorizer/household_rows.jsonl'
SYN = DATA / 'v6/pilot50k-m2/rows.jsonl'
VERSION = 'rc2-cat-arms-1'
M_W, V_W, S_CUT = (.3, 1., 3.), (.1, .3), (.85, .95)
CFGS = [('R', 0., 0.)] + [('M', w, 0.) for w in M_W] + [('V', w, v) for w in M_W for v in V_W]
ARMS = {  # name: (cfgs, synthetic key or None, places tier)
    'A0': ([('R', 0., 0.)], None, False),
    'A0p': ([c for c in CFGS if c[0] == 'M'], 'syn', False),
    'A0p_nl': ([c for c in CFGS if c[0] == 'M'], 'syn_nl', False),
    'A1': ([('R', 0., 0.)], None, True),
    'A1p': ([c for c in CFGS if c[0] == 'M'], 'syn', True),
    'A3': ([c for c in CFGS if c[0] == 'V'], 'syn', False),
}
SLICE_BASE = .561  # dev seen share 267/476, assumed fully covered (labelled projection only)
_S: dict = {}


def _init() -> None:
    import os
    os.environ['OMP_NUM_THREADS'] = '1'
    rows = [json.loads(l) for l in ROWS.read_text(encoding='utf-8').splitlines() if l.strip()]
    from finlab.lab.fresh import refuse_blocked  # fresh-set statements never enter a build (docs/fresh-tests.md)
    refuse_blocked(rows, release_is_new=False)
    train = [r for r in rows if r['split'] == 'train']
    dev = [r for r in rows if r['split'] == 'dev']
    syn = v6.load_syn(SYN, None)
    ex = v6.build_extras(syn, train)
    pl = {}
    for l in (RC2 / 'places-feat.jsonl').read_text(encoding='utf-8').splitlines():
        d = json.loads(l)
        pl[d['mk2']] = (d['cat'], d['score'])
    v7 = [json.loads(l) for l in (RC2 / 'v7-text.jsonl').read_text(encoding='utf-8').splitlines()]
    _S.update(train=train, dev=dev, ex=ex, pl=pl, v7=[(x['text'], x['category']) for x in v7])


def extra(cfg: tuple) -> list:
    kind, wm, wv = cfg
    if kind == 'R':
        return []
    out = [(t, c, wm * cw) for t, c, cw in _S['ex']['m']]
    if kind == 'V':
        out += [(t, c, wv) for t, c in _S['v7']]
    return out


def annotate(recs: list[dict]) -> list[dict]:
    for r in recs:
        r['syn'] = _S['ex']['lookup'].get(r['mk2'])
        r['syn_nl'] = _S['ex']['lookup_nl'].get(r['mk2'])
        r['plc'], r['pls'] = _S['pl'].get(r['mk2'], (None, 0.))
    return recs


def _job(args: tuple) -> tuple:
    cfg, f, j = args
    train = _S['train']
    if j is None:
        tr = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        held = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') == f]
    else:
        sub = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        tr = [r for r in sub if c2.fold_of(r['mk2'], 4, f'inner-{f}') != j]
        held = [r for r in sub if c2.fold_of(r['mk2'], 4, f'inner-{f}') == j]
    return cfg, f, j, annotate(v6.ModelX(tr, 'aG', extra(cfg)).score(held))


def _job_full(args: tuple) -> tuple:
    cfg, j = args
    train = _S['train']
    tr = [r for r in train if c2.fold_of(r['mk2'], 4, 'inner-full') != j]
    held = [r for r in train if c2.fold_of(r['mk2'], 4, 'inner-full') == j]
    return cfg, j, annotate(v6.ModelX(tr, 'aG', extra(cfg)).score(held))


def predict(r: dict, p: dict) -> str | None:
    if r['abstain']:
        return None
    if r['look']:
        return r['look']
    if p['key'] and r[p['key']] and r[p['key']] in p['syn']:
        return r[p['key']]
    if p['pl'] and r['plc'] and r['pls'] >= p['s'] and r['plc'] in p['pl']:
        return r['plc']
    label, conf = r['m']
    return label if conf >= p['t'] else None


def _u(recs: list[dict], p: dict) -> int:
    ok = bad = 0
    for r in recs:
        q = predict(r, p)
        if q is not None:
            ok += q == r['gold']; bad += q != r['gold']
    return ok - 19 * bad


def tune(recs: list[dict], key: str | None, use_pl: bool, s: float) -> tuple[dict, int]:
    """Gates (per-category U > 0, v6 P-gate) then threshold maximising U; ties choose the higher threshold."""
    syn: set = set()
    if key:
        by = defaultdict(lambda: [0, 0])
        for r in recs:
            if not r['abstain'] and not r['look'] and r[key]:
                by[r[key]][0] += r[key] == r['gold']; by[r[key]][1] += r[key] != r['gold']
        syn = {c for c, (ok, bad) in by.items() if ok - 19 * bad > 0}
    pl: set = set()
    if use_pl:
        by = defaultdict(lambda: [0, 0])
        for r in recs:
            if r['abstain'] or r['look'] or (key and r[key] in syn) or not r['plc'] or r['pls'] < s:
                continue
            by[r['plc']][0] += r['plc'] == r['gold']; by[r['plc']][1] += r['plc'] != r['gold']
        pl = {c for c, (ok, bad) in by.items() if ok - 19 * bad > 0}
    best = max(((_u(recs, {'key': key, 'syn': syn, 'pl': pl, 's': s, 't': t}), t) for t in c2.GRID))
    u, t = best
    return {'key': key, 'syn': syn, 'pl': pl, 's': s, 't': t}, u


def select(inner_of, arm: str) -> tuple[tuple, dict, int, int]:
    """Return (cfg, params, inner U, candidate count) for one arm from inner-CV recs only."""
    cfgs, key, use_pl = ARMS[arm]
    best, n = None, 0
    for i, cfg in enumerate(cfgs):
        for si, s in enumerate(S_CUT if use_pl else (0.,)):
            p, u = tune(inner_of(cfg), key, use_pl, s)
            n += 1
            rank = (u, -i, -si)
            if best is None or rank > best[0]:
                best = (rank, cfg, p, u)
    return best[1], best[2], best[3], n


def cp_lower(k: int, n: int, a: float = .05) -> float | None:
    if not n:
        return None
    from scipy.stats import beta
    return round(float(beta.ppf(a / 2, k, n - k + 1)), 4) if k else 0.


def stats(recs: list[dict], size: dict | None = None) -> dict:
    cov = [r for r in recs if r['pred'] is not None]
    ok = sum(r['pred'] == r['gold'] for r in cov)
    out = {'rows': len(recs), 'covered': len(cov), 'correct': ok, 'coverage': round(len(cov) / len(recs), 4) if recs else None,
           'precision': round(ok / len(cov), 4) if cov else None, 'precision_cp_lower95': cp_lower(ok, len(cov))}
    if size is not None and recs:
        w = {id(r): 1. / size[r['mk2']] for r in recs}
        tw = sum(w.values()); cw = sum(w[id(r)] for r in cov)
        out['gw_coverage'] = round(cw / tw, 4)
        out['gw_precision'] = round(sum(w[id(r)] for r in cov if r['pred'] == r['gold']) / cw, 4) if cw else None
    return out


def boot_gain(a: list[dict], b: list[dict], n: int = 1000, weighted: bool = False, size: dict | None = None) -> dict:
    """Paired cluster (mk2) bootstrap of coverage(a) - coverage(b); a and b are aligned by id."""
    groups = defaultdict(list)
    for x, y in zip(a, b):
        groups[x['mk2']].append((x['pred'] is not None, y['pred'] is not None, 1. / size[x['mk2']] if weighted else 1.))
    keys = sorted(groups)
    rng = random.Random(20261103)
    diffs = []
    for _ in range(n):
        ta = tb = tw = 0.
        for k in (keys[rng.randrange(len(keys))] for _ in keys):
            for ca, cb, w in groups[k]:
                ta += ca * w; tb += cb * w; tw += w
        diffs.append((ta - tb) / tw)
    diffs.sort()
    tot = sum(w for g in groups.values() for _, _, w in g)
    point = sum((ca - cb) * w for g in groups.values() for ca, cb, w in g) / tot
    return {'gain': round(point, 4), 'lo95': round(diffs[int(.025 * n)], 4), 'hi95': round(diffs[int(.975 * n)], 4)}


def run_cv(a: argparse.Namespace) -> dict:
    t0 = time.time()
    _init()
    train = _S['train']
    size = defaultdict(int)
    for r in train:
        size[r['mk2']] += 1
    tasks = [(cfg, f, j) for cfg in CFGS for f in range(5) for j in (None, 0, 1, 2, 3)]
    res: dict = {}
    with ProcessPoolExecutor(a.workers, initializer=_init) as pool:
        for cfg, f, j, recs in pool.map(_job, tasks, chunksize=1):
            res[(cfg, f, j)] = recs
            print('.', end='', flush=True)
    print()
    pooled, chosen, nconf = {}, {}, {}
    for arm in ARMS:
        pooled[arm], chosen[arm], nconf[arm] = [], [], 0
        for f in range(5):
            cfg, p, u, n = select(lambda c: [r for j in range(4) for r in res[(c, f, j)]], arm)
            nconf[arm] += n * len(c2.GRID)
            chosen[arm].append({'cfg': list(cfg), 't': p['t'], 's': p['s'], 'syn_gate': len(p['syn']), 'pl_gate': len(p['pl']), 'inner_U': u})
            pooled[arm] += [{**r, 'pred': predict(r, p)} for r in res[(cfg, f, None)]]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / 'cv-preds.json').write_text(json.dumps({a_: [{k: r[k] for k in ('id', 'mk2', 'gold', 'pred')} for r in v] for a_, v in pooled.items()}), encoding='utf-8')
    single = lambda recs: [r for r in recs if size[r['mk2']] == 1]
    arms = {}
    for arm, recs in pooled.items():
        s = stats(recs, size)
        s['singleton'] = stats(single(recs), size)
        s['cv_projected_overall'] = round(SLICE_BASE + (1 - SLICE_BASE) * s['coverage'], 4)
        s['chosen_per_outer_fold'] = chosen[arm]; s['configurations_evaluated'] = nconf[arm]
        arms[arm] = s
    key = lambda x: {r['id']: r for r in x}
    base = max(('A0', 'A0p'), key=lambda n: arms[n]['coverage'])
    base_gw = max(('A0', 'A0p'), key=lambda n: arms[n]['gw_coverage'])
    gains = {}
    for arm in ARMS:
        if arm in ('A0', 'A0p'):
            continue
        gains[arm] = {'vs_max_A0_A0p_rows': {'baseline': base, **boot_gain(pooled[arm], pooled[base])},
                      'vs_max_A0_A0p_group_weighted': {'baseline': base_gw, **boot_gain(pooled[arm], pooled[base_gw], weighted=True, size=size)}}
    elig = [n for n in arms if (arms[n]['precision_cp_lower95'] or 0) >= .93]
    best = max(elig, key=lambda n: (arms[n]['coverage'], -list(ARMS).index(n))) if elig else None
    return {'status': 'scored', 'version': VERSION, 'arms': arms, 'gains': gains, 'best_arm_by_cv_rule': best,
            'rule': 'max pooled coverage among arms with pooled CP lower95 precision >= 0.93',
            'total_configurations': sum(nconf.values()), 'lr_fits': len(tasks), 'runtime_seconds': round(time.time() - t0, 1)}


def run_dev(a: argparse.Namespace) -> dict:
    out = OUTDIR / 'dev.json'
    if out.exists() and json.loads(out.read_text(encoding='utf-8')).get('status') == 'scored':
        raise SystemExit('dev already scored; refusing to rerun')
    t0 = time.time()
    _init()
    train, dev = _S['train'], _S['dev']
    tasks = [(cfg, j) for cfg in CFGS for j in range(4)]
    res: dict = {}
    with ProcessPoolExecutor(a.workers, initializer=_init) as pool:
        for cfg, j, recs in pool.map(_job_full, tasks, chunksize=1):
            res[(cfg, j)] = recs
    frozen = {}
    for arm in ARMS:
        cfg, p, u, n = select(lambda c: [r for j in range(4) for r in res[(c, j)]], arm)
        frozen[arm] = {'cfg': list(cfg), 'p': {**p, 'syn': sorted(p['syn']), 'pl': sorted(p['pl'])}, 'inner_U': u}
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / 'dev-frozen.json').write_text(json.dumps({'status': 'frozen_before_dev_scoring', 'frozen': frozen}, indent=1), encoding='utf-8')
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}
    need = sorted({tuple(f['cfg']) for f in frozen.values()})
    scored: dict = {}

    with ProcessPoolExecutor(min(a.workers, len(need)), initializer=_init) as pool:
        for cfg, recs in pool.map(fit_one_top, [(c,) for c in need]):
            scored[cfg] = recs
    tk = {r['mk2'] for r in train}
    size = defaultdict(int)
    for r in dev:
        size[r['mk2']] += 1
    preds = {}
    for arm, f in frozen.items():
        p = {**f['p'], 'syn': set(f['p']['syn']), 'pl': set(f['p']['pl'])}
        preds[arm] = [{**r, 'pred': predict(r, p)} for r in scored[tuple(f['cfg'])]]
    rep = {}
    for arm, recs in preds.items():
        un = [r for r in recs if r['mk2'] not in tk]
        rep[arm] = {'all': stats(recs, size), 'unseen': stats(un, size), 'seen': stats([r for r in recs if r['mk2'] in tk], size)}
    base = max(('A0', 'A0p'), key=lambda n: rep[n]['all']['coverage'])
    gains = {}
    for arm in ARMS:
        un_a = [r for r in preds[arm] if r['mk2'] not in tk]; un_b = [r for r in preds[base] if r['mk2'] not in tk]
        gains[arm] = {'baseline': base, 'all': boot_gain(preds[arm], preds[base]), 'unseen': boot_gain(un_a, un_b)}
    (OUTDIR / 'dev-preds.json').write_text(json.dumps({a_: [{k: r[k] for k in ('id', 'mk2', 'gold', 'pred')} for r in v] for a_, v in preds.items()}), encoding='utf-8')
    return {'status': 'scored', 'version': VERSION, 'dev_rows': len(dev), 'dev_unseen_rows': sum(r['mk2'] not in tk for r in dev), 'arms': rep, 'gains': gains,
            'frozen': {k: {'cfg': v['cfg'], 't': v['p']['t'], 's': v['p']['s'], 'syn_gate': len(v['p']['syn']), 'pl_gate': len(v['p']['pl'])} for k, v in frozen.items()},
            'note': 'dev is not fresh (looked at >= 6 times)', 'runtime_seconds': round(time.time() - t0, 1)}


def fit_one_top(args: tuple) -> tuple:
    cfg = args[0]
    return cfg, annotate(v6.ModelX(_S['train'], 'aG', extra(cfg)).score(_S['dev']))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('cv', 'dev'), required=True)
    ap.add_argument('--workers', type=int, default=20)
    a = ap.parse_args()
    rep = run_cv(a) if a.mode == 'cv' else run_dev(a)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / f'{a.mode}.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({k: (v if k not in ('arms',) else {n: {m: x[m] for m in x if m not in ('chosen_per_outer_fold',)} for n, x in v.items()}) for k, v in rep.items()}))


if __name__ == '__main__':
    main()
