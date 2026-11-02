"""Steps 7-8: M0 / M1 / M2 / M2-L on public ledgers and household dev (plan D8, D9, section 5 rows 4-9).

Usage:  python evaluate.py priors     # PM fits (M0, M1) and out-of-fold priors -> private cache
        python evaluate.py eval       # HGB stage 2, thresholds, scoring, bootstrap -> private json + public md
Models
  M0   v6 'PM' (household train + synthetic tiers), tunable confidence: household lookup = 1.0, gated synthetic lookup = .998, else LR max prob.
  M1   M0 refit with A-train as (a) extra weighted LR rows (one per mk2/category, weight A_WEIGHT) and (b) an A lookup tier (.999, single-category mk2 keys).
  M2   HGB over [M1 prior block, ledger features] trained on v7 synthetic (stride-sampled), A-train 15% payee-grouped sample (out-of-fold M1 priors,
       5 folds by payee group) and household train (out-of-fold priors by merchant fold, weight HH_WEIGHT).
  M2-L the same without ledger features (prior + sign/amount_log/roundness/account type).
Thresholds: coverage at target precision .95 (Other predictions count as abstention). Public sets use thresholds fixed on A-dev; household dev uses
thresholds from merchant-fold refits on household train (M2: 5 refits reusing fold_of(mk2, 5, 'outer')). Dev/test labels never fit anything.
Privacy: household rows are read for fitting (train) and one scoring pass (dev); stdout and outputs carry counts and metrics only.
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for sub in ('v7', 'v6', 'v5'):
    sys.path.insert(0, str(ROOT / 'experiments' / sub))
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np  # noqa: E402

import gen  # noqa: E402
import pools  # noqa: E402
import realfull_cat2 as c2  # noqa: E402
import stage2 as s2  # noqa: E402
import train_v6 as t6  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402

PUB = Path('F:/projects/finance-models-data/v7/public_ledgers')
CACHE = s2.PRIV / 'public-ledgers-cache'
K, CI, CATS, FOLDS = s2.K, s2.CI, s2.CATS, s2.FOLDS
A_WEIGHT, HH_WEIGHT, SYN_P = 1.0, 5.0, .04
TARGET = .95
OBS_SPLITS = {'dev': 'A_dev', 'test': 'A_test', 'test_dc': 'DC'}
CONF = dict(look=1.0, alook=.999, syn=.998)


# ---------------------------------------------------------------- data
def load_public() -> dict:
    cols = defaultdict(list)
    feat_chunks, buf = [], []
    for pr, pf in zip(sorted((PUB / 'rows').glob('*.jsonl')), sorted((PUB / 'ledger_features').glob('*.jsonl'))):
        with pr.open(encoding='utf-8') as fr, pf.open(encoding='utf-8') as ff:
            for a, b in zip(fr, ff):
                r = json.loads(a)
                for k in ('row_id', 'ledger_id', 'source', 'split', 'raw_description', 'mk2', 'payee_group', 'guide_mappable', 'seen', 'm2_prior_sample'):
                    cols[k].append(r[k])
                cols['cat'].append(CI[r['category']] if r['category'] else -1)
                buf.append(json.loads(b))
                if len(buf) >= 50000:
                    feat_chunks.append(s2.feat_matrix(buf)); buf = []
    if buf:
        feat_chunks.append(s2.feat_matrix(buf))
    out = {k: np.array(v) for k, v in cols.items()}
    out['feat'] = np.vstack(feat_chunks)
    led = {}
    for line in (PUB / 'ledgers.jsonl').open(encoding='utf-8'):
        l = json.loads(line)
        pm = l['rows'] / 12
        led[l['ledger_id']] = '<100' if pm < 100 else '100-1k' if pm <= 1000 else '>1k'
    out['bucket'] = np.array([led[x] for x in out['ledger_id']])
    return out


def a_fold(pg: str) -> int:
    return c2.fold_of(pg, FOLDS, 'v7-public-m1')


def a_tier(P: dict, excl: int | None):
    """Unique (mk2, category) LR rows and the single-category lookup from A-train rows outside payee fold `excl`."""
    idx = np.where((P['source'] == 'A') & (P['split'] == 'train') & (P['cat'] >= 0))[0]
    first, hist = {}, defaultdict(set)
    for i in idx:
        if excl is not None and a_fold(P['payee_group'][i]) == excl:
            continue
        mk, c = P['mk2'][i], CATS[P['cat'][i]]
        hist[mk].add(c)
        first.setdefault((mk, c), P['raw_description'][i])
    extra = [(d, c, A_WEIGHT) for (mk, c), d in first.items()]
    look = {mk: next(iter(v)) for mk, v in hist.items() if mk and len(v) == 1}
    return extra, look


def fit_m(train: list, syn: list, P: dict | None, excl: int | None = None):
    ex = t6.build_extras(syn, train)
    extra = [(t, c, s2.PM_WEIGHT * cw) for t, c, cw in ex['m']]
    alook = {}
    if P is not None:
        e2, alook = a_tier(P, excl)
        extra += e2
    return t6.ModelX(train, 'aG', extra), ex['lookup'], alook


def score1(model, lookup, alook, descs, mk2s) -> dict:
    s = s2.score_pm(model, lookup, descs, mk2s)
    s['alook'] = np.array([CI[alook[m]] if m in alook else -1 for m in mk2s])
    return s


def pm_pred_conf(s: dict, allow: set, use_a: bool):
    top, conf = s['P'].argmax(1), s['P'].max(1).astype(float)
    pred = top.copy()
    allow_idx = np.array([CI[c] for c in allow], dtype=int)
    m = (s['syn'] >= 0) & np.isin(s['syn'], allow_idx)
    pred = np.where(m, s['syn'], pred); conf = np.where(m, CONF['syn'], conf)
    if use_a and 'alook' in s:
        m = s['alook'] >= 0
        pred = np.where(m, s['alook'], pred); conf = np.where(m, CONF['alook'], conf)
    m = s['look'] >= 0
    pred = np.where(m, s['look'], pred); conf = np.where(m, CONF['look'], conf)
    conf = np.where(s['abstain'], 0., conf)
    return pred, conf


def prior_matrix1(s: dict) -> np.ndarray:
    al = np.zeros((len(s['P']), K), np.float32)
    m = s['alook'] >= 0
    al[np.where(m)[0], s['alook'][m]] = 1
    return np.hstack([s2.prior_matrix(s), al])


def sub(s: dict, idx) -> dict:
    return {k: v[idx] for k, v in s.items()}


def stack(parts: list[dict]) -> dict:
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


# ---------------------------------------------------------------- stage 1: priors
def variant_text(raw: str, cat: str, rid: str) -> str:
    t = gen.merge(gen.defaults(), {'tail': {'template_ref_share': 0, 'fx_tail_share': 0}})
    rng = random.Random(f'public-variant|{rid}')
    prof = 'cardA' if rng.random() < .5 else 'cardB'
    p = dict(name=raw, aliases=[], city='WASHINGTON', province='DC', source='lexicon', category=cat, website=None)
    return gen.render(p, 'credit_card', prof, t, rng)[0]


def priors() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    log = lambda *a: print(*a, round(time.time() - t0), 's', flush=True)  # noqa: E731
    P = load_public()
    log('public rows', len(P['row_id']))
    train, dev = s2.load_real()
    work = train + dev
    feat_real = s2.feat_matrix(s2.real_features(work))
    frozen = json.loads(s2.DEV_M2.read_text(encoding='utf-8'))['frozen']['PM']
    allow = sorted(frozen['syn_lookup_allow'])
    syn_all = s2.syn_rows(None)
    out: dict[str, np.ndarray] = {}
    mapp = P['cat'] >= 0
    ev = np.where(np.isin(P['split'], list(OBS_SPLITS)) & mapp)[0]
    out['ev_idx'] = ev
    dc = np.where((P['split'] == 'test_dc') & mapp)[0]
    descs = [P['raw_description'][i] for i in ev]
    mk = [P['mk2'][i] for i in ev]
    vdesc = [variant_text(P['raw_description'][i], CATS[P['cat'][i]], P['row_id'][i]) for i in dc]
    vmk = [merchant_key_v2(d[:50]) for d in vdesc]
    out['dc_idx'] = dc
    log('variants rendered', len(vdesc))

    def put(prefix, s):
        for k, v in s.items():
            out[f'{prefix}_{k}'] = v

    # M0 full
    m0, lk0, _ = fit_m(train, syn_all, None)
    put('m0_ev', score1(m0, lk0, {}, descs, mk))
    put('m0_dev', score1(m0, lk0, {}, [r['raw_description'] for r in dev], [r['mk2'] for r in dev]))
    put('m0_var', score1(m0, lk0, {}, vdesc, vmk))
    log('M0 full')
    # M1 full
    m1, lk1, al1 = fit_m(train, syn_all, P, None)
    put('m1_ev', score1(m1, lk1, al1, descs, mk))
    put('m1_dev', score1(m1, lk1, al1, [r['raw_description'] for r in dev], [r['mk2'] for r in dev]))
    put('m1_var', score1(m1, lk1, al1, vdesc, vmk))
    log('M1 full')
    # household out-of-fold priors (M1), merchant folds as stage2
    parts, order = [], []
    for f in range(FOLDS):
        tr = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        held = [i for i, r in enumerate(train) if c2.fold_of(r['mk2'], 5, 'outer') == f]
        m, lk, al = fit_m(tr, syn_all, P, None)
        parts.append(score1(m, lk, al, [train[i]['raw_description'] for i in held], [train[i]['mk2'] for i in held]))
        order += held
        log('hh OOF M1 fold', f)
    inv = np.argsort(order)
    st = stack(parts)
    put('m1_hhtr', {k: v[inv] for k, v in st.items()})
    # M0 household OOF from the stage-2 cache (same construction)
    z = np.load(s2.CACHE / 'priors.npz', allow_pickle=True)
    for k in ('P', 'look', 'abstain', 'syn', 'seen'):
        out[f'm0_hhtr_{k}'] = z[f'real_train_{k}']
    out['m0_hhtr_alook'] = -np.ones(len(train), dtype=int)
    out['hh_tr_gold'] = np.array([CI[r['gold']] for r in train])
    out['hh_dev_gold'] = np.array([CI[r['gold']] for r in dev])
    out['hh_tr_mk2'] = np.array([r['mk2'] for r in train])
    out['hh_dev_mk2'] = np.array([r['mk2'] for r in dev])
    out['hh_tr_feat'] = feat_real[:len(train)]
    out['hh_dev_feat'] = feat_real[len(train):]
    # A-train sample out-of-fold priors (payee folds)
    samp = np.where((P['source'] == 'A') & (P['split'] == 'train') & P['m2_prior_sample'].astype(bool) & mapp)[0]
    sf = np.array([a_fold(P['payee_group'][i]) for i in samp])
    parts = []
    for f in range(FOLDS):
        ix = samp[sf == f]
        m, lk, al = fit_m(train, syn_all, P, f)
        parts.append(score1(m, lk, al, [P['raw_description'][i] for i in ix], [P['mk2'][i] for i in ix]))
        log('A sample OOF fold', f, len(ix))
    put('m1_asamp', stack(parts))
    out['asamp_idx'] = np.concatenate([samp[sf == f] for f in range(FOLDS)])
    # synthetic sample out-of-fold priors
    rng = random.Random(s2.SEED + 7)
    rows, feats = [], []
    shards_r = sorted((s2.FULL / 'rows').glob('*.jsonl'))
    shards_f = sorted((s2.FULL / 'ledger_features').glob('*.jsonl'))
    for fr, ff in zip(shards_r, shards_f):
        with fr.open(encoding='utf-8') as rf, ff.open(encoding='utf-8') as fh:
            for rl, fl in zip(rf, fh):
                if '"split":"train"' in rl and rng.random() < SYN_P:
                    r = json.loads(rl)
                    if not r['guide_mappable']:
                        continue
                    rows.append({k: r[k] for k in ('row_id', 'category', 'payee_id', 'raw_description')})
                    feats.append(json.loads(fl))
    log('synthetic sample', len(rows))
    fold = np.array([c2.fold_of(r['payee_id'], FOLDS, 'v7-stage2') if not r['payee_id'].startswith(('TPL:', 'PERSON:', 'CORP:'))
                     else c2.fold_of(r['row_id'], FOLDS, 'v7-stage2-tpl') for r in rows])
    smk = [merchant_key_v2(r['raw_description']) for r in rows]
    parts, order = [], []
    for f in range(FOLDS):
        ix = np.where(fold == f)[0]
        m, lk, al = fit_m(train, s2.syn_rows(f), P, None)
        parts.append(score1(m, lk, al, [rows[i]['raw_description'] for i in ix], [smk[i] for i in ix]))
        order += list(ix)
        log('syn OOF fold', f, len(ix))
    inv = np.argsort(order)
    st = stack(parts)
    put('m1_syn', {k: v[inv] for k, v in st.items()})
    out['syn_feat'] = s2.feat_matrix(feats)
    out['syn_cat'] = np.array([CI[r['category']] for r in rows])
    out['hh_keys'] = np.array(sorted({r['mk2'] for r in train}))
    out['allow'] = np.array(allow)
    np.savez_compressed(CACHE / 'priors1.npz', **out)
    log('priors done')


# ---------------------------------------------------------------- stage 2
def state(z, prefix: str) -> dict:
    return {k: z[f'{prefix}_{k}'] for k in ('P', 'look', 'abstain', 'syn', 'seen', 'alook')}


def thresholds_grid():
    return [round(x, 3) for x in np.arange(.30, .9951, .005)]


def pick_t(pred: np.ndarray, conf: np.ndarray, gold: np.ndarray) -> dict:
    best, rows = None, []
    for t in thresholds_grid():
        p = np.where(conf >= t, pred, -1)
        s = s2.stats(gold, p, True)
        rows.append((t, s))
        if s['precision'] is not None and s['precision'] >= TARGET and (best is None or s['covered'] > best[1]['covered']):
            best = (t, s)
    feasible = best is not None
    if best is None:
        cand = [(t, s) for t, s in rows if s['coverage'] and s['coverage'] >= .02]
        best = max(cand, key=lambda x: (x[1]['precision'] or 0, x[1]['coverage'])) if cand else rows[-1]
    return dict(t=best[0], tune=best[1], feasible=feasible)


def apply_t(pred, conf, t):
    p = np.where(conf >= t, pred, -1)
    p[p == CI['Other']] = -1
    return p


def evaluate() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import log_loss
    t0 = time.time()
    log = lambda *a: print(*a, round(time.time() - t0), 's', flush=True)  # noqa: E731
    z = np.load(CACHE / 'priors1.npz', allow_pickle=True)
    P = load_public()
    allow = set(z['allow'].tolist())
    hh_keys = set(z['hh_keys'].tolist())
    ev = z['ev_idx']
    # --- row-level arrays for scored public rows
    cat, split, mk2s, grp, bucket = P['cat'][ev], P['split'][ev], P['mk2'][ev], P['payee_group'][ev], P['bucket'][ev]
    seen = P['seen'][ev].astype(bool) | np.array([m in hh_keys for m in mk2s])
    sets = {}
    for nm, sp in (('A_dev', 'dev'), ('A_test', 'test'), ('DC', 'test_dc')):
        base = split == sp
        sets[nm] = np.where(base)[0]
        sets[nm + '_unseen'] = np.where(base & ~seen)[0]
    # unmappable-row counts for coverage over all rows
    allrows = {}
    full_split, full_seen = P['split'], P['seen'].astype(bool) | np.array([m in hh_keys for m in P['mk2']])
    for nm, sp in (('A_dev', 'dev'), ('A_test', 'test'), ('DC', 'test_dc')):
        allrows[nm] = int((full_split == sp).sum())
        allrows[nm + '_unseen'] = int(((full_split == sp) & ~full_seen).sum())
    S0, S1 = state(z, 'm0_ev'), state(z, 'm1_ev')
    pr0, cf0 = pm_pred_conf(S0, allow, False)
    pr1, cf1 = pm_pred_conf(S1, allow, True)
    Xev1 = prior_matrix1(S1)
    # --- training mix
    Xsyn = np.hstack([prior_matrix1(state(z, 'm1_syn')), z['syn_feat']])
    ysyn = z['syn_cat']
    ai = z['asamp_idx']
    Xa = np.hstack([prior_matrix1(state(z, 'm1_asamp')), P['feat'][ai]])
    ya = P['cat'][ai]
    hh_tr = state(z, 'm1_hhtr')
    Xh = np.hstack([prior_matrix1(hh_tr), z['hh_tr_feat']])
    yh = z['hh_tr_gold']
    mkh = z['hh_tr_mk2']
    hfold = np.array([c2.fold_of(m, 5, 'outer') for m in mkh])
    n_prior = prior_matrix1({k: v[:2] for k, v in hh_tr.items()}).shape[1]
    row_cols = list(range(n_prior)) + [n_prior + i for i in s2.ROW_IDX]
    Xall = np.vstack([Xsyn, Xa, Xh])
    yall = np.concatenate([ysyn, ya, yh])
    wall = np.concatenate([np.ones(len(ysyn)), np.ones(len(ya)), np.full(len(yh), HH_WEIGHT)])
    is_h = np.concatenate([np.zeros(len(ysyn) + len(ya), bool), np.ones(len(yh), bool)])
    log('mix', len(ysyn), len(ya), len(yh))
    Xhdev = np.hstack([prior_matrix1(state(z, 'm1_dev')), z['hh_dev_feat']])
    grid = [(.1, 31), (.1, 63), (.05, 31), (.05, 63)]

    def fit(cols, cfg, mask=None):
        m = np.ones(len(yall), bool) if mask is None else mask
        return HistGradientBoostingClassifier(learning_rate=cfg[0], max_leaf_nodes=cfg[1], max_iter=150, early_stopping=False, random_state=0).fit(
            Xall[m][:, cols], yall[m], sample_weight=wall[m])

    full_cols = list(range(Xall.shape[1]))
    models, info = {}, {}
    ad = sets['A_dev']
    for name, cols in (('M2', full_cols), ('M2L', row_cols)):
        res = []
        for cfg in grid:
            m = fit(cols, cfg)
            Pdev = s2.stage2_proba(m, np.hstack([Xev1[:, :n_prior], P['feat'][ev]])[ad][:, cols])
            ll = float(log_loss(cat[ad], np.clip(Pdev, 1e-7, 1), labels=list(range(K))))
            res.append(dict(lr=cfg[0], leaves=cfg[1], A_dev_logloss=round(ll, 4)))
            log(name, 'grid', res[-1])
            if not models.get(name) or ll < models[name][1]:
                models[name] = (m, ll, cfg)
        info[name] = dict(grid=res, chosen=dict(zip(('lr', 'leaves'), models[name][2])))
        # merchant-fold refits on household train for thresholds
        Poof = np.zeros((len(yh), K), np.float32)
        for f in range(5):
            mask = np.ones(len(yall), bool)
            mask[len(ysyn) + len(ya):] = hfold != f
            mf = fit(cols, models[name][2], mask)
            ix = np.where(hfold == f)[0]
            Poof[ix] = s2.stage2_proba(mf, Xh[ix][:, cols])
            log(name, 'household fold', f)
        models[name] = models[name] + (Poof, cols)
    # --- predictions per model on public eval rows
    Xev_full = np.hstack([Xev1, P['feat'][ev]])
    preds = {'M0': (pr0, cf0), 'M1': (pr1, cf1)}
    hh = {}
    for name in ('M2', 'M2L'):
        m, _, cfg, Poof, cols = models[name]
        Pm = s2.stage2_proba(m, Xev_full[:, cols])
        preds[name] = (Pm.argmax(1), Pm.max(1))
        hh[name] = dict(Poof=Poof, Pdev=s2.stage2_proba(m, Xhdev[:, cols]))
    gold = cat
    thr, pub_pred = {}, {}
    for name, (pd, cf) in preds.items():
        thr[name] = pick_t(pd[ad], cf[ad], gold[ad])
        pub_pred[name] = apply_t(pd, cf, thr[name]['t'])
    res = dict(version='public-ledgers-eval-1', target_precision=TARGET, hgb=info, a_dev_thresholds={k: dict(t=v['t'], feasible=v['feasible'], tune=v['tune']) for k, v in thr.items()},
               weights=dict(A_WEIGHT=A_WEIGHT, HH_WEIGHT=HH_WEIGHT, syn_sample=len(ysyn), a_sample=len(ya), household_train=len(yh)))
    # --- public sets
    pub = {}
    for sname, ix in sets.items():
        d = {}
        for name in preds:
            st = s2.stats(gold[ix], pub_pred[name][ix], True)
            st['coverage_all_rows'] = round(st['covered'] / allrows[sname], 4) if allrows[sname] else None
            d[name] = st
        pub[sname] = d
    res['public'] = pub

    def diff(a, b, sname, seed):
        ix = sets[sname]
        return s2.boot_diff(gold[ix], pub_pred[a][ix], pub_pred[b][ix], grp[ix], draws=1000, seed=seed)
    cmp_pairs = [('M0', 'M1'), ('M0', 'M2'), ('M2L', 'M2'), ('M1', 'M2')]
    res['public_diffs'] = {sname: {f'{b}_minus_{a}': dict(point_cov_gain=round(pub[sname][b]['coverage'] - pub[sname][a]['coverage'], 4),
                                                       boot=diff(a, b, sname, 11)) for a, b in cmp_pairs}
                           for sname in ('DC', 'DC_unseen', 'A_test', 'A_test_unseen')}
    log('public diffs done')
    # --- post-hoc supplement (not pre-registered): thresholds tuned on A-dev UNSEEN rows only (still the tuning set, never test)
    adu = sets['A_dev_unseen']
    thr_u = {n: pick_t(preds[n][0][adu], preds[n][1][adu], gold[adu]) for n in preds}
    pred_u = {n: apply_t(preds[n][0], preds[n][1], thr_u[n]['t']) for n in preds}
    sup = dict(thresholds={n: dict(t=v['t'], feasible=v['feasible'], tune=v['tune']) for n, v in thr_u.items()}, sets={}, diffs={})
    for sname in ('DC_unseen', 'A_test_unseen'):
        ix = sets[sname]
        sup['sets'][sname] = {n: s2.stats(gold[ix], pred_u[n][ix], True) for n in preds}
        sup['diffs'][sname] = {f'{b}_minus_{a}': dict(point_cov_gain=round(sup['sets'][sname][b]['coverage'] - sup['sets'][sname][a]['coverage'], 4),
                                                   boot=s2.boot_diff(gold[ix], pred_u[a][ix], pred_u[b][ix], grp[ix], draws=1000, seed=31))
                               for a, b in cmp_pairs}
    res['posthoc_unseen_tuned'] = sup

    # --- per-category precision / recall, M2 on DC (all)
    ix = sets['DC']
    pc = {}
    for c in sorted(set(gold[ix])):
        g = gold[ix] == c
        pr = pub_pred['M2'][ix] == c
        pc[CATS[c]] = dict(rows=int(g.sum()), recall=round(float((pr & g).sum() / max(1, g.sum())), 4),
                           precision=round(float((pr & g).sum() / pr.sum()), 4) if pr.sum() else None)
    res['M2_DC_per_category'] = pc
    # --- size buckets (DC, M2 vs M0), all and unseen
    bk = {}
    for b in ('<100', '100-1k', '>1k'):
        for sname in ('DC', 'DC_unseen', 'A_test_unseen'):
            ix = sets[sname]
            ix = ix[bucket[ix] == b]
            if len(ix) == 0:
                continue
            row = {n: s2.stats(gold[ix], pub_pred[n][ix], True) for n in ('M0', 'M1', 'M2', 'M2L')}
            bk[f'{sname}:{b}'] = dict(rows=int(len(ix)), M0_cov=row['M0']['coverage'], M2_cov=row['M2']['coverage'], M2L_cov=row['M2L']['coverage'],
                                       M2_minus_M0=round(row['M2']['coverage'] - row['M0']['coverage'], 4),
                                       M2_minus_M2L=round(row['M2']['coverage'] - row['M2L']['coverage'], 4),
                                       M0_prec=row['M0']['precision'], M2_prec=row['M2']['precision'])
    res['size_buckets'] = bk
    # --- bank-style variant (DC, M0/M1 re-scored; M2 recomputed on variant priors with original ledger features)
    dcix = z['dc_idx']
    Sv0, Sv1 = state(z, 'm0_var'), state(z, 'm1_var')
    Xv = np.hstack([prior_matrix1(Sv1), P['feat'][dcix]])
    prv0, cfv0 = pm_pred_conf(Sv0, allow, False)
    prv1, cfv1 = pm_pred_conf(Sv1, allow, True)
    m2 = models['M2']
    Pv = s2.stage2_proba(m2[0], Xv)
    vpred = {'M0': apply_t(prv0, cfv0, thr['M0']['t']), 'M1': apply_t(prv1, cfv1, thr['M1']['t']), 'M2': apply_t(Pv.argmax(1), Pv.max(1), thr['M2']['t'])}
    pos = {int(i): k for k, i in enumerate(dcix)}
    evpos = {int(i): k for k, i in enumerate(ev)}
    sel_all = np.array([pos[int(ev[i])] for i in sets['DC']])
    sel_un = np.array([pos[int(ev[i])] for i in sets['DC_unseen']])
    res['variant_bank_style'] = {sn: {n: s2.stats(P['cat'][dcix][sel], vpred[n][sel], True) for n in vpred} for sn, sel in (('DC', sel_all), ('DC_unseen', sel_un))}
    res['variant_note'] = 'DC test rows rendered through gen.render (cardA/cardB profiles, 25-char seller, store numbers, city tail WASHINGTON DC); thresholds unchanged; ledger features reused from the raw rows'
    # --- household dev (private)
    gtr, gdv = z['hh_tr_gold'], z['hh_dev_gold']
    hk, dk = z['hh_tr_mk2'], z['hh_dev_mk2']
    hk_set = set(hk.tolist())
    seen_dev = np.array([m in hk_set for m in dk])
    H = {}
    ST = {'M0': (state(z, 'm0_hhtr'), state(z, 'm0_dev'), False), 'M1': (state(z, 'm1_hhtr'), state(z, 'm1_dev'), True)}
    hthr, hpred = {}, {}
    for name, (str_, sdev, ua) in ST.items():
        pt, ct = pm_pred_conf(str_, allow, ua)
        hthr[name] = pick_t(pt, ct, gtr)
        pdv, cdv = pm_pred_conf(sdev, allow, ua)
        hpred[name] = apply_t(pdv, cdv, hthr[name]['t'])
    for name in ('M2', 'M2L'):
        Poof, Pdev = hh[name]['Poof'], hh[name]['Pdev']
        hthr[name] = pick_t(Poof.argmax(1), Poof.max(1), gtr)
        hpred[name] = apply_t(Pdev.argmax(1), Pdev.max(1), hthr[name]['t'])
    hres = dict(thresholds={k: dict(t=v['t'], feasible=v['feasible'], train_cv=v['tune']) for k, v in hthr.items()})
    for sname, mask in (('unseen', ~seen_dev), ('all', np.ones(len(gdv), bool))):
        hres[sname] = {n: s2.stats(gdv[mask], hpred[n][mask], True) for n in hpred}
        hres[sname]['bootstrap_M2_minus_M0'] = s2.boot_diff(gdv[mask], hpred['M0'][mask], hpred['M2'][mask], dk[mask], draws=1000, seed=21)
        hres[sname]['bootstrap_M1_minus_M0'] = s2.boot_diff(gdv[mask], hpred['M0'][mask], hpred['M1'][mask], dk[mask], draws=1000, seed=22)
    hres['dev_rows'] = int(len(gdv))
    res['runtime_seconds'] = round(time.time() - t0)
    (s2.PRIV).mkdir(parents=True, exist_ok=True)
    (s2.PRIV / 'public-ledgers-eval.json').write_text(json.dumps(dict(public=res, household=hres), indent=1), encoding='utf-8')
    (PUB / 'eval-public.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    log('eval done')


if __name__ == '__main__':
    {'priors': priors, 'eval': evaluate}[sys.argv[1]]()
