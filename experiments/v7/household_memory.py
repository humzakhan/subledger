"""Household answer-memory simulation (plan 2026-11-02-household-memory-and-release, Part A).

Statement-level causal memory ordered by statement closing date (proxy: latest row date in the statement,
dates joined from pair-rows.jsonl by id). Pipeline per row: memory (mk2) -> lookup/LR arm a at 0.95 -> ask.
Models come from experiments/v5/realfull_cat.py (arm a, no e5 vectors needed). Output is counts/metrics only.

Usage: uv run --quiet --extra lab-train --with duckdb python experiments/v7/household_memory.py
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v5'))
from realfull_cat import Models, counts, metrics, predict  # noqa: E402

RF = Path('F:/projects/finance-models-data/private/lab/v5/realfull')
OUT = Path('F:/projects/finance-models-data/private/lab/v7/household-memory.json')
ARM, THR, OTHER, DRAWS = 'a', .95, 'Other', 1000


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(path: Path) -> list[dict]:
    dates = {}
    for l in (RF / 'pair-rows.jsonl').read_text(encoding='utf-8').splitlines():
        r = json.loads(l)
        dates[r['id']] = r['date']
    rows = [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
    for r in rows:
        r['date'] = dates[r['id']]
    return rows


def order(rows: list[dict]) -> list[list[dict]]:
    by = defaultdict(list)
    for r in rows:
        by[r['statement_id']].append(r)
    keys = sorted(by, key=lambda s: (max(r['date'] for r in by[s]), s))
    return [sorted(by[s], key=lambda r: (r['date'], r['id'])) for s in keys]


def build_models(rows: list[dict]) -> tuple[Models, dict]:
    train = [r for r in rows if r['split'] == 'train']
    dev = [r for r in rows if r['split'] == 'dev']
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}, 'statement_overlap'
    vec = {r['id']: np.zeros(2) for r in rows}  # arm a does not use e5 vectors
    recs = {r['id']: x for r, x in zip(dev, Models(train, vec, None).score(dev))}
    return Models(train, vec, None), recs


def simulate(stmts: list[list[dict]], recs: dict, write: str, memory: bool, causal: bool, other_falls: bool = False) -> dict:
    """write in {'filed','confirmed'}; returns per-dev-row results keyed by id."""
    mem: dict[str, tuple[str, str]] = {}
    hist: dict[str, set] = defaultdict(set)  # causal train lookup history
    seen_any: set[str] = set()
    seen_item: set[str] = set()
    res = {}
    for stmt in stmts:
        pend = []
        for r in stmt:
            if r['split'] == 'train':
                pend.append((r, r['gold'], False))
                continue
            rec = dict(recs[r['id']])
            if causal:
                h = hist.get(r['mk2'], set())
                rec['look'] = next(iter(h)) if len(h) == 1 else None
                rec['abstain'] = len(h) > 1
            m = mem.get(r['mk2']) if memory else None
            label = src = None
            if m is not None and m[0] != OTHER:
                label, src = m[0], 'mem'
            elif m is None or other_falls:  # an earlier "Other" is not filed silently unless other_falls
                label = predict(rec, ARM, THR)[0]
                src = 'model' if label is not None else None
            silent = label is not None
            item_seen = r['item'] in seen_item
            res[r['id']] = {'silent': silent, 'ok': silent and label == r['gold'], 'src': src,
                            'prior_mk2': r['mk2'] in seen_any, 'mem_hit': m is not None, 'item_seen': item_seen}
            pend.append((r, label if (silent and write == 'filed') else (None if silent else r['gold']), silent))
        for r, label, silent in pend:
            if label is not None:
                mem[r['mk2']] = (label, r['item'])
            if r['split'] == 'train':
                hist[r['mk2']].add(r['gold'])
            seen_any.add(r['mk2'])
            seen_item.add(r['item'])
    return res




def agg(dev: list[dict], on: dict, off: dict, stmt_of: dict | None = None) -> dict:
    """Aggregate metrics for memory-on result vs memory-off result over dev rows."""
    n = len(dev)
    s_off = sum(off[r['id']]['silent'] for r in dev); ok_off = sum(off[r['id']]['ok'] for r in dev)
    s_on = sum(on[r['id']]['silent'] for r in dev); ok_on = sum(on[r['id']]['ok'] for r in dev)
    inc = [r for r in dev if on[r['id']]['silent'] and not off[r['id']]['silent']]
    same = [r for r in inc if on[r['id']]['item_seen']]
    diff = [r for r in inc if not on[r['id']]['item_seen']]
    lost = sum(1 for r in dev if off[r['id']]['silent'] and not on[r['id']]['silent'])
    chg = sum(1 for r in dev if off[r['id']]['silent'] and on[r['id']]['silent'] and off[r['id']]['ok'] != on[r['id']]['ok'])
    pr = lambda rs: (sum(on[r['id']]['ok'] for r in rs) / len(rs)) if rs else None
    return {'rows': n,
            'off': {'covered': s_off, 'correct': ok_off, 'coverage': s_off / n, 'precision': ok_off / s_off if s_off else None},
            'on': {'covered': s_on, 'correct': ok_on, 'wrong': s_on - ok_on, 'coverage': s_on / n, 'precision': ok_on / s_on if s_on else None},
            'coverage_gain': (s_on - s_off) / n,
            'incremental': {'n': len(inc), 'correct': sum(on[r['id']]['ok'] for r in inc), 'precision': pr(inc),
                            'same_item': {'n': len(same), 'precision': pr(same)},
                            'diff_item_same_mk2': {'n': len(diff), 'precision': pr(diff)}},
            'rows_silent_off_not_on': lost, 'rows_silent_both_correctness_changed': chg,
            'silent_on_by_source': {k: sum(1 for r in dev if on[r['id']]['src'] == k) for k in ('mem', 'model')}}


def unit_sums(dev: list[dict], on: dict, off: dict) -> dict:
    out = {}
    for r in dev:
        a, b = on[r['id']], off[r['id']]
        inc = a['silent'] and not b['silent']
        out[r['id']] = np.array([1, b['silent'], b['ok'], a['silent'], a['ok'], inc, inc and a['ok']], dtype=float)
    return out


def boot(dev: list[dict], on: dict, off: dict, unit: str) -> dict:
    rows = unit_sums(dev, on, off)
    groups = defaultdict(lambda: np.zeros(7))
    for r in dev:
        groups[r['statement_id'] if unit == 'statement' else r['mk2']] += rows[r['id']]
    keys = sorted(groups); mat = np.stack([groups[k] for k in keys])
    rng = random.Random(20261102 + (unit == 'mk2'))
    vals = defaultdict(list)
    for _ in range(DRAWS):
        s = mat[[rng.randrange(len(keys)) for _ in keys]].sum(0)
        n, so, oo, sn, on_, inc, inco = s
        vals['coverage_on'].append(sn / n); vals['coverage_gain'].append((sn - so) / n)
        if sn: vals['precision_on'].append(on_ / sn)
        if inc: vals['incremental_precision'].append(inco / inc)
    q = lambda v: [round(float(np.quantile(v, .025)), 4), round(float(np.quantile(v, .975)), 4)]
    return {'units': len(keys), **{k: q(v) for k, v in vals.items()}}


def variant(name, dev, stmts, recs, off, **kw):
    on = simulate(stmts, recs, **kw)
    out = agg(dev, on, off)
    out['bootstrap'] = {'statement': boot(dev, on, off, 'statement'), 'mk2_cluster': boot(dev, on, off, 'mk2')}
    bs = out['bootstrap']
    out['lower_bounds'] = {k: min(bs['statement'][k][0], bs['mk2_cluster'][k][0]) for k in ('coverage_on', 'precision_on', 'coverage_gain', 'incremental_precision') if k in bs['statement'] and k in bs['mk2_cluster']}
    # grouped ask: non-silent dev rows repeating an mk2 already asked in the same statement
    ga, asked_rows = 0, 0
    for stmt in stmts:
        seen = set()
        for r in stmt:
            if r['split'] == 'dev' and not on[r['id']]['silent']:
                asked_rows += 1
                ga += r['mk2'] in seen
                seen.add(r['mk2'])
    out['asks'] = {'rows_not_silent': asked_rows, 'grouped_repeats_in_statement': ga, 'questions': asked_rows - ga}
    out['_on'] = on
    return out


def run_file(path: Path, full: bool) -> dict:
    rows = load(path)
    dev = [r for r in rows if r['split'] == 'dev']
    stmts = order(rows)
    _, recs = build_models(rows)
    c = metrics(counts(list(recs.values()), ARM, THR))
    off = simulate(stmts, recs, write='confirmed', memory=False, causal=False)
    off_c = simulate(stmts, recs, write='confirmed', memory=False, causal=True)
    res = {'file_sha256': sha(path), 'dev_rows': len(dev), 'train_rows': len(rows) - len(dev),
           'statements': {'total': len(stmts), 'dev': len({r['statement_id'] for r in dev})},
           'memory_off': {'covered': sum(v['silent'] for v in off.values()), 'correct': sum(v['ok'] for v in off.values()),
                          'coverage': c['coverage'], 'precision': c['precision'], 'realfull_cat_counts': c}}
    assert res['memory_off']['covered'] == c['covered'] and res['memory_off']['correct'] == c['correct'], 'sim_off_mismatch'
    if not full:
        return res
    base_off_causal = agg(dev, off_c, off_c)
    res['memory_off_causal_lookup'] = {k: base_off_causal['on'][k] for k in ('covered', 'correct', 'coverage', 'precision')}
    unseen = [r for r in dev if not recs[r['id']]['seen']]
    first_stmt = 0
    seen_before: set = set()
    for stmt in stmts:
        for r in stmt:
            if r['split'] == 'dev' and not recs[r['id']]['seen']:
                first_stmt += r['mk2'] not in seen_before  # no occurrence in an earlier statement
        seen_before |= {r['mk2'] for r in stmt}
    res['unseen_dev'] = {'n': len(unseen), 'first_occurrence_no_earlier_statement': first_stmt,
                         'share_first_occurrence': first_stmt / len(unseen) if unseen else None}
    specs = {'primary_filed_writes': dict(write='filed', memory=True, causal=False),
             'secondary_confirmed_only': dict(write='confirmed', memory=True, causal=False),
             'primary_causal_lookup': dict(write='filed', memory=True, causal=True),
             'primary_other_falls_through': dict(write='filed', memory=True, causal=False, other_falls=True)}
    res['variants'] = {}
    for name, kw in specs.items():
        ref = off_c if kw['causal'] else off
        v = variant(name, dev, stmts, recs, ref, **kw)
        v.pop('_on')
        res['variants'][name] = v
    p = res['variants']['primary_filed_writes']
    lb = p['lower_bounds']
    pt = p['on']
    res['A_G1'] = {'point_pass': pt['precision'] >= .95 and pt['coverage'] >= .70,
                   'lower_bound_pass': lb['precision_on'] >= .93 and lb['coverage_on'] >= .65,
                   'fail_branch_adopt_memory': lb['coverage_gain'] > 0 and (p['incremental']['precision'] or 0) >= .95,
                   'falsified_gain_lb_le_0': lb['coverage_gain'] <= 0}
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=OUT)
    args = ap.parse_args()
    receipt = json.loads((RF / 'receipt.json').read_text(encoding='utf-8'))
    pinned = RF / 'labelled.jsonl'
    assert sha(pinned) == receipt['labelled_sha256'] and sha(pinned).startswith('46ffacc1'), 'pinned_file_changed'
    eq = run_file(pinned, full=False)
    ok = round(eq['memory_off']['coverage'], 2) == .58 and round(eq['memory_off']['precision'], 3) == .996
    report = {'schema': 'household-memory-v1', 'arm': ARM, 'threshold': THR, 'bootstrap_draws': DRAWS,
              'equivalence_pinned': {**eq, 'reproduces_dev_0.996_0.58': ok}}
    if not ok:
        report['stopped'] = 'equivalence_failed'
    else:
        report['current_labelled_v2'] = run_file(RF / 'labelled-v2.jsonl', full=True)
        report['pinned_full'] = run_file(pinned, full=True)  # same simulation on the pinned labels, for reference
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
