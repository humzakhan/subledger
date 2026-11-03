"""rc1 artifacts (plan 2026-11-02-rc1-train-and-bench, step 1).

Usage: python train_rc1.py {household,household-full,business,matcher}
Writes F:/projects/finance-models-data/private/lab/models/rc1/<name>/{artifact, manifest.json}. Stdout is counts/aggregates only.
Artifacts are private (D-009): household rows and Claude-policy labels feed them.
"""
from __future__ import annotations

import argparse
import builtins
import hashlib
import io
import json
import pickle
import platform
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'src'))
DATA = Path('F:/projects/finance-models-data')
RC1 = DATA / 'private/lab/release/rc1'
HH_ROWS = RC1 / 'categorizer/household_rows.jsonl'
GOLD = DATA / 'private/lab/v7/matchgold/match-gold.json'
OUT = DATA / 'private/lab/models/rc1'
PLAN_COMMIT = '1ccc5f5'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def jl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def libs() -> dict:
    out = {'python': platform.python_version()}
    for m in ('numpy', 'sklearn', 'scipy', 'pandas'):
        try:
            out[m] = __import__(m).__version__
        except Exception:
            pass
    return out


def git_head() -> str:
    return subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()


def jdefault(o):
    return o.item() if hasattr(o, 'item') else str(o)


def write_manifest(name: str, artifact: Path, inputs: list[Path], code: list[Path], extra: dict) -> dict:
    fwd = lambda p: str(p).replace('\\', '/')
    man = {'name': name, 'private': True, 'policy': 'D-009: local only, derived from household rows and Claude-policy labels',
           'artifact': {artifact.name: {'sha256': sha(artifact), 'bytes': artifact.stat().st_size}},
           'inputs_sha256': {fwd(p): sha(p) for p in sorted(set(inputs), key=str)},
           'plan_commit': PLAN_COMMIT, 'checkout_head': git_head(),
           'code_sha256': {fwd(p.relative_to(ROOT)): sha(p) for p in code}, 'libraries': libs(), **extra}
    (artifact.parent / 'manifest.json').write_text(json.dumps(man, indent=1, default=jdefault), encoding='utf-8')
    return man


def household(full: bool) -> None:
    import household_cat as hc
    rows = jl(HH_ROWS)
    fit = [r for r in rows if r['split'] == 'train' or (full and r['split'] == 'dev')]
    dev = [r for r in rows if r['split'] == 'dev']
    name = 'household-cat-rc1-full' if full else 'household-cat-rc1'
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    m = hc.HouseholdCat(fit)
    art = d / 'model.pkl'
    art.write_bytes(pickle.dumps(m, protocol=4))
    re = pickle.loads(art.read_bytes())
    p0, p1 = m.predict(dev), re.predict(dev)
    key = lambda ps: [(a['label'], a['conf'], a['source']) for a in ps]
    reload_ok = key(p0) == key(p1)
    chk = {'reload_equal': reload_ok, 'fit_rows': len(fit), 'fit_statements': len({r['statement_id'] for r in fit})}
    if not full:
        sys.path.insert(0, str(ROOT / 'experiments/v5'))
        import numpy as np
        import realfull_cat as rf
        train = [r for r in rows if r['split'] == 'train']
        # Models also fits an e5-input LR on vec[id]; zero vectors leave arm a unaffected.
        recs = rf.Models(train, {r['id']: np.zeros(2) for r in rows}, None).score(dev)
        pa = [rf.predict(rec, 'a', hc.THRESHOLD)[0] for rec in recs]
        eq = pa == [a['label'] for a in p0]
        n = len(dev)
        cov = sum(a['label'] is not None for a in p0)
        ok = sum(a['label'] == r['gold'] for a, r in zip(p0, dev) if a['label'] is not None)
        chk.update(equal_to_realfull_arm_a=eq, dev_rows=n, dev_covered=cov, dev_correct=ok, dev_coverage=round(cov / n, 3), dev_precision=round(ok / cov, 3))
        assert eq, 'predictions differ from Models arm a'
    assert reload_ok, 'reload mismatch'
    write_manifest(name, art, [HH_ROWS], [HERE / 'household_cat.py', HERE / 'train_rc1.py', ROOT / 'experiments/v5/realfull_cat.py'],
                   {'threshold': hc.THRESHOLD, 'fit': 'train+dev' if full else 'train', 'checks': chk,
                    'load': 'pickle; needs experiments/release on sys.path (module household_cat)'})
    print(name, json.dumps(chk))


