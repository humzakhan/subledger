"""v5 realfull categorizer, round 2: lookup + optional public lexicon tier + TF-IDF logistic, optional augmentation.

Usage:
  python realfull_cat2.py LABELLED.jsonl --mode cv  --out REPORT.json [--lexicon LEX.jsonl]
  python realfull_cat2.py LABELLED.jsonl --mode dev --arm ARM --out REPORT.json [--lexicon LEX.jsonl]
  python realfull_cat2.py LABELLED.jsonl --mode fit --arm ARM --model-dir DIR --out REPORT.json [--lexicon LEX.jsonl]
Arms: a (baseline), aL (lexicon tier + lexicon rows), aG (augmentation), aLG (both).
Stdout and reports are aggregate only. Held-out folds score original rows only; variants are fit-only.
U = correct - 19 * wrong; ties choose the higher threshold. Lexicon tier per category is CV-gated by the same U rule.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import pickle
import random
import re

GRID = (.3, .4, .5, .6, .7, .8, .9, .95, .97, .98, .99)
ARMS = ('a', 'aL', 'aG', 'aLG')
LEX_WEIGHT = .3
MAX_VARIANTS = 4
VERSION = 'realfull-cat2-v1'
# Frozen augmentation patterns (generic bank-descriptor noise; no row content).
PREFIXES = ('SQ *', 'TST* ', 'PAYPAL *', 'SP ', 'IC* ', 'FS *')
CITIES = ('MONTREAL QC', 'LAVAL QC', 'QUEBEC QC', 'LONGUEUIL QC', 'GATINEAU QC', 'TORONTO ON', 'OTTAWA ON', 'MISSISSAUGA ON',
          'VANCOUVER BC', 'CALGARY AB', 'SHERBROOKE QC', 'TROIS-RIVIERES QC', 'BROSSARD QC', 'TERREBONNE QC')


def norm(s: str) -> str:
    return re.sub(r'[^A-Z0-9]+', ' ', s.upper()).strip()


def fold_of(key: str, k: int, salt: str) -> int:
    return int(hashlib.sha256(f'{salt}|{key}'.encode()).hexdigest(), 16) % k


def variants(r: dict) -> list[dict]:
    rng = random.Random(f'aug|{r["id"]}')
    base = re.sub(r'\s+', ' ', r['raw_description']).strip()
    core = re.sub(r'\s+#?\d{3,}.*$', '', base) or base
    ops = [lambda s: f'{s} #{rng.randint(100, 9999)}', lambda s: f'{s} {rng.choice(CITIES)}', lambda s: rng.choice(PREFIXES) + s,
           lambda s: s[:rng.randint(18, 25)], lambda s: f'{core} {rng.randint(10, 999)} {rng.choice(CITIES)}', lambda s: s.lower().title()]
    out, seen = [], {base.lower()}
    for op in rng.sample(ops, len(ops)):
        t = op(base).strip()
        if t.lower() not in seen and len(t) >= 3:
            seen.add(t.lower()); out.append({**r, 'raw_description': t, 'aug': True})
        if len(out) == MAX_VARIANTS:
            break
    return out


def load_lexicon(path: Path | None) -> list[tuple[str, str]]:
    if not path:
        return []
    toks = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            e = json.loads(line)
            for t in {e['brand'], *e.get('tokens', [])}:
                n = norm(t)
                if len(n.replace(' ', '')) >= 4:
                    toks.append((n, e['category']))
    best: dict[str, set] = defaultdict(set)
    for n, c in toks:
        best[n].add(c)
    return sorted(((n, next(iter(c))) for n, c in best.items() if len(c) == 1), key=lambda x: -len(x[0]))


def lex_hit(desc: str, lex: list[tuple[str, str]]) -> str | None:
    d = f' {norm(desc)} '
    for n, c in lex:  # longest token first
        if f' {n} ' in d or d.startswith(f' {n}'):
            return c
    return None


class Model:
    def __init__(self, train: list[dict], arm: str, lex: list[tuple[str, str]]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        self.arm, self.lex = arm, (lex if 'L' in arm else [])
        hist = defaultdict(set)
        for r in train:
            hist[r['mk2']].add(r['gold'])
        self.lookup = {k: next(iter(v)) for k, v in hist.items() if len(v) == 1}
        self.conflict = {k for k, v in hist.items() if len(v) > 1}
        fit = list(train)
        if 'G' in arm:
            fit += [v for r in train for v in variants(r)]
        texts = [r['raw_description'].lower() for r in fit]; y = [r['gold'] for r in fit]; w = [1.] * len(fit)
        if self.lex:
            texts += [n.lower() for n, _ in self.lex]; y += [c for _, c in self.lex]; w += [LEX_WEIGHT] * len(self.lex)
        self.tf = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, max_features=40000)
        self.lr = LogisticRegression(C=4., max_iter=3000).fit(self.tf.fit_transform(texts), y, sample_weight=w)

    def score(self, rows: list[dict]) -> list[dict]:
        p = self.lr.predict_proba(self.tf.transform([r['raw_description'].lower() for r in rows]))
        out = []
        for i, r in enumerate(rows):
            j = int(p[i].argmax())
            out.append({'id': r['id'], 'gold': r.get('gold'), 'statement': r['statement_id'], 'tier': r.get('tier'), 'mk2': r['mk2'],
                        'seen': r['mk2'] in self.lookup or r['mk2'] in self.conflict, 'look': self.lookup.get(r['mk2']),
                        'abstain': r['mk2'] in self.conflict, 'lex': lex_hit(r['raw_description'], self.lex) if self.lex else None,
                        'm': (str(self.lr.classes_[j]), float(p[i][j]))})
        return out


def predict(rec: dict, t: float, allow: set) -> tuple[str | None, float]:
    if rec['abstain']:
        return None, 0.
    if rec['look']:
        return rec['look'], 3.
    if rec['lex'] and rec['lex'] in allow:
        return rec['lex'], 2.
    label, conf = rec['m']
    return (label, conf) if conf >= t else (None, conf)


def metrics(recs: list[dict], t: float, allow: set) -> dict:
    ps = [predict(r, t, allow)[0] for r in recs]
    cov = sum(p is not None for p in ps); ok = sum(p is not None and p == r['gold'] for p, r in zip(ps, recs))
    return {'rows': len(recs), 'covered': cov, 'correct': ok, 'wrong': cov - ok, 'U': ok - 19 * (cov - ok),
            'coverage': round(cov / len(recs), 4) if recs else None, 'precision': round(ok / cov, 4) if cov else None}


def cv_scores(rows: list[dict], arm: str, lex, k: int, salt: str) -> list[dict]:
    out = []
    for f in range(k):
        tr = [r for r in rows if fold_of(r['mk2'], k, salt) != f]; held = [r for r in rows if fold_of(r['mk2'], k, salt) == f]
        if tr and held:
            out += Model(tr, arm, lex).score(held)
    return out


def tune(rows: list[dict], arm: str, lex, salt: str) -> tuple[float, set]:
    recs = cv_scores(rows, arm, lex, 4, salt)
    allow = set()
    if 'L' in arm:  # per-category lexicon gate: keep a category only if its lexicon-tier hits have U > 0
        by = defaultdict(lambda: [0, 0])
        for r in recs:
            if not r['abstain'] and not r['look'] and r['lex']:
                by[r['lex']][0] += r['lex'] == r['gold']; by[r['lex']][1] += r['lex'] != r['gold']
        allow = {c for c, (ok, bad) in by.items() if ok - 19 * bad > 0}
    t = max(GRID, key=lambda t: (metrics(recs, t, allow)['U'], t))
    return t, allow


def cov_at(recs: list[dict], allow: set, target: float = .95) -> float:
    s = sorted(((predict(r, 0., allow)[1], predict(r, 0., allow)[0] == r['gold']) for r in recs if not r['abstain']), reverse=True)
    best = ok = 0
    for i, (_, hit) in enumerate(s, 1):
        ok += hit
        if ok / i >= target:
            best = i
    return round(best / len(recs), 4) if recs else 0.


def boot_prec(recs: list[dict], t: float, allow: set, draws: int = 2000) -> list[float]:
    by = defaultdict(list)
    for r in recs:
        by[r['statement']].append(r)
    sts = sorted(by); rng = random.Random(20261102); v = []
    for _ in range(draws):
        m = metrics([r for s in (rng.choice(sts) for _ in sts) for r in by[s]], t, allow)
        if m['precision'] is not None:
            v.append(m['precision'])
    v.sort()
    return [v[int(.025 * (len(v) - 1))], v[int(.975 * (len(v) - 1))]] if v else [None, None]


def summary(recs: list[dict], t: float, allow: set) -> dict:
    sub = lambda f: metrics([r for r in recs if f(r)], t, allow)
    return {'all': metrics(recs, t, allow), 'claude': sub(lambda r: r['tier'] and r['tier'].startswith('claude')),
            'user': sub(lambda r: r['tier'] in ('user-gold', 'user-confirmed')), 'seen': sub(lambda r: r['seen']),
            'unseen': sub(lambda r: not r['seen']), 'lexicon_tier_hits': sum(1 for r in recs if r['lex'] in allow and not r['look'] and not r['abstain'])}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('rows', type=Path); ap.add_argument('--mode', choices=('cv', 'dev', 'fit'), required=True)
    ap.add_argument('--arm', choices=ARMS); ap.add_argument('--lexicon', type=Path); ap.add_argument('--model-dir', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in a.rows.read_text(encoding='utf-8').splitlines() if l.strip()]
    train = [r for r in rows if r['split'] == 'train']; dev = [r for r in rows if r['split'] == 'dev']
    assert not {r['statement_id'] for r in train} & {r['statement_id'] for r in dev}, 'statement_overlap'
    lex = load_lexicon(a.lexicon)
    arms = [x for x in ARMS if 'L' not in x or lex]
    rep = {'version': VERSION, 'mode': a.mode, 'grid': GRID, 'labelled_sha256': sha(a.rows), 'lexicon_sha256': sha(a.lexicon) if a.lexicon else None,
           'lexicon_tokens': len(lex)}
    if lex:  # independence check: lexicon-token hit rate on train vs dev merchants (aggregate)
        hit = lambda rs: round(sum(1 for k in {r['mk2']: r for r in rs}.values() if lex_hit(k['raw_description'], lex)) / len({r['mk2'] for r in rs}), 4)
        rep['lexicon_mk2_hit_rate'] = {'train': hit(train), 'dev': hit(dev)}
    if a.mode == 'cv':
        rep['arms'] = {}
        for arm in arms:
            pooled, folds = [], []
            for f in range(5):
                tr = [r for r in train if fold_of(r['mk2'], 5, 'outer') != f]; held = [r for r in train if fold_of(r['mk2'], 5, 'outer') == f]
                t, allow = tune(tr, arm, lex, f'inner-{f}')
                folds.append({'t': t, 'allow': sorted(allow)})
                pooled += [{**r, 'pred': predict(r, t, allow)[0]} for r in Model(tr, arm, lex).score(held)]
            cov = sum(r['pred'] is not None for r in pooled); ok = sum(r['pred'] == r['gold'] for r in pooled if r['pred'])
            rep['arms'][arm] = {'rows': len(pooled), 'covered': cov, 'correct': ok, 'U': ok - 19 * (cov - ok), 'coverage': round(cov / len(pooled), 4),
                                'precision': round(ok / cov, 4) if cov else None, 'oracle_cov_p95': cov_at(pooled, set().union(*(set(x['allow']) for x in folds))),
                                'folds': folds}
            print(arm, {k: v for k, v in rep['arms'][arm].items() if k != 'folds'}, flush=True)
        rep['chosen'] = max(arms, key=lambda x: (rep['arms'][x]['U'], -arms.index(x)))
    elif a.mode == 'dev':
        t, allow = tune(train, a.arm, lex, 'inner-full')
        rep['frozen'] = {'arm': a.arm, 't': t, 'allow': sorted(allow)}
        a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')  # frozen before dev is scored
        recs = Model(train, a.arm, lex).score(dev)
        rep['dev'] = summary(recs, t, allow); rep['dev_precision_ci95'] = boot_prec(recs, t, allow); rep['dev_oracle_cov_p95'] = cov_at(recs, allow)
    else:
        both = train + dev
        t, allow = tune(both, a.arm, lex, 'inner-final')
        model = Model(both, a.arm, lex)
        a.model_dir.mkdir(parents=True, exist_ok=True)
        with open(a.model_dir / 'model.pkl', 'wb') as fh:
            pickle.dump({'model': model, 't': t, 'allow': allow, 'version': VERSION}, fh)
        card = {**rep, 'arm': a.arm, 'threshold': t, 'lexicon_allow': sorted(allow), 'fit_rows': len(both),
                'fit_tiers': dict(Counter(r['tier'] for r in both)), 'model_sha256': sha(a.model_dir / 'model.pkl'),
                'note': 'Fit on train+dev; dev numbers describe the train-only model. Private (D-009): trained on real rows.'}
        (a.model_dir / 'card.json').write_text(json.dumps(card, indent=1), encoding='utf-8')
        rep.update(card)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in rep.items() if k not in ('arms', 'folds')}, indent=1, default=str))


if __name__ == '__main__':  # run via the module so pickled classes resolve as realfull_cat2.Model
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    import realfull_cat2
    realfull_cat2.main()
