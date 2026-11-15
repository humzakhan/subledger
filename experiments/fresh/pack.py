"""Build the blind review pack for a registered fresh set (counts only on stdout).

  python experiments/fresh/pack.py --set fresh-1 [--models final|rc2.1]   (must equal the set pinned by the register)

Inputs: <lab>/fresh/<set>/register.json and the code-parsed ledger rows of exactly those statements in <real>/ledger/*.jsonl
(statement hashes are re-checked against the manifest). Outputs, only in <lab>/fresh/<set>/: category-queue.csv (review-UI
holdout format; category and confidence blank/constant, mk2 by code), link-queue.csv + link-candidates.jsonl (candidate pairs
from the rc1 generator logic, blank labels; the sidecar also carries the leg fields the matcher needs), pack-manifest.json.
Refuses an unregistered, spent or already-packed set, a registered statement with no rows, a changed FINAL.json or model code,
and any statement or row whose split is not `fresh`. Nobody but the user opens the outputs. Failures print only the class name.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from common import (CATEGORY_IMMUTABLE, LINK_IMMUTABLE, MODEL_SETS, PACK_FILES, REGISTER, SPENT, fail, immutable_hash, pin_key, read_jsonl,
                    register_models, require_pinned, roots, set_dir, sha_file, statement_tokens, utc, verify_models, models_json_sha,
                    write_atomic)
import holdout_pack as hp

SCHEMA = 'fresh-pack-1'
CONSTANT_CONFIDENCE, CONSTANT_REASON = 'low', 'fresh_full_review'


def build(name: str, models: str | None = None) -> dict:
    from finlab.lab.diagnose import merchant_key_v2
    _data, real, lab = roots()
    out = set_dir(lab, name)
    if not (out / REGISTER).is_file():
        raise FileNotFoundError('not_registered')
    if (out / SPENT).exists() or any((out / f).exists() for f in PACK_FILES):
        raise FileExistsError('pack_exists_or_spent')
    register = json.loads((out / REGISTER).read_text(encoding='utf-8'))
    models = register_models(register) if models is None else models
    verify_models(lab, models)
    require_pinned(register, models_json_sha(lab, models), models)
    wanted = {s['id']: s for s in register['statements']}
    manifest = {r['id']: r for r in read_jsonl(real / 'manifest.jsonl')}
    for sid, s in wanted.items():
        if sid not in manifest or manifest[sid]['sha256'] != s['sha256']:
            raise ValueError('manifest_hash_mismatch')
        if manifest[sid].get('split') != 'fresh':
            raise ValueError('statement_not_fresh')
    token_of = {tok: s['id'] for s in register['statements'] for tok in statement_tokens(s)}
    ledger_files = sorted((real / 'ledger').glob('*.jsonl'))
    rows: list[dict] = []
    covered: set[str] = set()
    for path in ledger_files:
        for r in read_jsonl(path):
            owners = {token_of[x] for x in {hp.statement_of(r), *(ref['source_id'] for ref in r.get('source_refs') or [])}
                      if x in token_of}
            if owners:
                if r.get('split') != 'fresh':
                    raise ValueError('row_not_fresh')
                rows.append(r)
                covered |= owners
    if not rows:
        raise ValueError('no_rows')
    if len({r['txn_id'] for r in rows}) != len(rows):
        raise ValueError('duplicate_txn_id')
    if covered != set(wanted):
        raise ValueError('registered_statement_without_rows')

    cat_rows = []
    for r in rows:
        mk2 = merchant_key_v2(r['raw_description'])
        cat_rows.append({
            'txn_id': r['txn_id'], 'account': r['account'], 'split': 'holdout', 'statement_id': hp.statement_of(r),
            'merchant_clean': mk2, 'mk2': mk2, 'category': '', 'confidence': CONSTANT_CONFIDENCE, 'review_reason': CONSTANT_REASON,
            'txn_date': r['txn_date'] or '', 'posted_date': r['posted_date'] or '', 'raw_description': r['raw_description'],
            'amount': str(hp.bank_amount(r)), 'ledger_amount': str(r['amount']), 'corrected_category': '',
            'corrected_merchant': '', 'reviewed': '', 'reviewer': '', 'notes': '', 'labelled_as': ''})
    cat_rows.sort(key=lambda c: (c['mk2'], c['txn_date'], c['txn_id']))

    endpoints = hp.pair_endpoints(rows)
    legs = {r['txn_id']: r for r in rows}
    generated = hp.generate(endpoints)
    link_rows, side = [], []
    for key in sorted(generated, key=lambda k: '|'.join(k)):
        c = generated[key]
        a, b = (c['a'], c['b']) if c['a']['id'] == key[0] else (c['b'], c['a'])
        pid = '|'.join(key)
        link_rows.append({'pair_id': pid, 'a_txn_id': a['id'], 'a_account': a['account'], 'a_date': a['date'],
                          'a_amount': a['amount'], 'a_description': a['raw_description'],
                          'b_txn_id': b['id'], 'b_account': b['account'], 'b_date': b['date'],
                          'b_amount': b['amount'], 'b_description': b['raw_description'], 'label': '', 'reviewer': ''})
        entry = {'pair_id': pid, 'txn_a': a['id'], 'txn_b': b['id'], 'kind': c['kind'], 'lag_days': c['lag_days'],
                 'statement_a': a['statement_id'], 'statement_b': b['statement_id']}
        for tag, leg in (('a', a), ('b', b)):
            src = legs[leg['id']]
            entry[f'{tag}_account_type'] = src['account_type']
            entry[f'{tag}_currency'] = src.get('currency') or 'CAD'
            entry[f'{tag}_txn_date'] = src.get('txn_date')
            entry[f'{tag}_posted_date'] = src.get('posted_date')
        side.append(entry)

    blobs = {'category-queue.csv': hp.csv_bytes(hp.CATEGORY_FIELDS, cat_rows),
             'link-queue.csv': hp.csv_bytes(hp.LINK_FIELDS, link_rows),
             'link-candidates.jsonl': ''.join(json.dumps(s, sort_keys=True) + '\n' for s in side).encode('utf-8')}
    for fname, blob in blobs.items():
        write_atomic(out / fname, blob)
    descriptions: dict[str, set[str]] = {}
    for c in cat_rows:
        descriptions.setdefault(c['mk2'], set()).add(' '.join(c['raw_description'].casefold().split()))
    manifest_out = {
        'schema': SCHEMA, 'set': name, 'built_utc': utc(),
        'register_sha256': sha_file(out / REGISTER),
        'inputs': {'real_manifest_sha256': sha_file(real / 'manifest.jsonl'),
                   'ledger_files': {p.name: sha_file(p) for p in ledger_files}},
        'code': {'pack_sha256': sha_file(Path(__file__).resolve()), 'holdout_pack_sha256': sha_file(Path(hp.__file__).resolve()),
                 'merchant_key_v2': 'finlab.lab.diagnose.merchant_key_v2'},
        'immutable_sha256': {'category': immutable_hash(cat_rows, CATEGORY_IMMUTABLE),
                             'link': immutable_hash(link_rows, LINK_IMMUTABLE)},
        pin_key(models): register[pin_key(models)], 'model_code_sha256': register['model_code_sha256'],
        **({} if models == 'final' else {'models': models}),
        'outputs_initial_sha256': {n: hashlib.sha256(b).hexdigest() for n, b in blobs.items()},
        'txn_ids_sha256': hashlib.sha256('\n'.join(sorted(c['txn_id'] for c in cat_rows)).encode()).hexdigest(),
        'constants': {'confidence': CONSTANT_CONFIDENCE, 'review_reason': CONSTANT_REASON},
        'counts': {'rows': len(cat_rows), 'groups_mk2': len(descriptions), 'statements': len({c['statement_id'] for c in cat_rows}),
                   'candidate_pairs': len(link_rows),
                   'pairs_by_kind': dict(Counter(s['kind'] for s in side)),
                   'rows_by_account': dict(Counter(c['account'] for c in cat_rows))},
        'suggestions': 'none: category blank, confidence and review_reason constant'}
    write_atomic(out / 'pack-manifest.json', (json.dumps(manifest_out, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    return manifest_out['counts']


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--set', required=True, dest='name')
        parser.add_argument('--models', choices=MODEL_SETS, default=None)
        args = parser.parse_args()
        print(json.dumps(build(args.name, args.models), sort_keys=True))
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        return fail('fresh pack', error)


if __name__ == '__main__':
    raise SystemExit(main())
