"""Cascade-calibration steps 2-5 (plan 2026-11-02-cascade-calibration): refit, equivalence check, t_fill, F scoring, gates.
Usage: python fresh.py cascade     Household rows are read in-process; only aggregate metrics are written (private json) / printed."""
from __future__ import annotations

import json
import time

import numpy as np

import evaluate as E

s2, CI, CATS, K = E.s2, E.CI, E.CATS, E.K
OTHER = CI['Other']
LOOK_CONF = .998


def _fresh():
    import fresh
    return fresh.FRESH


def load_fresh_new(FRESH) -> dict:
    cols = {k: [] for k in ('row_id', 'raw_description', 'mk2', 'payee_group', 'seen', 'unit', 'seen_atrain', 'seen_pm_syn', 'seen_pool')}
    feats, cats = [], []
    for pr, pf in zip(sorted((FRESH / 'rows').glob('*.jsonl')), sorted((FRESH / 'ledger_features').glob('*.jsonl'))):
        with pr.open(encoding='utf-8') as fr, pf.open(encoding='utf-8') as ff:
            for a, b in zip(fr, ff):
                r = json.loads(a)
                if not (r['f_new'] and r['guide_mappable']):
                    continue
                for k in cols:
                    cols[k].append(r[k])
                cats.append(CI[r['category']])
                feats.append(json.loads(b))
    out = {k: np.array(v) for k, v in cols.items()}
    out['cat'] = np.array(cats)
    out['feat'] = s2.feat_matrix(feats)
    return out


def cascade_pred(p0, c0, pm, cm, t_fill, t_m0):
    n = len(p0)
    a0 = p0.copy(); a0[a0 == OTHER] = -1
    s1 = c0 >= LOOK_CONF
    s2m = ~s1 & (cm >= t_fill) & (pm != OTHER)
    s3 = ~s1 & ~s2m & (c0 >= t_m0) & (p0 != OTHER)
    out = np.full(n, -1)
    out[s1] = a0[s1]; out[s2m] = pm[s2m]; out[s3] = p0[s3]
    step = np.where(s1, 1, np.where(s2m, 2, np.where(s3, 3, 0)))
    return out, step


def boot_prec(gold, p, groups, draws=1000, seed=5) -> dict:
    rng = np.random.default_rng(seed)
    ug, inv = np.unique(groups, return_inverse=True)
    cov = p >= 0
    c = np.bincount(inv, weights=cov.astype(float), minlength=len(ug))
    o = np.bincount(inv, weights=(cov & (p == gold)).astype(float), minlength=len(ug))
    v = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(ug), len(ug)), minlength=len(ug))
        cs = (c * w).sum()
        if cs:
            v.append((o * w).sum() / cs)
    lo, hi = np.percentile(v, [2.5, 97.5])
    return dict(lo=round(float(lo), 4), hi=round(float(hi), 4))


def breakdown(gold, p, step) -> dict:
    d = {}
    for k in (1, 2, 3):
        c = (step == k) & (p >= 0)
        d[f'step{k}'] = dict(rows=int(c.sum()), coverage=round(float(c.sum() / len(gold)), 4) if len(gold) else None,
                             precision=round(float((c & (p == gold)).sum() / c.sum()), 4) if c.sum() else None)
    return d


def score_slice(gold, p0, pc, step, groups, seed) -> dict:
    s0, sc = s2.stats(gold, p0, True), s2.stats(gold, pc, True)
    ok = len(gold) > 0
    return dict(rows=int(len(gold)), M0=s0, cascade=sc, steps=breakdown(gold, pc, step),
                cov_gain_point=round(sc['coverage'] - s0['coverage'], 4) if ok else None,
                diff_boot=s2.boot_diff(gold, p0, pc, groups, draws=1000, seed=seed) if ok else None,
                cascade_prec_boot=boot_prec(gold, pc, groups, 1000, seed + 1) if ok else None)


