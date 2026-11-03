"""Register a fresh test set by statement metadata only (never reads rows).

  python experiments/fresh/register.py --set fresh-1 [--after-date YYYY-MM-DD] [--bank NAME ...]

The user marks newly arrived statements with manifest split `fresh` (extract.py --split fresh, ledger.py and the work tools
treat it like holdout). This script selects exactly the `fresh` statements whose period end is after --after-date (default: the
latest period end among holdout statements AND every earlier fresh set), and refuses a statement whose period start is not after
that date. Writes <lab>/fresh/<set>/register.json: statement ids and ledger keys, sha256, bank, dates, plus the sha256 of
FINAL.json and of every repo module the final models execute. Refuses when the set exists, nothing is selected, a selected
statement is already in an earlier fresh set or shares a file hash with a work/holdout/earlier statement, or the final models
do not verify. Stdout is counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from common import (KNOWN_SPLITS, REGISTER, earlier_sets, fail, model_code_hashes, read_jsonl, roots, set_dir, sha_file,
                    statement_date, utc, verify_final, write_atomic)


def default_after_date(manifest: list[dict], earlier: dict[str, dict]) -> str:
    dates = [statement_date(r) for r in manifest if r.get('split') == 'holdout']
    dates += [s['period_end'] for reg in earlier.values() for s in reg['statements']]
    if not dates:
        raise ValueError('no_holdout_statements')
    return max(dates)


def ledger_key(record: dict) -> str:
    """Identity the ledger gives the statement's rows: manifest id for a PDF, `<bank>-<account>:<cycle>` for a CSV cycle."""
    if record['kind'] == 'pdf':
        return record['id']
    cycle = record.get('statement_date') or record.get('cycle_close') or statement_date(record)
    return f"{record['bank']}-{record['account']}:{cycle}"


def register(name: str, after: str | None, banks: list[str] | None) -> dict:
    _data, real, lab = roots()
    target = set_dir(lab, name)
    if target.exists():
        raise FileExistsError('set_exists')
    models_dir = lab / 'models' / 'final'
    verify_final(models_dir)
    manifest = read_jsonl(real / 'manifest.jsonl')
    ids = [r['id'] for r in manifest]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate_statement_id')
    earlier = earlier_sets(lab)
    floor = default_after_date(manifest, earlier)
    if after is not None and after < floor:
        raise ValueError('after_date_before_default')
    after = after or floor
    known_hashes = {r['sha256'] for r in manifest if r.get('split') in KNOWN_SPLITS}
    earlier_ids = {s['id'] for reg in earlier.values() for s in reg['statements']}
    earlier_hashes = {s['sha256'] for reg in earlier.values() for s in reg['statements']}
    selected = []
    for r in sorted(manifest, key=lambda m: (statement_date(m), m['id'])):
        if r.get('split') != 'fresh' or statement_date(r) <= after or (banks and r['bank'] not in banks):
            continue
        if r['id'] in earlier_ids or r['sha256'] in earlier_hashes:
            raise ValueError('statement_in_earlier_fresh_set')
        if r['sha256'] in known_hashes:
            raise ValueError('statement_already_known')
        if not r.get('period_start'):
            raise ValueError('period_start_missing')
        if r['period_start'] <= after:
            raise ValueError('period_starts_before_cutoff')
        selected.append({'id': r['id'], 'key': ledger_key(r), 'sha256': r['sha256'], 'bank': r['bank'], 'account': r.get('account'),
                         'kind': r.get('kind'), 'period_start': r.get('period_start'), 'period_end': statement_date(r)})
    if not selected:
        raise ValueError('nothing_selected')
    if len({s['sha256'] for s in selected}) != len(selected) or len({s['key'] for s in selected}) != len(selected):
        raise ValueError('duplicate_statement')
    value = {'schema': 'fresh-register-2', 'set': name, 'registered_utc': utc(), 'after_date': after,
             'banks': sorted(banks) if banks else None, 'statements': selected,
             'final_json_sha256': sha_file(models_dir / 'FINAL.json'), 'model_code_sha256': model_code_hashes(),
             'register_script_sha256': sha_file(Path(__file__).resolve()),
             'rule': 'manifest split fresh, metadata and file hash only; rows were not read'}
    target.mkdir(parents=True)
    write_atomic(target / REGISTER, (json.dumps(value, indent=2, sort_keys=True) + chr(10)).encode('utf-8'))
    return {'statements': len(selected), 'after_date': after, 'model_code_files': len(value['model_code_sha256']),
            'by_bank': dict(Counter(s['bank'] for s in selected))}


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--set', required=True, dest='name')
        parser.add_argument('--after-date')
        parser.add_argument('--bank', action='append')
        args = parser.parse_args()
        print(json.dumps(register(args.name, args.after_date, args.bank), sort_keys=True))
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        return fail('fresh register', error)


if __name__ == '__main__':
    raise SystemExit(main())
