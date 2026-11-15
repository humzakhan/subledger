"""rc3 harness: burden metric (D1), grouped CV (G1 + tune), forward-chained replay (D2), cluster bootstrap, baselines (D3), lever hook.

Local, private: reads private/lab/rc3/pool.jsonl + split.json (G1 mode reads the rc2 train rows through experiments/rc2/cat_arms).
Stdout and reports hold counts and metrics only; per-row records stay under private/lab/rc3/.
Run: uv run --quiet --extra lab-train python experiments/rc3/harness.py --mode g1|baseline|confirm1|levers|h0 [--workers 20] [--levers] [--outdir DIR]
  g1        G1 reproduction on the 1,294 rc2 rows (unchanged)
  baseline  S0 step 4 on TUNE rows only: grouped-by-mk2 CV, forward-chained warm replay (memory-only + rc2 method), month-1 cold start
  confirm1  CONFIRM USE 1: rc2-method warm replay over the full timeline, aggregates for confirm rows; refuses without a matching ticket
  levers    paired base vs experiments/rc3/levers.py on tune (same folds / replay), merchant-cluster bootstrap 90% CI of the coverage delta
  h0        H0 harness (plan 2026-11-15-rc3-v3 step 6.1) on TUNE only: provenance memory, confirmed-only calibration, source split, earlier-only cold start

Leakage rules: memory, model fit and calibration at a replay point use only rows dated earlier than that point's month (memory also updates
inside the month); tune modes never load confirm rows; CV folds are by the ORIGINAL mk2 (`grp`) even when levers re-key rows.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
for p in ('src', 'experiments/rc2', 'experiments/v5', 'experiments/v6'):
    sys.path.insert(0, str(ROOT / p))
import cat_arms as ca  # noqa: E402  (rc2 code, imported not copied)
import realfull_cat2 as c2  # noqa: E402
import train_v6 as v6  # noqa: E402
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402

OUT = ca.DATA / 'private/lab/rc3'
WOUT = OUT  # write directory for per-run artifacts (--outdir); inputs (pool, split, ticketed baselines) always come from OUT
POOL = OUT / 'pool.jsonl'
SPLIT = OUT / 'split.json'
LEVERS_PATH = Path(__file__).resolve().parent / 'levers.py'
SEED = 20261114
CFG = ('M', 1.0, 0.0)  # frozen rc2 A0p configuration (dev-frozen.json); replay re-tunes thresholds/gates only
MIN_PRIOR = 150  # D2: fewer prior rows -> fixed 0.95 raw LR probability, no synthetic gate
FALLBACK_T = 0.95
COSTS = {'top1': 1, 'top3': 2, 'manual': 4, 'silent_wrong': 20}
# levers.apply_rules returns snake_case ids; the pool's gold uses the household taxonomy display names
RULE_CATS = {'credit_card_payment': 'Credit card payment', 'internal_transfer': 'Internal transfer', 'fees_interest': 'Fees & interest',
             'income': 'Income', 'cash_atm': 'Cash & ATM', 'government_taxes': 'Government & taxes'}
BOOT = 1000
_S: dict = {}


# ---------------------------------------------------------------- data


def load_levers():
    spec = importlib.util.spec_from_file_location('rc3_levers', LEVERS_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_pool(scope: str = 'tune', levers: bool = False) -> list[dict]:
    """Usable pool rows of `scope` ('tune' | 'all'). Adds grp (original mk2: folds/bootstrap clusters), sp, m3 (>= 2 prior statements of the
    account in the pool); with levers re-keys mk2 / text through levers.normalize and attaches apply_rules hits."""
    rows = [json.loads(l) for l in POOL.read_text(encoding='utf-8').splitlines() if l.strip()]
    rows = [r for r in rows if r['usable']]
    side = json.loads(SPLIT.read_text(encoding='utf-8'))['rows']
    first: dict = defaultdict(dict)
    for r in rows:
        d = first[r['account']]
        d[r['statement_id']] = min(d.get(r['statement_id'], '9'), r['date'])
    rank = {(a, sid): i for a, d in first.items() for i, (sid, _) in enumerate(sorted(d.items(), key=lambda kv: (kv[1], kv[0])))}
    lv = load_levers() if levers else None
    out = []
    for r in rows:
        r['sp'], r['grp'], r['m3'] = side[r['id']], r['mk2'], rank[(r['account'], r['statement_id'])] >= 2
        if scope == 'tune' and r['sp'] != 'tune':
            continue
        r['rule'] = (None, None)
        if lv is not None:
            raw = r['raw_description']
            view = {k: r[k] for k in ('id', 'raw_description', 'amount', 'raw_amount', 'direction', 'account_type', 'account', 'date', 'month')}
            cat, rid = lv.apply_rules(view)
            if cat is not None and RULE_CATS.get(cat, cat) not in {x['gold'] for x in rows}:
                raise ValueError(f'unknown_rule_category:{cat}')
            r['rule'] = (RULE_CATS.get(cat, cat), rid)
            r['raw_description'] = lv.normalize(raw)
            r['mk2'] = merchant_key_v2(r['raw_description'])
        out.append(r)
    return out


def ask_cost(gold: str, top3: list[str]) -> int:
    """D1 ask cost: 1 if gold is the top suggestion, 2 if at rank 2-3, else 4 (manual pick; memory-only asks have no suggestions)."""
    if top3 and gold == top3[0]:
        return COSTS['top1']
    return COSTS['top3'] if gold in top3[1:3] else COSTS['manual']


# ---------------------------------------------------------------- workers (process pool)


def _winit(mode: str = 'rc2', rows: list[dict] | None = None, levers: bool = False) -> None:
    import os
    os.environ['OMP_NUM_THREADS'] = '1'
    ca._init()  # rc2 household train rows + synthetic extras (unchanged rc2 state)
    syn = v6.load_syn(ca.SYN, None)
    if mode == 'pool':
        if levers:
            lv = load_levers()
            for r in syn:
                r['raw_description'] = lv.normalize(r['raw_description'])
        ca._S['train'] = rows  # extras (class weights) from the SAME scoped rows only
        ca._S['ex'] = v6.build_extras(syn, rows)
    _S['syn_m'] = [(r['raw_description'], r['category']) for r in syn]
    _S['syn_cnt'] = Counter(r['category'] for r in syn)
    _S['syn_lookup'] = ca._S['ex']['lookup']


def m_extra(train: list[dict], wm: float) -> list[tuple]:
    """Class-balanced synthetic rows weighted from the real label mix of `train` (same rule as v6.build_extras)."""
    n = max(len(train), 1)
    real = Counter(r['gold'] for r in train)
    ns = sum(_S['syn_cnt'].values())
    cw = {c: (max(real.get(c, 0), .5) / n) / (k / ns) for c, k in _S['syn_cnt'].items()}
    mean = sum(cw[c] for _, c in _S['syn_m']) / ns
    return [(t, c, wm * cw[c] / mean) for t, c in _S['syn_m']]


def _lr_rows(model, rows: list[dict]) -> list[dict]:
    p = model.lr.predict_proba(model.tf.transform([r['raw_description'].lower() for r in rows]))
    out = []
    for i, r in enumerate(rows):
        order = p[i].argsort()[::-1]
        out.append({'id': r['id'], 'mk2': r['mk2'], 'gold': r.get('gold'), 'syn': _S['syn_lookup'].get(r['mk2']), 'abstain': False,
                    'look': None, 'plc': None, 'pls': 0., 'm': (str(model.lr.classes_[order[0]]), float(p[i][order[0]])),
                    'top3': [str(model.lr.classes_[j]) for j in order[:3]]})
    return out


def _cv_job(args: tuple):
    """One CV fit (outer fold f, or inner fold j of f) on the process's training rows; folds by `key` field with salts (`gk` groups inner folds)."""
    cfg, f, j, key, outer_salt, inner_salt, gk = args
    train = ca._S['train']
    sub = [r for r in train if c2.fold_of(r[key], 5, outer_salt) != f]
    if j is None:
        tr, held = sub, [r for r in train if c2.fold_of(r[key], 5, outer_salt) == f]
    else:
        tr = [r for r in sub if c2.fold_of(r[gk], 4, f'{inner_salt}-{f}') != j]
        held = [r for r in sub if c2.fold_of(r[gk], 4, f'{inner_salt}-{f}') == j]
    ex = m_extra(tr, cfg[1]) if cfg[0] == 'M' else ca.extra(cfg)  # class weights from fold-train rows only (review D)
    return cfg, f, j, ca.annotate(v6.ModelX(tr, 'aG', ex).score(held))


