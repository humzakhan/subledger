"""v6 categorizer arms R/O/M/P on real-train merchant-grouped CV; aggregate output only.

Usage:  python train_v6.py --mode cv --real LABELLED.jsonl --syn ROWS.jsonl --receipt RECEIPT.json --out REPORT.json
Reuses realfull_cat2 (Model, predict, metrics, fold_of, GRID). Held-out folds score ORIGINAL real train rows only;
synthetic rows are fit-only and added to every training fold. Real split=='dev' rows are never read into any computation.
Arms: R = cat2 aG; O = R + raw Overture names (low weight); M = R + rendered synthetic rows (class-balanced weights);
P = R + synthetic merchant-key lookup tier after the real lookup, per-category gated by inner-CV U>0.
Weights are chosen per outer fold from inner-CV U only (nested); outer score never picks anything.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import sys
import time
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v5'))
import realfull_cat2 as c2  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402

O_WEIGHTS = (.03, .1)
M_WEIGHTS = (.03, .1, .3)
M_EXT = (.3, 1., 3.)
CONFIGS = [('R', 0.)] + [('O', w) for w in O_WEIGHTS] + [('M', w) for w in M_WEIGHTS]
EXT_CONFIGS = [('R', 0.)] + [('M', w) for w in M_EXT]
G3_COV, G3_PREC = round(.1082 + .05, 4), .95
BASE = {'coverage': .1082, 'precision': .9929, 'U': 120}

_S: dict = {}


def fold_ascii(s: str) -> str:
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()[:25]


def load_syn(path: Path, max_per_class: int | None) -> list[dict]:
    out, per = [], defaultdict(int)
    with path.open(encoding='utf-8') as fh:
        for line in fh:
            r = json.loads(line)
            if r['split'] != 'train':
                continue
            out.append({k: r[k] for k in ('raw_description', 'category', 'source', 'merchant_group', 'name_truth')})
    if max_per_class:  # deterministic stride subsample per class
        by = defaultdict(list)
        for r in out:
            by[r['category']].append(r)
        out = [r for c in sorted(by) for r in by[c][::max(1, math.ceil(len(by[c]) / max_per_class))]]
    return out


def build_extras(syn: list[dict], real_train: list[dict]) -> dict:
    """Return fit-only row sets: O rows (flat weight), M rows (class-balanced, mean weight 1), P key lookup."""
    seen, o_rows = set(), []
    for r in syn:
        if r['source'] != 'overture' or not r['name_truth']:
            continue
        t = fold_ascii(r['name_truth'])
        if len(t) >= 3 and (r['merchant_group'], t) not in seen:
            seen.add((r['merchant_group'], t)); o_rows.append((t, r['category']))
    n = len(real_train)
    real_cnt = defaultdict(int)
    for r in real_train:
        real_cnt[r['gold']] += 1
    syn_cnt = defaultdict(int)
    for r in syn:
        syn_cnt[r['category']] += 1
    ns = len(syn)
    # class weight = real_share / synthetic_share; categories absent from real train get half a row of real mass
    cw = {c: (max(real_cnt.get(c, 0), .5) / n) / (syn_cnt[c] / ns) for c in syn_cnt}
    mean = sum(cw[r['category']] for r in syn) / ns
    cw = {c: v / mean for c, v in cw.items()}
    m_rows = [(r['raw_description'], r['category'], cw[r['category']]) for r in syn]
    hist = defaultdict(set)
    for r in syn:
        hist[merchant_key_v2(r['raw_description'])].add(r['category'])
    lookup = {k: next(iter(v)) for k, v in hist.items() if k and len(v) == 1}
    hn = defaultdict(set)  # P_noLex: drop lexicon-source rows
    for r in syn:
        if r['source'] in ('overture', 'template'):
            hn[merchant_key_v2(r['raw_description'])].add(r['category'])
    lookup_nl = {k: next(iter(v)) for k, v in hn.items() if k and len(v) == 1}
    return {'o': o_rows, 'm': m_rows, 'lookup': lookup, 'lookup_nl': lookup_nl, 'class_weights': cw, 'absent_real': sorted(c for c in cw if c not in real_cnt)}


class ModelX(c2.Model):
    def __init__(self, train: list[dict], arm: str, extra: list[tuple[str, str, float]]):
        if not extra:
            super().__init__(train, arm, [])
            return
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        self.arm, self.lex = arm, []
        hist = defaultdict(set)
        for r in train:
            hist[r['mk2']].add(r['gold'])
        self.lookup = {k: next(iter(v)) for k, v in hist.items() if len(v) == 1}
        self.conflict = {k for k, v in hist.items() if len(v) > 1}
        fit = list(train) + [v for r in train for v in c2.variants(r)]  # identical to aG
        texts = [r['raw_description'].lower() for r in fit] + [t.lower() for t, _, _ in extra]
        y = [r['gold'] for r in fit] + [c for _, c, _ in extra]
        w = [1.] * len(fit) + [x for _, _, x in extra]
        self.tf = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, max_features=40000)
        self.lr = LogisticRegression(C=4., max_iter=3000).fit(self.tf.fit_transform(texts), y, sample_weight=w)


def _init(real_path: str, syn_path: str, max_per_class: int | None) -> None:
    import os
    os.environ['OMP_NUM_THREADS'] = '1'
    rows = [json.loads(l) for l in Path(real_path).read_text(encoding='utf-8').splitlines() if l.strip()]
    train = [r for r in rows if r['split'] == 'train']
    del rows
    syn = load_syn(Path(syn_path), max_per_class)
    _S.update(train=train, ex=build_extras(syn, train))


def _extra(cfg: tuple[str, float]) -> list:
    kind, w = cfg
    if kind == 'O':
        return [(t, c, w) for t, c in _S['ex']['o']]
    if kind == 'M':
        return [(t, c, w * cw) for t, c, cw in _S['ex']['m']]
    return []


def _job(args: tuple) -> tuple:
    """Fit one model (outer fold f, or inner fold j of outer f) and score its held-out rows (+ synthetic-key hit)."""
    cfg, f, j = args
    train = _S['train']
    if j is None:
        tr = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        held = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') == f]
    else:
        sub = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        salt = f'inner-{f}'
        tr = [r for r in sub if c2.fold_of(r['mk2'], 4, salt) != j]
        held = [r for r in sub if c2.fold_of(r['mk2'], 4, salt) == j]
    recs = ModelX(tr, 'aG', _extra(cfg)).score(held)
    lk = _S['ex']['lookup']
    for r in recs:
        r['syn'] = lk.get(r['mk2'])
        r['syn_nl'] = _S['ex']['lookup_nl'].get(r['mk2'])
    return cfg, f, j, recs


def predict(rec: dict, t: float, allow_syn: set | None, key: str = 'syn') -> str | None:
    if rec['abstain']:
        return None
    if rec['look']:
        return rec['look']
    if allow_syn and rec[key] in allow_syn:
        return rec[key]
    label, conf = rec['m']
    return label if conf >= t else None


def metr(recs: list[dict], t: float, allow_syn: set | None, key: str = 'syn') -> dict:
    ps = [predict(r, t, allow_syn, key) for r in recs]
    cov = sum(p is not None for p in ps)
    ok = sum(p is not None and p == r['gold'] for p, r in zip(ps, recs))
    return {'rows': len(recs), 'covered': cov, 'correct': ok, 'U': ok - 19 * (cov - ok)}


def tune(recs: list[dict], gated: bool, key: str = 'syn') -> tuple[float, set, int]:
    allow: set = set()
    if gated:  # per-category gate: keep a synthetic-lookup category only if its inner-CV hits have U > 0
        by = defaultdict(lambda: [0, 0])
        for r in recs:
            if not r['abstain'] and not r['look'] and r[key]:
                by[r[key]][0] += r[key] == r['gold']; by[r[key]][1] += r[key] != r['gold']
        allow = {c for c, (ok, bad) in by.items() if ok - 19 * bad > 0}
    t = max(c2.GRID, key=lambda t: (metr(recs, t, allow, key)['U'], t))
    return t, allow, metr(recs, t, allow, key)['U']


def wilson_lower(k: int, n: int, z: float = 1.96) -> float | None:
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    return round((p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d, 4)


def per_category(pooled: list[dict]) -> dict:
    out = {}
    for c in sorted({r['gold'] for r in pooled}):
        g = [r for r in pooled if r['gold'] == c]
        cov = [r for r in g if r['pred']]
        out[c] = {'rows': len(g), 'covered': len(cov), 'correct': sum(r['pred'] == c for r in cov),
                  'coverage': round(len(cov) / len(g), 4), 'precision': round(sum(r['pred'] == c for r in cov) / len(cov), 4) if cov else None}
    return out


def arm_report(pooled: list[dict], chosen: list, extra: dict) -> dict:
    cov = sum(r['pred'] is not None for r in pooled)
    ok = sum(r['pred'] == r['gold'] for r in pooled if r['pred'])
    return {'rows': len(pooled), 'covered': cov, 'correct': ok, 'wrong': cov - ok, 'U': ok - 19 * (cov - ok),
            'coverage': round(cov / len(pooled), 4), 'precision': round(ok / cov, 4) if cov else None,
            'precision_wilson_lower95': wilson_lower(ok, cov), 'chosen_per_outer_fold': chosen,
            'per_category': per_category(pooled), **extra}


def run_ext(a: argparse.Namespace) -> dict:
    """Follow-up: M weights {.3,1,3}; P (all synthetic keys), P_noLex (overture+template keys), PM (P tier on M)."""
    t0 = time.time()
    _init(str(a.real), str(a.syn), a.max_per_class)
    ex = _S['ex']
    tasks = [(cfg, f, j) for cfg in EXT_CONFIGS for f in range(5) for j in (None, 0, 1, 2, 3)]
    res: dict = {}
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(str(a.real), str(a.syn), a.max_per_class)) as pool:
        for cfg, f, j, recs in pool.map(_job, tasks, chunksize=1):
            res[(cfg, f, j)] = recs
            print('.', end='', flush=True)
    print()
    inner = lambda cfg, f: [r for j in range(4) for r in res[(cfg, f, j)]]
    R = ('R', 0.)
    arms, mw = {}, []
    pooled, chosen = [], []
    for f in range(5):
        t, _, u = tune(inner(R, f), False)
        chosen.append({'t': t, 'inner_U': u})
        pooled += [{**r, 'pred': predict(r, t, None)} for r in res[(R, f, None)]]
    arms['R'] = arm_report(pooled, chosen, {'configs': 1})
    r = arms['R']
    if not ((r['covered'], r['correct']) == (140, 139) and r['U'] == 120 and [c['t'] for c in chosen] == [.99, .99, .95, .97, .98]):
        return {'status': 'R_NOT_REPRODUCED', 'R': {k: r[k] for k in ('covered', 'correct', 'U')}}
    pooled, chosen = [], []
    for f in range(5):
        (t, _, u), w = max(((tune(inner(('M', w), f), False), w) for w in M_EXT), key=lambda x: (x[0][2], -x[1]))
        mw.append(w)
        chosen.append({'weight': w, 't': t, 'inner_U': u, 'inner_U_by_weight': {str(x): tune(inner(('M', x), f), False)[2] for x in M_EXT}})
        pooled += [{**q, 'pred': predict(q, t, None)} for q in res[(('M', w), f, None)]]
    arms['M'] = arm_report(pooled, chosen, {'configs': len(M_EXT)})
    for name, key in (('P', 'syn'), ('P_noLex', 'syn_nl')):
        pooled, chosen = [], []
        for f in range(5):
            t, allow, u = tune(inner(R, f), True, key)
            chosen.append({'t': t, 'inner_U': u, 'syn_lookup_allow': sorted(allow)})
            pooled += [{**q, 'pred': predict(q, t, allow, key)} for q in res[(R, f, None)]]
        arms[name] = arm_report(pooled, chosen, {'configs': 1, 'syn_lookup_keys': len(ex['lookup' if key == 'syn' else 'lookup_nl'])})
    pooled, chosen = [], []  # PM: P tier (all synthetic keys) on top of M at the per-fold weight chosen for M
    for f in range(5):
        cfg = ('M', mw[f])
        t, allow, u = tune(inner(cfg, f), True)
        chosen.append({'weight': mw[f], 't': t, 'inner_U': u, 'syn_lookup_allow': sorted(allow)})
        pooled += [{**q, 'pred': predict(q, t, allow)} for q in res[(cfg, f, None)]]
    arms['PM'] = arm_report(pooled, chosen, {'configs': 1})
    gate = {k: bool(v['coverage'] >= G3_COV and (v['precision'] or 0) >= G3_PREC) for k, v in arms.items() if k != 'R'}
    return {'status': 'scored', 'version': 'v6-train-cv-ext-1', 'arms': arms, 'R_reproduced': True, 'baseline': BASE,
            'g3': {'coverage_min': G3_COV, 'precision_min': G3_PREC, 'pass': gate},
            'config_count': {'this_run': {'model_configs': len(EXT_CONFIGS), 'lr_fits': len(tasks), 'lookup_tiers': 3},
                             'cumulative_including_first_run': {'distinct_model_configs': 8, 'note': 'R, O x2, M x5 weights {.03,.1,.3,1,3}',
                                                                'lookup_tier_arms': 4, 'thresholds_per_config': len(c2.GRID),
                                                                'lr_fits_executed': 150 + len(tasks)}},
            'synthetic_lexicon_free_keys': len(ex['lookup_nl']), 'runtime_seconds': round(time.time() - t0, 1)}


def _job_full(args: tuple) -> tuple:
    """Fit on all real train minus inner-full fold j (4-fold, salt inner-full), as cat2 dev-mode tuning does."""
    cfg, j = args
    tr = [r for r in _S['train'] if c2.fold_of(r['mk2'], 4, 'inner-full') != j]
    held = [r for r in _S['train'] if c2.fold_of(r['mk2'], 4, 'inner-full') == j]
    recs = ModelX(tr, 'aG', _extra(cfg)).score(held)
    for r in recs:
        r['syn'] = _S['ex']['lookup'].get(r['mk2'])
    return cfg, j, recs


def _summ(recs: list[dict], preds: list) -> dict:
    cov = sum(p is not None for p in preds)
    ok = sum(p is not None and p == r['gold'] for r, p in zip(recs, preds))
    return {'rows': len(recs), 'covered': cov, 'correct': ok, 'wrong': cov - ok, 'U': ok - 19 * (cov - ok),
            'coverage': round(cov / len(recs), 4) if recs else None, 'precision': round(ok / cov, 4) if cov else None,
            'precision_wilson_lower95': wilson_lower(ok, cov)}


def run_dev(a: argparse.Namespace) -> dict:
    """Single dev scoring. Selection comes only from the CV report (arm rule) and CV on real train (weights/t/gate)."""
    if a.out.exists() and json.loads(a.out.read_text(encoding='utf-8')).get('status') == 'scored':
        raise SystemExit('dev already scored once; refusing to rerun')
    t0 = time.time()
    cv = json.loads(a.cv_report.read_text(encoding='utf-8'))
    pa, pm_ = cv['arms']['P'], cv['arms']['PM']
    chosen = 'PM' if (pm_['precision_wilson_lower95'] >= .95 and pm_['coverage'] > pa['coverage']) else 'P'
    _init(str(a.real), str(a.syn), a.max_per_class)
    ex = _S['ex']
    cfgs = [('R', 0.)] + ([('M', w) for w in M_EXT] if chosen == 'PM' else [])
    tasks = [(c, j) for c in cfgs for j in range(4)]
    res = {}
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(str(a.real), str(a.syn), a.max_per_class)) as pool:
        for cfg, j, recs in pool.map(_job_full, tasks, chunksize=1):
            res[(cfg, j)] = recs
    inner = lambda cfg: [r for j in range(4) for r in res[(cfg, j)]]
    tR, _, uR = tune(inner(('R', 0.)), False)
    if chosen == 'PM':
        (tC, aC, uC), wC = max(((tune(inner(('M', w)), True), w) for w in M_EXT), key=lambda x: (x[0][2], -x[1]))
        cfgC = ('M', wC)
    else:
        tC, aC, uC = tune(inner(('R', 0.)), True); wC, cfgC = None, ('R', 0.)
    frozen = {'chosen': chosen, 'rule_inputs': {'PM_cv_wilson_lower': pm_['precision_wilson_lower95'], 'PM_cv_cov': pm_['coverage'], 'P_cv_cov': pa['coverage']},
              'R': {'t': tR, 'inner_U': uR}, chosen: {'t': tC, 'weight': wC, 'syn_lookup_allow': sorted(aC), 'inner_U': uC}}
    rep = {'status': 'frozen_before_dev_scoring', 'frozen': frozen}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    train = _S['train']
    dev = [json.loads(l) for l in Path(a.real).read_text(encoding='utf-8').splitlines() if l.strip()]
    dev = [r for r in dev if r['split'] == 'dev']
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}, 'statement_overlap'
    mR = ModelX(train, 'aG', []).score(dev)
    mC = ModelX(train, 'aG', _extra(cfgC)).score(dev)
    for recs in (mR, mC):
        for r in recs:
            r['syn'] = ex['lookup'].get(r['mk2'])
    trainkeys = {r['mk2'] for r in train}
    pR = [predict(r, tR, None) for r in mR]
    pC = [predict(r, tC, aC) for r in mC]
    sl = {'all': [True] * len(dev), 'unseen_vs_train': [r['mk2'] not in trainkeys for r in mR],
          'in_synthetic_key_table': [r['mk2'] in ex['lookup'] for r in mR]}
    sl['unseen_and_in_synthetic'] = [u and s for u, s in zip(sl['unseen_vs_train'], sl['in_synthetic_key_table'])]
    out = {}
    for name, mask in sl.items():
        idx = [i for i, m in enumerate(mask) if m]
        out[name] = {'R': _summ([mR[i] for i in idx], [pR[i] for i in idx]), chosen: _summ([mC[i] for i in idx], [pC[i] for i in idx])}
    allm = out['all']
    g4 = bool(allm[chosen]['precision_wilson_lower95'] is not None and allm[chosen]['precision_wilson_lower95'] >= .92
              and allm[chosen]['coverage'] > allm['R']['coverage'])
    rep.update(status='scored', slices=out, G4_pass=g4, dev_rows=len(dev), train_rows=len(train), runtime_seconds=round(time.time() - t0, 1),
               config_count={'inner_full_lr_fits': len(tasks), 'final_fits': 2, 'm_weights': list(M_EXT) if chosen == 'PM' else None})
    return rep


def run(a: argparse.Namespace) -> dict:
    if a.mode == 'dev':
        return run_dev(a)
    if a.mode == 'ext':
        return run_ext(a)
    t0 = time.time()
    _init(str(a.real), str(a.syn), a.max_per_class)
    ex = _S['ex']
    tasks = [(cfg, f, j) for cfg in CONFIGS for f in range(5) for j in (None, 0, 1, 2, 3)]
    res: dict = {}
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(str(a.real), str(a.syn), a.max_per_class)) as pool:
        for cfg, f, j, recs in pool.map(_job, tasks, chunksize=1):
            res[(cfg, f, j)] = recs
            print('.', end='', flush=True)
    print()
    inner = lambda cfg, f: [r for j in range(4) for r in res[(cfg, f, j)]]
    rep_arms, nfit = {}, len(tasks)
    # R: must reproduce cat2 aG before any synthetic arm is reported
    pooled, chosen = [], []
    for f in range(5):
        t, _, u = tune(inner(('R', 0.), f), False)
        chosen.append({'t': t, 'inner_U': u})
        pooled += [{**r, 'pred': predict(r, t, None)} for r in res[(('R', 0.), f, None)]]
    rep_arms['R'] = arm_report(pooled, chosen, {'configs': 1})
    r = rep_arms['R']
    reproduced = (r['covered'], r['correct']) == (140, 139) and r['U'] == 120 and [c['t'] for c in chosen] == [.99, .99, .95, .97, .98]
    if not reproduced:
        return {'status': 'R_NOT_REPRODUCED', 'R': {k: r[k] for k in ('covered', 'correct', 'U', 'coverage', 'precision')},
                'folds': chosen, 'expected': BASE}
    for kind, weights in (('O', O_WEIGHTS), ('M', M_WEIGHTS)):
        pooled, chosen = [], []
        for f in range(5):
            best = max(((tune(inner((kind, w), f), False), w) for w in weights), key=lambda x: (x[0][2], -x[1]))
            (t, _, u), w = best
            chosen.append({'weight': w, 't': t, 'inner_U': u, 'inner_U_by_weight': {str(x): tune(inner((kind, x), f), False)[2] for x in weights}})
            pooled += [{**q, 'pred': predict(q, t, None)} for q in res[((kind, w), f, None)]]
        rep_arms[kind] = arm_report(pooled, chosen, {'configs': len(weights)})
    pooled, chosen = [], []
    for f in range(5):
        t, allow, u = tune(inner(('R', 0.), f), True)
        chosen.append({'t': t, 'inner_U': u, 'syn_lookup_allow': sorted(allow)})
        pooled += [{**q, 'pred': predict(q, t, allow)} for q in res[(('R', 0.), f, None)]]
    rep_arms['P'] = arm_report(pooled, chosen, {'configs': 1, 'syn_lookup_keys': len(ex['lookup'])})
    gate = {k: bool(v['coverage'] >= G3_COV and (v['precision'] or 0) >= G3_PREC) for k, v in rep_arms.items() if k != 'R'}
    return {'status': 'scored', 'version': 'v6-train-cv-1', 'arms': rep_arms, 'R_reproduced': True, 'baseline': BASE,
            'g3': {'coverage_min': G3_COV, 'precision_min': G3_PREC, 'pass': gate},
            'M_minus_O_coverage': round(rep_arms['M']['coverage'] - rep_arms['O']['coverage'], 4),
            'config_count': {'model_configs': len(CONFIGS), 'thresholds': len(c2.GRID), 'threshold_evals': len(CONFIGS) * len(c2.GRID) + len(c2.GRID),
                             'lr_fits': nfit, 'outer_folds': 5, 'inner_folds': 4},
            'synthetic': {'train_rows_used': len(ex['m']), 'overture_name_rows': len(ex['o']), 'max_per_class': a.max_per_class,
                          'class_weights': ex['class_weights'], 'classes_absent_from_real_train': ex['absent_real']},
            'runtime_seconds': round(time.time() - t0, 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('cv', 'ext', 'dev'), required=True)
    ap.add_argument('--m-weights', type=float, nargs='+'); ap.add_argument('--cv-report', type=Path)
    ap.add_argument('--real', type=Path, required=True); ap.add_argument('--syn', type=Path, required=True)
    ap.add_argument('--receipt', type=Path); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=20); ap.add_argument('--max-per-class', type=int)
    a = ap.parse_args()
    global M_EXT, EXT_CONFIGS
    if a.m_weights:
        M_EXT = tuple(a.m_weights); EXT_CONFIGS = [('R', 0.)] + [('M', w) for w in M_EXT]
    rep = run(a)
    if a.mode == 'dev':
        a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')
        print(json.dumps({'chosen': rep['frozen']['chosen'], 'G4': rep['G4_pass'],
                          'slices': {k: {arm: {m: v[m] for m in ('rows', 'covered', 'coverage', 'precision', 'precision_wilson_lower95', 'U')}
                                         for arm, v in s.items()} for k, s in rep['slices'].items()}}))
        return
    if a.receipt:
        rep['receipt_class_weights_note'] = 'receipt class_weights are ~1.0 (fit to blended prior); real-mix balancing computed here from real train counts'
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    if rep['status'] != 'scored':
        print(json.dumps(rep)); return
    if a.mode == 'ext':
        print('arm cov prec wilsonL U weights')
        for k, v in rep['arms'].items():
            print(k, v['coverage'], v['precision'], v['precision_wilson_lower95'], v['U'], [c.get('weight') for c in v['chosen_per_outer_fold']])
        print('G3', rep['g3'], rep['config_count'], rep['runtime_seconds'])
        return
    print(f"{'arm':3} {'cov':>6} {'prec':>6} {'wilsonL':>7} {'U':>5}  chosen")
    for k, v in rep['arms'].items():
        print(f"{k:3} {v['coverage']:6.4f} {v['precision']:6.4f} {v['precision_wilson_lower95']:7.4f} {v['U']:5d}  "
              f"{[c.get('weight') for c in v['chosen_per_outer_fold']]}")
    print('G3', rep['g3'], 'M-O', rep['M_minus_O_coverage'], 'configs', rep['config_count'], 'sec', rep['runtime_seconds'])


if __name__ == '__main__':
    main()