def matcher() -> None:
    import matcher_rule as mr
    rows = jl(HH_ROWS)
    d = OUT / 'matcher-rc1'
    d.mkdir(parents=True, exist_ok=True)
    art = d / 'params.json'
    art.write_text(json.dumps(mr.PARAMS, indent=1, sort_keys=True), encoding='utf-8')
    p = json.loads(art.read_text(encoding='utf-8'))
    gold = json.loads(GOLD.read_text(encoding='utf-8'))
    g = {tuple(sorted(x[:2])) for x in gold['gated']}
    chk = {}
    for v in p['variants']:
        a = mr.match(rows, v, p['max_lag_days'])
        b = mr.match(list(reversed(rows)), v)
        tp = len(set(a) & g)
        chk[v] = {'reload_equal': a == b, 'order_independent': a == b, 'pred': len(a), 'gold': len(g), 'tp': tp, 'fp': len(a) - tp, 'fn': len(g) - tp}
    write_manifest('matcher-rc1', art, [HH_ROWS, GOLD], [HERE / 'matcher_rule.py', HERE / 'train_rc1.py'],
                   {'params': p, 'checks': chk, 'fitting': 'none (D-012)'})
    print('matcher-rc1', json.dumps(chk))


def business() -> None:
    sys.path.insert(0, str(ROOT / 'experiments/public_ledgers'))
    opened: set[str] = set()
    real_open, real_io = builtins.open, io.open

    def track(fn):
        def w(file, *a, **k):
            mode = a[0] if a else k.get('mode', 'r')
            if isinstance(file, (str, Path)) and 'r' in str(mode) and '+' not in str(mode):
                opened.add(str(Path(file).resolve()).replace('\\', '/'))
            return fn(file, *a, **k)
        return w
    builtins.open, io.open = track(real_open), track(real_io)
    t0 = time.time()
    try:
        import numpy as np
        import evaluate as E
        import tiers_eval as T
        log = lambda *a: print(*a, flush=True)
        M = T.refit(E, log)
        look, info = T.build_b1(E, T.f2_units(), E.CI['Other'])
    finally:
        builtins.open, io.open = real_open, real_io
    d = OUT / 'business-cat-rc1'
    d.mkdir(parents=True, exist_ok=True)
    art = d / 'model.pkl'
    cfg = dict(m=6, n_min=40, t_review=T.T_REVIEW, look_conf=T.LOOK_CONF, hh_weight=E.HH_WEIGHT, b1_support=T.B1_SUPPORT,
               b1_purity=T.B1_PURITY, gate='B0', d011=True)
    payload = dict(version='business-cat-rc1', m=M, b1_lookup=look, b1_info=info, config=cfg, cats=E.CATS)
    art.write_bytes(pickle.dumps(payload, protocol=4))
    re = pickle.loads(art.read_bytes())
    # reload check: M1 scores and M2 probabilities on household train descriptors equal the in-memory fit
    train, _ = E.s2.load_real()
    ds, ks = [r['raw_description'] for r in train], [r['mk2'] for r in train]
    res = {}
    for tag, mm in (('mem', M), ('reload', re['m'])):
        S1 = E.score1(mm['m1'], mm['lk1'], mm['al1'], ds, ks)
        pri = E.prior_matrix1(S1)
        w = mm['m2'].n_features_in_ - pri.shape[1]
        res[tag] = (S1['P'], E.s2.stage2_proba(mm['m2'], np.hstack([pri, np.zeros((len(ds), w), np.float32)])))
    chk = {'reload_equal': bool(np.array_equal(res['mem'][0], res['reload'][0]) and np.array_equal(res['mem'][1], res['reload'][1])),
           'equivalence': M['eq'], 'b1_keys': len(look), 'allow': len(M['allow']), 'hh_keys': len(M['hh_keys']), 'runtime_s': round(time.time() - t0)}
    assert chk['reload_equal'], 'reload mismatch'
    prefix = str(DATA).replace('\\', '/')
    files = sorted(Path(p) for p in opened if p.startswith(prefix) and Path(p).is_file() and 'private/lab/models/rc1' not in p)
    code = [HERE / 'train_rc1.py'] + [ROOT / 'experiments' / s for s in (
        'public_ledgers/tiers_eval.py', 'public_ledgers/evaluate.py', 'v7/stage2.py', 'v7/ledger_features.py', 'v6/train_v6.py', 'v5/realfull_cat2.py')]
    write_manifest('business-cat-rc1', art, files + [HH_ROWS], code,
                   {'checks': chk, 'config': cfg, 'repackaged_from_existing_fit': True, 'inputs_read_count': len(files),
                    'load': 'pickle; needs experiments/{public_ledgers,v7,v6,v5} and src on sys.path'})
    print('business-cat-rc1', json.dumps(chk, default=jdefault), 'inputs', len(files))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('which', choices=['household', 'household-full', 'business', 'matcher'])
    w = ap.parse_args().which
    {'household': lambda: household(False), 'household-full': lambda: household(True), 'business': business, 'matcher': matcher}[w]()
