"""v7 step 7: usefulness evaluation (plan D14, D15, section 5 rows 5-8). Variant S: stage-2 HGB over [PM prior + ledger features].

Usage:  python experiments/v7/stage2.py priors     # expensive: PM out-of-fold priors + features -> private cache
        python experiments/v7/stage2.py evaluate   # stage-2 fit, matched precision, bootstraps, indep set, biz_class F1
Privacy: reads real TRAIN rows for fitting and real DEV rows for scoring only (dev labels never used for fit, tuning or
thresholds; the dev rows contribute descriptors/amounts/dates as ledger context only). No holdout. Outputs counts and
metrics; no descriptions or amounts. Private results -> private/lab/v7/usefulness.json (public summary: usefulness-public.json).

PM = the v6 frozen 'PM' arm (dev-m2.json frozen: M weight 3.0, t=0.9, 6-category synthetic-lookup gate) over the v6
pilot50k-m2 synthetic rows. Synthetic tiers always exclude v7 test-side payee groups; for v7 synthetic rows they also
exclude the row's own payee-group fold (5 folds), and real-train priors are out-of-fold by merchant (mk2) folds.
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'experiments' / 'v6'))
sys.path.insert(0, str(ROOT / 'experiments' / 'v5'))

import numpy as np  # noqa: E402

import pools  # noqa: E402
import realfull_cat2 as c2  # noqa: E402
import train_v6 as t6  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402
from ledger_features import features  # noqa: E402

DATA = Path('F:/projects/finance-models-data')
REAL = DATA / 'private/lab/v5/realfull'
V6 = DATA / 'v6/pilot50k-m2/rows.jsonl'
DEV_M2 = DATA / 'private/lab/v6/dev-m2.json'
FULL = DATA / 'v7/full'
INDEP = DATA / 'v7/indep_biz/ledgers.jsonl'
PRIV = DATA / 'private/lab/v7'
CACHE = PRIV / 'stage2-cache'
CATS = ['Cash & ATM', 'Credit card payment', 'Dining & coffee', 'Education', 'Entertainment', 'Fees & interest', 'Fuel', 'Gifts & donations',
        'Government & taxes', 'Groceries', 'Health & pharmacy', 'Housing', 'Income', 'Insurance', 'Internal transfer', 'Other', 'Personal care',
        'Professional services', 'Shopping & retail', 'Subscriptions & software', 'Transportation', 'Travel', 'Utilities & telecom']
CI = {c: i for i, c in enumerate(CATS)}
K = len(CATS)
FOLDS = 5
PM_WEIGHT = 3.0
SAMPLE = {'train': .10, 'val': .07, 'test_archetype': .09}
SEED = 20261102
ATYPES = ['chequing', 'credit_card', 'savings', 'loc']
CAD = ['count', 'months_present', 'gap_median', 'gap_cv', 'day_of_month_circular_spread', 'amount_cv', 'amount_fixedness',
       'amount_roundness', 'amount_log', 'amount_relative_size', 'sign']
CTX = ['counterpart_count', 'counterpart_min_lag', 'profile_processor', 'profile_government', 'profile_payroll_provider',
       'profile_etransfer', 'profile_cheque']
ROW_ONLY = ['sign', 'amount_log', 'amount_roundness']
ADS = re.compile(r'\b(FACEBK|FACEBOOK|META|GOOGLE|BING|TIKTOK|INSTAGRAM|LINKEDIN|YELP)\b.{0,6}\bADS?\b')


# ------------------------------------------------------------------ PM
def vkey(name: str) -> str:
    return pools.canon_key(name)


def syn_rows(exclude_fold: int | None) -> list[dict]:
    """v6 synthetic train rows minus v7 test-side groups (and, for synthetic scoring, one payee-group fold)."""
    rows = t6.load_syn(V6, None)
    out = []
    for r in rows:
        if r['source'] != 'template':
            k = vkey(r['name_truth'])
            if pools.side_of(k) == 'test':
                continue
            if exclude_fold is not None and c2.fold_of(k, FOLDS, 'v7-stage2') == exclude_fold:
                continue
        out.append(r)
    return out


def fit_pm(train: list[dict], syn: list[dict], class_ref: list[dict]):
    ex = t6.build_extras(syn, class_ref)
    extra = [(t, c, PM_WEIGHT * cw) for t, c, cw in ex['m']]
    return t6.ModelX(train, 'aG', extra), ex['lookup']


def score_pm(model, lookup: dict, descs: list[str], mk2s: list[str]) -> dict:
    p = model.lr.predict_proba(model.tf.transform([d.lower() for d in descs]))
    P = np.zeros((len(descs), K), dtype=np.float32)
    for j, c in enumerate(model.lr.classes_):
        P[:, CI[c]] = p[:, j]
    return dict(P=P, look=np.array([CI.get(model.lookup.get(m), -1) if model.lookup.get(m) else -1 for m in mk2s]),
                abstain=np.array([m in model.conflict for m in mk2s]), syn=np.array([CI[lookup[m]] if m in lookup else -1 for m in mk2s]),
                seen=np.array([m in model.lookup or m in model.conflict for m in mk2s]))


def pm_predict(s: dict, t: float, allow: set) -> np.ndarray:
    """Per-row predicted class index or -1 (abstain), mirroring train_v6.predict."""
    top, conf = s['P'].argmax(1), s['P'].max(1)
    allow_idx = np.array([CI[c] for c in allow], dtype=int)
    pred = np.where(conf >= t, top, -1)
    use_syn = (s['syn'] >= 0) & np.isin(s['syn'], allow_idx)
    pred = np.where(use_syn, s['syn'], pred)
    pred = np.where(s['look'] >= 0, s['look'], pred)
    return np.where(s['abstain'], -1, pred)


def prior_matrix(s: dict) -> np.ndarray:
    P = s['P']
    srt = np.sort(P, 1)
    ent = -(P * np.log(P + 1e-9)).sum(1, keepdims=True)
    look = np.zeros((len(P), K), np.float32)
    syn = np.zeros((len(P), K), np.float32)
    rows = np.arange(len(P))
    m = s['look'] >= 0
    look[rows[m], s['look'][m]] = 1
    m = s['syn'] >= 0
    syn[rows[m], s['syn'][m]] = 1
    return np.hstack([P, look, syn, srt[:, -1:], srt[:, -1:] - srt[:, -2:-1], ent, s['abstain'][:, None], s['seen'][:, None]]).astype(np.float32)


def feat_matrix(feats: list[dict]) -> np.ndarray:
    out = []
    for f in feats:
        v = [float(f[c] or 0) for c in CAD] + [float(f[c]) if f[c] is not None else -1.0 for c in CTX]
        v += [float(f['account_type'] == a) for a in ATYPES]
        out.append(v)
    return np.array(out, dtype=np.float32)


FEAT_NAMES = CAD + CTX + ATYPES
ROW_IDX = [FEAT_NAMES.index(c) for c in ROW_ONLY] + [FEAT_NAMES.index(a) for a in ATYPES]


# ------------------------------------------------------------------ real rows
def load_real() -> tuple[list[dict], list[dict]]:
    lab = {}
    for line in (REAL / 'labelled-v2.jsonl').open(encoding='utf-8'):
        r = json.loads(line)
        lab[r['id']] = r
    rows = []
    for line in (REAL / 'pair-rows.jsonl').open(encoding='utf-8'):
        r = json.loads(line)
        if r['id'] in lab:
            rows.append({**lab[r['id']], 'amount': r['amount'], 'posted_date': r['date']})
    train = [r for r in rows if r['split'] == 'train']
    dev = [r for r in rows if r['split'] == 'dev']
    assert len(train) == 1294 and len(dev) == 476
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}
    return train, dev


def real_features(rows: list[dict]) -> list[dict]:
    """One ledger over all work rows (train + dev descriptors/amounts/dates; labels unused)."""
    obs = [dict(ledger_id='REAL', account_id=r['account'], account_type=r['account_type'].replace('-', '_'), currency='CAD',
                posted_date=r['posted_date'], amount=r['amount'], raw_description=r['raw_description']) for r in rows]
    return features(obs)


# ------------------------------------------------------------------ priors
def build_priors() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    frozen = json.loads(DEV_M2.read_text(encoding='utf-8'))['frozen']['PM']
    allow = set(frozen['syn_lookup_allow'])
    assert frozen['weight'] == PM_WEIGHT and frozen['t'] == .9
    train, dev = load_real()
    work = train + dev
    wf = real_features(work)
    feat_real = feat_matrix(wf)
    tr_idx = np.arange(len(train))
    dv_idx = np.arange(len(train), len(work))
    out: dict[str, np.ndarray] = {}

    # (a) real-train OOF priors (merchant folds) and (b) dev priors, synthetic tiers = v6 minus v7 test groups
    syn_all = syn_rows(None)
    parts = defaultdict(list)
    oof = {k: None for k in ('P', 'look', 'abstain', 'syn', 'seen')}
    order = []
    for f in range(FOLDS):
        tr = [r for r in train if c2.fold_of(r['mk2'], 5, 'outer') != f]
        held = [i for i, r in enumerate(train) if c2.fold_of(r['mk2'], 5, 'outer') == f]
        m, lk = fit_pm(tr, syn_all, train)
        s = score_pm(m, lk, [train[i]['raw_description'] for i in held], [train[i]['mk2'] for i in held])
        for k, v in s.items():
            parts[k].append(v)
        order += held
        print('real OOF fold', f, round(time.time() - t0), 's', flush=True)
    inv = np.argsort(order)
    for k, v in parts.items():
        out[f'real_train_{k}'] = np.concatenate(v)[inv]
    m_dev, lk_dev = fit_pm(train, syn_all, train)
    s = score_pm(m_dev, lk_dev, [r['raw_description'] for r in dev], [r['mk2'] for r in dev])
    for k, v in s.items():
        out[f'real_dev_{k}'] = v
    # unmodified PM (all v6 synthetic rows) to confirm the quoted dev baseline reproduces
    m_o, lk_o = fit_pm(train, t6.load_syn(V6, None), train)
    s = score_pm(m_o, lk_o, [r['raw_description'] for r in dev], [r['mk2'] for r in dev])
    for k, v in s.items():
        out[f'real_dev_orig_{k}'] = v
    out['real_train_feat'] = feat_real[tr_idx]
    out['real_dev_feat'] = feat_real[dv_idx]
    out['real_train_gold'] = np.array([CI[r['gold']] for r in train])
    out['real_dev_gold'] = np.array([CI[r['gold']] for r in dev])
    out['real_dev_mk2_seen'] = np.array([r['mk2'] in {x['mk2'] for x in train} for r in dev])
    out['real_train_mk2'] = np.array([r['mk2'] for r in train])
    out['real_dev_mk2'] = np.array([r['mk2'] for r in dev])
    out['real_train_work_index'] = tr_idx
    print('real priors done', round(time.time() - t0), 's', flush=True)

    # (c) independent business set (12 ledgers), PM = dev PM
    ind = [json.loads(l) for l in INDEP.open(encoding='utf-8')]
    feats, by = [], defaultdict(list)
    for i, r in enumerate(ind):
        by[r['ledger_id']].append(i)
    ifeat = [None] * len(ind)
    for lid, ix in by.items():
        fs = features([{k: ind[i][k] for k in ('ledger_id', 'account_id', 'account_type', 'currency', 'posted_date', 'amount', 'raw_description')} for i in ix])
        for i, f in zip(ix, fs):
            ifeat[i] = f
    s = score_pm(m_dev, lk_dev, [r['raw_description'] for r in ind], [merchant_key_v2(r['raw_description']) for r in ind])
    for k, v in s.items():
        out[f'indep_{k}'] = v
    out['indep_feat'] = feat_matrix(ifeat)
    out['indep_gold'] = np.array([CI.get(r['category'], -1) for r in ind])
    out['indep_mappable'] = np.array([bool(r['guide_mappable']) for r in ind])
    out['indep_ledger'] = np.array([r['ledger_id'] for r in ind])
    out['indep_ads'] = np.array([bool(ADS.search(r['raw_description'].upper())) for r in ind])
    out['indep_biz'] = np.array([r['biz_class'] for r in ind])
    print('indep done', round(time.time() - t0), 's', flush=True)

    # (d) sampled v7 synthetic rows with payee-group-fold PM priors (tiers refit per fold)
    rng = random.Random(SEED)
    rows, feats = [], []
    shards_r = sorted((FULL / 'rows').glob('*.jsonl'))
    shards_f = sorted((FULL / 'ledger_features').glob('*.jsonl'))
    for fr, ff in zip(shards_r, shards_f):
        with fr.open(encoding='utf-8') as rf, ff.open(encoding='utf-8') as fh:
            for rl, fl in zip(rf, fh):
                m = re.search(r'"split":"([^"]+)"', rl)
                p = SAMPLE.get(m.group(1), 0.0) if m else 0.0
                if p and rng.random() < p:
                    r = json.loads(rl)
                    rows.append({k: r[k] for k in ('row_id', 'ledger_id', 'split', 'category', 'guide_mappable', 'biz_class', 'payee_id',
                                                   'raw_description', 'account_type', 'archetype')})
                    feats.append(json.loads(fl))
    print('sampled', len(rows), Counter(r['split'] for r in rows), round(time.time() - t0), 's', flush=True)
    fold = np.array([c2.fold_of(r['payee_id'], FOLDS, 'v7-stage2') if not r['payee_id'].startswith(('TPL:', 'PERSON:', 'CORP:'))
                     else c2.fold_of(r['row_id'], FOLDS, 'v7-stage2-tpl') for r in rows])
    # the payee-group fold must match the one used to exclude tier rows: vendors use canonical keys, templates are never excluded
    mk2 = [merchant_key_v2(r['raw_description']) for r in rows]
    P = np.zeros((len(rows), K), np.float32)
    parts = {k: np.zeros(len(rows), dtype=int if k != 'abstain' and k != 'seen' else bool) for k in ('look', 'abstain', 'syn', 'seen')}
    for f in range(FOLDS):
        syn_f = syn_rows(f)
        m, lk = fit_pm(train, syn_f, train)
        ix = np.where(fold == f)[0]
        s = score_pm(m, lk, [rows[i]['raw_description'] for i in ix], [mk2[i] for i in ix])
        P[ix] = s['P']
        for k in parts:
            parts[k][ix] = s[k]
        print('syn fold', f, len(ix), round(time.time() - t0), 's', flush=True)
    out['syn_P'] = P
    for k, v in parts.items():
        out[f'syn_{k}'] = v
    out['syn_feat'] = feat_matrix(feats)
    out['syn_ledger'] = np.array([r['ledger_id'] for r in rows])
    out['syn_split'] = np.array([r['split'] for r in rows])
    out['syn_cat'] = np.array([CI[r['category']] if r['guide_mappable'] else -1 for r in rows])
    out['syn_biz'] = np.array([r['biz_class'] for r in rows])
    out['syn_arch'] = np.array([r['archetype'] for r in rows])
    out['syn_atype'] = np.array([r['account_type'] for r in rows])
    np.savez_compressed(CACHE / 'priors.npz', **out)
    (CACHE / 'priors-meta.json').write_text(json.dumps(dict(seconds=round(time.time() - t0), syn_rows=len(rows), allow=sorted(allow),
                                                            sample=SAMPLE, folds=FOLDS), indent=1), encoding='utf-8')
    print('done', round(time.time() - t0), 's', flush=True)


# ------------------------------------------------------------------ evaluation helpers
def stats(gold: np.ndarray, pred: np.ndarray, other_abstains: bool = False) -> dict:
    p = pred.copy()
    if other_abstains:
        p[p == CI['Other']] = -1
    cov = p >= 0
    ok = cov & (p == gold)
    n, c, o = len(gold), int(cov.sum()), int(ok.sum())
    return dict(rows=n, covered=c, correct=o, wrong=c - o, coverage=round(c / n, 4) if n else None,
                precision=round(o / c, 4) if c else None, U=o - 19 * (c - o))


def stage2_proba(model, X: np.ndarray) -> np.ndarray:
    p = model.predict_proba(X)
    P = np.zeros((len(X), K), np.float32)
    for j, c in enumerate(model.classes_):
        P[:, int(c)] = p[:, j]
    return P


def thresh_pred(P: np.ndarray, t: float) -> np.ndarray:
    return np.where(P.max(1) >= t, P.argmax(1), -1)


def pick_threshold(P: np.ndarray, gold: np.ndarray, target_prec: float, other_abstains: bool = False) -> dict:
    """Largest coverage with CV precision >= target; fallback: highest-precision point with >= 5% coverage."""
    best = None
    grid = [round(x, 3) for x in np.arange(.30, .9951, .005)]
    rows = []
    for t in grid:
        s = stats(gold, thresh_pred(P, t), other_abstains)
        rows.append((t, s))
        if s['precision'] is not None and s['precision'] >= target_prec and (best is None or s['covered'] > best[1]['covered']):
            best = (t, s)
    feasible = best is not None
    if best is None:
        cand = [(t, s) for t, s in rows if s['coverage'] and s['coverage'] >= .05]
        best = max(cand, key=lambda x: (x[1]['precision'] or 0, x[1]['coverage']))
    return dict(t=best[0], cv=best[1], feasible=feasible)


def boot_diff(gold, pa, pb, groups, draws=2000, seed=1) -> dict:
    """Paired cluster bootstrap of (b - a) for coverage, precision and U."""
    rng = np.random.default_rng(seed)
    ug, inv = np.unique(groups, return_inverse=True)
    n_g = len(ug)
    ca, cb = (pa >= 0), (pb >= 0)
    oa, ob = ca & (pa == gold), cb & (pb == gold)
    arr = {k: np.bincount(inv, weights=v.astype(float), minlength=n_g) for k, v in dict(n=np.ones(len(gold)), ca=ca, cb=cb, oa=oa, ob=ob).items()}
    res = defaultdict(list)
    for _ in range(draws):
        w = np.bincount(rng.integers(0, n_g, n_g), minlength=n_g)
        n, a_c, b_c, a_o, b_o = (float((arr[k] * w).sum()) for k in ('n', 'ca', 'cb', 'oa', 'ob'))
        res['coverage_gain'].append((b_c - a_c) / n)
        res['U_gain_per_row'].append(((b_o - 19 * (b_c - b_o)) - (a_o - 19 * (a_c - a_o))) / n)
        if a_c and b_c:
            res['precision_diff'].append(b_o / b_c - a_o / a_c)
    out = {}
    for k, v in res.items():
        lo, hi = np.percentile(v, [2.5, 97.5])
        out[k] = dict(lo=round(float(lo), 4), hi=round(float(hi), 4))
    return out


def macro_f1(y: np.ndarray, p: np.ndarray, labels) -> float:
    f = []
    for c in labels:
        tp = float(((p == c) & (y == c)).sum())
        fp = float(((p == c) & (y != c)).sum())
        fn = float(((p != c) & (y == c)).sum())
        f.append(2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return float(np.mean(f))


def evaluate() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    t0 = time.time()
    z = np.load(CACHE / 'priors.npz', allow_pickle=True)
    frozen = json.loads(DEV_M2.read_text(encoding='utf-8'))['frozen']['PM']
    allow, PM_T = set(frozen['syn_lookup_allow']), frozen['t']
    res: dict = dict(version='v7-stage2-1', variant='S (stage-2 trained on synthetic train only; real train/dev used for thresholds/scoring)')

    def pm_state(prefix):
        return dict(P=z[f'{prefix}_P'], look=z[f'{prefix}_look'], abstain=z[f'{prefix}_abstain'], syn=z[f'{prefix}_syn'], seen=z[f'{prefix}_seen'])

    # ---- synthetic training data
    cat, split = z['syn_cat'], z['syn_split']
    S = dict(train=np.where((split == 'train') & (cat >= 0))[0], val=np.where((split == 'val') & (cat >= 0))[0])
    syn_pm = dict(P=z['syn_P'], look=z['syn_look'], abstain=z['syn_abstain'], syn=z['syn_syn'], seen=z['syn_seen'])
    Xs_full = np.hstack([prior_matrix(syn_pm), z['syn_feat']])
    n_prior = prior_matrix({k: v[:2] for k, v in syn_pm.items()}).shape[1]
    row_cols = list(range(n_prior)) + [n_prior + i for i in ROW_IDX]

    # ---- hyperparameter grid on val (<= 6 configs)
    from sklearn.metrics import log_loss
    grid = [(.1, 31), (.1, 63), (.05, 31), (.05, 63)]
    gres = []
    for lr, leaves in grid:
        m = HistGradientBoostingClassifier(learning_rate=lr, max_leaf_nodes=leaves, max_iter=150, early_stopping=False, random_state=0).fit(
            Xs_full[S['train']], cat[S['train']])
        P = stage2_proba(m, Xs_full[S['val']])
        gres.append(dict(lr=lr, leaves=leaves, val_logloss=round(float(log_loss(cat[S['val']], np.clip(P, 1e-7, 1), labels=list(range(K)))), 4),
                         val_acc=round(float((P.argmax(1) == cat[S['val']]).mean()), 4)))
        print('grid', gres[-1], round(time.time() - t0), 's', flush=True)
    best = min(gres, key=lambda g: g['val_logloss'])
    res['hgb_grid_on_val'] = dict(configs=gres, chosen=best)
    model = HistGradientBoostingClassifier(learning_rate=best['lr'], max_leaf_nodes=best['leaves'], max_iter=150, early_stopping=False,
                                           random_state=0).fit(Xs_full[S['train']], cat[S['train']])

    # ---- real train (matched precision) and real dev
    def real_X(prefix, feat):
        return np.hstack([prior_matrix(pm_state(prefix)), z[feat]])

    Xtr, Xdv = real_X('real_train', 'real_train_feat'), real_X('real_dev', 'real_dev_feat')
    gtr, gdv = z['real_train_gold'], z['real_dev_gold']
    Ptr, Pdv = stage2_proba(model, Xtr), stage2_proba(model, Xdv)
    pm_tr = pm_predict(pm_state('real_train'), PM_T, allow)
    pm_cv = stats(gtr, pm_tr)
    res['pm_real_train_cv'] = pm_cv
    op = pick_threshold(Ptr, gtr, pm_cv['precision'])
    res['stage2_matched_threshold'] = dict(t=op['t'], real_train_cv=op['cv'], feasible=op['feasible'], target_precision=pm_cv['precision'])
    t_s = op['t']
    pm_dv = pm_predict(pm_state('real_dev'), PM_T, allow)
    s2_dv = thresh_pred(Pdv, t_s)
    pm_orig = pm_predict(pm_state('real_dev_orig'), PM_T, allow)
    seen_dev = z['real_dev_mk2_seen']
    mk = z['real_dev_mk2']
    out_dev = {}
    for name, mask in (('unseen_merchants', ~seen_dev), ('all_dev', np.ones(len(gdv), bool)), ('seen_merchants', seen_dev)):
        g, a, b, o = gdv[mask], pm_dv[mask], s2_dv[mask], pm_orig[mask]
        out_dev[name] = dict(PM=stats(g, a), PM_original_tiers=stats(g, o), stage2_S=stats(g, b),
                             PM_other_abstains=stats(g, a, True), stage2_other_abstains=stats(g, b, True),
                             paired_bootstrap_stage2_minus_PM=boot_diff(g, a, b, mk[mask]))
    res['real_dev'] = out_dev
    # risk-coverage curve on the unseen slice (information only; no selection)
    curve = []
    for t in (.5, .6, .7, .8, .85, .9, .93, .95, .97, .98, .99):
        m_ = ~seen_dev
        s = stats(gdv[m_], thresh_pred(Pdv[m_], t))
        curve.append(dict(t=t, coverage=s['coverage'], precision=s['precision'], correct=s['correct'], wrong=s['wrong']))
    res['real_dev_unseen_risk_coverage_stage2'] = curve
    res['real_train_cv_risk_coverage_stage2'] = [dict(t=t, **{k: stats(gtr, thresh_pred(Ptr, t))[k] for k in ('coverage', 'precision')}) for t in (.5, .7, .9, .95, .98)]

    # ---- independent business set
    Xi = np.hstack([prior_matrix(pm_state('indep')), z['indep_feat']])
    Pi = stage2_proba(model, Xi)
    gi, mapp, led, ads = z['indep_gold'], z['indep_mappable'], z['indep_ledger'], z['indep_ads']
    pm_i = pm_predict(pm_state('indep'), PM_T, allow)
    s2_i = thresh_pred(Pi, t_s)

    def indep_slice(mask, label):
        g, a, b, l = gi[mask], pm_i[mask], s2_i[mask], led[mask]
        r = dict(PM=stats(g, a, True), stage2_S=stats(g, b, True))
        a2, b2 = a.copy(), b.copy()
        a2[a2 == CI['Other']] = -1
        b2[b2 == CI['Other']] = -1
        r['paired_ledger_bootstrap_stage2_minus_PM'] = boot_diff(g, a2, b2, l, seed=3)
        return r

    res['independent_set'] = dict(
        threshold=t_s, note='guide layer, mappable rows; predicted Other counts as abstention',
        main_excluding_ads=indep_slice(mapp & ~ads, 'main'),
        ads_label_convention_rows=dict(rows=int((mapp & ads).sum()), PM=stats(gi[mapp & ads], pm_i[mapp & ads], True),
                                       stage2_S=stats(gi[mapp & ads], s2_i[mapp & ads], True)),
        including_ads=indep_slice(mapp, 'incl'))

    # ---- test_archetype biz_class macro-F1: with ledger features vs row-only (stage-2 style, PM prior in both)
    biz, arch, led_s = z['syn_biz'], z['syn_arch'], z['syn_ledger']
    tr_b = np.where(split == 'train')[0]
    te_b = np.where(split == 'test_archetype')[0]
    full_m = HistGradientBoostingClassifier(learning_rate=best['lr'], max_leaf_nodes=best['leaves'], max_iter=150, early_stopping=False, random_state=0).fit(Xs_full[tr_b], biz[tr_b])
    row_m = HistGradientBoostingClassifier(learning_rate=best['lr'], max_leaf_nodes=best['leaves'], max_iter=150, early_stopping=False, random_state=0).fit(Xs_full[tr_b][:, row_cols], biz[tr_b])
    pf, pr = full_m.predict(Xs_full[te_b]), row_m.predict(Xs_full[te_b][:, row_cols])
    yb = biz[te_b]
    labels = sorted(set(yb))
    f_full, f_row = macro_f1(yb, pf, labels), macro_f1(yb, pr, labels)
    ug, inv = np.unique(led_s[te_b], return_inverse=True)
    rng = np.random.default_rng(5)
    d = []
    for _ in range(300):
        pick = rng.integers(0, len(ug), len(ug))
        # resample ledgers: gather their row indices
        idx = np.concatenate([np.where(inv == g)[0] for g in pick])
        d.append(macro_f1(yb[idx], pf[idx], labels) - macro_f1(yb[idx], pr[idx], labels))
    res['test_archetype_biz_class'] = dict(rows=int(len(te_b)), ledgers=int(len(ug)), classes_present=len(labels), archetypes=sorted(set(arch[te_b])),
                                           macro_f1_with_ledger_features=round(f_full, 4), macro_f1_row_only=round(f_row, 4),
                                           gain=round(f_full - f_row, 4), gain_ci95=[round(float(np.percentile(d, 2.5)), 4), round(float(np.percentile(d, 97.5)), 4)],
                                           accuracy_with_ledger=round(float((pf == yb).mean()), 4), accuracy_row_only=round(float((pr == yb).mean()), 4),
                                           note='synthetic-on-synthetic; row-only = PM prior + sign/amount/roundness/account type; train rows = 10% sample')

    # ---- POST-HOC diagnostics (not pre-registered; motivated by the S results above; reported separately)
    post = {}
    # (i) tiered S: PM prediction where PM covers, stage-2 only where PM abstains; threshold from real-train CV only
    best_t = None
    for t in [round(x, 3) for x in np.arange(.30, .9951, .005)]:
        comb = np.where(pm_tr >= 0, pm_tr, thresh_pred(Ptr, t))
        st_ = stats(gtr, comb)
        if st_['precision'] is not None and st_['precision'] >= pm_cv['precision'] and (best_t is None or st_['covered'] > best_t[1]['covered']):
            best_t = (t, st_)
    if best_t is None:
        post['tiered_S'] = dict(feasible=False, note='no threshold matches PM real-train CV precision')
    else:
        t_c = best_t[0]
        tiered = {}
        for name, mask in (('unseen_merchants', ~seen_dev), ('all_dev', np.ones(len(gdv), bool))):
            comb = np.where(pm_dv >= 0, pm_dv, thresh_pred(Pdv, t_c))
            tiered[name] = dict(PM=stats(gdv[mask], pm_dv[mask]), tiered=stats(gdv[mask], comb[mask]),
                                paired_bootstrap_tiered_minus_PM=boot_diff(gdv[mask], pm_dv[mask], comb[mask], mk[mask], seed=7))
        comb_i = np.where(pm_i >= 0, pm_i, thresh_pred(Pi, t_c))
        mm = mapp & ~ads
        tiered['independent_main'] = dict(PM=stats(gi[mm], pm_i[mm], True), tiered=stats(gi[mm], comb_i[mm], True),
                                          paired_ledger_bootstrap=boot_diff(np.where(gi[mm] == CI['Other'], -2, gi[mm]),
                                                                            np.where(pm_i[mm] == CI['Other'], -1, pm_i[mm]),
                                                                            np.where(comb_i[mm] == CI['Other'], -1, comb_i[mm]), led[mm], seed=9))
        post['tiered_S'] = dict(feasible=True, t=t_c, real_train_cv=best_t[1], **tiered)
    # (ii) biz_class sensitivity with a less flexible HGB (lr .05, 31 leaves, 80 iterations)
    sens = {}
    for nm, cols in (('with_ledger_features', slice(None)), ('row_only', row_cols)):
        mdl = HistGradientBoostingClassifier(learning_rate=.05, max_leaf_nodes=31, max_iter=80, early_stopping=False, random_state=0).fit(Xs_full[tr_b][:, cols], biz[tr_b])
        sens[nm] = round(macro_f1(yb, mdl.predict(Xs_full[te_b][:, cols]), labels), 4)
    post['biz_class_less_flexible_hgb_macro_f1'] = sens
    # (iii) guide-category accuracy on test_archetype for the S model (argmax)
    tm = np.where((split == 'test_archetype') & (cat >= 0))[0]
    post['stage2_category_accuracy_test_archetype'] = round(float((stage2_proba(model, Xs_full[tm]).argmax(1) == cat[tm]).mean()), 4)
    post['stage2_vs_PM_top1_accuracy_real_train'] = dict(stage2=round(float((Ptr.argmax(1) == gtr).mean()), 4), PM=round(float((pm_state('real_train')['P'].argmax(1) == gtr).mean()), 4))
    res['post_hoc_diagnostics'] = post
    res['sizes'] = dict(syn_train_rows=int(len(tr_b)), syn_val_rows=int(len(S['val'])), syn_test_archetype_rows=int(len(te_b)),
                        real_train_rows=int(len(gtr)), real_dev_rows=int(len(gdv)), runtime_seconds=round(time.time() - t0))
    PRIV.mkdir(parents=True, exist_ok=True)
    (PRIV / 'usefulness.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    {'priors': build_priors, 'evaluate': evaluate}[sys.argv[1]]()