def _chain_fit(args: tuple):
    """Replay fit on earlier-month rows (labels = filed/asked labels); scores one slice."""
    train, held = args
    if not held:
        return []
    model = v6.ModelX(train, 'aG', m_extra(train, CFG[1]))
    return _lr_rows(model, held)


# ---------------------------------------------------------------- statistics


def cp_lower(k: int, n: int) -> float | None:
    return ca.cp_lower(k, n)


def cv_stats(recs: list[dict], pred_key: str = 'pred') -> dict:
    cov = [r for r in recs if r[pred_key] is not None]
    ok = sum(r[pred_key] == r['gold'] for r in cov)
    return {'rows': len(recs), 'covered': len(cov), 'correct': ok, 'coverage': round(len(cov) / len(recs), 4) if recs else None,
            'precision': round(ok / len(cov), 4) if cov else None, 'precision_cp_lower95': cp_lower(ok, len(cov))}


def _clusters(recs: list[dict], vals) -> tuple:
    """Aggregate per-row value vectors per merchant cluster (grp) -> (sorted keys, matrix)."""
    import numpy as np
    by: dict = {}
    for r in recs:
        v = np.array(vals(r), dtype=float)
        by[r['grp']] = v if r['grp'] not in by else by[r['grp']] + v
    keys = sorted(by)
    return keys, np.array([by[k] for k in keys])


