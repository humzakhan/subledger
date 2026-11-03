"""Per-client three-tier categorizer simulation (plan 2026-11-02-per-client-tiers, steps 1-3).
Usage:  python tiers_eval.py dev     # F + DC dev grid (D5), writes fresh2/tiers-dev.json (frozen m, n_min)
        python tiers_eval.py test    # F2 once with the frozen settings, writes fresh2/tiers-test.{json,md}
Household rows are read in-process for the M0/M1/M2 refit only; stdout and outputs are counts/metrics, never descriptors.
Top-level imports stay light because the prefix-feature workers (multiprocessing spawn) re-import this module."""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _sub in ('v7', 'v6', 'v5'):
    sys.path.insert(0, str(ROOT / 'experiments' / _sub))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(HERE))

PUB = Path('F:/projects/finance-models-data/v7/public_ledgers')
F1, F2 = PUB / 'fresh', PUB / 'fresh2'
LOOK_CONF = .998
T_REVIEW = .90
GRID_M, GRID_N = (1, 2, 3, 6), (10, 20, 40)
BUCKETS = [(0, 25, '<25'), (25, 50, '25-50'), (50, 100, '50-100'), (100, 200, '100-200'), (200, 10**9, '>200')]
WORKERS = 20


# ------------------------------------------------------------------ prefix features (worker, light imports only)
def _prefix_worker(args):
    dates, amts, descs, months, names = args
    from ledger_features import features
    cad, ctx, aty = names
    out = np.zeros((len(dates), len(cad) + len(ctx) + len(aty)), np.float32)
    months = np.asarray(months)
    for j in sorted(set(months.tolist())):
        idx = np.flatnonzero(months <= j)
        obs = [dict(ledger_id='C', account_id='C-cc', account_type='credit_card', currency='USD', posted_date=dates[i], amount=amts[i],
                    raw_description=descs[i]) for i in idx]
        fs = features(obs)
        for i, f in zip(idx, fs):
            if months[i] != j:
                continue
            v = [float(f[c] or 0) for c in cad] + [float(f[c]) if f[c] is not None else -1.0 for c in ctx]
            v += [float(f['account_type'] == a) for a in aty]
            out[i] = v
    return out


def prefix_features(D: dict, names) -> np.ndarray:
    jobs = []
    for c in D['clients']:
        a, b = c['a'], c['b']
        jobs.append((D['date'][a:b], D['amount'][a:b], D['desc'][a:b], D['month'][a:b].tolist(), names))
    order = sorted(range(len(jobs)), key=lambda i: -len(jobs[i][0]))
    res = [None] * len(jobs)
    with Pool(WORKERS) as pool:
        for i, r in zip(order, pool.imap(_prefix_worker, [jobs[i] for i in order], chunksize=1)):
            res[i] = r
    return np.vstack(res)


# ------------------------------------------------------------------ loading
def load_set(root: Path, tag: str, only_source: str | None, min_window: int, E, with_full: bool) -> dict:
    s2 = E.s2
    wstart = {}
    for line in (root / 'ledgers.jsonl').open(encoding='utf-8'):
        l = json.loads(line)
        wstart[l['ledger_id']] = l['window_start']
    cols = {k: [] for k in ('date', 'amount', 'desc', 'mk2', 'cat', 'unit', 'window', 'ws', 'split', 'seen', 'fnew', 'ledger_id')}
    full, buf = [], []
    for pr, pf in zip(sorted((root / 'rows').glob('*.jsonl')), sorted((root / 'ledger_features').glob('*.jsonl'))):
        with pr.open(encoding='utf-8') as fr, pf.open(encoding='utf-8') as ff:
            for a, b in zip(fr, ff):
                r = json.loads(a)
                if (only_source and r['source'] != only_source) or r['window'] < min_window:
                    continue
                cols['date'].append(r['posted_date']); cols['amount'].append(r['amount']); cols['desc'].append(r['raw_description'])
                cols['mk2'].append(r['mk2']); cols['cat'].append(E.CI[r['category']] if r['category'] else -1)
                cols['unit'].append(f"{tag}|{r['unit']}|{r['window']}"); cols['window'].append(r['window']); cols['ws'].append(wstart[r['ledger_id']])
                cols['split'].append(r['split']); cols['seen'].append(bool(r['seen'])); cols['fnew'].append(bool(r.get('f_new', False)))
                cols['ledger_id'].append(r['ledger_id'])
                if with_full:
                    buf.append(json.loads(b))
                    if len(buf) >= 50000:
                        full.append(s2.feat_matrix(buf)); buf = []
    if buf:
        full.append(s2.feat_matrix(buf))
    cols['full'] = np.vstack(full) if full else None
    cols['tag'] = [tag] * len(cols['date'])
    return cols


def combine(parts: list[dict]) -> dict:
    out = {k: sum((p[k] for p in parts), []) for k in parts[0] if k != 'full'}
    out['full'] = np.vstack([p['full'] for p in parts]) if parts[0]['full'] is not None else None
    return out