def cascade() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    FRESH = _fresh()
    OUT_PUB = FRESH / 'eval-cascade'
    OUT_PRIV = s2.PRIV / 'cascade-eval.json'
    t0 = time.time()
    log = lambda *a: print(*a, round(time.time() - t0), 's', flush=True)  # noqa: E731
    z = np.load(E.CACHE / 'priors1.npz', allow_pickle=True)
    P = E.load_public()
    prior = json.loads((E.PUB / 'eval-public.json').read_text(encoding='utf-8'))
    cfg = (prior['hgb']['M2']['chosen']['lr'], prior['hgb']['M2']['chosen']['leaves'])
    allow, hh_keys = set(z['allow'].tolist()), set(z['hh_keys'].tolist())
    F = load_fresh_new(FRESH)
    log('F-new mappable rows', len(F['row_id']))
    train, dev = s2.load_real()
    syn_all = s2.syn_rows(None)
    ev = z['ev_idx']
    keep = np.where(np.isin(P['split'][ev], ['dev', 'test_dc']))[0]      # positions in ev: A_dev + DC
    evi = ev[keep]
    descs, mks = [P['raw_description'][i] for i in evi], [P['mk2'][i] for i in evi]
    dd, dm = [r['raw_description'] for r in dev], [r['mk2'] for r in dev]
    fd, fm = F['raw_description'].tolist(), F['mk2'].tolist()
    inputs = dict(ev=(descs, mks), dev=(dd, dm), F=(fd, fm))
    m0, lk0, _ = E.fit_m(train, syn_all, None)
    S0 = {n: E.score1(m0, lk0, {}, d, k) for n, (d, k) in inputs.items()}
    log('M0 refit')
    m1, lk1, al1 = E.fit_m(train, syn_all, P, None)
    S1 = {n: E.score1(m1, lk1, al1, d, k) for n, (d, k) in inputs.items()}
    log('M1 refit')
    drift = {}
    for tag, S in (('m0', S0), ('m1', S1)):
        zc = E.state(z, f'{tag}_ev')
        drift[tag] = dict(max_abs_P=round(float(np.abs(S['ev']['P'] - zc['P'][keep]).max()), 7),
                          look_eq=bool((S['ev']['look'] == zc['look'][keep]).all()), alook_eq=bool((S['ev']['alook'] == zc['alook'][keep]).all()),
                          syn_eq=bool((S['ev']['syn'] == zc['syn'][keep]).all()))
    log('refit vs cache', drift)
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
    log('M2 full')
    Poof = np.zeros((len(yh), K), np.float32)
    for f in range(5):
        mask = np.ones(len(yall), bool); mask[len(ysyn) + len(ya):] = hfold != f
        ix = np.where(hfold == f)[0]
        Poof[ix] = s2.stage2_proba(fit(mask), Xh[ix])
    log('M2 household folds')

    def m2p(S, feat):
        return s2.stage2_proba(m2, np.hstack([E.prior_matrix1(S), feat]))
    Pev, Pdev, PF = m2p(S1['ev'], P['feat'][evi]), m2p(S1['dev'], z['hh_dev_feat']), m2p(S1['F'], F['feat'])
    cat, split = P['cat'][evi], P['split'][evi]
    seen = P['seen'][evi].astype(bool) | np.array([m in hh_keys for m in mks])
    ad, dcu = np.where(split == 'dev')[0], np.where((split == 'test_dc') & ~seen)[0]
    p0e, c0e = E.pm_pred_conf(S0['ev'], allow, False)
    pme, cme = Pev.argmax(1), Pev.max(1)
    # --- equivalence check
    thr_m2 = E.pick_t(pme[ad], cme[ad], cat[ad])
    thr_m0 = E.pick_t(p0e[ad], c0e[ad], cat[ad])
    dcs = s2.stats(cat[dcu], E.apply_t(pme, cme, thr_m2['t'])[dcu], True)
    pm_ref, pm_dc = prior['a_dev_thresholds']['M2'], prior['public']['DC_unseen']['M2']
    eq = dict(t_new=thr_m2['t'], t_prior=pm_ref['t'], tune_new=thr_m2['tune'], tune_prior=pm_ref['tune'],
              dc_unseen_new=dict(coverage=dcs['coverage'], precision=dcs['precision']),
              dc_unseen_prior=dict(coverage=pm_dc['coverage'], precision=pm_dc['precision']),
              m0_t_new=thr_m0['t'], m0_t_prior=prior['a_dev_thresholds']['M0']['t'], cache_drift=drift)
    eq['d_cov'] = round(abs(dcs['coverage'] - pm_dc['coverage']), 4)
    eq['d_prec'] = round(abs(dcs['precision'] - pm_dc['precision']), 4)
    eq['pass'] = bool(eq['t_new'] == eq['t_prior'] and eq['tune_new'] == eq['tune_prior'] and eq['d_cov'] == 0 and eq['d_prec'] == 0
                      and eq['m0_t_new'] == eq['m0_t_prior'])
    eq['tiny'] = bool(eq['d_cov'] < .002 and eq['d_prec'] < .002 and abs(eq['t_new'] - eq['t_prior']) < .002 and eq['m0_t_new'] == eq['m0_t_prior'])
    log('EQUIVALENCE', json.dumps(eq))
    if not eq['pass'] and not eq['tiny']:
        (FRESH / 'eval-cascade-equiv-fail.json').write_text(json.dumps(eq, indent=1), encoding='utf-8')
        raise SystemExit('equivalence failed')
    # --- t_fill (D2)
    t_m0 = thr_m0['t']
    sel_i = ad[(c0e[ad] < LOOK_CONF) & ~seen[ad]]
    ti = E.pick_t(pme[sel_i], cme[sel_i], cat[sel_i])
    gtr = z['hh_tr_gold']
    p0h, c0h = E.pm_pred_conf(E.state(z, 'm0_hhtr'), allow, False)
    hthr0 = E.pick_t(p0h, c0h, gtr)
    sel_h = np.where(c0h < LOOK_CONF)[0]
    tii = E.pick_t(Poof.argmax(1)[sel_h], Poof.max(1)[sel_h], gtr[sel_h])
    feasible = bool(ti['feasible'] and tii['feasible'])
    t_fill = max(ti['t'], tii['t']) if feasible else .995
    tun = dict(t_i=ti['t'], t_i_feasible=ti['feasible'], t_i_tune=ti['tune'], t_ii=tii['t'], t_ii_feasible=tii['feasible'],
               t_ii_tune=tii['tune'], t_fill=t_fill, feasible=feasible, binding='household' if tii['t'] >= ti['t'] else 'public',
               t_m0_public=t_m0, t_m0_household=hthr0['t'], n_tune_i=int(len(sel_i)), n_tune_ii=int(len(sel_h)))
    log('TUNING', json.dumps(tun))
    # --- score F
    p0f, c0f = E.pm_pred_conf(S0['F'], allow, False)
    pmf, cmf = PF.argmax(1), PF.max(1)
    seenF = F['seen'].astype(bool) | np.array([m in hh_keys for m in F['mk2']])
    pc_f, st_f = cascade_pred(p0f, c0f, pmf, cmf, t_fill, t_m0)
    pb_f = E.apply_t(p0f, c0f, t_m0)
    train_units = set()
    for line in (E.PUB / 'ledgers.jsonl').open(encoding='utf-8'):
        l = json.loads(line)
        if l['source'] == 'A' and l['split_counts'].get('train', 0) > 0:
            train_units.add(l['unit'])
    nounit = np.array([u not in train_units for u in F['unit']])
    slices = {'F_new_unseen': ~seenF, 'F_new_all': np.ones(len(seenF), bool), 'F_new_unseen_no_Atrain_unit': ~seenF & nounit}
    res_f = {}
    for i, (nm, m) in enumerate(slices.items()):
        ix = np.where(m)[0]
        res_f[nm] = score_slice(F['cat'][ix], pb_f[ix], pc_f[ix], st_f[ix], F['payee_group'][ix], 100 + 10 * i)
    counts = dict(f_new_mappable=int(len(seenF)), f_new_unseen=int((~seenF).sum()), payee_groups=int(len(set(F['payee_group']))),
                  mk2_in_atrain=int(F['seen_atrain'].astype(bool).sum()), mk2_in_household=int(sum(m in hh_keys for m in F['mk2'])),
                  seen_pm_syn=int(F['seen_pm_syn'].astype(bool).sum()), seen_pool=int(F['seen_pool'].astype(bool).sum()),
                  step1_conf_ge_998_nonlookup=int(((c0f >= LOOK_CONF) & (S0['F']['look'] < 0) & (S0['F']['syn'] < 0)).sum()),
                  no_atrain_unit_unseen_rows=int(slices['F_new_unseen_no_Atrain_unit'].sum()))
    u = res_f['F_new_unseen']
    g1 = dict(precision_point=u['cascade']['precision'], precision_boot_lo=u['cascade_prec_boot']['lo'],
              cov_gain_lo=u['diff_boot']['coverage_gain']['lo'])
    g1['pass'] = bool(g1['precision_point'] is not None and g1['precision_point'] >= .94 and g1['precision_boot_lo'] >= .90
                      and g1['cov_gain_lo'] >= .10)
    pub = dict(version='cascade-eval-1', equivalence=eq, tuning=tun, f_counts=counts, F=res_f, G1=g1)
    # --- household (private)
    gdv, dk = z['hh_dev_gold'], z['hh_dev_mk2']
    hk_set = set(z['hh_tr_mk2'].tolist())
    seen_dev = np.array([m in hk_set for m in dk])
    p0d, c0d = E.pm_pred_conf(S0['dev'], allow, False)
    pb_h = E.apply_t(p0d, c0d, hthr0['t'])
    pc_h, st_h = cascade_pred(p0d, c0d, Pdev.argmax(1), Pdev.max(1), t_fill, hthr0['t'])
    H = dict(dev_rows=int(len(gdv)), hh_m0_t=hthr0['t'])
    for nm, m in (('all', np.ones(len(gdv), bool)), ('unseen', ~seen_dev)):
        ix = np.where(m)[0]
        H[nm] = score_slice(gdv[ix], pb_h[ix], pc_h[ix], st_h[ix], dk[ix], 200)
    diff = (pc_h >= 0) & (pc_h != pb_h)
    fill_n, fill_ok = int(diff.sum()), int((diff & (pc_h == gdv)).sum())
    H['fill_rows'] = dict(n=fill_n, correct=fill_ok, precision=round(fill_ok / fill_n, 4) if fill_n else None)
    d_all = H['all']
    g2 = dict(fill_rows=fill_n, fill_precision=H['fill_rows']['precision'],
              fill_ok=bool(fill_n >= 30 and H['fill_rows']['precision'] >= .93), insufficient=bool(fill_n < 30),
              all_prec_cascade=d_all['cascade']['precision'], all_prec_m0=d_all['M0']['precision'],
              all_prec_ok=bool(d_all['cascade']['precision'] is not None and d_all['cascade']['precision'] >= d_all['M0']['precision'] - .005))
    g2['pass'] = bool(g2['fill_ok'] and g2['all_prec_ok'])
    H['G2'] = g2
    pub['G2_pass'] = g2['pass']
    pub['adopt_cascade'] = bool(g1['pass'] and g2['pass'] and feasible)
    pub['runtime_seconds'] = round(time.time() - t0)
    OUT_PUB.with_suffix('.json').write_text(json.dumps(pub, indent=1), encoding='utf-8')
    OUT_PUB.with_suffix('.md').write_text(render_md(pub), encoding='utf-8')
    OUT_PRIV.parent.mkdir(parents=True, exist_ok=True)
    OUT_PRIV.write_text(json.dumps(dict(household=H, tuning=tun, G1=g1, G2=g2, adopt=pub['adopt_cascade']), indent=1), encoding='utf-8')
    log('DONE')
    print(json.dumps(dict(counts=counts, G1=g1, G2=g2, adopt=pub['adopt_cascade'])))
    for nm, r in res_f.items():
        print(nm, json.dumps(r))
    for nm in ('all', 'unseen'):
        print('HH', nm, json.dumps(H[nm]))
    print('HH fill', H['fill_rows'])


