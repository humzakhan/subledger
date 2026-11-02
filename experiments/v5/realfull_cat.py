"""v5 realfull categorizer candidates: merchant-grouped nested CV on train, one frozen dev run.

Usage: python realfull_cat.py LABELLED.jsonl --out REPORT.json [--dev]
Rows need id, split, statement_id, raw_description, gold, mk2, tier. Stdout is aggregate only.
Candidates: a = lookup + TF-IDF, b = lookup + e5 logistic, c = lookup + lexicon + e5 logistic.
U = correct - 19 * wrong (95% precision break-even); ties choose the higher threshold.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import random

GRID = (.3, .4, .5, .6, .7, .8, .9, .95)
ARMS = ('a', 'b', 'c')
E5 = 'intfloat/multilingual-e5-base'


def e5_path() -> str:
    snaps = sorted((Path.home() / '.cache/huggingface/hub/models--intfloat--multilingual-e5-base/snapshots').glob('*/config.json'))
    if not snaps:
        raise FileNotFoundError('e5_not_prefetched')
    return str(snaps[-1].parent)


def embed(texts: list[str]) -> 'object':
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    import torch
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(e5_path(), local_files_only=True)
    model = AutoModel.from_pretrained(e5_path(), local_files_only=True).eval()
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    out = []
    with torch.inference_mode():
        for i in range(0, len(texts), 64):
            batch = tok(['query: ' + t for t in texts[i:i + 64]], padding=True, truncation=True, max_length=64, return_tensors='pt')
            h = model(**batch).last_hidden_state
            m = batch['attention_mask'].unsqueeze(-1).float()
            v = (h * m).sum(1) / m.sum(1)
            out.append(torch.nn.functional.normalize(v, dim=-1))
    return torch.cat(out).numpy()


def fold_of(key: str, k: int, salt: str) -> int:
    return int(hashlib.sha256(f'{salt}|{key}'.encode()).hexdigest(), 16) % k


class Models:
    """Fits per-arm scorers on a training subset; vectors are precomputed per row id."""

    def __init__(self, train: list[dict], vec: dict, entries: dict | None):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        import numpy as np
        self.entries = entries
        hist = defaultdict(set)
        for r in train:
            hist[r['mk2']].add(r['gold'])
        self.lookup = {k: next(iter(v)) for k, v in hist.items() if len(v) == 1}
        self.conflict = {k for k, v in hist.items() if len(v) > 1}
        y = [r['gold'] for r in train]
        self.single = y[0] if len(set(y)) == 1 else None
        if self.single is None:
            self.tf = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, max_features=20000)
            xt = self.tf.fit_transform([r['raw_description'].lower() for r in train])
            self.lt = LogisticRegression(C=4., max_iter=2000).fit(xt, y)
            self.le = LogisticRegression(C=4., max_iter=2000).fit(np.stack([vec[r['id']] for r in train]), y)
        self.vec = vec

    def score(self, rows: list[dict]) -> list[dict]:
        import numpy as np
        from finlab.lab.diagnose import lex_predict
        if self.single is None:
            pt = self.lt.predict_proba(self.tf.transform([r['raw_description'].lower() for r in rows]))
            pe = self.le.predict_proba(np.stack([self.vec[r['id']] for r in rows]))
        out = []
        for i, r in enumerate(rows):
            if self.single is None:
                ta, ea = int(pt[i].argmax()), int(pe[i].argmax())
                t = (self.lt.classes_[ta], float(pt[i][ta])); e = (self.le.classes_[ea], float(pe[i][ea]))
            else:
                t = e = (self.single, 1.)
            look = self.lookup.get(r['mk2'])
            lex = lex_predict(r, self.entries) if self.entries else None
            out.append({'id': r['id'], 'gold': r['gold'], 'statement': r['statement_id'], 'tier': r['tier'],
                        'seen': r['mk2'] in self.lookup or r['mk2'] in self.conflict,
                        'look': look, 'abstain': r['mk2'] in self.conflict, 'lex': lex, 'a': t, 'b': e, 'c': e})
        return out


def predict(rec: dict, arm: str, t: float) -> tuple[str | None, float]:
    """Returns (label, score) where score orders confidence for coverage curves."""
    if rec['abstain']:
        return None, 0.
    if rec['look']:
        return rec['look'], 2.
    if arm == 'c' and rec['lex']:
        return rec['lex'], 1.5
    label, conf = rec[arm]
    return (label, conf) if conf >= t else (None, conf)


def counts(recs: list[dict], arm: str, t: float) -> list[int]:
    ps = [predict(r, arm, t)[0] for r in recs]
    return [len(recs), sum(p is not None for p in ps), sum(p is not None and p == r['gold'] for p, r in zip(ps, recs))]


def metrics(c: list[int]) -> dict:
    n, cov, ok = c
    return {'rows': n, 'covered': cov, 'correct': ok, 'wrong': cov - ok, 'U': ok - 19 * (cov - ok),
            'coverage': cov / n if n else None, 'precision': ok / cov if cov else None}


def grouped_cache(train: list[dict], vec: dict, entries, k: int, salt: str) -> list[dict]:
    cached = []
    for f in range(k):
        tr = [r for r in train if fold_of(r['mk2'], k, salt) != f]
        held = [r for r in train if fold_of(r['mk2'], k, salt) == f]
        if held and tr:
            cached += Models(tr, vec, entries).score(held)
    return cached


def tune(train: list[dict], vec: dict, entries, salt: str) -> dict:
    cached = grouped_cache(train, vec, entries, 4, salt)
    return {a: max(GRID, key=lambda t: (metrics(counts(cached, a, t))['U'], t)) for a in ARMS}


def cov_at(recs: list[dict], arm: str, target: float = .95) -> float:
    scored = sorted(((predict(r, arm, 0.)[1], predict(r, arm, 0.)[0] == r['gold']) for r in recs if not r['abstain']), reverse=True)
    best, ok = 0, 0
    for i, (_, hit) in enumerate(scored, 1):
        ok += hit
        if ok / i >= target:
            best = i
    return best / len(recs) if recs else 0.


def boot(recs_by_arm: dict, fn, pairs: list[tuple[str, str | None]], draws: int = 2000) -> dict:
    statements = sorted({r['statement'] for r in next(iter(recs_by_arm.values()))})
    rng = random.Random(20261102)
    by = {a: defaultdict(list) for a in recs_by_arm}
    for a, recs in recs_by_arm.items():
        for r in recs:
            by[a][r['statement']].append(r)
    out = {}
    samples = defaultdict(list)
    for _ in range(draws):
        keys = [rng.choice(statements) for _ in statements]
        vals = {a: fn([r for s in keys for r in by[a][s]], a) for a in recs_by_arm}
        for left, right in pairs:
            if vals[left] is None or (right and vals[right] is None):
                continue
            samples[(left, right)].append(vals[left] - (vals[right] if right else 0.))
    for (left, right), v in samples.items():
        v.sort()
        out[f'{left}-{right}' if right else left] = [round(v[int(.025 * (len(v) - 1))], 4), round(v[int(.975 * (len(v) - 1))], 4)]
    return out


def summary(recs: list[dict], arm: str, t: float) -> dict:
    sub = lambda f: metrics(counts([r for r in recs if f(r)], arm, t))
    return {'all': metrics(counts(recs, arm, t)), 'claude_double': sub(lambda r: r['tier'] == 'claude-double'),
            'seen': sub(lambda r: r['seen']), 'unseen': sub(lambda r: not r['seen'])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('rows', type=Path); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--dev', action='store_true')
    args = ap.parse_args()
    rows = [json.loads(l) for l in args.rows.read_text(encoding='utf-8').splitlines() if l.strip()]
    train = [r for r in rows if r['split'] == 'train']; dev = [r for r in rows if r['split'] == 'dev']
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}, 'statement_overlap'
    try:
        from finlab.lab.diagnose import lexicon
        entries = lexicon()['entries']
    except FileNotFoundError:
        entries = None
    used = train + dev if args.dev else train
    vectors = embed([r['raw_description'] for r in used])
    vec = {r['id']: v for r, v in zip(used, vectors)}
    report = {'mode': 'dev' if args.dev else 'nested_grouped_cv', 'encoder': E5, 'grid': GRID, 'lexicon': entries is not None}
    if args.dev:
        frozen = tune(train, vec, entries, 'inner-full')
        report['frozen_thresholds'] = frozen
        args.out.write_text(json.dumps(report, indent=1), encoding='utf-8')  # frozen before scoring dev
        recs = Models(train, vec, entries).score(dev)
        report['arms'] = {a: summary(recs, a, frozen[a]) for a in ARMS}
        prec = lambda rs, a: metrics(counts(rs, a, frozen[a]))['precision']
        report['precision_ci95'] = boot({a: recs for a in ARMS}, prec, [(a, None) for a in ARMS])
        report['coverage_at_p95_oracle'] = {a: round(cov_at(recs, a), 4) for a in ARMS}
    else:
        per = {a: [] for a in ARMS}; folds = []
        for f in range(5):
            tr = [r for r in train if fold_of(r['mk2'], 5, 'outer') != f]
            held = [r for r in train if fold_of(r['mk2'], 5, 'outer') == f]
            th = tune(tr, vec, entries, f'inner-{f}')
            recs = Models(tr, vec, entries).score(held)
            folds.append(th)
            for a in ARMS:
                per[a] += [{**r, 'pred': predict(r, a, th[a])[0]} for r in recs]
        report['folds'] = folds
        mt = lambda rs: metrics([len(rs), sum(r['pred'] is not None for r in rs), sum(r['pred'] == r['gold'] for r in rs if r['pred'])])
        report['arms'] = {a: {'all': mt(per[a]), 'claude_double': mt([r for r in per[a] if r['tier'] == 'claude-double'])} for a in ARMS}
        report['coverage_at_p95_pooled'] = {a: round(cov_at(per[a], a), 4) for a in ARMS}
        report['U_ci95'] = boot(per, lambda rs, a: mt(rs)['U'], [('b', 'a'), ('c', 'a'), ('c', 'b')])
        report['cov95_ci95'] = boot(per, lambda rs, a: cov_at(rs, a), [('b', 'a'), ('c', 'a'), ('c', 'b')], draws=500)
        report['chosen'] = max(ARMS, key=lambda a: (report['arms'][a]['all']['U'], -ARMS.index(a)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps({k: report[k] for k in report if k not in ('folds',)}, indent=1))


if __name__ == '__main__':
    main()