def finalize(raw: dict) -> dict:
    """Sort rows by (client, date, original order); derive month index (1..12), client slices, local mk2 codes."""
    n = len(raw['date'])
    cid_map = {}
    cid = np.array([cid_map.setdefault(u, len(cid_map)) for u in raw['unit']])
    dord = np.array(raw['date'], dtype='datetime64[D]').astype(np.int64)
    order = np.lexsort((np.arange(n), dord, cid))
    D = {}
    for k in ('date', 'amount', 'desc', 'mk2', 'unit', 'split', 'tag', 'ws'):
        D[k] = [raw[k][i] for i in order]
    for k in ('cat', 'window'):
        D[k] = np.array(raw[k])[order]
    for k in ('seen', 'fnew'):
        D[k] = np.array(raw[k], bool)[order]
    D['full'] = raw['full'][order] if raw['full'] is not None else None
    D['cid'] = cid[order]
    month = np.array([(int(d[:4]) - int(w[:4])) * 12 + int(d[5:7]) - int(w[5:7]) + 1 for d, w in zip(D['date'], D['ws'])])
    assert month.min() >= 1 and month.max() <= 12, (month.min(), month.max())
    D['month'] = month
    D['gold'] = D['cat']
    D['audit'] = np.array([s.startswith('dc_audit') for s in D['split']])
    D['scored'] = (D['gold'] >= 0) & ~D['audit']
    bounds = np.flatnonzero(np.diff(D['cid'])) + 1
    starts = np.concatenate([[0], bounds]); ends = np.concatenate([bounds, [n]])
    mk = np.array(D['mk2'], dtype=object)
    D['lc'] = np.zeros(n, np.int64)
    clients = []
    for a, b in zip(starts, ends):
        u, inv = np.unique(mk[a:b].astype(str), return_inverse=True)
        nloc = len(u)
        inv = inv.astype(np.int64)
        if len(u) and u[0] == '':
            inv = np.where(inv == 0, -1, inv - 1); nloc -= 1
        inv = np.where(inv < 0, nloc, inv)
        D['lc'][a:b] = inv
        m = month[a:b]
        sb = np.flatnonzero(np.diff(m)) + 1
        ss, ee = np.concatenate([[0], sb]), np.concatenate([sb, [b - a]])
        clients.append(dict(a=int(a), b=int(b), nloc=nloc, slices=[(int(m[s]), int(a + s), int(a + e)) for s, e in zip(ss, ee)], tag=D['tag'][a]))
    D['clients'] = clients
    D['n'] = n
    return D


# ------------------------------------------------------------------ models
def refit(E, log):
    from sklearn.ensemble import HistGradientBoostingClassifier
    s2, CI, K = E.s2, E.CI, E.K
    z = np.load(E.CACHE / 'priors1.npz', allow_pickle=True)
    P = E.load_public()
    prior = json.loads((E.PUB / 'eval-public.json').read_text(encoding='utf-8'))
    cfg = (prior['hgb']['M2']['chosen']['lr'], prior['hgb']['M2']['chosen']['leaves'])
    allow, hh_keys = set(z['allow'].tolist()), set(z['hh_keys'].tolist())
    train, _dev = s2.load_real()
    syn_all = s2.syn_rows(None)
    ev = z['ev_idx']
    keep = np.where(np.isin(P['split'][ev], ['dev', 'test_dc']))[0]
    evi = ev[keep]
    inputs = dict(ev=([P['raw_description'][i] for i in evi], [P['mk2'][i] for i in evi]))
    m0, lk0, _ = E.fit_m(train, syn_all, None)
    S0 = E.score1(m0, lk0, {}, *inputs['ev'])
    m1, lk1, al1 = E.fit_m(train, syn_all, P, None)
    S1 = E.score1(m1, lk1, al1, *inputs['ev'])
    log('M0/M1 refit')
    drift = {}
    for tag, S in (('m0', S0), ('m1', S1)):
        zc = E.state(z, f'{tag}_ev')
        drift[tag] = dict(max_abs_P=round(float(np.abs(S['P'] - zc['P'][keep]).max()), 7), look_eq=bool((S['look'] == zc['look'][keep]).all()),
                          alook_eq=bool((S['alook'] == zc['alook'][keep]).all()), syn_eq=bool((S['syn'] == zc['syn'][keep]).all()))
    hh_tr = E.state(z, 'm1_hhtr')
    Xsyn = np.hstack([E.prior_matrix1(E.state(z, 'm1_syn')), z['syn_feat']])
    ai = z['asamp_idx']
    Xa = np.hstack([E.prior_matrix1(E.state(z, 'm1_asamp')), P['feat'][ai]])
    Xh = np.hstack([E.prior_matrix1(hh_tr), z['hh_tr_feat']])
    Xall = np.vstack([Xsyn, Xa, Xh]); yall = np.concatenate([z['syn_cat'], P['cat'][ai], z['hh_tr_gold']])
    wall = np.concatenate([np.ones(len(Xsyn)), np.ones(len(Xa)), np.full(len(Xh), E.HH_WEIGHT)])
    m2 = HistGradientBoostingClassifier(learning_rate=cfg[0], max_leaf_nodes=cfg[1], max_iter=150, early_stopping=False,
                                        random_state=0).fit(Xall, yall, sample_weight=wall)
    log('M2 fit')
    Pev = s2.stage2_proba(m2, np.hstack([E.prior_matrix1(S1), P['feat'][evi]]))
    cat, split = P['cat'][evi], P['split'][evi]
    seen = P['seen'][evi].astype(bool) | np.array([m in hh_keys for m in inputs['ev'][1]])
    ad, dcu = np.where(split == 'dev')[0], np.where((split == 'test_dc') & ~seen)[0]
    p0e, c0e = E.pm_pred_conf(S0, allow, False)
    pme, cme = Pev.argmax(1), Pev.max(1)
    thr_m2, thr_m0 = E.pick_t(pme[ad], cme[ad], cat[ad]), E.pick_t(p0e[ad], c0e[ad], cat[ad])
    dcs = s2.stats(cat[dcu], E.apply_t(pme, cme, thr_m2['t'])[dcu], True)
    pm_ref, pm_dc = prior['a_dev_thresholds']['M2'], prior['public']['DC_unseen']['M2']
    eq = dict(t_new=thr_m2['t'], t_prior=pm_ref['t'], tune_new=thr_m2['tune'], tune_prior=pm_ref['tune'],
              dc_unseen_new=dict(coverage=dcs['coverage'], precision=dcs['precision']),
              dc_unseen_prior=dict(coverage=pm_dc['coverage'], precision=pm_dc['precision']),
              m0_t_new=thr_m0['t'], m0_t_prior=prior['a_dev_thresholds']['M0']['t'], cache_drift=drift)
    eq['d_cov'] = round(abs(dcs['coverage'] - pm_dc['coverage']), 4); eq['d_prec'] = round(abs(dcs['precision'] - pm_dc['precision']), 4)
    eq['pass'] = bool(eq['t_new'] == eq['t_prior'] and eq['tune_new'] == eq['tune_prior'] and eq['d_cov'] == 0 and eq['d_prec'] == 0
                      and eq['m0_t_new'] == eq['m0_t_prior'])
    eq['tiny'] = bool(eq['d_cov'] < .002 and eq['d_prec'] < .002 and abs(eq['t_new'] - eq['t_prior']) < .002 and eq['m0_t_new'] == eq['m0_t_prior'])
    log('EQUIVALENCE', json.dumps(eq))
    if not eq['pass'] and not eq['tiny']:
        raise SystemExit('equivalence failed')
    del P
    return dict(m0=m0, lk0=lk0, m1=m1, lk1=lk1, al1=al1, m2=m2, allow=allow, hh_keys=hh_keys, eq=eq)