def cv_boot(recs: list[dict], n_boot: int = BOOT, seed: int = SEED) -> dict:
    """Cluster bootstrap 95% CIs of coverage and precision for CV records (pred vs gold)."""
    import numpy as np
    _, a = _clusters(recs, lambda r: (1, r['pred'] is not None, r['pred'] is not None and r['pred'] == r['gold']))
    s = a[np.random.default_rng(seed).integers(0, len(a), size=(n_boot, len(a)))].sum(axis=1)
    cov, prec = s[:, 1] / s[:, 0], np.where(s[:, 1] > 0, s[:, 2] / np.maximum(s[:, 1], 1), np.nan)
    q = lambda x: [round(float(np.nanpercentile(x, 2.5)), 4), round(float(np.nanpercentile(x, 97.5)), 4)]
    return {'coverage_ci95': q(cov), 'precision_ci95': q(prec)}


def top1_stats(recs: list[dict]) -> dict:
    ok = sum((r['pred'] if r['pred'] is not None else r['top1']) == r['gold'] for r in recs)
    return {'top1_incl_suggestions': round(ok / len(recs), 4) if recs else None}


def rule_stats(recs: list[dict]) -> dict:
    by: dict = defaultdict(lambda: [0, 0])
    for r in recs:
        if r.get('rule_id'):
            by[r['rule_id']][0] += 1
            by[r['rule_id']][1] += (r['pred'] == r['gold']) if 'pred' in r else r['correct']
    return {k: {'fires': a, 'correct': b, 'precision': round(b / a, 4), 'cp_lower95': cp_lower(b, a)} for k, (a, b) in sorted(by.items())}


# ---------------------------------------------------------------- grouped CV (rc2 method = A0p)


def cv_rc2_method(pool: ProcessPoolExecutor, key: str, outer_salt: str, inner_salt: str, gk: str = 'mk2',
                  meta: dict | None = None) -> list[dict]:
    """rc2 A0p protocol: per outer fold choose cfg/threshold/gate from inner CV, score the held-out fold. `key` picks the outer grouping.
    `meta` (id -> row) supplies grp and rule hits; a rule hit overrides the model prediction (rules file silently before the model)."""
    cfgs = [c for c in ca.CFGS if c[0] == 'M']
    tasks = [(cfg, f, j, key, outer_salt, inner_salt, gk) for cfg in cfgs for f in range(5) for j in (None, 0, 1, 2, 3)]
    res = {(cfg, f, j): recs for cfg, f, j, recs in pool.map(_cv_job, tasks, chunksize=1)}
    out = []
    for f in range(5):
        cfg, p, _, _ = ca.select(lambda c: [r for j in range(4) for r in res[(c, f, j)]], 'A0p')
        for r in res[(cfg, f, None)]:
            m = meta.get(r['id']) if meta else None
            rc, rid = (m['rule'] if m else (None, None))
            pred = rc if rc else ca.predict(r, p)
            out.append({'id': r['id'], 'mk2': r['mk2'], 'grp': m['grp'] if m else r['mk2'], 'gold': r['gold'], 'seen': r['seen'], 'pred': pred,
                        'pred_mem': None if r['abstain'] else r['look'], 'top1': r['m'][0], 'rule_id': rid if rc else None})
    return out


