"""Multi-source calibration steps 2-5 (plan 2026-11-02-multisource-calibration): refit, K, LOSO, D4 early stop, C2 on F2.
Usage: python calib_eval.py     Household rows are read in-process; household metrics only go to the private json / stdout counts.
Does not modify evaluate.py / cascade_eval.py outputs."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

import evaluate as E
from cascade_eval import LOOK_CONF, OTHER, boot_prec, breakdown, cascade_pred

s2, CI, CATS, K = E.s2, E.CI, E.CATS, E.K
F1 = Path('F:/projects/finance-models-data/v7/public_ledgers/fresh')
F2 = Path('F:/projects/finance-models-data/v7/public_ledgers/fresh2')
OUT_PUB = F2 / 'eval-calib'
OUT_PRIV = s2.PRIV / 'calib-eval.json'
HH_LEDGER_ROWS = 1770                     # one 'REAL' ledger over train+dev work rows (stage2.real_features)
FEAT_NAMES = ['top1', 'margin'] + [f'pred_{c}' for c in CATS] + ['log_payee_rows', 'log_payee_months', 'log_ledger_rows']
CONT = [0, 1, len(FEAT_NAMES) - 3, len(FEAT_NAMES) - 2, len(FEAT_NAMES) - 1]


# ---------------------------------------------------------------- loading
def load_fresh(root: Path, min_window: int = 0) -> dict:
    """f_new mappable rows (window >= min_window) with ledger sizes counted over ALL rows of each ledger."""
    cols = {k: [] for k in ('row_id', 'raw_description', 'mk2', 'payee_group', 'seen', 'unit', 'seen_atrain', 'ledger_id', 'window')}
    feats, cats, ledger_n = [], [], {}
    for pr, pf in zip(sorted((root / 'rows').glob('*.jsonl')), sorted((root / 'ledger_features').glob('*.jsonl'))):
        with pr.open(encoding='utf-8') as fr, pf.open(encoding='utf-8') as ff:
            for a, b in zip(fr, ff):
                r = json.loads(a)
                ledger_n[r['ledger_id']] = ledger_n.get(r['ledger_id'], 0) + 1
                if not (r['f_new'] and r['guide_mappable']) or r['window'] < min_window:
                    continue
                for k in cols:
                    cols[k].append(r[k])
                cats.append(CI[r['category']])
                feats.append(json.loads(b))
    out = {k: np.array(v) for k, v in cols.items()}
    out['cat'] = np.array(cats)
    out['feat'] = s2.feat_matrix(feats)
    out['ledger_rows'] = np.array([ledger_n[x] for x in out['ledger_id']])
    return out


# ---------------------------------------------------------------- K model
def kmat(P: np.ndarray, feat: np.ndarray, ledger_rows: np.ndarray) -> np.ndarray:
    srt = np.sort(P, axis=1)
    top1, margin = srt[:, -1], srt[:, -1] - srt[:, -2]
    oh = np.zeros((len(P), K)); oh[np.arange(len(P)), P.argmax(1)] = 1
    return np.column_stack([top1, margin, oh, np.log1p(feat[:, 0]), np.log1p(feat[:, 1]), np.log1p(ledger_rows)])


def fit_k(srcs: list[dict]):
    from sklearn.linear_model import LogisticRegression
    X = np.vstack([s['X'] for s in srcs]); y = np.concatenate([s['y'] for s in srcs])
    n_tot = len(y)
    w = np.concatenate([np.full(len(s['y']), n_tot / (len(srcs) * len(s['y']))) for s in srcs])
    lo, hi = X[:, CONT].min(0), X[:, CONT].max(0)
    m = LogisticRegression(C=1.0, class_weight=None, max_iter=3000).fit(X, y, sample_weight=w)
    return dict(m=m, lo=lo, hi=hi, X=X, y=y, w=w)


def k_score(km: dict, X: np.ndarray):
    Xc = X.copy()
    Xc[:, CONT] = np.clip(X[:, CONT], km['lo'], km['hi'])
    share = {FEAT_NAMES[j]: round(float(((X[:, j] < km['lo'][i]) | (X[:, j] > km['hi'][i])).mean()), 4) for i, j in enumerate(CONT)}
    share['any'] = round(float(((X[:, CONT] < km['lo']) | (X[:, CONT] > km['hi'])).any(1).mean()), 4)
    return km['m'].predict_proba(Xc)[:, 1], share


def cov_prec(sc, pm, y, t, w=None):
    c = (sc >= t) & (pm != OTHER)
    w = np.ones(len(sc)) if w is None else w
    cw = float((w * c).sum())
    return (float((w * c * y).sum() / cw) if cw else None), float(c.mean()) if len(sc) else 0.0, int(c.sum())


def smallest_t(sc, pm, y, w=None, per_source=None):
    for t in E.thresholds_grid():
        if per_source is None:
            p, _, n = cov_prec(sc, pm, y, t, w)
            if p is not None and p >= .95:
                return t
    return None


def top3(P, gold, mask):
    ix = np.where(mask)[0]
    if not len(ix):
        return dict(rows=0, acc=None)
    t3 = np.argsort(-P[ix], axis=1)[:, :3]
    return dict(rows=int(len(ix)), acc=round(float((t3 == gold[ix][:, None]).any(1).mean()), 4))


def score2(gold, p0, pc, step, g_vendor, g_ledger, seed) -> dict:
    s0, sc = s2.stats(gold, p0, True), s2.stats(gold, pc, True)
    ok = len(gold) > 0
    r = dict(rows=int(len(gold)), M0=s0, C2=sc, steps=breakdown(gold, pc, step),
             cov_gain_point=round(sc['coverage'] - s0['coverage'], 4) if ok else None)
    for nm, g, sd in (('vendor', g_vendor, seed), ('ledger', g_ledger, seed + 50)):
        r[f'boot_{nm}'] = dict(prec=boot_prec(gold, pc, g, 1000, sd + 1) if ok else None,
                               diff=s2.boot_diff(gold, p0, pc, g, draws=1000, seed=sd) if ok else None)
    return r


def main() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    t0 = time.time()
    log = lambda *a: print(*a, round(time.time() - t0), 's', flush=True)  # noqa: E731
    z = np.load(E.CACHE / 'priors1.npz', allow_pickle=True)
    P = E.load_public()
    prior = json.loads((E.PUB / 'eval-public.json').read_text(encoding='utf-8'))
    cfg = (prior['hgb']['M2']['chosen']['lr'], prior['hgb']['M2']['chosen']['leaves'])
    allow, hh_keys = set(z['allow'].tolist()), set(z['hh_keys'].tolist())
    F = load_fresh(F1)
    log('F-new mappable rows', len(F['row_id']))
    train, dev = s2.load_real()
    syn_all = s2.syn_rows(None)
    ev = z['ev_idx']
    keep = np.where(np.isin(P['split'][ev], ['dev', 'test_dc']))[0]
    evi = ev[keep]
    descs, mks = [P['raw_description'][i] for i in evi], [P['mk2'][i] for i in evi]
    inputs = dict(ev=(descs, mks), dev=([r['raw_description'] for r in dev], [r['mk2'] for r in dev]), F=(F['raw_description'].tolist(), F['mk2'].tolist()))
    m0, lk0, _ = E.fit_m(train, syn_all, None)
    S0 = {n: E.score1(m0, lk0, {}, d, k) for n, (d, k) in inputs.items()}
    m1, lk1, al1 = E.fit_m(train, syn_all, P, None)
    S1 = {n: E.score1(m1, lk1, al1, d, k) for n, (d, k) in inputs.items()}
    log('M0/M1 refit')
    drift = {}
    for tag, S in (('m0', S0), ('m1', S1)):
        zc = E.state(z, f'{tag}_ev')
        drift[tag] = dict(max_abs_P=round(float(np.abs(S['ev']['P'] - zc['P'][keep]).max()), 7),
                          look_eq=bool((S['ev']['look'] == zc['look'][keep]).all()), alook_eq=bool((S['ev']['alook'] == zc['alook'][keep]).all()),
                          syn_eq=bool((S['ev']['syn'] == zc['syn'][keep]).all()))
    hh_tr = E.state(z, 'm1_hhtr')
    Xsyn = np.hstack([E.prior_matrix1(E.state(z, 'm1_syn')), z['syn_feat']])
    ai = z['asamp_idx']
    Xa = np.hstack([E.prior_matrix1(E.state(z, 'm1_asamp')), P['feat'][ai]])
    Xh = np.hstack([E.prior_matrix1(hh_tr), z['hh_tr_feat']])
    ysyn, ya, yh = z['syn_cat'], P['cat'][ai], z['hh_tr_gold']
    hfold = np.array([E.c2.fold_of(m, 5, 'outer') for m in z['hh_tr_mk2']])
    Xall, yall = np.vstack([Xsyn, Xa, Xh]), np.concatenate([ysyn, ya, yh])
    wall = np.concatenate([np.ones(len(ysyn)), np.ones(len(ya)), np.full(len(yh), E.HH_WEIGHT)])

    def fit(mask):
        return HistGradientBoostingClassifier(learning_rate=cfg[0], max_leaf_nodes=cfg[1], max_iter=150, early_stopping=False,
                                              random_state=0).fit(Xall[mask], yall[mask], sample_weight=wall[mask])
    m2 = fit(np.ones(len(yall), bool))
    Poof = np.zeros((len(yh), K), np.float32)
    for f in range(5):
        mask = np.ones(len(yall), bool); mask[len(ysyn) + len(ya):] = hfold != f
        ix = np.where(hfold == f)[0]
        Poof[ix] = s2.stage2_proba(fit(mask), Xh[ix])
    log('M2 full + household folds')

    def m2p(S, feat):
        return s2.stage2_proba(m2, np.hstack([E.prior_matrix1(S), feat]))
    Pev, Pdev, PF = m2p(S1['ev'], P['feat'][evi]), m2p(S1['dev'], z['hh_dev_feat']), m2p(S1['F'], F['feat'])
    cat, split = P['cat'][evi], P['split'][evi]
    seen = P['seen'][evi].astype(bool) | np.array([m in hh_keys for m in mks])
    ad = np.where(split == 'dev')[0]
    p0e, c0e = E.pm_pred_conf(S0['ev'], allow, False)
    pme, cme = Pev.argmax(1), Pev.max(1)
    # --- equivalence
    thr_m2 = E.pick_t(pme[ad], cme[ad], cat[ad])
    thr_m0 = E.pick_t(p0e[ad], c0e[ad], cat[ad])
    dcu = np.where((split == 'test_dc') & ~seen)[0]
    dcs = s2.stats(cat[dcu], E.apply_t(pme, cme, thr_m2['t'])[dcu], True)
    pm_ref, pm_dc = prior['a_dev_thresholds']['M2'], prior['public']['DC_unseen']['M2']
    eq = dict(t_new=thr_m2['t'], t_prior=pm_ref['t'], tune_new=thr_m2['tune'], tune_prior=pm_ref['tune'],
              dc_unseen_new=dict(coverage=dcs['coverage'], precision=dcs['precision']), dc_unseen_prior=dict(coverage=pm_dc['coverage'], precision=pm_dc['precision']),
              m0_t_new=thr_m0['t'], m0_t_prior=prior['a_dev_thresholds']['M0']['t'], cache_drift=drift)
    eq['d_cov'] = round(abs(dcs['coverage'] - pm_dc['coverage']), 4)
    eq['d_prec'] = round(abs(dcs['precision'] - pm_dc['precision']), 4)
    eq['pass'] = bool(eq['t_new'] == eq['t_prior'] and eq['tune_new'] == eq['tune_prior'] and eq['d_cov'] == 0 and eq['d_prec'] == 0
                      and eq['m0_t_new'] == eq['m0_t_prior'])
    eq['tiny'] = bool(eq['d_cov'] < .002 and eq['d_prec'] < .002 and abs(eq['t_new'] - eq['t_prior']) < .002 and eq['m0_t_new'] == eq['m0_t_prior'])
    log('EQUIVALENCE pass', eq['pass'], 'tiny', eq['tiny'], 'drift', json.dumps(drift))
    if not eq['pass'] and not eq['tiny']:
        (F2 / 'eval-calib-equiv-fail.json').write_text(json.dumps(eq, indent=1), encoding='utf-8')
        raise SystemExit('equivalence failed')
    t_m0 = thr_m0['t']
    gtr = z['hh_tr_gold']
    p0h, c0h = E.pm_pred_conf(E.state(z, 'm0_hhtr'), allow, False)
    hthr0 = E.pick_t(p0h, c0h, gtr)
    log('t_M0 public', t_m0, 'household', hthr0['t'])

    # --- pool (D1)
    p0f, c0f = E.pm_pred_conf(S0['F'], allow, False)
    pmf, cmf_ = PF.argmax(1), PF.max(1)
    seenF = F['seen'].astype(bool) | np.array([m in hh_keys for m in F['mk2']])
    led_n = {}
    for l in P['ledger_id']:
        led_n[l] = led_n.get(l, 0) + 1
    ev_led = np.array([led_n[x] for x in P['ledger_id'][evi]])
    selA = ad[(c0e[ad] < LOOK_CONF) & ~seen[ad] & (cat[ad] >= 0)]
    selDC = dcu[(c0e[dcu] < LOOK_CONF) & (cat[dcu] >= 0)]
    selF = np.where(~seenF & (c0f < LOOK_CONF))[0]
    XA = kmat(Pev[selA], P['feat'][evi][selA], ev_led[selA])
    XDC = kmat(Pev[selDC], P['feat'][evi][selDC], ev_led[selDC])
    XF = kmat(PF[selF], F['feat'][selF], F['ledger_rows'][selF])
    src = dict(S_A=dict(X=XA, y=(pme[selA] == cat[selA]).astype(float), pm=pme[selA], P=Pev[selA], gold=cat[selA]),
               S_F=dict(X=XF, y=(pmf[selF] == F['cat'][selF]).astype(float), pm=pmf[selF], P=PF[selF], gold=F['cat'][selF]),
               S_DC=dict(X=XDC, y=(pme[selDC] == cat[selDC]).astype(float), pm=pme[selDC], P=Pev[selDC], gold=cat[selDC]))
    pool_counts = {k: int(len(v['y'])) for k, v in src.items()}
    pool_counts['m2_top1_acc'] = {k: round(float(v['y'].mean()), 4) for k, v in src.items()}
    log('POOL', pool_counts)
    names = list(src)

    # --- LOSO (D3)
    loso = {}
    for h in names:
        fit_s = [src[n] for n in names if n != h]
        km = fit_k(fit_s)
        sc_fit = [k_score(km, s['X'])[0] for s in fit_s]
        scf = np.concatenate(sc_fit); pmf_ = np.concatenate([s['pm'] for s in fit_s]); yf = km['y']
        t_s = smallest_t(scf, pmf_, yf, km['w'])
        sh, share = k_score(km, src[h]['X'])
        if t_s is None:
            loso[h] = dict(t_s=None, feasible=False, clip=share)
            continue
        p, c, n = cov_prec(sh, src[h]['pm'], src[h]['y'], t_s)
        loso[h] = dict(t_s=t_s, feasible=True, heldout_precision=None if p is None else round(p, 4), heldout_coverage=round(c, 4), covered=n,
                       passed=bool(p is not None and p >= .93 and n > 0), clip=share)
        log('LOSO', h, json.dumps({k: v for k, v in loso[h].items() if k != 'clip'}))
    loso_pass = all(v.get('passed') for v in loso.values())

    # --- final K, t_K, S_H
    kf = fit_k([src[n] for n in names])
    sc_src = {n: k_score(kf, src[n]['X'])[0] for n in names}
    t_K = None
    for t in E.thresholds_grid():
        ps = [cov_prec(sc_src[n], src[n]['pm'], src[n]['y'], t)[0] for n in names]
        if all(p is not None and p >= .95 for p in ps):
            t_K = t
            break
    sel_h = np.where(c0h < LOOK_CONF)[0]
    XH = kmat(Poof[sel_h], z['hh_tr_feat'][sel_h], np.full(len(sel_h), HH_LEDGER_ROWS))
    sh_h, share_h = k_score(kf, XH)
    yH = (Poof[sel_h].argmax(1) == gtr[sel_h]).astype(float)
    sH = None
    pool_cov = None
    if t_K is not None:
        pp, pcv, pn = cov_prec(sh_h, Poof[sel_h].argmax(1), yH, t_K)
        sH = dict(rows=int(len(sel_h)), covered=pn, precision=None if pp is None else round(pp, 4), coverage=round(pcv, 4), reportable=bool(pn >= 30), clip=share_h)
        allsc = np.concatenate([sc_src[n] for n in names]); allpm = np.concatenate([src[n]['pm'] for n in names])
        pool_cov = round(float(((allsc >= t_K) & (allpm != OTHER)).mean()), 4)
        pool_per = {n: dict(zip(('precision', 'coverage', 'covered'), (lambda r: (None if r[0] is None else round(r[0], 4), round(r[1], 4), r[2]))(cov_prec(sc_src[n], src[n]['pm'], src[n]['y'], t_K)))) for n in names}
    else:
        pool_per = None
    g0 = bool(loso_pass and t_K is not None and pool_cov is not None and pool_cov >= .10)
    log('t_K', t_K, 'pool step-2 coverage', pool_cov, 'S_H', json.dumps(sH), 'LOSO pass', loso_pass, 'G0', g0)
    coefs = dict(zip(FEAT_NAMES, [round(float(c), 4) for c in kf['m'].coef_[0]]), intercept=round(float(kf['m'].intercept_[0]), 4))
    pub = dict(version='calib-eval-1', equivalence=eq, t_M0_public=t_m0, pool=pool_counts, loso=loso, loso_pass=loso_pass, t_K=t_K,
               pool_at_tK=pool_per, pool_step2_coverage=pool_cov, G0=g0, K_coefficients=coefs,
               pool_clip_note='F2/household clip shares are reported per slice below')
    # D6 via LOSO (always reported): top-3 of M2 on held-out pool rows not auto-filed by K_s at t_s
    d6 = {}
    for h in names:
        if loso[h].get('feasible'):
            km = fit_k([src[n] for n in names if n != h])
            sh, _ = k_score(km, src[h]['X'])
            nf = ~((sh >= loso[h]['t_s']) & (src[h]['pm'] != OTHER))
            d6[h] = top3(src[h]['P'], src[h]['gold'], nf)
    pub['top3_loso_not_autofiled'] = d6
    priv = dict(t_m0_household=hthr0['t'], S_H=sH, tuning_note='household metrics private')
    if not g0:
        pub['F2_scored'] = False
        pub['adopt_C2'] = False
        pub['runtime_seconds'] = round(time.time() - t0)
        finish(pub, priv)
        print(json.dumps(dict(G0=g0, loso=loso, t_K=t_K, pool_cov=pool_cov, d6=d6)))
        return

    # --- F2 scoring (D4 passed)
    log('G0 pass; loading F2')
    G = load_fresh(F2, min_window=1)
    gd, gm = G['raw_description'].tolist(), G['mk2'].tolist()
    S0g, S1g = E.score1(m0, lk0, {}, gd, gm), E.score1(m1, lk1, al1, gd, gm)
    PG = m2p(S1g, G['feat'])
    p0g, c0g = E.pm_pred_conf(S0g, allow, False)
    pmg = PG.argmax(1)
    Kg, clip_g = k_score(kf, kmat(PG, G['feat'], G['ledger_rows']))
    seenG = G['seen'].astype(bool) | np.array([m in hh_keys for m in G['mk2']])
    pc_g, st_g = cascade_pred(p0g, c0g, pmg, Kg, t_K, t_m0)
    pb_g = E.apply_t(p0g, c0g, t_m0)
    train_units = set()
    for line in (E.PUB / 'ledgers.jsonl').open(encoding='utf-8'):
        l = json.loads(line)
        if l['source'] == 'A' and l['split_counts'].get('train', 0) > 0:
            train_units.add(l['unit'])
    nounit = np.array([u not in train_units for u in G['unit']])
    g_ledger = np.array([f'{u}|{w}' for u, w in zip(G['unit'], G['window'])])
    slices = {'F2_new_unseen': ~seenG, 'F2_new_all': np.ones(len(seenG), bool), 'F2_new_unseen_no_Atrain_unit': ~seenG & nounit}
    res = {}
    for i, (nm, m) in enumerate(slices.items()):
        ix = np.where(m)[0]
        r = score2(G['cat'][ix], pb_g[ix], pc_g[ix], st_g[ix], G['payee_group'][ix], g_ledger[ix], 300 + 10 * i)
        r['top3_not_autofiled'] = top3(PG[ix], G['cat'][ix], pc_g[ix] < 0)
        r['top3_all'] = top3(PG[ix], G['cat'][ix], np.ones(len(ix), bool))
        res[nm] = r
    counts = dict(f2_new_mappable_scored=int(len(seenG)), f2_new_unseen=int((~seenG).sum()), payee_groups=int(len(set(G['payee_group']))),
                  ledgers=int(len(set(g_ledger))), mk2_in_household=int(sum(m in hh_keys for m in G['mk2'])), no_atrain_unit_unseen_rows=int(slices['F2_new_unseen_no_Atrain_unit'].sum()))
    u = res['F2_new_unseen']
    lo_prec = min(u['boot_vendor']['prec']['lo'], u['boot_ledger']['prec']['lo'])
    lo_gain = min(u['boot_vendor']['diff']['coverage_gain']['lo'], u['boot_ledger']['diff']['coverage_gain']['lo'])
    g1 = dict(precision_point=u['C2']['precision'], precision_lo_min=lo_prec, cov_gain_lo_min=lo_gain)
    g1['pass'] = bool(g1['precision_point'] is not None and g1['precision_point'] >= .94 and lo_prec >= .90 and lo_gain >= .08)
    pub.update(F2_scored=True, F2_counts=counts, F2=res, F2_clip_shares=clip_g, G1=g1)

    # --- household dev (private)
    gdv, dk = z['hh_dev_gold'], z['hh_dev_mk2']
    hk_set = set(z['hh_tr_mk2'].tolist())
    seen_dev = np.array([m in hk_set for m in dk])
    p0d, c0d = E.pm_pred_conf(S0['dev'], allow, False)
    pb_h = E.apply_t(p0d, c0d, hthr0['t'])
    Kd, clip_d = k_score(kf, kmat(Pdev, z['hh_dev_feat'], np.full(len(gdv), HH_LEDGER_ROWS)))
    pc_h, st_h = cascade_pred(p0d, c0d, Pdev.argmax(1), Kd, t_K, hthr0['t'])
    H = dict(dev_rows=int(len(gdv)), hh_m0_t=hthr0['t'], clip=clip_d)
    for nm, m in (('all', np.ones(len(gdv), bool)), ('unseen', ~seen_dev)):
        ix = np.where(m)[0]
        s0, sc = s2.stats(gdv[ix], pb_h[ix], True), s2.stats(gdv[ix], pc_h[ix], True)
        H[nm] = dict(rows=int(len(ix)), M0=s0, C2=sc, steps=breakdown(gdv[ix], pc_h[ix], st_h[ix]), cov_gain=round(sc['coverage'] - s0['coverage'], 4))
    diff = (pc_h >= 0) & (pc_h != pb_h)
    fn, fok = int(diff.sum()), int((diff & (pc_h == gdv)).sum())
    H['differing_rows'] = dict(n=fn, correct=fok, precision=round(fok / fn, 4) if fn else None)
    a = H['all']
    g2 = dict(differing_rows=fn, differing_precision=H['differing_rows']['precision'], all_prec_C2=a['C2']['precision'], all_prec_M0=a['M0']['precision'],
              all_prec_ok=bool(a['C2']['precision'] is not None and a['C2']['precision'] >= a['M0']['precision'] - .005),
              no_harm_only=bool(fn < 30), differing_ok=bool(fn < 30 or H['differing_rows']['precision'] >= .93))
    g2['pass'] = bool(g2['all_prec_ok'] and g2['differing_ok'])
    priv.update(household=H, G2=g2)
    pub['G2_pass'] = g2['pass']
    pub['G2_no_harm_only'] = g2['no_harm_only']
    pub['adopt_C2'] = bool(g0 and g1['pass'] and g2['pass'])
    pub['runtime_seconds'] = round(time.time() - t0)
    finish(pub, priv)
    print(json.dumps(dict(G0=g0, counts=counts, G1=g1, G2=g2, adopt=pub['adopt_C2'], clipF2=clip_g, clipHH=clip_d)))
    for nm, r in res.items():
        print(nm, json.dumps(r))
    for nm in ('all', 'unseen'):
        print('HH', nm, json.dumps(H[nm]))
    print('HH differing', H['differing_rows'])


def finish(pub: dict, priv: dict) -> None:
    OUT_PUB.with_suffix('.json').write_text(json.dumps(pub, indent=1), encoding='utf-8')
    OUT_PUB.with_suffix('.md').write_text(render_md(pub), encoding='utf-8')
    OUT_PRIV.parent.mkdir(parents=True, exist_ok=True)
    OUT_PRIV.write_text(json.dumps(priv, indent=1), encoding='utf-8')


def render_md(p: dict) -> str:
    L = ['# Multi-source calibration C2 on fresh Delaware F2 (public aggregate)', '',
         f"Equivalence: pass={p['equivalence']['pass']} tiny={p['equivalence']['tiny']}; t_M0 public={p['t_M0_public']}", '',
         f"Pool rows: {json.dumps(p['pool'])}", '', '## LOSO', '', '| held-out | t_s | feasible | precision | coverage | pass |', '| --- | --- | --- | --- | --- | --- |']
    for k, v in p['loso'].items():
        L.append(f"| {k} | {v.get('t_s')} | {v['feasible']} | {v.get('heldout_precision')} | {v.get('heldout_coverage')} | {v.get('passed')} |")
    L += ['', f"LOSO pass: {p['loso_pass']}; t_K={p['t_K']}; pooled step-2 coverage at t_K={p['pool_step2_coverage']}; pool at t_K: {json.dumps(p['pool_at_tK'])}",
          f"**G0: {p['G0']}**  F2 scored: {p['F2_scored']}", f"Top-3 (LOSO held-out, not auto-filed): {json.dumps(p['top3_loso_not_autofiled'])}"]
    if p['F2_scored']:
        L += ['', f"F2 counts: {json.dumps(p['F2_counts'])}", f"F2 clip shares: {json.dumps(p['F2_clip_shares'])}", '',
              '| slice | rows | M0 cov/prec | C2 cov/prec | prec CI vendor | prec CI ledger | gain pt | gain CI vendor | gain CI ledger | step1/2/3 cov | top3 not-filed |',
              '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
        for nm, r in p['F2'].items():
            st = '/'.join(str(r['steps'][f'step{k}']['coverage']) for k in (1, 2, 3))
            bv, bl = r['boot_vendor'], r['boot_ledger']
            L.append(f"| {nm} | {r['rows']} | {r['M0']['coverage']}/{r['M0']['precision']} | {r['C2']['coverage']}/{r['C2']['precision']} | "
                     f"[{bv['prec']['lo']}, {bv['prec']['hi']}] | [{bl['prec']['lo']}, {bl['prec']['hi']}] | {r['cov_gain_point']} | "
                     f"[{bv['diff']['coverage_gain']['lo']}, {bv['diff']['coverage_gain']['hi']}] | [{bl['diff']['coverage_gain']['lo']}, {bl['diff']['coverage_gain']['hi']}] | {st} | {r['top3_not_autofiled']} |")
        L += ['', f"G1: {json.dumps(p['G1'])}", f"G2 (household; details private): pass={p['G2_pass']} no_harm_only={p['G2_no_harm_only']}"]
    L += ['', f"Adopt C2: {p['adopt_C2']}"]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    main()