def score_rows(M, E, D: dict, feat: np.ndarray, log=None) -> dict:
    """M0 pred/conf and M2 top-1/conf/top-3 per row (dedupe by (descriptor, mk2) for the text models)."""
    s2 = E.s2
    n = D['n']
    keys, uidx, inv = {}, [], np.empty(n, np.int64)
    for i, k in enumerate(zip(D['desc'], D['mk2'])):
        j = keys.get(k)
        if j is None:
            j = keys[k] = len(keys); uidx.append(i)
        inv[i] = j
    ud, um = [D['desc'][i] for i in uidx], [D['mk2'][i] for i in uidx]
    S0 = E.score1(M['m0'], M['lk0'], {}, ud, um)
    S1 = E.score1(M['m1'], M['lk1'], M['al1'], ud, um)
    p0u, c0u = E.pm_pred_conf(S0, M['allow'], False)
    prior = E.prior_matrix1(S1)
    pm, cm, t3 = np.zeros(n, np.int64), np.zeros(n, np.float32), np.zeros((n, 3), np.int8)
    for a in range(0, n, 150000):
        b = min(n, a + 150000)
        Pc = s2.stage2_proba(M['m2'], np.hstack([prior[inv[a:b]], feat[a:b]]))
        pm[a:b], cm[a:b] = Pc.argmax(1), Pc.max(1)
        t3[a:b] = np.argsort(-Pc, axis=1)[:, :3]
    if log:
        log('scored rows', n, 'unique descriptors', len(uidx))
    return dict(p0=p0u[inv], c0=c0u[inv].astype(np.float32), pm=pm, cm=cm, t3=t3, t3hit=(t3 == D['gold'][:, None]).any(1) & (D['gold'] >= 0))


# ------------------------------------------------------------------ simulation
def pick_tc(c: np.ndarray, correct: np.ndarray, n_min: int, grid: np.ndarray) -> float:
    if len(c) < n_min:
        return np.nan
    o = np.argsort(-c, kind='stable')
    cs, cc = c[o], np.cumsum(correct[o])
    k = np.searchsorted(-cs, -grid, side='right')
    ok = (k >= n_min) & (cc[np.maximum(k - 1, 0)] >= .95 * k - 1e-9)
    return float(grid[np.argmax(ok)]) if ok.any() else np.nan


def simulate(D: dict, S: dict, m: int, n_min: int, other: int, grid: np.ndarray, tier1: bool = True, tc_fixed=None,
             d011: bool = False, gate: str = 'none', b1=None) -> dict:
    """d011: tier 3 (per-client M2 silent) is folded into the review tier. gate B0/B1: no silent filing via the M0 lookup tier (tier 2);
    B1 additionally routes public-lookup hits (b1 = per-row category index or -1) to the flagged review tier with the lookup category."""
    n = D['n']
    tier, ok, cum = np.zeros(n, np.int8), np.zeros(n, bool), np.zeros(n, np.int32)
    isb1 = np.zeros(n, bool)
    tcs = np.full(len(D['clients']), np.nan)
    gold, p0, c0, pm, cm, lc = D['gold'], S['p0'], S['c0'], S['pm'], S['cm'], D['lc']
    for ci, cl in enumerate(D['clients']):
        last = np.full(cl['nloc'] + 1, -1, np.int64)
        nlab, tc, tc_done = 0, np.nan, False
        labc, labok = [], []
        if tc_fixed is not None:
            tc, tc_done = tc_fixed[ci], True
        for j, s, e in cl['slices']:
            if not tc_done and j > m:
                if labc:
                    tc = pick_tc(np.concatenate(labc), np.concatenate(labok), n_min, grid)
                tc_done = True
            tcs[ci] = tc
            g, pmj, cmj, lcj = gold[s:e], pm[s:e], cm[s:e], lc[s:e]
            mem = last[lcj] if tier1 else np.full(e - s, -1)
            t1 = (mem >= 0) & (mem != other)
            t2 = ~t1 & (c0[s:e] >= LOOK_CONF) & (p0[s:e] != other)
            if gate != 'none':
                t2 = np.zeros(e - s, bool)
            t3 = ~t1 & ~t2 & (j > m) & (not np.isnan(tc)) & (cmj >= (tc if not np.isnan(tc) else 2)) & (pmj != other)
            if d011:
                t3 = np.zeros(e - s, bool)
            hb = (~t1 & ~t2 & (b1[s:e] >= 0)) if gate == 'B1' else np.zeros(e - s, bool)
            t4 = ~t1 & ~t2 & ~t3 & (((cmj >= T_REVIEW) & (pmj != other)) | hb)
            t5 = ~(t1 | t2 | t3 | t4)
            tier[s:e] = np.where(t1, 1, np.where(t2, 2, np.where(t3, 3, np.where(t4, 4, 5))))
            filed = np.where(t1, mem, np.where(t2, p0[s:e], np.where(hb, b1[s:e] if b1 is not None else pmj, pmj)))
            isb1[s:e] = hb
            ok[s:e] = (filed == g) & (g >= 0) & ~t5
            cum[s:e] = nlab
            li = np.flatnonzero((t4 | t5) & (g >= 0))
            if len(li):
                if tier1:
                    keep = lcj[li] < cl['nloc']
                    last[lcj[li][keep]] = g[li][keep]
                nlab += len(li)
                if not tc_done:
                    q = li[pmj[li] != other]
                    labc.append(cmj[q].astype(np.float64)); labok.append(pmj[q] == g[q])
        if not tc_done and labc and tc_fixed is None:
            pass   # client never passed burn-in: no t_c
    return dict(tier=tier, ok=ok, cum=cum, tc=tcs, b1=isb1)