def run_g1(workers: int) -> dict:
    """G1: rc2 method on rc2 train rows with the frozen rc2 folds (salt 'outer'/'inner-f') must give 0.500 coverage +- 3 pts."""
    t0 = time.time()
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=('rc2',)) as pool:
        recs = cv_rc2_method(pool, 'mk2', 'outer', 'inner')
    st = cv_stats(recs)
    ref = json.loads((ca.OUTDIR / 'cv.json').read_text(encoding='utf-8'))['arms']['A0p']
    ok = abs(st['coverage'] - 0.500) <= 0.03
    return {'status': 'PASS' if ok else 'FAIL', 'rows': st['rows'], 'unseen_coverage': st['coverage'], 'precision': st['precision'],
            'precision_cp_lower95': st['precision_cp_lower95'], 'rc2_reference': {'coverage': ref['coverage'], 'precision': ref['precision']},
            'rule': '|coverage - 0.500| <= 0.03', 'runtime_seconds': round(time.time() - t0, 1)}


def run_cv(pool: ProcessPoolExecutor, rows: list[dict], tag: str, seed: int = 0) -> tuple[dict, list[dict]]:
    """Merchant-grouped (grp) 5 seeded folds on the scoped rows: every held-out row is unseen by its ORIGINAL merchant key."""
    meta = {r['id']: r for r in rows}
    recs = cv_rc2_method(pool, 'grp', f'rc3-outer-{seed}', f'rc3-inner-{seed}', 'grp', meta)
    rep = {'rc2_method': cv_stats(recs) | cv_boot(recs) | top1_stats(recs), 'rules': rule_stats(recs),
           'memory_only': cv_stats(recs, 'pred_mem') | {'note': 'memory cannot file a merchant it has not seen: grouped-CV unseen coverage is 0 by construction'}}
    (WOUT / f'cv-recs-{tag}.json').write_text(json.dumps(recs), encoding='utf-8')
    return rep, recs


# ---------------------------------------------------------------- replay (D2)


def months_of(rows: list[dict]) -> list[str]:
    return sorted({r['month'] for r in rows})


