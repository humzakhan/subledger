"""Apply explicit local human corrections; holdout gold requires reviewed=yes."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from categorize import CATEGORIES, flags, recurring
from ledger_common import (ROOT, atomic_json, atomic_jsonl, identity, load_ledgers,
                           read_jsonl, safe_error, sha)


def correction(value: str) -> str:
    # Excel export protection is decoded only for its exact leading apostrophe.
    return value[1:] if len(value) > 1 and value[0] == "'" and value[1] in '=+-@\t\r\n' else value


def apply(root: Path, review: Path, reviewer: str) -> dict[str, Any]:
    rows = [r for r in load_ledgers(root) if r['split'] != 'fresh']  # fresh rows are never labelled here
    by_id = {r['txn_id']: r for r in rows}
    path = root / 'labels' / 'categories.jsonl'
    original_sha = sha(path)
    original = read_jsonl(path)
    labels = {r['txn_id']: dict(r) for r in original}
    if len(labels) != len(original) or set(labels) != set(by_id):
        raise ValueError('label_coverage')
    review_sha = sha(review)
    seen = set()
    changes = []
    with review.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        required = {'txn_id', 'account', 'split', 'corrected_category', 'corrected_merchant', 'reviewed'}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError('review_columns')
        for index, row in enumerate(reader):
            if index >= 100000 or None in row or any(v is None for v in row.values()):
                raise ValueError('review_limit')
            txn_id = row['txn_id']
            if txn_id in seen or txn_id not in labels:
                raise ValueError('review_id')
            seen.add(txn_id)
            source = by_id[txn_id]
            if row['split'] != source['split'] or row['account'] != source['account']:
                raise ValueError('review_identity')
            category = row['corrected_category'].strip()
            merchant = correction(row['corrected_merchant']).strip()
            reviewed = row['reviewed'].strip().casefold()
            if reviewed not in {'', 'yes', 'no'}:
                raise ValueError('reviewed_contract')
            if category and category not in CATEGORIES:
                raise ValueError('review_category')
            if len(merchant) > 120:
                raise ValueError('review_merchant')
            if reviewed == 'no' and (category or merchant):
                raise ValueError('review_conflict')
            if not category and not merchant and reviewed != 'yes':
                continue
            old = labels[txn_id]
            if source['split'] == 'holdout' and reviewed != 'yes':
                # Corrections alone are not proof the entire holdout row was reviewed.
                raise ValueError('holdout_confirmation_required')
            updated = dict(old)
            updated.update({'category': category or old['category'],
                            'merchant_clean': merchant or old['merchant_clean'],
                            'method': 'human', 'confidence': 'high', 'human_reviewed': True,
                            'reviewer': reviewer, 'review_sha256': review_sha,
                            'reviewed_at': datetime.now(timezone.utc).isoformat(),
                            'prior_method': old['method']})
            updated.update(flags(source, updated['category']))
            labels[txn_id] = updated
            changes.append({'txn_id': txn_id, 'before': old, 'after': updated})
    if sha(path) != original_sha or sha(review) != review_sha:
        raise ValueError('review_inputs_changed')
    # Baseline remains immutable and repeat review imports retain an audit.
    backup = root / 'labels' / 'categories.pre-human.jsonl'
    if not backup.exists():
        atomic_jsonl(backup, original)
    recurring(rows, labels)
    audit = root / 'labels' / 'review-history' / (identity(original_sha, review_sha, reviewer) + '.jsonl')
    if audit.exists():
        raise FileExistsError('review_already_applied')
    atomic_jsonl(audit, changes)
    atomic_jsonl(path, (labels[r['txn_id']] for r in rows))
    holdout = [labels[r['txn_id']] for r in rows if r['split'] == 'holdout']
    approved = [r for r in holdout if r.get('human_reviewed')]
    # This file contains only explicitly confirmed holdout labels, never predictions.
    atomic_jsonl(root / 'labels' / 'holdout-human-reviewed.jsonl', approved)
    report = {'schema': 'review-application-v0', 'updated': len(changes),
              'by_split': dict(Counter(by_id[c['txn_id']]['split'] for c in changes)),
              'holdout_human_reviewed': len(approved), 'holdout_total': len(holdout),
              'holdout_review_complete': len(approved) == len(holdout),
              'before_sha256': original_sha, 'after_sha256': sha(path),
              'review_sha256': review_sha, 'apply_source_sha256': sha(Path(__file__))}
    atomic_json(root / 'labels' / 'review-application-report.json', report)
    print('review_applied', len(changes), sep='\t')
    print('holdout_reviewed', len(approved), len(holdout), sep='\t')
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--reviewer', required=True)
    args = parser.parse_args()
    try:
        apply(args.root, args.review, args.reviewer)
        return 0
    except Exception as exc:
        safe_error(exc, 'apply_review')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