# ------------------------------------------------------------------ metrics
def boot(cid: np.ndarray, num: np.ndarray, den: np.ndarray, draws=1000, seed=7) -> dict:
    ug, inv = np.unique(cid, return_inverse=True)
    nn = np.bincount(inv, weights=num.astype(float), minlength=len(ug)); dd = np.bincount(inv, weights=den.astype(float), minlength=len(ug))
    rng = np.random.default_rng(seed)
    v = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(ug), len(ug)), minlength=len(ug))
        d = (dd * w).sum()
        if d:
            v.append((nn * w).sum() / d)
    if not v:
        return dict(lo=None, hi=None, clients=int(len(ug)))
    lo, hi = np.percentile(v, [2.5, 97.5])
    return dict(lo=round(float(lo), 4), hi=round(float(hi), 4), clients=int(len(ug)))


def r4(x):
    return None if x is None else round(float(x), 4)


def summ(D: dict, S: dict, R: dict, sel: np.ndarray, with_boot: bool = True) -> dict:
    """Metrics over scored rows in `sel`."""
    t, ok, cid, hit = R['tier'][sel], R['ok'][sel], D['cid'][sel], S['t3hit'][sel]
    n = int(sel.sum())
    out = dict(rows=n)
    if not n:
        return out
    for k in range(1, 6):
        mk = t == k
        out[f'tier{k}'] = dict(rows=int(mk.sum()), share=r4(mk.mean()), precision=r4(ok[mk].mean()) if k < 5 and mk.any() else None)
    sil = t <= 3
    out['silent'] = dict(rows=int(sil.sum()), share=r4(sil.mean()), precision=r4(ok[sil].mean()) if sil.any() else None)
    rv = t == 4
    out['review'] = dict(rows=int(rv.sum()), share=r4(rv.mean()), precision=r4(ok[rv].mean()) if rv.any() else None)
    if 'b1' in R:
        bb = R['b1'][sel]
        out['review_b1'] = dict(rows=int(bb.sum()), share=r4(bb.mean()), precision=r4(ok[bb].mean()) if bb.any() else None)
        rm = rv & ~bb
        out['review_m2'] = dict(rows=int(rm.sum()), share=r4(rm.mean()), precision=r4(ok[rm].mean()) if rm.any() else None)
    ask = t == 5
    out['ask'] = dict(rows=int(ask.sum()), share=r4(ask.mean()), top3=r4(hit[ask].mean()) if ask.any() else None)
    out['questions_per_100'] = r4(100 * ask.mean())
    if with_boot:
        out['silent']['boot'] = boot(cid, ok & sil, sil, seed=11)
        out['review']['boot'] = boot(cid, ok & rv, rv, seed=12)
        out['tier3_boot'] = boot(cid, ok & (t == 3), t == 3, seed=13)
    # client-weighted (median client, clients with >=10 relevant rows)
    ug, inv = np.unique(cid, return_inverse=True)
    tot = np.bincount(inv, minlength=len(ug)); ns = np.bincount(inv, weights=sil, minlength=len(ug)); no = np.bincount(inv, weights=ok & sil, minlength=len(ug))
    g1, g2 = ns >= 10, tot >= 10
    out['client_median'] = dict(silent_precision=r4(np.median(no[g1] / ns[g1])) if g1.any() else None, clients_prec=int(g1.sum()),
                                silent_share=r4(np.median(ns[g2] / tot[g2])) if g2.any() else None, clients_share=int(g2.sum()))
    return out


def month_curve(D, S, R, sel) -> dict:
    t, mo = R['tier'][sel], D['month'][sel]
    return {int(j): dict(rows=int((mo == j).sum()), q_per_100=r4(100 * (t[mo == j] == 5).mean()), silent=r4((t[mo == j] <= 3).mean()))
            for j in range(1, 13) if (mo == j).any()}


def bucket_curve(R, D, sel) -> dict:
    t, c = R['tier'][sel], R['cum'][sel]
    return {nm: dict(rows=int(((c >= lo) & (c < hi)).sum()), silent_share=r4((t[(c >= lo) & (c < hi)] <= 3).mean()) if ((c >= lo) & (c < hi)).any() else None)
            for lo, hi, nm in BUCKETS}


def u_counts(D, R, win) -> dict:
    u = (D['gold'] < 0) & ~D['audit'] & win
    return {f'tier{k}': int((R['tier'][u] == k).sum()) for k in range(1, 6)}


def multi_gold(D) -> dict:
    sel = D['scored']
    pairs = {}
    for c, k, g in zip(D['cid'][sel], D['mk2'] if False else np.array(D['mk2'], dtype=object)[sel], D['gold'][sel]):
        if k == '':
            continue
        pairs.setdefault((c, k), set()).add(g)
    multi = sum(len(v) > 1 for v in pairs.values())
    return dict(pairs=len(pairs), multi=multi, share=r4(multi / max(1, len(pairs))))