class Chain:
    """Forward-chained replay for one method. Memory (key -> {label: provenance}) is updated online inside a month; the model, calibration
    and thresholds see only rows of EARLIER months, with the labels the app would have: gold for asked rows, its own output for silent rows.
    Order of precedence for a row: conflicting memory -> ask; single-label memory -> silent; lever rule hit -> silent; model/gate -> silent or ask.

    h0=False is the legacy S0 behaviour (confirm use 1 ran on it). h0=True (plan step 6.1) adds provenance: a label is 'conf' (asked row ->
    gold) or 'prov' (silent output). A confirmed label replaces the key's provisional entries. The model still TRAINS on every label the app
    holds, but thresholds / synthetic gate are fitted on confirmed rows only, and MIN_PRIOR counts confirmed rows."""

    def __init__(self, rows: list[dict], method: str, pool: ProcessPoolExecutor, h0: bool = False):
        self.months = months_of(rows)
        self.rows = {m: sorted((r for r in rows if r['month'] == m), key=lambda r: (r['date'], r['id'])) for m in self.months}
        self.method, self.pool, self.h0 = method, pool, h0
        self.memory: dict[str, dict[str, str]] = defaultdict(dict)
        self.train: list[dict] = []
        self.seen_keys: set[str] = set()
        self.month_info: list[dict] = []

    def _month_model(self, month_rows: list[dict]) -> tuple[dict, dict, dict]:
        """Fit on prior rows and tune the gate/threshold on prior rows only; returns (scored rows by id, params, calibration info)."""
        n = len(self.train)
        n_cal = sum(r['conf'] for r in self.train) if self.h0 else n  # calibration rows: confirmed only under H0
        tasks = [(self.train, month_rows)]
        if n_cal >= MIN_PRIOR:
            for j in range(4):
                held = [r for r in self.train if c2.fold_of(r['grp'], 4, 'rc3-chain-inner') == j]
                tasks.append(([r for r in self.train if c2.fold_of(r['grp'], 4, 'rc3-chain-inner') != j],
                              [r for r in held if r['conf']] if self.h0 else held))
        got = [f.result() for f in [self.pool.submit(_chain_fit, t) for t in tasks]]
        scored = {r['id']: r for r in got[0]}
        if n_cal >= MIN_PRIOR:
            p, _ = ca.tune([r for part in got[1:] for r in part], 'syn', False, 0.)
        else:
            p = {'key': 'syn', 'syn': set(), 'pl': set(), 's': 0., 't': FALLBACK_T}
        return scored, p, {'train_rows': n, 'calibration_rows': n_cal, 'calibration': 'tuned' if n_cal >= MIN_PRIOR else 'fallback',
                           'threshold': p['t'], 'gated_categories': len(p['syn'])}

    def run(self) -> list[dict]:
        out: list[dict] = []
        for mi, month in enumerate(self.months):
            rows = self.rows[month]
            scored, p, info = self._month_model(rows) if self.method == 'rc2' else (None, None, {})
            self.month_info.append({'month_index': mi, 'rows': len(rows)} | info)
            fallback = info.get('calibration') == 'fallback'
            new_train = []
            for r in rows:
                key, mem = r['mk2'], self.memory.get(r['mk2'], {})
                first = key not in self.seen_keys
                top3 = scored[r['id']]['top3'] if scored is not None else []
                mpred = ca.predict(scored[r['id']], p) if scored is not None else None  # model decision ignoring memory (cold-start view)
                rc, rid = r['rule']
                label, src = None, None
                if len(mem) > 1:
                    action = 'ask'  # conflicting memory: ask
                elif len(mem) == 1:
                    label = next(iter(mem))
                    action, src = 'silent', ('mem' if not self.h0 else 'mem_conf' if mem[label] == 'conf' else 'mem_prov')
                elif rc:
                    action, label, src = 'silent', rc, 'rule'
                elif scored is not None:
                    action, label, src = ('silent', mpred, 'model') if mpred is not None else ('ask', None, None)
                else:
                    action = 'ask'
                if action == 'silent':
                    cost, trained = (0 if label == r['gold'] else COSTS['silent_wrong']), label
                    top1 = label
                    self.memory[key].setdefault(label, 'prov')  # silent output is provisional; an existing entry keeps its provenance
                else:
                    cost, trained = ask_cost(r['gold'], top3), r['gold']
                    top1 = top3[0] if top3 else None
                    d = self.memory[key]
                    if self.h0:  # confirmed label replaces provisional entries so a resolved key stops asking
                        for l in [l for l, v in d.items() if v == 'prov']:
                            del d[l]
                    d[trained] = 'conf'
                self.seen_keys.add(key)
                new_train.append({'id': r['id'], 'raw_description': r['raw_description'], 'mk2': key, 'grp': r['grp'], 'gold': trained,
                                  'conf': action == 'ask'})
                out.append({'id': r['id'], 'mk2': key, 'grp': r['grp'], 'month': month, 'month_index': mi, 'gold': r['gold'], 'first_seen': first,
                            'action': action, 'label': label, 'src': src, 'rule_id': rid if src == 'rule' else None, 'cost': cost,
                            'correct': action == 'silent' and label == r['gold'], 'top1': top1, 'top1_ok': top1 == r['gold'],
                            'top3_ok': r['gold'] in top3, 'm3': r['m3'], 'sp': r['sp'], 'mpred': mpred,
                            'mtop1': top3[0] if top3 else None, 'calib_fallback': fallback})
            self.train += new_train
        return out


def by_source(sil: list[dict]) -> dict:
    """Silent rows and precision per source (mem / mem_prov / mem_conf / model / rule)."""
    by: dict = defaultdict(lambda: [0, 0])
    for r in sil:
        by[r['src']][0] += 1
        by[r['src']][1] += r['correct']
    return {k: {'silent': a, 'correct': b, 'precision': round(b / a, 4), 'cp_lower95': cp_lower(b, a)} for k, (a, b) in sorted(by.items())}


def agg(recs: list[dict]) -> dict:
    """Replay aggregates for one row population. s = share of rows whose key had appeared before; u = silent share among first-seen rows."""
    n = len(recs)
    if not n:
        return {'rows': 0}
    sil = [r for r in recs if r['action'] == 'silent']
    ok = sum(r['correct'] for r in sil)
    first, seen = [r for r in recs if r['first_seen']], [r for r in recs if not r['first_seen']]
    asks = [r for r in recs if r['action'] == 'ask']
    share = lambda xs, f: round(sum(f(r) for r in xs) / len(xs), 4) if xs else None
    return {'rows': n, 's_seen_key_share': round(len(seen) / n, 4), 'seen_coverage': share(seen, lambda r: r['action'] == 'silent'),
            'unseen_coverage_u': share(first, lambda r: r['action'] == 'silent'), 'silent': len(sil), 'silent_correct': ok,
            'silent_coverage': round(len(sil) / n, 4), 'silent_precision': round(ok / len(sil), 4) if sil else None,
            'silent_precision_cp_lower95': cp_lower(ok, len(sil)), 'top1_incl_suggestions': share(recs, lambda r: r['top1_ok']),
            'top1_incl_suggestions_unseen': share(first, lambda r: r['top1_ok']), 'asks': len(asks),
            'top3_on_asked': share(asks, lambda r: r['top3_ok']), 'top1_on_asked': share(asks, lambda r: r['top1_ok']),
            'burden_per_100': round(100 * sum(r['cost'] for r in recs) / n, 2), 'first_seen_rows': len(first), 'by_source': by_source(sil)}


