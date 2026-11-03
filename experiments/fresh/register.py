"""Register a fresh test set by statement metadata only (never reads rows).

  python experiments/fresh/register.py --set fresh-1 [--after-date YYYY-MM-DD] [--bank NAME ...] [--exclude-known]

Selects statements from <real>/manifest.jsonl whose period end (else statement date) is after --after-date (default: the latest
period end of any `holdout` statement in the same manifest, from metadata only). Writes <lab>/fresh/<set>/register.json with
statement ids, sha256, bank, dates. Refuses when the set exists, when nothing is selected, or when a selected statement is
already known: manifest split work/holdout/train/dev, the same file hash as a known statement, or any earlier fresh set (spent or
not). --exclude-known drops statements already in work/holdout instead of refusing (earlier fresh sets always refuse). Stdout is counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from common import (KNOWN_SPLITS, REGISTER, earlier_sets, fail, read_jsonl, roots, set_dir, statement_date, utc, write_atomic)


def default_after_date(manifest: list[dict]) -> str:
    dates = [statement_date(r) for r in manifest if r.get('split') == 'holdout']
    if not dates:
        raise ValueError('no_holdout_statements')
    return max(dates)


def register(name: str, after: str | None, banks: list[str] | None, exclude_known: bool) -> dict:
    _data, real, lab = roots()
    target = set_dir(lab, name)
    if target.exists():
        raise FileExistsError('set_exists')
    manifest = read_jsonl(real / 'manifest.jsonl')
    ids = [r['id'] for r in manifest]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate_statement_id')
    after = after or default_after_date(manifest)
    known_hashes = {r['sha256'] for r in manifest if r.get('split') in KNOWN_SPLITS}
    earlier = earlier_sets(lab)
    earlier_ids = {s['id'] for reg in earlier.values() for s in reg['statements']}
    earlier_hashes = {s['sha256'] for reg in earlier.values() for s in reg['statements']}
    selected, dropped = [], 0
    for r in sorted(manifest, key=lambda m: (statement_date(m), m['id'])):
        if statement_date(r) <= after or (banks and r['bank'] not in banks):
            continue
        if r['id'] in earlier_ids or r['sha256'] in earlier_hashes:
            raise ValueError('statement_in_earlier_fresh_set')
        if r.get('split') in KNOWN_SPLITS or r['sha256'] in known_hashes:
            if not exclude_known or r['sha256'] in earlier_hashes:
                raise ValueError('statement_already_known')
            dropped += 1
            continue
        selected.append({'id': r['id'], 'sha256': r['sha256'], 'bank': r['bank'], 'account': r.get('account'),
                         'kind': r.get('kind'), 'period_start': r.get('period_start'), 'period_end': statement_date(r)})
    if not selected:
        raise ValueError('nothing_selected')
    if len({s['sha256'] for s in selected}) != len(selected):
        raise ValueError('duplicate_file_hash')
    value = {'schema': 'fresh-register-1', 'set': name, 'registered_utc': utc(), 'after_date': after,
             'banks': sorted(banks) if banks else None, 'statements': selected,
             'rule': 'metadata and file hash only; rows were not read'}
    target.mkdir(parents=True)
    write_atomic(target / REGISTER, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    return {'statements': len(selected), 'dropped_known': dropped, 'after_date': after,
            'by_bank': dict(Counter(s['bank'] for s in selected))}


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--set', required=True, dest='name')
        parser.add_argument('--after-date')
        parser.add_argument('--bank', action='append')
        parser.add_argument('--exclude-known', action='store_true')
        args = parser.parse_args()
        print(json.dumps(register(args.name, args.after_date, args.bank, args.exclude_known), sort_keys=True))
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        return fail('fresh register', error)


if __name__ == '__main__':
    raise SystemExit(main())