def slices_of(D, ms) -> dict:
    sc = D['scored']
    return {'all': sc, 'seen': sc & D['seen'], 'unseen': sc & ~D['seen'], 'new_unseen': sc & D['fnew'] & ~D['seen']}


def window_masks(D, m) -> dict:
    mo = D['month']
    return {'m7_12': mo >= 7, f'm{m + 1}_12': mo > m, 'm1_12': mo >= 1}


# ------------------------------------------------------------------ stages
def make_logger():
    t0 = time.time()
    return (lambda *a: print(*a, round(time.time() - t0), 's', flush=True)), t0


def tier_json(x):
    return json.loads(json.dumps(x, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))


def dev() -> None:
    import evaluate as E
    import stage2 as s2
    log, t0 = make_logger()
    M = refit(E, log)
    names = (s2.CAD, s2.CTX, s2.ATYPES)
    OTHER = E.CI['Other']
    grid = np.array(E.thresholds_grid())
    raw = combine([load_set(F1, 'F', 'A', 0, E, True), load_set(PUB, 'DC', 'B', 0, E, True)])
    D = finalize(raw)
    log('dev rows', D['n'], 'clients', len(D['clients']), 'scored', int(D['scored'].sum()), 'U rows', int(((D['gold'] < 0) & ~D['audit']).sum()),
        'audit rows', int(D['audit'].sum()))
    Xp = prefix_features(D, names)
    log('prefix features')
    # sanity: prefix features at the last month of each client equal the cached full-ledger features
    last_rows = np.concatenate([np.arange(sl[1], sl[2]) for c in D['clients'] for sl in [c['slices'][-1]]])
    prefix_check = dict(rows=int(len(last_rows)), max_abs_diff=round(float(np.abs(Xp[last_rows] - D['full'][last_rows]).max()), 6))
    log('prefix vs full at last month', prefix_check)
    S = score_rows(M, E, D, Xp, log)
    grid_res, detail = [], {}
    for m in GRID_M:
        for nm in GRID_N:
            R = simulate(D, S, m, nm, OTHER, grid)
            W = window_masks(D, m)
            sc = D['scored']
            r = summ(D, S, R, sc & W['m7_12'], with_boot=False)
            full = summ(D, S, R, sc & W['m1_12'], with_boot=False)
            has = ~np.isnan(R['tc'])
            rows_has = has[D['cid']]
            row = dict(m=m, n_min=nm, rows_7_12=r['rows'], silent_share_7_12=r['silent']['share'], silent_prec_7_12=r['silent']['precision'],
                       tier1_share=r['tier1']['share'], tier2_share=r['tier2']['share'], tier3_share=r['tier3']['share'],
                       tier3_prec=r['tier3']['precision'], tier3_rows=r['tier3']['rows'], review_prec=r['review']['precision'],
                       review_share=r['review']['share'], ask_share=r['ask']['share'], silent_share_1_12=full['silent']['share'],
                       q_per_100_1_12=full['questions_per_100'], tc_client_share=r4(has.mean()), tc_row_share=r4(rows_has[sc].mean()),
                       tc_client_share_F=r4(has[[c['tag'] == 'F' for c in D['clients']]].mean()),
                       tc_client_share_DC=r4(has[[c['tag'] == 'DC' for c in D['clients']]].mean()))
            grid_res.append(row)
            detail[(m, nm)] = R
            log('grid', json.dumps(row))
    qual = [g for g in grid_res if g['silent_prec_7_12'] is not None and g['silent_prec_7_12'] >= .955 and g['tier3_prec'] is not None
            and g['tier3_prec'] >= .95 and g['tier3_rows'] > 0]
    if qual:
        best = max(qual, key=lambda g: (g['silent_share_7_12'], g['n_min']))
        rule = 'qualifying pair with highest silent share on months 7..12 (ties: larger n_min)'
    else:
        best = max(grid_res, key=lambda g: (g['silent_prec_7_12'] or 0, g['n_min']))
        rule = 'no qualifying pair: highest silent precision on months 7..12'
    m, nm = best['m'], best['n_min']
    R = detail[(m, nm)]
    W = window_masks(D, m)
    sls = slices_of(D, m)
    chosen = {}
    for wn, wm in W.items():
        chosen[wn] = {sn: summ(D, S, R, sm & wm, with_boot=(wn == 'm7_12' and sn == 'all')) for sn, sm in sls.items()}
    for src in ('F', 'DC'):
        sm = D['scored'] & np.array([c['tag'] == src for c in D['clients']])[D['cid']]
        chosen[f'm7_12_source_{src}'] = summ(D, S, R, sm & W['m7_12'], with_boot=True)
    chosen['months'] = month_curve(D, S, R, D['scored'])
    chosen['labelled_buckets_m7_12'] = bucket_curve(R, D, D['scored'] & W['m7_12'])
    chosen['U_rows_routed_m7_12'] = u_counts(D, R, W['m7_12'])
    chosen['multi_gold'] = multi_gold(D)
    # G3-style learning ratio on dev (informational)
    Roff = simulate(D, S, m, nm, OTHER, grid, tier1=False, tc_fixed=R['tc'])
    w10 = D['scored'] & (D['month'] >= 10)
    qon, qoff = w10 & (R['tier'] == 5), w10 & (Roff['tier'] == 5)
    ratio = dict(q_on=int(qon.sum()), q_off=int(qoff.sum()), ratio=r4(qon.sum() / max(1, qoff.sum())), boot=boot(D['cid'][w10], qon[w10], qoff[w10], seed=21))
    # prefix-vs-full feature comparison for the chosen pair (full-ledger features leak later months into early rows)
    Sf = score_rows(M, E, D, D['full'], log)
    Rf = simulate(D, Sf, m, nm, OTHER, grid)
    pf = {}
    for nmf, (SS, RR) in {'prefix': (S, R), 'full': (Sf, Rf)}.items():
        x = summ(D, SS, RR, D['scored'] & W['m7_12'], with_boot=False)
        pf[nmf] = dict(silent_prec=x['silent']['precision'], silent_share=x['silent']['share'], tier3_prec=x['tier3']['precision'],
                       tier3_rows=x['tier3']['rows'], review_prec=x['review']['precision'], review_share=x['review']['share'])
    out = dict(version='tiers-dev-1', equivalence=M['eq'], prefix_check=prefix_check, rule=rule, qualifying_pairs=len(qual),
               frozen=dict(m=m, n_min=nm, t_review=T_REVIEW, look_conf=LOOK_CONF), grid=grid_res, chosen=chosen, g3_dev=ratio,
               prefix_vs_full=pf, rows=dict(total=D['n'], scored=int(D['scored'].sum()), clients=len(D['clients'])), runtime_seconds=round(time.time() - t0))
    (F2 / 'tiers-dev.json').write_text(json.dumps(tier_json(out), indent=1), encoding='utf-8')
    log('FROZEN', json.dumps(out['frozen']), rule)
    print(json.dumps(tier_json(dict(chosen_m7_12=chosen['m7_12']['all'], prefix_vs_full=pf, g3_dev=ratio, multi_gold=chosen['multi_gold'],
                                    sources={k: chosen[k] for k in ('m7_12_source_F', 'm7_12_source_DC')}))))


