"""Run the saved v5 realfull categorizer / matcher on new rows (local, offline).

Usage:
  python realfull_predict.py cat   --model-dir DIR --rows ROWS.jsonl --out PRED.jsonl
  python realfull_predict.py match --model-dir DIR --rows ROWS.jsonl --out PAIRS.jsonl
cat rows need raw_description (mk2 is computed if absent). match rows need id, account, account_type, amount
(bank perspective: money out negative), date, raw_description. Output holds predictions only; stdout is counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import pickle
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]


def load(model_dir: Path) -> dict:
    import realfull_cat2  # noqa: F401  (class definitions for unpickling)
    import realfull_match2  # noqa: F401
    with open(model_dir / 'model.pkl', 'rb') as fh:
        return pickle.load(fh)


def categorize(model_dir: Path, rows: list[dict]) -> list[dict]:
    from realfull_cat2 import predict
    from finlab.lab.diagnose import merchant_key_v2
    b = load(model_dir)
    for r in rows:
        r.setdefault('mk2', merchant_key_v2(r['raw_description'])); r.setdefault('statement_id', ''); r.setdefault('id', '')
    out = []
    for r, rec in zip(rows, b['model'].score(rows)):
        label, conf = predict(rec, b['t'], b['allow'])
        src = 'abstain-conflict' if rec['abstain'] else 'lookup' if rec['look'] else 'lexicon' if rec['lex'] in b['allow'] and rec['lex'] else 'model'
        out.append({'id': r.get('id'), 'category': label, 'source': src if label else 'abstain', 'score': round(conf, 4)})
    return out


def candidates(rows: list[dict]) -> list[tuple[dict, dict]]:
    rows = sorted(rows, key=lambda r: r['date']); out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if (date.fromisoformat(b['date']) - date.fromisoformat(a['date'])).days > 10:
                break
            x, y = Decimal(str(a['amount'])), Decimal(str(b['amount']))
            if x and y and x * y < 0 and a['account'] != b['account'] and abs(abs(x) - abs(y)) <= Decimal('0.02') * max(abs(x), abs(y)):
                out.append((a, b))
    return out


def match(model_dir: Path, rows: list[dict]) -> list[dict]:
    import realfull_match as m1
    from realfull_match2 import prob, tiers
    b = load(model_dir)
    cands = candidates(rows)
    ends = [(m1.endpoint({**a, 'posted_date': a['date']}), m1.endpoint({**c, 'posted_date': c['date']})) for a, c in cands]
    feats = m1.featurize(ends); ps = prob(b['bundle'], feats)
    pairs = [{'pair_id': f"{a['id']}|{c['id']}", 'txn_a': a['id'], 'txn_b': c['id']} for a, c in cands]
    auto, sug = tiers(pairs, feats, ps, b['t_auto'])
    return [{**p, 'decision': 'auto' if au else 'suggest', 'p': round(float(q), 4)} for p, au, s, q in zip(pairs, auto, sug, ps) if au or s]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('task', choices=('cat', 'match')); ap.add_argument('--model-dir', type=Path, required=True)
    ap.add_argument('--rows', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    res = (categorize if a.task == 'cat' else match)(a.model_dir, jl(a.rows))
    a.out.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in res), encoding='utf-8')
    print(a.task, len(res), dict(Counter(r.get('source') or r.get('decision') for r in res)))


if __name__ == '__main__':
    main()
