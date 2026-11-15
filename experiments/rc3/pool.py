"""rc3 pool: rc2 fit rows (train+dev, 1,770) + the spent rc1 holdout (678 gold rows) -> private/lab/rc3/pool.jsonl.

This is the ONLY code allowed past the holdout gate (plan D6: the spent rc1 holdout may train rc3+, never be quoted again).
It refuses any fresh-split row and any statement blocked by an unspent fresh set. Rows stay private; stdout/report hold counts and hashes.
Run: uv run --quiet python experiments/rc3/pool.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from finlab.lab.diagnose import merchant_key_v2  # noqa: E402
from finlab.lab.fresh import refuse_blocked  # noqa: E402
from finlab.lab.paths import lab_root  # noqa: E402

LAB = lab_root()
OUT = LAB / 'rc3'
HOUSEHOLD = LAB / 'release/rc1/categorizer/household_rows.jsonl'
HOLDOUT = LAB / 'holdout/rc1'
FOLDS = LAB / 'release/rc2/folds.json'
DIRECTION = {'credit-card': 'card-debit-positive-credit-negative', 'chequing': 'chequing-credit-positive-debit-negative-description-rule'}
SOURCE = {'train': 'work', 'dev': 'dev'}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def row(r: dict, source: str) -> dict:
    return {'id': r['id'], 'statement_id': r['statement_id'], 'month': r['date'][:7], 'date': r['date'], 'account': r['account'],
            'account_type': r['account_type'], 'direction': r['direction'], 'amount': str(r['amount']), 'raw_amount': str(r['raw_amount']),
            'raw_description': r['raw_description'], 'mk2': r['mk2'], 'gold': r['gold'], 'source': source,
            'usable': r['gold'] != 'unsure'}


def holdout_row(h: dict) -> dict:
    kind = 'credit-card' if 'credit-card' in h['account'] else 'chequing'
    raw = h['ledger_amount']
    return row({'id': h['txn_id'], 'statement_id': h['statement_id'], 'date': h['posted_date'] or h['txn_date'], 'account': h['account'],
                'account_type': kind, 'direction': f"{DIRECTION[kind]}:{'-' if raw.startswith('-') else '+'}", 'amount': h['amount'],
                'raw_amount': raw, 'raw_description': h['raw_description'], 'mk2': h['mk2'], 'gold': h['corrected_category']}, 'holdout')


def main() -> None:
    freeze = json.loads((HOLDOUT / 'gold-freeze.json').read_text(encoding='utf-8'))
    for name, expected in freeze['sha256'].items():
        if sha(HOLDOUT / name) != expected:
            raise ValueError(f'holdout_gold_changed:{name}')
    hh = [json.loads(l) for l in HOUSEHOLD.read_text(encoding='utf-8').splitlines() if l.strip()]
    with (HOLDOUT / 'category-queue.csv').open(encoding='utf-8-sig', newline='') as fh:
        ho = [r for r in csv.DictReader(fh)]
    if any(r['split'] == 'fresh' for r in hh + ho) or any(r['split'] != 'holdout' or r['reviewed'] != 'yes' for r in ho):
        raise ValueError('fresh_or_unreviewed_rows')
    pool = [row(r, SOURCE[r['split']]) for r in hh] + [holdout_row(r) for r in ho]
    # the gate: spent fresh sets may train a NEW release (rc3); unspent ones never
    refuse_blocked([{'statement_id': r['statement_id']} for r in pool], release_is_new=True)
    if any(merchant_key_v2(r['raw_description']) != r['mk2'] for r in pool):
        raise ValueError('mk2_mismatch')
    if len({r['id'] for r in pool}) != len(pool):
        raise ValueError('duplicate_ids')
    pool.sort(key=lambda r: (r['date'], r['id']))
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / 'pool.jsonl'
    dst.write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in pool), encoding='utf-8', newline='\n')
    count = lambda f: {k: sum(1 for r in pool if f(r) == k) for k in sorted({f(r) for r in pool})}
    keys = {s: {r['mk2'] for r in pool if r['source'] == s} for s in ('work', 'dev', 'holdout')}
    rep = {'rows': len(pool), 'usable': sum(r['usable'] for r in pool), 'by_source': count(lambda r: r['source']),
           'unsure_rows': sum(not r['usable'] for r in pool), 'accounts': len({r['account'] for r in pool}),
           'by_account_type': count(lambda r: r['account_type']), 'distinct_mk2': len({r['mk2'] for r in pool}),
           'holdout_mk2_seen_in_rc2_fit': len(keys['holdout'] & (keys['work'] | keys['dev'])), 'holdout_mk2': len(keys['holdout']),
           'months': len({r['month'] for r in pool}), 'statements': len({r['statement_id'] for r in pool}),
           'fresh_rows': 0, 'release_is_new': True,
           'inputs_sha256': {'household_rows': sha(HOUSEHOLD), 'category-queue.csv': sha(HOLDOUT / 'category-queue.csv'),
                             'gold-freeze.json': sha(HOLDOUT / 'gold-freeze.json'), 'rc2_folds': sha(FOLDS)},
           'pool_sha256': sha(dst)}
    (OUT / 'pool.report.json').write_text(json.dumps(rep, indent=1, sort_keys=True), encoding='utf-8')
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
