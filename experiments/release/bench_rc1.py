"""rc1 not-fresh benchmark (plan 2026-11-02-rc1-train-and-bench, step 2). Every number is NOT FRESH: dev/F2/work split were used for selection.

Usage: python bench_rc1.py
Loads the packaged rc1 artifacts (not the in-memory fits), scores them, checks gate G1, and writes
  F:/projects/finance-models-data/private/lab/bench/rc1/not-fresh.json  and  reports/rc1-not-fresh.md (counts and aggregates only).
Stdout is aggregates only. Exit code 1 if any G1 check fails (never re-tune).
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'experiments/public_ledgers'))
DATA = Path('F:/projects/finance-models-data')
MODELS = DATA / 'private/lab/models/rc1'
HH_ROWS = DATA / 'private/lab/release/rc1/categorizer/household_rows.jsonl'
PAIR_ROWS = DATA / 'private/lab/v5/realfull/pair-rows.jsonl'
GOLD = DATA / 'private/lab/v7/matchgold/match-gold.json'
PRIOR_GATE = DATA / 'v7/public_ledgers/fresh2/tiers-lookupgate.json'
OUT_JSON = DATA / 'private/lab/bench/rc1/not-fresh.json'
OUT_MD = ROOT / 'reports/rc1-not-fresh.md'
LABEL = 'not fresh: used for selection'


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]


def cp(k: int, n: int, alpha: float = .05) -> list[float | None]:
    """Clopper-Pearson two-sided interval."""
    from scipy.stats import beta
    if n == 0:
        return [None, None]
    lo = 0. if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1. if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def rate(k: int, n: int) -> dict:
    return {'k': k, 'n': n, 'rate': round(k / n, 4) if n else None, 'cp95': cp(k, n)}


def household() -> dict:
    import household_cat  # noqa: F401  (pickle needs the module)
    m = pickle.loads((MODELS / 'household-cat-rc1/model.pkl').read_bytes())
    dev = [r for r in jl(HH_ROWS) if r['split'] == 'dev']
    pr = m.predict(dev)
    out = {'label': LABEL, 'rows': len(dev)}
    for name, sel in (('all', lambda r, p: True), ('seen', lambda r, p: p['seen']), ('unseen', lambda r, p: not p['seen'])):
        idx = [i for i, (r, p) in enumerate(zip(dev, pr)) if sel(r, p)]
        cov = [i for i in idx if pr[i]['label'] is not None]
        ok = [i for i in cov if pr[i]['label'] == dev[i]['gold']]
        out[name] = {'coverage': rate(len(cov), len(idx)), 'precision': rate(len(ok), len(cov))}
    return out


def business() -> dict:
    import numpy as np
    import evaluate as E
    import tiers_eval as T
    s2 = E.s2
    art = pickle.loads((MODELS / 'business-cat-rc1/model.pkl').read_bytes())
    M, cfg, b1map = art['m'], art['config'], art['b1_lookup']
    other = E.CI['Other']
    grid = np.array(E.thresholds_grid())
    names = (s2.CAD, s2.CTX, s2.ATYPES)
    t0 = time.time()
    D = T.finalize(T.load_set(T.F2, 'F2', 'A', 1, E, False))
    D['seen'] = D['seen'] | np.array([k in M['hh_keys'] for k in D['mk2']])
    S = T.score_rows(M, E, D, T.prefix_features(D, names))
    b1 = np.array([b1map.get(k, -1) if k else -1 for k in D['mk2']], np.int64)
    win = T.window_masks(D, cfg['m'])['m7_12']
    sls = T.slices_of(D, cfg['m'])
    runs = {}
    for gate in ('none', 'B0', 'B1'):
        R = T.simulate(D, S, cfg['m'], cfg['n_min'], other, grid, d011=True, gate=gate, b1=b1)
        runs[f'd011+{gate}'] = {sn: T.summ(D, S, R, sm & win, with_boot=True) for sn, sm in sls.items()}
    allB0 = runs['d011+B0']['all']
    # row-level Clopper-Pearson (rows are correlated within clients; the cluster bootstrap above is the primary interval)
    sil, rv = allB0['silent'], allB0['review']
    ask = allB0['ask']
    n_ok_sil = int(round(sil['precision'] * sil['rows']))
    n_ok_rv = int(round(rv['precision'] * rv['rows']))
    cpb = {'silent_precision': rate(n_ok_sil, sil['rows']), 'review_precision': rate(n_ok_rv, rv['rows']),
           'ask_top3': rate(int(round(ask['top3'] * ask['rows'])), ask['rows'])}
    return {'label': LABEL, 'window': 'months 7..12, F2 (spent test)', 'equivalence': M['eq'], 'frozen': cfg, 'rows': dict(total=D['n'], scored=int(D['scored'].sum()), clients=len(D['clients'])),
            'runs': T.tier_json(runs), 'cp_row_level_B0': cpb, 'runtime_seconds': round(time.time() - t0)}


def matcher() -> dict:
    import matcher_rule as mr
    hh = {r['id']: r for r in jl(HH_ROWS)}
    rows = list(hh.values())
    ordered = [hh[r['id']] for r in jl(PAIR_ROWS)]
    gold = {tuple(sorted(x[:2])) for x in json.loads(GOLD.read_text(encoding='utf-8'))['gated']}
    dev_ids = {r['id'] for r in rows if r['split'] == 'dev'}
    out = {'label': LABEL, 'gold_sha_prefix': '124f421c'}
    preds = {v: set(mr.match(rows, v)) for v in mr.VARIANTS}
    preds['order_dependent_superseded'] = set(mr.match_order_dependent(ordered))
    for v, pred in preds.items():
        out[v] = {}
        for name, keep in (('all_work_rows', lambda p: True), ('dev', lambda p: p[0] in dev_ids or p[1] in dev_ids)):
            P, G = {p for p in pred if keep(p)}, {g for g in gold if keep(g)}
            tp = len(P & G)
            out[v][name] = {'pred': len(P), 'gold': len(G), 'tp': tp, 'fp': len(P - G), 'fn': len(G - P), 'precision': rate(tp, len(P)), 'recall': rate(tp, len(G))}
    return out


def g1(res: dict) -> dict:
    h, b, mt = res['household'], res['business'], res['matcher']
    ba, prior = b['runs']['d011+B0']['all'], json.loads(PRIOR_GATE.read_text(encoding='utf-8'))['runs']['d011+B0']['all']
    near = lambda x, e: x is not None and abs(round(x, 3) - e) < 1e-9
    checks = {
        'household_dev_coverage_0.580': near(h['all']['coverage']['rate'], .58),
        'household_dev_precision_0.996': near(h['all']['precision']['rate'], .996),
        'household_276_275_of_476': (h['all']['coverage']['k'], h['all']['precision']['k'], h['rows']) == (276, 275, 476),
        'business_refit_eq_pass': bool(b['equivalence']['pass']),
        'business_B0_silent_0.623_at_0.9987': near(ba['silent']['share'], .623) and abs(ba['silent']['precision'] - .9987) < 5e-5,
        'business_B0_review_0.248_at_0.970': near(ba['review']['share'], .248) and near(ba['review']['precision'], .970),
        'business_B0_ask_top3_0.879': near(ba['ask']['top3'], .879),
        'business_B0_equals_prior_counts': all(ba[k]['rows'] == prior[k]['rows'] for k in ('silent', 'review', 'ask', 'tier1')),
        'matcher_26_of_26_0fp_order_dependent_superseded': (lambda m: (m['tp'], m['pred'], m['fp'], m['fn']) == (26, 26, 0, 0))(mt['order_dependent_superseded']['all_work_rows']),
    }
    checks['all_pass'] = all(checks.values())
    return checks


def md(res: dict, gate: dict) -> str:
    h, b, mt = res['household'], res['business'], res['matcher']
    L = [f'# rc1 not-fresh benchmark ({LABEL})', '',
         'Counts and aggregates only. Every table below is **not fresh**: the household dev split, F2 and the work-split matcher gold were used for',
         'selection or tuning. Artifacts: `household-cat-rc1`, `business-cat-rc1` (D-011 + B0), `matcher-rc1`; see their manifests under `private/lab/models/rc1/`.',
         '', f'## Household categorizer, dev (476 rows) - {LABEL}', '', '| slice | coverage | CP95 | precision | CP95 |', '| --- | --- | --- | --- | --- |']
    for s in ('all', 'seen', 'unseen'):
        c, p = h[s]['coverage'], h[s]['precision']
        L.append(f"| {s} | {c['k']}/{c['n']} = {c['rate']} | {c['cp95']} | {p['k']}/{p['n']} = {p['rate']} | {p['cp95']} |")
    L += ['', f'## Business categorizer, F2 months 7-12, D-011 - {LABEL}', '',
          f"Refit equivalence pass: {b['equivalence']['pass']}. Cells are share / precision; cluster-bootstrap 95% in brackets (silent, review).", '',
          '| run | slice | rows | memory | lookup | review | silent | ask share / top3 |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
    f = lambda x: f"{x['share']}/{x['precision']}" if x.get('rows') else '0/-'
    for key, r in b['runs'].items():
        for sn in ('all', 'new_unseen'):
            x = r[sn]
            L.append(f"| {key} | {sn} | {x['rows']} | {f(x['tier1'])} | {f(x['tier2'])} | {f(x['review'])} [{x['review']['boot']['lo']}, {x['review']['boot']['hi']}] | "
                     f"{f(x['silent'])} [{x['silent']['boot']['lo']}, {x['silent']['boot']['hi']}] | {x['ask']['share']}/{x['ask']['top3']} |")
    L += ['', f"Row-level Clopper-Pearson (B0, all; rows are correlated within clients, so the bootstrap is primary): {json.dumps(b['cp_row_level_B0'])}", '',
          f'## Matcher rule on the work split - {LABEL}', '', 'Variants are order-independent. The pair-rows-order line is order-dependent and superseded: it only reproduced 26/26 under one input order.', '',
          '| variant | set | pred | gold | TP | FP | FN | precision CP95 lb | recall CP95 lb |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for v in ('tiebreak', 'abstain', 'order_dependent_superseded'):
        for s_ in ('all_work_rows', 'dev'):
            m = mt[v][s_]
            L.append(f"| {v.replace('_', ' ')} | {s_} | {m['pred']} | {m['gold']} | {m['tp']} | {m['fp']} | {m['fn']} | {m['precision']['cp95'][0]} | {m['recall']['cp95'][0]} |")
    L += [
          '', '## Gate G1', '', '| check | result |', '| --- | --- |'] + [f'| {k} | {v} |' for k, v in gate.items()]
    return '\n'.join(L) + '\n'


def main() -> int:
    t0 = time.time()
    res = {'household': household(), 'matcher': matcher()}
    print('household', json.dumps({s: res['household'][s] for s in ('all',)}), flush=True)
    print('matcher', json.dumps({v: {k: res['matcher'][v]['all_work_rows'][k] for k in ('pred', 'tp', 'fp', 'fn')} for v in ('tiebreak', 'abstain', 'order_dependent_superseded')}), flush=True)
    res['business'] = business()
    ba = res['business']['runs']['d011+B0']['all']
    print('business B0', json.dumps({k: ba[k] for k in ('silent', 'review', 'ask')}), flush=True)
    gate = g1(res)
    res['G1'] = gate
    res['runtime_seconds'] = round(time.time() - t0)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(res, indent=1), encoding='utf-8')
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(md(res, gate), encoding='utf-8')
    print('G1', json.dumps(gate))
    return 0 if gate['all_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
