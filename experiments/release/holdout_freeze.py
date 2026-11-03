"""rc1 holdout gold freeze (plan D7). Run by the user after finishing the review; agents may run it (counts only).

  python experiments/release/holdout_freeze.py [--lab-root DIR]

Reads the reviewed category-queue.csv / link-queue.csv in private/lab/holdout/rc1/ and reports the reviewed share.
Only when 100% of category rows and link pairs are reviewed does it write gold-freeze.json: sha256 of both reviewed
queues, the link sidecar, the pack manifest and the three model artifact manifests (the models are frozen before the
gold, so a later model change is detected by the score script). Refuses to overwrite a freeze. Stdout is counts only;
any failure prints only the exception class and a fixed message.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'src'))

CATEGORIES = ['Income', 'Internal transfer', 'Credit card payment', 'Groceries',
              'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail',
              'Housing', 'Utilities & telecom', 'Subscriptions & software',
              'Entertainment', 'Travel', 'Health & pharmacy', 'Personal care',
              'Education', 'Insurance', 'Fees & interest', 'Government & taxes',
              'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other']
LABELS = [*CATEGORIES, 'unsure']
LINK_LABELS = ('yes', 'no', 'unsure')
MODELS = ('household', 'household-full', 'matcher')
MODEL_DIRS = {'household': 'household-cat-rc1', 'household-full': 'household-cat-rc1-full', 'matcher': 'matcher-rc1'}
FREEZE = 'gold-freeze.json'


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, strict=True))


def default_lab_root() -> Path:
    from finlab.lab.paths import lab_root
    return lab_root()


def write_once(path: Path, value: dict) -> None:
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8')
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def review_state(pack: Path) -> dict:
    cats = read_csv(pack / 'category-queue.csv')
    links = read_csv(pack / 'link-queue.csv')
    bad = 0
    reviewed = 0
    labels: Counter = Counter()
    modes: Counter = Counter()
    for row in cats:
        done = row['reviewed'].strip().casefold() == 'yes'
        if done:
            reviewed += 1
            labels[row['corrected_category'] == 'unsure'] += 1
            modes[row['labelled_as']] += 1
            if row['corrected_category'] not in LABELS or row['labelled_as'] not in ('group', 'individual') or row['split'] != 'holdout':
                bad += 1
        elif row['corrected_category'] or row['labelled_as']:
            bad += 1
    link_done = sum(bool(r['label']) for r in links)
    bad += sum(bool(r['label']) and r['label'] not in LINK_LABELS for r in links)
    return {'category_rows': len(cats), 'category_reviewed': reviewed, 'category_unsure': labels[True],
            'category_labelled_individual': modes['individual'], 'category_labelled_group': modes['group'],
            'link_pairs': len(links), 'link_reviewed': link_done, 'invalid_rows': bad,
            'link_label_counts': dict(Counter(r['label'] for r in links if r['label']))}


def freeze(lab: Path) -> int:
    pack = lab / 'holdout' / 'rc1'
    state = review_state(pack)
    share = {'category': state['category_reviewed'] / state['category_rows'] if state['category_rows'] else 0.0,
             'link': state['link_reviewed'] / state['link_pairs'] if state['link_pairs'] else 1.0}
    print(json.dumps({**state, 'reviewed_share': share}, sort_keys=True))
    if state['invalid_rows'] or share['category'] < 1.0 or share['link'] < 1.0 or not state['category_rows']:
        print('Not frozen: review incomplete or invalid; no freeze written.')
        return 2
    manifests = {name: sha_file(lab / 'models' / 'rc1' / MODEL_DIRS[name] / 'manifest.json') for name in MODELS}
    value = {'schema': 'holdout-gold-freeze-rc1', 'frozen_utc': datetime.now(timezone.utc).isoformat(),
             'sha256': {name: sha_file(pack / name) for name in
                        ('category-queue.csv', 'link-queue.csv', 'link-candidates.jsonl', 'pack-manifest.json')},
             'model_manifest_sha256': manifests, 'counts': state, 'reviewed_share': share,
             'freeze_script_sha256': sha_file(Path(__file__).resolve())}
    write_once(pack / FREEZE, value)
    print('Frozen: ' + json.dumps({'freeze_sha256': sha_file(pack / FREEZE)}))
    return 0


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--lab-root', type=Path)
        args = parser.parse_args()
        return freeze(args.lab_root if args.lab_root is not None else default_lab_root())
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - never print row values or tracebacks
        print(f'{type(error).__name__}: holdout freeze failed (details suppressed)')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