def agg_boot(recs: list[dict], n_boot: int = BOOT, seed: int = SEED) -> dict:
    """Merchant-cluster (grp) bootstrap 95% CIs for burden/100, silent coverage and silent precision."""
    import numpy as np
    _, a = _clusters(recs, lambda r: (1, r['cost'], r['action'] == 'silent', r['correct']))
    s = a[np.random.default_rng(seed).integers(0, len(a), size=(n_boot, len(a)))].sum(axis=1)
    prec = np.where(s[:, 2] > 0, s[:, 3] / np.maximum(s[:, 2], 1), np.nan)
    q = lambda x: [round(float(np.nanpercentile(x, 2.5)), 4), round(float(np.nanpercentile(x, 97.5)), 4)]
    return {'burden_per_100_ci95': q(100 * s[:, 1] / s[:, 0]), 'silent_coverage_ci95': q(s[:, 2] / s[:, 0]), 'silent_precision_ci95': q(prec),
            'clusters': len(a)}


def block(recs: list[dict]) -> dict:
    return agg(recs) | agg_boot(recs) if recs else {'rows': 0}


def paired_delta(a: list[dict], b: list[dict], fa, fb, level: float = 90., n_boot: int = BOOT, seed: int = SEED) -> dict:
    """Paired merchant-cluster bootstrap of mean(fa(a_i)) - mean(fb(b_i)) in points; rows aligned by id. level = CI percent."""
    import numpy as np
    assert [r['id'] for r in a] == [r['id'] for r in b]
    by: dict = defaultdict(lambda: [0., 0., 0.])
    for x, y in zip(a, b):
        c = by[x['grp']]
        c[0] += 1
        c[1] += float(fa(x))
        c[2] += float(fb(y))
    m = np.array([by[k] for k in sorted(by)])
    s = m[np.random.default_rng(seed).integers(0, len(m), size=(n_boot, len(m)))].sum(axis=1)
    d = 100 * (s[:, 1] - s[:, 2]) / s[:, 0]
    lo, hi = (100 - level) / 2, 100 - (100 - level) / 2
    return {'delta_points': round(float(100 * (m[:, 1].sum() - m[:, 2].sum()) / m[:, 0].sum()), 2),
            f'ci{int(level)}': [round(float(np.percentile(d, lo)), 2), round(float(np.percentile(d, hi)), 2)]}


def cold_start(cv: list[dict], rows: list[dict]) -> dict:
    """Month-1 cold start (tune): per account, its first pool statement in date order with EMPTY memory; the model is the grouped-CV fit
    (excludes that merchant's rows; thresholds from the other folds). A key seen earlier inside the statement files from memory."""
    by = {r['id']: r for r in cv}
    first_sid: dict = {}
    for r in sorted(rows, key=lambda r: (r['date'], r['id'])):
        first_sid.setdefault(r['account'], r['statement_id'])
    mem: dict = defaultdict(set)
    out = []
    for r in sorted((r for r in rows if r['statement_id'] == first_sid[r['account']]), key=lambda r: (r['account'], r['date'], r['id'])):
        c = by[r['id']]
        m = mem[(r['account'], r['mk2'])]
        label = next(iter(m)) if len(m) == 1 else (None if m else c['pred'])
        silent = label is not None
        out.append({'silent': silent, 'correct': silent and label == r['gold'], 'top1_ok': (label if silent else c['top1']) == r['gold']})
        mem[(r['account'], r['mk2'])].add(label if silent else r['gold'])
    sil = [x for x in out if x['silent']]
    ok = sum(x['correct'] for x in sil)
    return {'rows': len(out), 'silent': len(sil), 'silent_coverage': round(len(sil) / len(out), 4) if out else None,
            'silent_correct': ok, 'silent_precision': round(ok / len(sil), 4) if sil else None, 'silent_precision_cp_lower95': cp_lower(ok, len(sil)),
            'top1_incl_suggestions': round(sum(x['top1_ok'] for x in out) / len(out), 4) if out else None,
            'accounts': len({r['account'] for r in rows})}


