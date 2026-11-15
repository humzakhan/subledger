"""rc3 H2 (plan step 6.3): suggestion candidate lists for ASKED rows of the H0 tune replay. Suggest-only, never files silently.

Per asked row: up to K=10 categories = memory labels (earlier rows only; all labels of the key) first, then the rc2 month-model top-k, then the
chain-list brand prior category when the descriptor matches (a slot is reserved so the prior is not cut by the cap); deduplicated.
Run: uv run --quiet --extra lab-train python experiments/rc3/candidates.py [--workers 20] [--replay]
  --replay  re-run the H0 rc2 replay (tune only) to capture the model top-10 per row; asserts it reproduces the stored H0 records.
Without --replay it reads the captured top-10 and builds/reports the lists. Outputs under private/lab/rc3/h2/; stdout is counts/rates only.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as h  # noqa: E402
from build_chain_list import key as norm_key  # noqa: E402

H2 = h.OUT / 'h2'
H0_RECS = h.OUT / 'h0' / 'replay-recs-tune-rc2-h0.json'
CHAIN = HERE / 'chain_list.jsonl'
GUIDE = HERE.parents[0].parent / 'docs' / 'category-guide.md'
K = 10


def category_names() -> dict[str, str]:
    """Chain-list ids (snake_case) -> household taxonomy display names; guide bullet order equals CATEGORY_KEYS order."""
    from build_chain_list import CATEGORIES
    names = [m.group(1) for m in (re.match(r'- ([^:]+):', l) for l in GUIDE.read_text(encoding='utf-8').splitlines()) if m]
    assert len(names) == len(CATEGORIES) == 23
    return dict(zip(CATEGORIES, names, strict=True))


def guide_defs() -> dict[str, str]:
    """Display name -> short definition from docs/category-guide.md."""
    out = {}
    for l in GUIDE.read_text(encoding='utf-8').splitlines():
        m = re.match(r'- ([^:]+): (.*)', l)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


class ChainPrior:
    """Whole-token match of chain-list variants in the normalized descriptor. Longest matching variant wins; ties keep file order."""

    def __init__(self) -> None:
        self.names = category_names()
        self.index: list[tuple[str, str, bool]] = []  # (padded normalized variant, display category, ambiguous)
        for line in CHAIN.read_text(encoding='utf-8').splitlines():
            e = json.loads(line)
            for v in {norm_key(x) for x in e['variants'] + [e['brand']]}:
                if len(v) >= 4:
                    self.index.append((f' {v} ', self.names[e['category']], e['ambiguous']))
        self.index.sort(key=lambda t: -len(t[0]))

    def match(self, descriptor: str) -> list[str]:
        text = f' {norm_key(descriptor)} '
        out: list[str] = []
        for v, cat, _ in self.index:
            if v in text and cat not in out:
                out.append(cat)
        return out


def build_list(mem: list[str], top10: list[str], prior: list[str], k: int = K) -> list[str]:
    """Memory labels, model top-k, then the chain prior; dedupe; cap k with the prior's slots reserved."""
    head = list(dict.fromkeys(mem + top10))
    extra = [c for c in prior if c not in head][:2]
    return head[:k - len(extra)] + extra


# ---------------------------------------------------------------- replay capture


def _lr_rows_k(model, rows):
    p = model.lr.predict_proba(model.tf.transform([r['raw_description'].lower() for r in rows]))
    out = []
    for i, r in enumerate(rows):
        order = p[i].argsort()[::-1]
        out.append({'id': r['id'], 'mk2': r['mk2'], 'gold': r.get('gold'), 'syn': h._S['syn_lookup'].get(r['mk2']), 'abstain': False,
                    'look': None, 'plc': None, 'pls': 0., 'm': (str(model.lr.classes_[order[0]]), float(p[i][order[0]])),
                    'top3': [str(model.lr.classes_[j]) for j in order[:3]],
                    'top10': [str(model.lr.classes_[j]) for j in order[:K]]})
    return out


def _winit_k(mode, rows, levers):
    h._winit(mode, rows, levers)
    h._lr_rows = _lr_rows_k  # _chain_fit resolves _lr_rows in the worker's harness module


class TopKChain(h.Chain):
    def _month_model(self, month_rows):
        scored, p, info = super()._month_model(month_rows)
        self.top10 = getattr(self, 'top10', {}) | {i: r['top10'] for i, r in scored.items()}
        return scored, p, info


def replay_topk(workers: int, scope: str = 'tune') -> tuple[list[dict], dict, float]:
    """H0 rc2 warm replay (Chain h0=True) over the pool rows of `scope` ('tune' | 'all'), capturing the month-model top-10 per row.
    scope 'all' is the confirm path: the same full-timeline replay as harness.run_confirm1 (tune rows carry the app's labels: gold on asked rows,
    own output on silent rows; fits see only earlier months). Returns (records, top10 by id, seconds)."""
    t0 = time.time()
    rows = h.load_pool(scope)
    with ProcessPoolExecutor(workers, initializer=_winit_k, initargs=('pool', rows, False)) as pool:
        chain = TopKChain(rows, 'rc2', pool, h0=True)
        recs = chain.run()
    return recs, chain.top10, round(time.time() - t0, 1)


