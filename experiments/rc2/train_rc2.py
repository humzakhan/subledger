"""rc2 final artifacts: household-cat-rc2 (chosen arm) and matcher-rc2 (rule + optional LightGBM ranking). Aggregates only.

Reads the frozen CV/dev reports (private/lab/rc2/cv), applies the section 7 gates, fits, saves under private/lab/models/rc2/ with
manifests, and checks reload equality. The train-only fit must reproduce the frozen dev predictions exactly before the train+dev
product fit is saved (equivalence). Run: uv run --quiet --extra lab-train --with holidays --with pandas python experiments/rc2/train_rc2.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import pickle
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/rc2'))
import cat_arms as ca  # noqa: E402
import household_cat2 as hc2  # noqa: E402
import matcher_m2 as mm  # noqa: E402

CV = ca.OUTDIR
MODELS = ca.DATA / 'private/lab/models/rc2'


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def libs() -> dict:
    import numpy, scipy, sklearn
    out = {'python': sys.version.split()[0], 'numpy': numpy.__version__, 'sklearn': sklearn.__version__, 'scipy': scipy.__version__}
    try:
        import lightgbm
        out['lightgbm'] = lightgbm.__version__
    except ImportError:
        pass
    return out


def head() -> str:
    return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def choose() -> tuple[str | None, dict]:
    """Safety criteria (frozen): CV CP lower >= .93 pooled; dev precision >= .95; dev unseen silent precision >= .90; paired dev gain
    over the best of A0/A0p > 0 for arms other than A0/A0p. Highest pooled CV coverage among passing arms wins; ties go to the simpler arm."""
    cv = json.loads((CV / 'cv.json').read_text(encoding='utf-8'))
    dv = json.loads((CV / 'dev.json').read_text(encoding='utf-8'))
    why = {}
    for arm in ca.ARMS:
        a, d = cv['arms'][arm], dv['arms'][arm]
        ok = {'cv_cp_lower>=.93': (a['precision_cp_lower95'] or 0) >= .93, 'dev_precision>=.95': (d['all']['precision'] or 0) >= .95,
              'dev_unseen_precision>=.90': (d['unseen']['precision'] or 0) >= .90}
        if arm not in ('A0', 'A0p'):  # new levers must beat max(A0, A0p) (G3): CV rows + group-weighted, dev all + unseen, point gain > 0
            g, h = cv['gains'][arm], dv['gains'][arm]
            ok['cv_gain_rows>0'] = g['vs_max_A0_A0p_rows']['gain'] > 0
            ok['cv_gain_group_weighted>0'] = g['vs_max_A0_A0p_group_weighted']['gain'] > 0
            ok['dev_gain_all>0'] = h['all']['gain'] > 0
            ok['dev_gain_unseen>0'] = h['unseen']['gain'] > 0
        why[arm] = ok
    passing = [a for a in ca.ARMS if all(why[a].values())]
    best = max(passing, key=lambda n: (cv['arms'][n]['coverage'], -list(ca.ARMS).index(n))) if passing else None
    return best, why


def household(arm: str) -> dict:
    ca._init()
    train, dev, ex = ca._S['train'], ca._S['dev'], ca._S['ex']
    fr = json.loads((CV / 'dev-frozen.json').read_text(encoding='utf-8'))['frozen'][arm]
    cfg, p = tuple(fr['cfg']), fr['p']
    key = ca.ARMS[arm][1]
    syn_tbl = ex['lookup' if key == 'syn' else 'lookup_nl'] if key else {}
    pl_table = {k: tuple(v) for k, v in ca._S['pl'].items()}

    def build(rows):
        m = ca.v6.ModelX(rows, 'aG', ca.extra(cfg))
        return hc2.HouseholdCat2(m, syn_tbl, set(p['syn']), pl_table, set(p['pl']), p['s'], p['t'], arm, cfg)
    tr_only = build(train)
    pred = tr_only.predict(dev)
    frozen = {r['id']: r['pred'] for r in json.loads((CV / 'dev-preds.json').read_text(encoding='utf-8'))[arm]}
    eq = all(frozen[r['id']] == q['label'] for r, q in zip(dev, pred))
    full = build(train + dev)
    out = MODELS / 'household-cat-rc2'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'model.pkl').write_bytes(pickle.dumps(full))
    back = pickle.loads((out / 'model.pkl').read_bytes())
    sample = train + dev
    reload_eq = [q['label'] for q in full.predict(sample)] == [q['label'] for q in back.predict(sample)]
    man = {'name': 'household-cat-rc2', 'private': True, 'policy': 'D-009: local only, derived from household rows and Claude-policy labels',
           'arm': arm, 'cfg': list(cfg), 'threshold': p['t'], 'places_score_cut': p['s'], 'syn_gate_categories': len(p['syn']), 'places_gate_categories': len(p['pl']),
           'fit': 'train+dev with train-only CV thresholds/gates (rc1 precedent)',
           'artifact': {'model.pkl': {'sha256': sha(out / 'model.pkl'), 'bytes': (out / 'model.pkl').stat().st_size}},
           'inputs_sha256': {'household_rows': sha(ca.ROWS), 'syn_rows': sha(ca.SYN), 'places_feat': sha(ca.RC2 / 'places-feat.jsonl'),
                             'v7_text': sha(ca.RC2 / 'v7-text.jsonl'), 'dev_frozen': sha(CV / 'dev-frozen.json')},
           'checkout_head': head(), 'libraries': libs(),
           'checks': {'equal_to_frozen_dev_predictions': eq, 'reload_equal': reload_eq, 'fit_rows': len(train) + len(dev)},
           'places_runtime_note': 'places tier needs places_fn (read-only places database) for keys unseen at fit time' if p['pl'] else 'no places tier'}
    (out / 'manifest.json').write_text(json.dumps(man, indent=1, sort_keys=True), encoding='utf-8')
    return {'arm': arm, 'equal_to_frozen_dev': eq, 'reload_equal': reload_eq, 'manifest_sha256': sha(out / 'manifest.json')[:16], 'places_tier': bool(p['pl'])}


def matcher() -> dict:
    cvm = json.loads((mm.OUT / 'm2-cv.json').read_text(encoding='utf-8'))
    t2 = cvm['metric2_tie_groups']
    ship_rank = (t2['ranking_correct'] >= t2['tiebreak_correct'] and all(v['fp'] == 0 for v in cvm['metric1_preselected'].values())
                 and cvm['order_invariance']['identical'] == 20)
    out = MODELS / 'matcher-rc2'
    out.mkdir(parents=True, exist_ok=True)
    info: dict = {'ship_ranking': bool(ship_rank)}
    if ship_rank:
        rows = mm.jl(mm.HH)
        by_id = {r['id']: r for r in rows}
        gold = {tuple(sorted(x[:2])) for x in json.loads(mm.GOLD.read_text(encoding='utf-8'))['gated']}
        cands = mm.candidates(rows)
        mm.comp_features(cands)
        for c in cands:
            c['y'] = int((c['a'], c['b']) in gold)
        xr = mm.feats(by_id, cands)
        sp = random.Random(7).sample(mm.jl(mm.SYN / 'pairs.jsonl'), mm.N_SYN)
        need = {p['left'] for p in sp} | {p['right'] for p in sp}
        legs = {r['id']: r for r in mm.jl(mm.SYN / 'leg_rows.jsonl') if r['id'] in need}
        xs = mm.m1.featurize([(mm.m1.endpoint(legs[p['left']]), mm.m1.endpoint(legs[p['right']])) for p in sp])
        ys = [p['label'] for p in sp]
        model, cols, lev = mm.fit(xs + xr, ys + [c['y'] for c in cands], [1.] * len(xs) + [mm.REAL_W] * len(cands))
        p1 = mm.proba(model, cols, lev, xr)
        blob = pickle.dumps({'model': model, 'cols': list(cols), 'levels': lev, 'params': mm.PARAMS, 'real_weight': mm.REAL_W, 'n_syn': mm.N_SYN})
        (out / 'model.pkl').write_bytes(blob)
        b = pickle.loads(blob)
        info['reload_equal'] = mm.proba(b['model'], b['cols'], b['levels'], xr) == p1
        info['fit_candidates'] = len(cands)
    man = {'name': 'matcher-rc2', 'private': True, 'policy': 'D-009 (gold is model-labelled, real-derived)',
           'contract': 'preselect = rule-unique AND p >= 0.5, awaiting user confirmation (D-012); equal-lag ties: ranking if ship_ranking else shown together',
           'rule_params_version': mm.mr.PARAMS['version'], 'rule_sha256': sha(ROOT / 'experiments/release/matcher_rule.py'), 'ranking': info,
           'cv_report_sha256': sha(mm.OUT / 'm2-cv.json'),
           'artifact': {'model.pkl': {'sha256': sha(out / 'model.pkl')}} if ship_rank else {},
           'checkout_head': head(), 'libraries': libs()}
    (out / 'manifest.json').write_text(json.dumps(man, indent=1, sort_keys=True), encoding='utf-8')
    return info | {'manifest_sha256': sha(out / 'manifest.json')[:16]}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    res: dict = {}
    if which in ('all', 'household'):
        best, why = choose()
        res['household_selection'] = {'best': best, 'criteria': why}
        (CV / 'selection.json').write_text(json.dumps(res['household_selection'], indent=1), encoding='utf-8')
        if best:
            res['household'] = household(best)
    if which in ('all', 'matcher'):
        res['matcher'] = matcher()
    print(json.dumps(res))


if __name__ == '__main__':
    main()