def cold_start_h0(recs: list[dict], rows: list[dict]) -> dict:
    """H0 month-1 cold start (tune): per account, its first pool statement in date order with EMPTY memory keyed by mk2 (as in replay). The model
    decision is the replay's own (`mpred`/`mtop1`): fitted on rows of strictly EARLIER months only, calibrated on confirmed rows only."""
    by = {r['id']: r for r in recs}
    first_sid: dict = {}
    for r in sorted(rows, key=lambda r: (r['date'], r['id'])):
        first_sid.setdefault(r['account'], r['statement_id'])
    mem: dict = defaultdict(set)
    out = []
    for r in sorted((r for r in rows if r['statement_id'] == first_sid[r['account']]), key=lambda r: (r['account'], r['date'], r['id'])):
        c = by[r['id']]
        m = mem[(r['account'], r['mk2'])]
        label = next(iter(m)) if len(m) == 1 else (None if m else c['mpred'])
        silent = label is not None
        out.append({'silent': silent, 'correct': silent and label == r['gold'], 'top1_ok': (label if silent else c['mtop1']) == r['gold'],
                    'fallback': c['calib_fallback'], 'month_index': c['month_index']})
        mem[(r['account'], r['mk2'])].add(label if silent else r['gold'])
    sil = [x for x in out if x['silent']]
    ok = sum(x['correct'] for x in sil)
    return {'rows': len(out), 'silent': len(sil), 'silent_coverage': round(len(sil) / len(out), 4) if out else None,
            'silent_correct': ok, 'silent_precision': round(ok / len(sil), 4) if sil else None, 'silent_precision_cp_lower95': cp_lower(ok, len(sil)),
            'top1_incl_suggestions': round(sum(x['top1_ok'] for x in out) / len(out), 4) if out else None,
            'accounts': len({r['account'] for r in rows}), 'rows_in_fallback_calibration_months': sum(x['fallback'] for x in out),
            'rows_in_first_replay_month': sum(x['month_index'] == 0 for x in out)}


def run_replays(pool: ProcessPoolExecutor, rows: list[dict], methods: tuple[str, ...]) -> dict:
    with ThreadPoolExecutor(len(methods)) as threads:
        jobs = {m: threads.submit(lambda m=m: Chain(rows, m, pool).run()) for m in methods}
        return {m: f.result() for m, f in jobs.items()}


def populations(recs: list[dict], sp: str | None = None) -> dict:
    sel = [r for r in recs if sp is None or r['sp'] == sp]
    return {'overall': block(sel), 'month3plus': block([r for r in sel if r['m3']])}


# ---------------------------------------------------------------- modes


def git_blob(path: Path) -> str:
    return subprocess.run(['git', 'hash-object', str(path)], capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()


def config_hash() -> str:
    cfg = {'CFG': CFG, 'MIN_PRIOR': MIN_PRIOR, 'FALLBACK_T': FALLBACK_T, 'COSTS': COSTS, 'GRID': c2.GRID, 'M_W': ca.M_W,
           'split_sha256': hashlib.sha256(SPLIT.read_bytes()).hexdigest(), 'method': 'rc2-A0p', 'levers': None}
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()


def run_baseline(workers: int) -> dict:
    t0 = time.time()
    rows = load_pool('tune')
    rep: dict = {'scope': 'tune', 'rows': len(rows), 'split_sha256': hashlib.sha256(SPLIT.read_bytes()).hexdigest()}
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=('pool', rows, False)) as pool:
        rep['tune_cv_grouped'], cvrecs = run_cv(pool, rows, 'base')
        recs = run_replays(pool, rows, ('memory', 'rc2'))
    for m, rs in recs.items():
        (WOUT / f'replay-recs-tune-{m}.json').write_text(json.dumps(rs), encoding='utf-8')
    rep['tune_replay'] = {m: populations(rs) for m, rs in recs.items()}
    rep['cold_start_month1'] = cold_start(cvrecs, rows)
    rep['runtime_seconds'] = round(time.time() - t0, 1)
    return rep


def run_h0(workers: int) -> dict:
    """H0 on TUNE only: grouped CV (unchanged protocol, all labels are gold), provenance warm replay of rc2, earlier-only cold start."""
    t0 = time.time()
    rows = load_pool('tune')
    rep: dict = {'scope': 'tune', 'rows': len(rows), 'split_sha256': hashlib.sha256(SPLIT.read_bytes()).hexdigest(), 'harness': 'H0'}
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=('pool', rows, False)) as pool:
        rep['tune_cv_grouped'], _ = run_cv(pool, rows, 'h0')
        chain = Chain(rows, 'rc2', pool, h0=True)
        recs = chain.run()
    (WOUT / 'replay-recs-tune-rc2-h0.json').write_text(json.dumps(recs), encoding='utf-8')
    rep['tune_replay_h0'] = populations(recs)
    rep['calibration_by_month'] = chain.month_info
    rep['cold_start_month1_h0'] = cold_start_h0(recs, rows)
    rep['runtime_seconds'] = round(time.time() - t0, 1)
    return rep


