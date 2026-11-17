"""Freeze R1-dev: private household rows (rc3 tune scope) as guide23-v1 episodes, veto-only (plan 2026-11-16 §4.1).

Scope: rc2 fit rows (train+dev household rows) whose rc3 split side is `tune`, gold != unsure. The spent rc1 holdout
rows that the rc3 pool adds are never read (this reads the household rows, not pool.jsonl); confirm rows are dropped
by split.json; every fresh-set statement (spent or not) is refused via finlab.lab.fresh. All paths are CLI arguments.
Episodes reuse experiments/opencat/episodes/build.py (episodes() and renamed()) unchanged: guide23-v1, k in {0, 4},
ledger = account (hashed), earlier rows of the same account only, original + renamed twin.
Stdout: counts and hashes only.

Run (repo root): .venv/Scripts/python -m experiments.opencat.private.r1dev_build --household H --split S --split-sha T
    --pool-report R --lab L --out OUT
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from finlab.lab.fresh import refuse_blocked  # noqa: E402
from experiments.opencat.episodes.build import SEED, episodes, renamed, taxonomy  # noqa: E402
from experiments.opencat.eval.manifest import freeze, sha256  # noqa: E402
from experiments.opencat.frozen import verify_frozen  # noqa: E402

TAXONOMY = 'guide23'
KS = (0, 4)
NOTE = ('R1-dev v1: private household rows, rc3 tune scope, guide23-v1, k in {0,4}, original + renamed. '
        'Veto-only; counts-only reporting. unseen_vendor = first occurrence of the merchant key in its ledger prefix.')
FORBIDDEN = ('holdout', 'confirm', 'public_ledgers', 'v7', 'statements')


def private_path(path: Path, *, must_exist: bool) -> Path:
    """Private lab paths only; never holdout/confirm/fresh/v7/public_ledgers/Statements components."""
    p = path.resolve()
    parts = [x.lower() for x in p.parts]
    if 'private' not in parts or any(x in FORBIDDEN or x.startswith('fresh') for x in parts):
        raise ValueError('Path outside the permitted private scope')
    if must_exist and not p.is_file():
        raise FileNotFoundError('Missing input')
    return p


def account_ledger(account: str) -> str:
    return hashlib.sha256(f'{SEED}:r1dev-ledger:{account}'.encode()).hexdigest()[:16]


def load_rows(a: argparse.Namespace) -> tuple[list[dict], dict]:
    household, split = private_path(a.household, must_exist=True), private_path(a.split, must_exist=True)
    split_sha, report = private_path(a.split_sha, must_exist=True), private_path(a.pool_report, must_exist=True)
    hashes = {'household_rows': sha256(household), 'split.json': sha256(split), 'pool.report.json': sha256(report)}
    if split_sha.read_text(encoding='utf-8').strip() != hashes['split.json']:
        raise ValueError('split.json does not match its recorded sha256')
    if json.loads(report.read_text(encoding='utf-8'))['inputs_sha256']['household_rows'] != hashes['household_rows']:
        raise ValueError('household rows differ from the rc3 pool input')
    side = json.loads(split.read_text(encoding='utf-8'))['rows']
    rows, counts = [], Counter()
    with household.open(encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r['split'] not in ('train', 'dev'):
                raise ValueError('Household rows must be rc2 train/dev only')
            s = side.get(r['id'])
            if s is None:
                raise ValueError('Row missing from the rc3 split')
            counts['household_rows'] += 1
            counts['side_' + s] += 1
            if s != 'tune':
                continue
            if r['gold'] == 'unsure':
                counts['tune_unsure_excluded'] += 1
                continue
            rows.append(r)
    refuse_blocked([{'statement_id': r['statement_id']} for r in rows], release_is_new=False, lab=a.lab.resolve())
    counts['tune_rows'] = len(rows)
    return rows, dict(inputs_sha256=hashes, counts=dict(counts))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('household', 'split', 'split-sha', 'pool-report', 'lab', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    frozen = verify_frozen()
    out = private_path(a.out, must_exist=False)
    if out.exists():
        raise FileExistsError('Output exists; frozen sets are never rebuilt in place')
    rows, info = load_rows(a)
    cats = taxonomy(TAXONOMY)
    by_label = {c['label']: str(c['cat_id']) for c in cats}
    mapping, excluded, prepared = Counter(), Counter(), []
    for r in rows:
        cat = by_label.get(r['gold'])
        if cat is None:
            excluded['gold_not_in_guide23'] += 1
            continue
        mapping[cat] += 1
        prepared.append(dict(row_id=r['id'], source='r1dev', ledger_unit=account_ledger(r['account']), jurisdiction='CA',
                             vendor_raw=r['raw_description'], vendor_key=r['mk2'], amount=str(r['amount']), date=r['date'],
                             mapped={TAXONOMY: cat}, split='r1dev', ledger_id='r1dev:' + account_ledger(r['account'])))
    # Same ordering contract as build.enrich: ledger, then date, then row id; history never sees later rows.
    prepared.sort(key=lambda r: (r['ledger_id'], r['date'], r['row_id']))
    slices = Counter()

    def generate():
        for k in KS:
            for e in episodes(prepared, TAXONOMY, k=k):
                e['tags'] = ['r1dev-private']
                e['unseen_vendor'] = not e['memory']['memory_hit']
                for item in (e, renamed(e)):
                    slices[f"k{k}:{'renamed' if item['rename_of'] else 'original'}"] += 1
                    yield item

    set_dir = out / 'set-v1'
    set_dir.mkdir(parents=True, exist_ok=False)
    count = pairs = 0
    with (set_dir / 'episodes.jsonl').open('x', encoding='utf-8') as f:
        for e in generate():
            f.write(json.dumps(e, ensure_ascii=False, allow_nan=False) + '\n')
            count += 1
            pairs += len(e['candidates'])
    contracts = {'taxonomy/guide23-v1.yaml': sha256(ROOT / 'experiments/opencat/taxonomy/guide23-v1.yaml'),
                 'episodes/build.py': sha256(ROOT / 'experiments/opencat/episodes/build.py'),
                 'private/r1dev_build.py': sha256(Path(__file__)), 'map/FROZEN.json': frozen}
    provenance = dict(version=1, seed=SEED, scope='rc3 tune, rc2 train+dev household rows, gold != unsure, fresh refused',
                      taxonomy=TAXONOMY + '-v1', ks=list(KS), ledger='account (hashed)', inputs_sha256=info['inputs_sha256'],
                      contracts=contracts, input_counts=info['counts'], mapped_rows=sum(mapping.values()),
                      excluded=dict(excluded), gold_distinct=len(mapping), slices=dict(slices))
    (set_dir / 'provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    freeze(set_dir, SEED, NOTE)
    receipt = dict(episodes=count, pairs=pairs, slices=dict(slices), manifest_sha256=sha256(set_dir / 'manifest.json'),
                   input_counts=info['counts'], inputs_sha256=info['inputs_sha256'], mapped_rows=sum(mapping.values()),
                   excluded=dict(excluded), gold_distinct=len(mapping), guide23_size=len(cats),
                   mapped_by_category_count=sorted(mapping.values(), reverse=True))
    (out / 'build-receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