def capture(workers: int) -> dict:
    recs, top10, secs = replay_topk(workers, 'tune')
    old = json.loads(H0_RECS.read_text(encoding='utf-8'))
    same = sum(all(a[k] == b[k] for k in ('id', 'action', 'label', 'src', 'top1', 'mtop1', 'mpred', 'cost')) for a, b in zip(recs, old))
    assert len(recs) == len(old) and same == len(old), f'replay mismatch: {same}/{len(old)}'
    H2.mkdir(parents=True, exist_ok=True)
    (H2 / 'top10-tune.json').write_text(json.dumps(top10), encoding='utf-8')
    return {'rows': len(recs), 'reproduced_h0_records': same, 'seconds': secs}


# ---------------------------------------------------------------- lists + recall


def memory_at_row(recs: list[dict]) -> dict[str, list[str]]:
    """Memory labels of the row's key before it was processed (H0 provenance rules), replayed from the records in order."""
    mem: dict[str, dict[str, str]] = defaultdict(dict)
    out: dict[str, list[str]] = {}
    for r in recs:
        d = mem[r['mk2']]
        out[r['id']] = list(d)
        if r['action'] == 'silent':
            d.setdefault(r['label'], 'prov')
        else:
            for l in [l for l, v in d.items() if v == 'prov']:
                del d[l]
            d[r['gold']] = 'conf'
        if len(out[r['id']]) > 1:
            assert r['action'] == 'ask'
        elif len(out[r['id']]) == 1:
            assert r['action'] == 'silent'
    return out


def build_lists(recs: list[dict], top10: dict, pool_rows: list[dict], only: set[str] | None = None) -> list[dict]:
    """Candidate lists for the ASKED rows of `recs` (restricted to ids in `only` when given). Memory is replayed over ALL records in order."""
    mem = memory_at_row(recs)
    pool = {r['id']: r for r in pool_rows}
    prior = ChainPrior()
    out = []
    for r in recs:
        if r['action'] != 'ask' or (only is not None and r['id'] not in only):
            continue
        p = pool[r['id']]
        pr = prior.match(p['raw_description'])
        cand = build_list(mem[r['id']], top10[r['id']], pr)
        out.append({'id': r['id'], 'grp': r['grp'], 'month': r['month'], 'gold': r['gold'], 'mem': mem[r['id']], 'prior': pr, 'cand': cand,
                    'h0_top1_ok': r['top1_ok'], 'h0_top3_ok': r['top3_ok'], 'h0_cost': r['cost'], 'first_seen': r['first_seen'],
                    'm3': r['m3'], 'in_list': r['gold'] in cand,
                    'in_mem_or_top10': r['gold'] in mem[r['id']] or r['gold'] in top10[r['id']]})
    return out


def build_tune_lists() -> list[dict]:
    recs = json.loads(H0_RECS.read_text(encoding='utf-8'))
    top10 = json.loads((H2 / 'top10-tune.json').read_text(encoding='utf-8'))
    return build_lists(recs, top10, h.load_pool('tune'))


def recall_report(rows: list[dict]) -> dict:
    n = len(rows)
    rate = lambda f: round(sum(f(r) for r in rows) / n, 4)
    rep = {'asked_rows': n, 'asked_rows_with_memory': sum(bool(r['mem']) for r in rows), 'asked_rows_with_prior': sum(bool(r['prior']) for r in rows),
           'h0_baseline_top1': rate(lambda r: r['h0_top1_ok']), 'h0_baseline_top3': rate(lambda r: r['h0_top3_ok'])}
    for k in (3, 5, 10):
        rep[f'h2_recall_at_{k}'] = rate(lambda r, k=k: r['gold'] in r['cand'][:k])
    rep['h2_recall_at_1'] = rate(lambda r: r['gold'] in r['cand'][:1])
    rep['model_only_top10_recall'] = None
    rep['prior_only_gold'] = sum(r['gold'] in r['prior'] and not r['in_mem_or_top10'] for r in rows)
    rep['prior_top1_when_matched'] = round(sum(r['prior'][0] == r['gold'] for r in rows if r['prior']) / max(1, sum(bool(r['prior']) for r in rows)), 4)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=20)
    ap.add_argument('--replay', action='store_true')
    a = ap.parse_args()
    H2.mkdir(parents=True, exist_ok=True)
    rep: dict = {'chain_list_sha256': hashlib.sha256(CHAIN.read_bytes()).hexdigest(), 'h0_records_sha256': hashlib.sha256(H0_RECS.read_bytes()).hexdigest()}
    if a.replay:
        rep['capture'] = capture(a.workers)
    rows = build_tune_lists()
    (H2 / 'candidates-tune.json').write_text(json.dumps(rows), encoding='utf-8')
    top10 = json.loads((H2 / 'top10-tune.json').read_text(encoding='utf-8'))
    recs = {r['id']: r for r in json.loads(H0_RECS.read_text(encoding='utf-8'))}
    rep['h2'] = recall_report(rows)
    rep['h2']['model_only_top10_recall'] = round(sum(r['gold'] in top10[r['id']] for r in rows) / len(rows), 4)
    rep['h2']['model_only_top3_recall'] = round(sum(r['gold'] in top10[r['id']][:3] for r in rows) / len(rows), 4)
    (H2 / 'h2-tune.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