def run_confirm1(workers: int, ticket: Path) -> dict:
    t = json.loads(ticket.read_text(encoding='utf-8'))
    if t.get('stage') != 'confirm-use-1-baseline' or t.get('harness_blob') != git_blob(Path(__file__)) or t.get('config_sha256') != config_hash():
        raise SystemExit('confirm ticket does not match harness blob / config hash: refusing to read confirm')
    t0 = time.time()
    rows = load_pool('all')
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=('pool', rows, False)) as pool:
        recs = Chain(rows, 'rc2', pool).run()
    return {'scope': 'confirm', 'confirm_use': '1 of 6 (baseline, rc2 method, warm replay over the full timeline)', 'ticket': ticket.name,
            'confirm': populations(recs, 'confirm'), 'runtime_seconds': round(time.time() - t0, 1)}


def run_levers(workers: int) -> dict:
    """Paired base vs levers on tune: same grouped folds (by original mk2) and the same replay; per-rule fires and precision."""
    t0 = time.time()
    base_rows, lev_rows = load_pool('tune'), load_pool('tune', levers=True)
    rep: dict = {'scope': 'tune', 'rows': len(base_rows)}
    cv_p, rp_p = OUT / 'cv-recs-base.json', OUT / 'replay-recs-tune-rc2.json'
    if cv_p.exists() and rp_p.exists():  # the baseline run already produced the identical base arm (same rows, folds, code path)
        cv_b, rp_b = json.loads(cv_p.read_text(encoding='utf-8')), json.loads(rp_p.read_text(encoding='utf-8'))
        rep['base_arm'] = 'reused from baseline run'
    else:
        with ProcessPoolExecutor(workers, initializer=_winit, initargs=('pool', base_rows, False)) as pb:
            cv_b = run_cv(pb, base_rows, 'base')[1]
            rp_b = Chain(base_rows, 'rc2', pb).run()
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=('pool', lev_rows, True)) as pl:
        cv_rep, cv_l = run_cv(pl, lev_rows, 'levers')
        rp_l = Chain(lev_rows, 'rc2', pl).run()
    cov = lambda r: r['pred'] is not None
    sil = lambda r: r['action'] == 'silent'
    rep['cv_grouped'] = {'base': cv_stats(cv_b), 'levers': cv_rep['rc2_method'],
                         'unseen_coverage_delta': paired_delta(cv_l, cv_b, cov, cov), 'rules': cv_rep['rules']}
    rep['replay'] = {'base': populations(rp_b), 'levers': populations(rp_l),
                     'overall_coverage_delta': paired_delta(rp_l, rp_b, sil, sil),
                     'month3plus_coverage_delta': paired_delta([r for r in rp_l if r['m3']], [r for r in rp_b if r['m3']], sil, sil),
                     'rules': rule_stats(rp_l)}
    rep['runtime_seconds'] = round(time.time() - t0, 1)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('g1', 'baseline', 'confirm1', 'levers', 'h0'), required=True)
    ap.add_argument('--workers', type=int, default=20)
    ap.add_argument('--levers', action='store_true', help='levers mode: import experiments/rc3/levers.py (normalize, apply_rules)')
    ap.add_argument('--ticket', type=Path)
    ap.add_argument('--outdir', type=Path, help='write outputs here instead of private/lab/rc3 (e.g. private/lab/rc3/h0)')
    a = ap.parse_args()
    global WOUT
    if a.outdir:
        WOUT = a.outdir
    WOUT.mkdir(parents=True, exist_ok=True)
    if a.mode == 'g1':
        rep, name = run_g1(a.workers), 'g1.json'
    elif a.mode == 'baseline':
        rep, name = run_baseline(a.workers), 'baseline-tune.json'
    elif a.mode == 'confirm1':
        rep, name = run_confirm1(a.workers, a.ticket), 'confirm-use-01.json'
    elif a.mode == 'h0':
        rep, name = run_h0(a.workers), 'h0-tune.json'
    else:
        if not a.levers or not LEVERS_PATH.exists():
            raise SystemExit('levers mode needs --levers and experiments/rc3/levers.py')
        rep, name = run_levers(a.workers), 'levers-paired.json'
    (WOUT / name).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