def test() -> None:
    import evaluate as E
    import stage2 as s2
    log, t0 = make_logger()
    dev_res = json.loads((F2 / 'tiers-dev.json').read_text(encoding='utf-8'))
    m, nm = dev_res['frozen']['m'], dev_res['frozen']['n_min']
    assert dev_res['frozen']['t_review'] == T_REVIEW and dev_res['frozen']['look_conf'] == LOOK_CONF
    log('frozen settings', m, nm)
    M = refit(E, log)
    names = (s2.CAD, s2.CTX, s2.ATYPES)
    OTHER = E.CI['Other']
    grid = np.array(E.thresholds_grid())
    D = finalize(load_set(F2, 'F2', 'A', 1, E, False))
    # rows with seen flag also from household keys, as in the earlier F2 evaluation
    D['seen'] = D['seen'] | np.array([k in M['hh_keys'] for k in D['mk2']])
    log('F2 rows', D['n'], 'clients', len(D['clients']), 'scored', int(D['scored'].sum()), 'new_unseen scored', int((D['scored'] & D['fnew'] & ~D['seen']).sum()))
    Xp = prefix_features(D, names)
    S = score_rows(M, E, D, Xp, log)
    R = simulate(D, S, m, nm, OTHER, grid)
    Roff = simulate(D, S, m, nm, OTHER, grid, tier1=False, tc_fixed=R['tc'])
    W = window_masks(D, m)
    sls = slices_of(D, m)
    res = {}
    for wn, wm in W.items():
        res[wn] = {sn: summ(D, S, R, sm & wm, with_boot=True) for sn, sm in sls.items()}
    res['months'] = month_curve(D, S, R, D['scored'])
    res['months_tier1_off'] = month_curve(D, S, Roff, D['scored'])
    res['labelled_buckets_m7_12'] = bucket_curve(R, D, D['scored'] & W['m7_12'])
    res['U_rows_routed_m7_12'] = u_counts(D, R, W['m7_12'])
    res['multi_gold'] = multi_gold(D)
    has = ~np.isnan(R['tc'])
    res['tc'] = dict(client_share=r4(has.mean()), row_share=r4(has[D['cid']][D['scored']].mean()), clients=len(has))
    # top-3 of the three ask-top candidates: the 3 most frequent gold categories on asked rows m7..12
    ask = D['scored'] & W['m7_12'] & (R['tier'] == 5)
    cnt = np.bincount(D['gold'][ask], minlength=E.K)
    res['ask_gold_top3'] = [dict(category=E.CATS[i], share=r4(cnt[i] / max(1, ask.sum()))) for i in np.argsort(-cnt)[:3]]
    res['ask_gold_total'] = int(ask.sum())
    res['tier5_by_pred_top3'] = [dict(category=E.CATS[i], share=r4(c / max(1, ask.sum()))) for i, c in
                                 sorted(((i, int(((S['pm'] == i) & ask).sum())) for i in range(E.K)), key=lambda x: -x[1])[:3]]
    # G3
    w10 = D['scored'] & (D['month'] >= 10)
    qon, qoff = w10 & (R['tier'] == 5), w10 & (Roff['tier'] == 5)
    g3 = dict(q_on=int(qon.sum()), q_off=int(qoff.sum()), rows=int(w10.sum()), ratio=r4(qon.sum() / max(1, qoff.sum())), boot=boot(D['cid'][w10], qon[w10], qoff[w10], seed=21))
    p = res['m7_12']['all']; u = res['m7_12']['new_unseen']
    t3 = p['tier3']
    g1 = dict(silent_prec=p['silent']['precision'], silent_prec_lo=p['silent']['boot']['lo'], silent_share=p['silent']['share'],
              tier3_prec=t3['precision'], tier3_lo=p['tier3_boot']['lo'], tier3_rows=t3['rows'],
              tier3_new_unseen=dict(prec=u['tier3']['precision'] if u.get('rows') else None, lo=u['tier3_boot']['lo'] if u.get('rows') else None,
                                    rows=u['tier3']['rows'] if u.get('rows') else 0))
    g1['silent_ok'] = bool(g1['silent_prec'] is not None and g1['silent_prec'] >= .95 and g1['silent_prec_lo'] >= .93 and g1['silent_share'] >= .15)
    g1['tier3_ok'] = bool(g1['tier3_prec'] is not None and g1['tier3_rows'] >= 300 and g1['tier3_prec'] >= .95 and g1['tier3_lo'] is not None and g1['tier3_lo'] >= .90)
    g1['tier3_ok_new_unseen'] = bool(g1['tier3_new_unseen']['rows'] >= 300 and g1['tier3_new_unseen']['prec'] is not None and g1['tier3_new_unseen']['prec'] >= .95
                                     and g1['tier3_new_unseen']['lo'] is not None and g1['tier3_new_unseen']['lo'] >= .90)
    g1['pass'] = bool(g1['silent_ok'] and g1['tier3_ok'])
    g2 = dict(top3_asked=p['ask']['top3'], rows=p['ask']['rows'], pass_=bool(p['ask']['top3'] is not None and p['ask']['top3'] >= .70))
    g3['pass'] = bool(g3['ratio'] <= .75 and g3['boot']['hi'] is not None and g3['boot']['hi'] < .85)
    falsified = bool(p['silent']['precision'] < .93 or p['silent']['share'] < .15)
    out = dict(version='tiers-test-1', frozen=dev_res['frozen'], equivalence=M['eq'], rows=dict(total=D['n'], scored=int(D['scored'].sum()), clients=len(D['clients'])),
               results=res, G1=g1, G2=g2, G3=g3, falsified=falsified, runtime_seconds=round(time.time() - t0))
    out = tier_json(out)
    (F2 / 'tiers-test.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    (F2 / 'tiers-test.md').write_text(render_md(out), encoding='utf-8')
    log('DONE')
    print(json.dumps(dict(G1=g1, G2=g2, G3=g3, falsified=falsified, tc=res['tc'], multi_gold=res['multi_gold'], ask_top=res['ask_gold_top3'], pred_top=res['tier5_by_pred_top3'])))
    for sn in ('all', 'seen', 'unseen', 'new_unseen'):
        print(sn, json.dumps(res['m7_12'][sn]))


# ------------------------------------------------------------------ B-D1/B-D2: business lookup gate (plan 2026-11-02-matcher-proof)
B1_SUPPORT, B1_PURITY = 5, .95


def _label_rows(root: Path, only_source: str, split: str | None, E):
    """Yield (unit, mk2, category index) for labelled non-audit rows; reads the row files only."""
    for pr in sorted((root / 'rows').glob('*.jsonl')):
        with pr.open(encoding='utf-8') as fr:
            for a in fr:
                r = json.loads(a)
                if r['source'] != only_source or (split and r['split'] != split) or not r['category'] or str(r['split']).startswith('dc_audit'):
                    continue
                yield r['unit'], r['mk2'], E.CI[r['category']]


def f2_units() -> set:
    return {json.loads(a)['unit'] for pr in sorted((F2 / 'rows').glob('*.jsonl')) for a in pr.open(encoding='utf-8')}


def build_b1(E, excl_units: set, other: int) -> tuple[dict, dict]:
    """payee key (mk2) -> majority category: support >= 5, purity >= .95, Other excluded. Sources: A-train, F (fresh/), DC; rows of any unit in F2 are dropped."""
    from collections import Counter, defaultdict
    hist = defaultdict(Counter)
    info = {}
    for nm, root, src, split in (('A_train', PUB, 'A', 'train'), ('F', F1, 'A', None), ('DC', PUB, 'B', None)):
        n_in = n_ex = 0
        for unit, mk, c in _label_rows(root, src, split, E):
            if unit in excl_units:
                n_ex += 1
                continue
            n_in += 1
            if mk:
                hist[mk][c] += 1
        info[nm] = dict(rows_used=n_in, rows_excluded_f2_units=n_ex)
    look = {}
    for mk, cn in hist.items():
        tot = sum(cn.values())
        c, k = cn.most_common(1)[0]
        if tot >= B1_SUPPORT and k / tot >= B1_PURITY and c != other:
            look[mk] = c
    info['keys'] = len(look)
    return look, info


def b1_coverage(D, R, sel, b1) -> dict:
    g = D['gold']
    h = sel & (b1 >= 0)
    routed = sel & R['b1']
    cu = D['unit']
    return dict(scored_rows=int(sel.sum()), hit_rows_any=int(h.sum()), hit_share_any=r4(h.sum() / max(1, sel.sum())),
                hit_precision_any=r4((b1[h] == g[h]).mean()) if h.any() else None,
                routed_rows=int(routed.sum()), routed_share=r4(routed.sum() / max(1, sel.sum())),
                routed_precision=r4((b1[routed] == g[routed]).mean()) if routed.any() else None,
                units_total=len({cu[i] for i in np.flatnonzero(sel)}), units_with_hit=len({cu[i] for i in np.flatnonzero(h)}),
                units_with_routed=len({cu[i] for i in np.flatnonzero(routed)}))


def lookupgate(which: list[tuple[str, str]]) -> None:
    import evaluate as E
    import stage2 as s2
    log, t0 = make_logger()
    dev_res = json.loads((F2 / 'tiers-dev.json').read_text(encoding='utf-8'))
    m, nm = dev_res['frozen']['m'], dev_res['frozen']['n_min']
    assert (m, nm) == (6, 40), (m, nm)
    M = refit(E, log)
    names = (s2.CAD, s2.CTX, s2.ATYPES)
    OTHER = E.CI['Other']
    grid = np.array(E.thresholds_grid())
    D = finalize(load_set(F2, 'F2', 'A', 1, E, False))
    D['seen'] = D['seen'] | np.array([k in M['hh_keys'] for k in D['mk2']])
    S = score_rows(M, E, D, prefix_features(D, names), log)
    excl = f2_units()
    look, info = build_b1(E, excl, OTHER)
    info['f2_units_excluded'] = len(excl)
    log('B1', json.dumps(info))
    b1 = np.array([look.get(k, -1) if k else -1 for k in D['mk2']], np.int64)
    W = window_masks(D, m)['m7_12']
    sls = slices_of(D, m)
    runs = {}
    for cfg, gate in which:
        R = simulate(D, S, m, nm, OTHER, grid, d011=(cfg == 'd011'), gate=gate, b1=b1)
        key = f'{cfg}+{gate}'
        runs[key] = {sn: summ(D, S, R, sm & W, with_boot=True) for sn, sm in sls.items()}
        if gate == 'B1':
            runs[key]['b1_coverage'] = {'m7_12_all_scored': b1_coverage(D, R, D['scored'] & W, b1),
                                        'm7_12_new_unseen': b1_coverage(D, R, sls['new_unseen'] & W, b1),
                                        'm1_12_all_scored': b1_coverage(D, R, D['scored'], b1)}
        log('ran', key, json.dumps(tier_json({k: runs[key]['all'][k] for k in ('silent', 'tier1', 'tier2', 'review', 'ask')})))
    out = tier_json(dict(version='tiers-lookupgate-1', frozen=dict(m=m, n_min=nm, t_review=T_REVIEW, look_conf=LOOK_CONF), b1_build=info,
                         b1_rule=dict(support=B1_SUPPORT, purity=B1_PURITY), equivalence=M['eq'],
                         rows=dict(total=D['n'], scored=int(D['scored'].sum()), clients=len(D['clients'])),
                         window='months 7..12', runs=runs, runtime_seconds=round(time.time() - t0)))
    (F2 / 'tiers-lookupgate.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    (F2 / 'tiers-lookupgate.md').write_text(render_gate_md(out), encoding='utf-8')
    log('DONE')


def render_gate_md(o: dict) -> str:
    def c(x, k='precision'):
        return f"{x['share']}/{x.get(k)}" if x and x.get('rows') else '0/-'
    L = ['# Business lookup gate on fresh Delaware F2 (public aggregate, months 7..12)', '',
         'Config d011 (tier 3 folded into review; m=6, n_min=40, t_review=0.90). Cells are share/precision. B1 precision is an upper bound (labels are merchant-code derived).', '',
         '| run | slice | rows | memory | lookup | review total | review M2 | review B1 | silent | ask share/top3 |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for key, r in o['runs'].items():
        for sn in ('all', 'new_unseen'):
            x = r[sn]
            ask = f"{x['ask']['share']}/{x['ask']['top3']}"
            L.append(f"| {key} | {sn} | {x['rows']} | {c(x['tier1'])} | {c(x['tier2'])} | {c(x['review'])} | {c(x.get('review_m2'))} | {c(x.get('review_b1'))} | {c(x['silent'])} | {ask} |")
    L += ['', f"B1 build: {json.dumps(o['b1_build'])}"]
    for key, r in o['runs'].items():
        if 'b1_coverage' in r:
            L.append(f"B1 coverage ({key}): {json.dumps(r['b1_coverage'])}")
    return '\n'.join(L) + '\n'


def render_md(o: dict) -> str:
    f = o['frozen']
    L = [f"# Per-client three-tier categorizer on fresh Delaware F2 (public aggregate)", '',
         f"Frozen: m={f['m']}, n_min={f['n_min']}, t_review={f['t_review']}. Equivalence pass={o['equivalence']['pass']} tiny={o['equivalence']['tiny']}.",
         f"Rows {o['rows']}. Primary window: months 7..12.", '', '| slice | rows | silent share | silent prec [CI] | t1 share/prec | t2 | t3 share/prec/rows | review share/prec | ask share | top3 |',
         '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for sn, r in o['results']['m7_12'].items():
        if not r.get('rows'):
            L.append(f'| {sn} | 0 |'); continue
        b = r['silent']['boot']
        L.append(f"| {sn} | {r['rows']} | {r['silent']['share']} | {r['silent']['precision']} [{b['lo']}, {b['hi']}] | {r['tier1']['share']}/{r['tier1']['precision']} | "
                 f"{r['tier2']['share']}/{r['tier2']['precision']} | {r['tier3']['share']}/{r['tier3']['precision']}/{r['tier3']['rows']} | "
                 f"{r['review']['share']}/{r['review']['precision']} | {r['ask']['share']} | {r['ask']['top3']} |")
    L += ['', f"G1: {json.dumps(o['G1'])}", f"G2: {json.dumps(o['G2'])}", f"G3: {json.dumps(o['G3'])}", f"Falsified (silent prec < .93 or share < .15): {o['falsified']}",
          '', f"t_c: {json.dumps(o['results']['tc'])}", f"multi-gold (client, mk2): {json.dumps(o['results']['multi_gold'])}",
          f"Questions per 100 rows by month (tier 1 on): {json.dumps({k: v['q_per_100'] for k, v in o['results']['months'].items()})}",
          f"Questions per 100 rows by month (tier 1 off): {json.dumps({k: v['q_per_100'] for k, v in o['results']['months_tier1_off'].items()})}",
          f"Silent share by cumulative labelled count (m7..12): {json.dumps(o['results']['labelled_buckets_m7_12'])}",
          f"U rows routed (m7..12): {json.dumps(o['results']['U_rows_routed_m7_12'])}"]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', choices=['dev', 'test'])
    ap.add_argument('--config', choices=['default', 'd011'], default='default')
    ap.add_argument('--lookup-gate', choices=['none', 'B0', 'B1', 'all'], default='none',
                    help="with --config d011 (test only): 'all' runs none, B0, B1 in one process and writes fresh2/tiers-lookupgate.{json,md}")
    a = ap.parse_args()
    if a.config == 'default' and a.lookup_gate == 'none':
        dev() if a.stage == 'dev' else test()
    elif a.stage == 'test' and a.config == 'd011':
        lookupgate([('d011', g) for g in (['none', 'B0', 'B1'] if a.lookup_gate == 'all' else [a.lookup_gate])])
    else:
        sys.exit('--lookup-gate/--config d011 apply to the test stage with --config d011')
