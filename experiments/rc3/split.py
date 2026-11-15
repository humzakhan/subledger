"""rc3 split (plan v2 S0 step 2): one calendar cut on a month boundary across all accounts; earlier ~70% of usable rows = tune, rest = confirm.

Matcher legs (Internal transfer / Credit card payment rows on different accounts, equal absolute amount, <= 5 days apart) that straddle the
cut move to confirm together. Writes private/lab/rc3/split.json (+ split.sha256.txt); stdout = counts only.
Run: uv run --quiet python experiments/rc3/split.py
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from finlab.lab.paths import lab_root  # noqa: E402

OUT = lab_root() / 'rc3'
TRANSFER = {'Internal transfer', 'Credit card payment'}
WINDOW_DAYS = 5
TARGET = 0.70


def pairs(rows: list[dict]) -> list[tuple[dict, dict]]:
    legs = [r for r in rows if r['gold'] in TRANSFER]
    cands = []
    for i, a in enumerate(legs):
        for b in legs[i + 1:]:
            if a['account'] == b['account'] or abs(Decimal(a['amount'])) != abs(Decimal(b['amount'])):
                continue
            gap = abs((date.fromisoformat(a['date']) - date.fromisoformat(b['date'])).days)
            if gap <= WINDOW_DAYS:
                cands.append((gap, a['id'], b['id'], a, b))
    used, out = set(), []
    for _, ia, ib, a, b in sorted(cands, key=lambda c: c[:3]):
        if ia not in used and ib not in used:
            used |= {ia, ib}
            out.append((a, b))
    return out


def main() -> None:
    rows = [json.loads(l) for l in (OUT / 'pool.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    usable = [r for r in rows if r['usable']]
    months = sorted({r['month'] for r in usable})
    cnt = Counter(r['month'] for r in usable)
    cum, best = 0, None
    for m in months[1:]:
        cum = sum(c for mm, c in cnt.items() if mm < m)
        if best is None or abs(cum / len(usable) - TARGET) < best[0]:
            best = (abs(cum / len(usable) - TARGET), m)
    cut = f'{best[1]}-01'
    side = {r['id']: ('tune' if r['date'] < cut else 'confirm') for r in rows}
    moved = 0
    prs = pairs(usable)
    for a, b in prs:
        if side[a['id']] != side[b['id']]:
            side[a['id']] = side[b['id']] = 'confirm'
            moved += 1
    rep = {'cut_date': cut, 'target_tune_share': TARGET, 'window_days': WINDOW_DAYS, 'matcher_pairs_found': len(prs),
           'pairs_crossing_cut_moved': moved, 'rule': 'date < cut -> tune else confirm; straddling matcher pairs -> confirm',
           'rows': side}
    dst = OUT / 'split.json'
    dst.write_text(json.dumps(rep, sort_keys=True), encoding='utf-8')
    digest = hashlib.sha256(dst.read_bytes()).hexdigest()
    (OUT / 'split.sha256.txt').write_text(digest + '\n', encoding='utf-8')
    comp = {s: Counter(r['source'] for r in usable if side[r['id']] == s) for s in ('tune', 'confirm')}
    print(json.dumps({'cut_date': cut, 'usable': len(usable), 'tune': sum(side[r['id']] == 'tune' for r in usable),
                      'confirm': sum(side[r['id']] == 'confirm' for r in usable), 'composition': {k: dict(v) for k, v in comp.items()},
                      'pairs_found': len(prs), 'pairs_moved': moved, 'split_sha256': digest}))


if __name__ == '__main__':
    main()
