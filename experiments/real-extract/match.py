"""Exact-amount, bounded-date candidate links; ambiguity is never greedily hidden."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from categorize import merchant_key
from ledger_common import (ACCOUNTS, ROOT, atomic_json, atomic_jsonl, code_hashes,
                           dec, identity, load_ledgers, read_jsonl, safe_error, sha)
from ledger_common import read_json


def day(row: dict[str, Any]) -> date:
    return date.fromisoformat(row['posted_date'] or row['txn_date'])


def outgoing(row: dict[str, Any]) -> bool:
    value = dec(row['amount'])
    return value > 0 if row['account_type'] == 'credit-card' else value < 0


def coverage(root: Path) -> dict[str, list[tuple[date, date]]]:
    return {account: [(date.fromisoformat(start), date.fromisoformat(end)) for start, end in periods]
            for account, periods in read_json(root / 'ledger' / 'receipt.json')['coverage'].items()}


def find(rows: list[dict[str, Any]], labels: dict[str, dict[str, Any]],
         periods: dict[str, list[tuple[date, date]]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_id = {r['txn_id']: r for r in rows}
    accounts_present = sorted({r['account'] for r in rows})
    chequing_accounts = [a for a in accounts_present if a.startswith('tangerine-chequing')]
    # Indexed by exact Decimal amount. Date slicing bounds each search; a hard
    # candidate cap prevents pathological duplicate inputs from exhausting RAM.
    indexes: dict[tuple[str, str, Decimal], list[dict[str, Any]]] = defaultdict(list)
    anchors: list[tuple[str, dict[str, Any]]] = []
    for row in rows:
        label = labels[row['txn_id']]
        value = dec(row['amount'])
        if value == 0:
            continue
        account = row['account']
        if account in chequing_accounts and value < 0:
            indexes['payment', account, abs(value)].append(row)
        if label['category'] == 'Credit card payment' and row['account_type'] == 'credit-card' and value < 0:
            anchors.append(('payment', row))
        if label['category'] == 'Internal transfer':
            anchors.append(('transfer', row))
            if not outgoing(row):
                indexes['transfer', account, abs(value)].append(row)
        if row['account_type'] == 'credit-card':
            if label['is_refund'] and value < 0:
                anchors.append(('refund', row))
            elif value > 0 and label['category'] not in {'Credit card payment', 'Internal transfer', 'Fees & interest', 'Income'}:
                indexes['refund', account, abs(value)].append(row)
    dates = {}
    for key, values in indexes.items():
        values.sort(key=lambda r: (day(r), r['txn_id']))
        dates[key] = [day(r) for r in values]
    candidates = []
    for kind, anchor in anchors:
        if kind == 'transfer' and not outgoing(anchor):
            # Incoming sides are counted for unmatched coverage, but only the
            # outgoing side emits a candidate pair to avoid duplicate links.
            continue
        if kind == 'payment':
            accounts = chequing_accounts
        elif kind == 'refund':
            accounts = [anchor['account']]
        else:
            accounts = [a for a in accounts_present if a != anchor['account']]
        for account in accounts:
            index_key = kind, account, abs(dec(anchor['amount']))
            values = indexes.get(index_key, [])
            ds = dates.get(index_key, [])
            # Payment: chequing debit precedes card credit. Refund: purchase
            # precedes refund. Transfer: source debit precedes destination credit.
            lo, hi = ((day(anchor), day(anchor) + timedelta(days=7)) if kind == 'transfer'
                      else (day(anchor) - timedelta(days=7), day(anchor)))
            for other in values[bisect_left(ds, lo):bisect_right(ds, hi)]:
                if other['txn_id'] == anchor['txn_id']:
                    continue
                lag = abs((day(anchor) - day(other)).days)
                la, lb = labels[anchor['txn_id']], labels[other['txn_id']]
                same_merchant = merchant_key(la['merchant_clean']) == merchant_key(lb['merchant_clean'])
                # Unknown currency is explicit, never assumed equal from '$'.
                ca, cb = anchor.get('currency'), other.get('currency')
                if ca and cb and ca != cb:
                    continue
                same_currency = bool(ca and cb and ca == cb)
                score = (Decimal('0.70') + Decimal(7 - lag) / Decimal(7) * Decimal('0.15')
                         + (Decimal('0.10') if same_merchant and merchant_key(la['merchant_clean']) not in {'', 'unknown'} else 0)
                         + (Decimal('0.05') if same_currency else 0))
                ids = sorted((anchor['txn_id'], other['txn_id']))
                candidates.append({'match_id': identity('match-v0', kind, ids), 'type': kind,
                                   'pair_ids': ids, 'anchor_id': anchor['txn_id'], 'lag_days': lag,
                                   'score': format(score.quantize(Decimal('0.0001')), 'f'),
                                   'currency_status': 'confirmed' if same_currency else 'unresolved',
                                   'date_basis': [anchor['date_basis'], other['date_basis']],
                                   'cross_split': anchor['split'] != other['split'],
                                   'status': 'candidate'})
                if len(candidates) > 100000:
                    raise ValueError('candidate_limit')
    degree: Counter[str] = Counter()
    for candidate in candidates:
        degree.update(candidate['pair_ids'])
    for candidate in candidates:
        candidate['status'] = 'ambiguous' if any(degree[t] > 1 for t in candidate['pair_ids']) else 'matched'
        # Matched means a unique candidate under these rules, never verified gold.
    output = list(candidates)
    counts: dict[str, Any] = {}
    for kind in ('payment', 'transfer', 'refund'):
        stats = Counter(c['status'] for c in candidates if c['type'] == kind)
        for _, anchor in [a for a in anchors if a[0] == kind]:
            txn_id = anchor['txn_id']
            if any(c['type'] == kind and txn_id in c['pair_ids'] for c in candidates):
                continue
            if kind == 'payment':
                accounts = chequing_accounts
                lo, hi = day(anchor) - timedelta(days=7), day(anchor)
            elif kind == 'refund':
                accounts = [anchor['account']]
                lo, hi = day(anchor) - timedelta(days=7), day(anchor)
            else:
                accounts = [a for a in accounts_present if a != anchor['account']]
                lo, hi = ((day(anchor), day(anchor) + timedelta(days=7)) if outgoing(anchor)
                          else (day(anchor) - timedelta(days=7), day(anchor)))
            covered = any(start <= hi and end >= lo for a in accounts for start, end in periods.get(a, []))
            status = 'unmatched' if covered else 'out_of_coverage'
            stats[status] += 1
            output.append({'match_id': identity('match-v0', kind, txn_id, status),
                           'type': kind, 'pair_ids': [txn_id], 'anchor_id': txn_id,
                           'lag_days': None, 'score': None, 'status': status})
        counts[kind] = {status: stats[status] for status in ('matched', 'ambiguous', 'out_of_coverage', 'unmatched')}
        counts[kind]['anchors'] = sum(k == kind for k, _ in anchors)
        counts[kind]['ambiguous_transactions'] = len({t for c in candidates if c['type'] == kind and c['status'] == 'ambiguous' for t in c['pair_ids']})
    output.sort(key=lambda c: (c['type'], c['status'], c['match_id']))
    return output, counts


def run(root: Path) -> dict[str, Any]:
    rows = [r for r in load_ledgers(root) if r['split'] != 'fresh']  # fresh rows are never labelled here
    label_path = root / 'labels' / 'categories.jsonl'
    label_sha = sha(label_path)
    values = read_jsonl(label_path)
    labels = {v['txn_id']: v for v in values}
    if len(labels) != len(values) or set(labels) != {r['txn_id'] for r in rows}:
        raise ValueError('label_coverage')
    output, counts = find(rows, labels, coverage(root))
    if sha(label_path) != label_sha:
        raise ValueError('labels_changed')
    atomic_jsonl(root / 'labels' / 'matches.jsonl', output)
    report = {'schema': 'match-v0', 'counts': counts, 'labels_sha256': label_sha,
              'ledger_receipt_sha256': sha(root / 'ledger' / 'receipt.json'),
              'code_sha256': code_hashes(), 'matches_sha256': sha(root / 'labels' / 'matches.jsonl')}
    atomic_json(root / 'labels' / 'match-report.json', report)
    for kind, stats in counts.items():
        for status, count in stats.items():
            print('match_count', kind, status, count, sep='\t')
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        run(args.root)
        return 0
    except Exception as exc:
        safe_error(exc, 'match')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