def render_md(p: dict) -> str:
    t = p['tuning']
    L = ['# Cascade C on fresh Delaware F (public aggregate)', '', f"Equivalence: pass={p['equivalence']['pass']} (tiny={p['equivalence']['tiny']})", '',
         f"t_i={t['t_i']} (feasible {t['t_i_feasible']}), t_ii={t['t_ii']} (feasible {t['t_ii_feasible']}), t_fill={t['t_fill']}, binding={t['binding']}",
         '', '| slice | rows | M0 cov | M0 prec | cascade cov | cascade prec (CI) | cov gain (CI) | step1/2/3 cov |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for nm, r in p['F'].items():
        d, g = r['diff_boot'], r['cascade_prec_boot']
        st = '/'.join(str(r['steps'][f'step{k}']['coverage']) for k in (1, 2, 3))
        L.append(f"| {nm} | {r['rows']} | {r['M0']['coverage']} | {r['M0']['precision']} | {r['cascade']['coverage']} | {r['cascade']['precision']} [{g['lo']}, {g['hi']}] | "
                 f"{r['cov_gain_point']} [{d['coverage_gain']['lo']}, {d['coverage_gain']['hi']}] | {st} |")
    L += ['', f"G1: {json.dumps(p['G1'])}", f"G2 (household; details private): pass={p['G2_pass']}", f"Adopt cascade: {p['adopt_cascade']}",
          '', f"F counts: {json.dumps(p['f_counts'])}"]
    return '\n'.join(L) + '\n'
