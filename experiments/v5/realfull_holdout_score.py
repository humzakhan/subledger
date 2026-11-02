"""User-run, one-time holdout score for the shipped v5 realfull categorizer. Prints aggregates only.

Usage (the user runs this; agents never read the holdout):
  python realfull_holdout_score.py --model-dir DIR --gold FILE.csv|FILE.jsonl --desc-col raw_description --gold-col category
      [--statement-col statement_id] [--guide-sha SHA]
Rows with an empty gold value are skipped and counted. Labels must follow docs/category-guide.md; pass --guide-sha
to record which guide version the labels used (frozen v5 guide starts 16c33e58a09d).
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from realfull_predict import categorize  # noqa: E402


def read(p: Path) -> list[dict]:
    if p.suffix.lower() == '.csv':
        with p.open(encoding='utf-8-sig', newline='') as fh:
            return list(csv.DictReader(fh))
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--model-dir', type=Path, required=True); ap.add_argument('--gold', type=Path, required=True)
    ap.add_argument('--desc-col', default='raw_description'); ap.add_argument('--gold-col', default='category')
    ap.add_argument('--statement-col', default='statement_id'); ap.add_argument('--guide-sha', default='unstated')
    a = ap.parse_args()
    src = read(a.gold)
    rows = [{'raw_description': r[a.desc_col], 'gold': r[a.gold_col].strip(), 'statement_id': str(r.get(a.statement_col, ''))}
            for r in src if (r.get(a.gold_col) or '').strip()]
    preds = categorize(a.model_dir, [dict(r) for r in rows])
    cov = [(r, p) for r, p in zip(rows, preds) if p['category']]
    ok = sum(p['category'] == r['gold'] for r, p in cov)
    by = {}
    for r, p in zip(rows, preds):
        by.setdefault(r['statement_id'], []).append((p['category'], r['gold']))
    rng = random.Random(20261103); sts = sorted(by); v = []
    for _ in range(2000):
        s = [x for k in (rng.choice(sts) for _ in sts) for x in by[k] if x[0]]
        if s:
            v.append(sum(c == g for c, g in s) / len(s))
    v.sort()
    print(json.dumps({'labelled_rows': len(rows), 'skipped_unlabelled': len(src) - len(rows), 'guide_sha': a.guide_sha,
                      'covered': len(cov), 'correct': ok, 'coverage': round(len(cov) / len(rows), 4) if rows else None,
                      'precision': round(ok / len(cov), 4) if cov else None,
                      'precision_ci95_statement_bootstrap': [round(v[int(.025 * (len(v) - 1))], 4), round(v[int(.975 * (len(v) - 1))], 4)] if v else None,
                      'by_source': dict(Counter(p['source'] for p in preds))}, indent=1))


if __name__ == '__main__':
    main()
