"""rc1 holdout review pack (plan D5). Builds blind review queues from the code parser's holdout ledger rows.

Run once, on the user's desktop:  python experiments/release/holdout_pack.py

Inputs (code-parsed, no PDF work): private/real-v1/ledger/<account>.jsonl rows with split == 'holdout', selected and
cross-checked against private/real-v1/manifest.jsonl (statement id + split only). Outputs, only under
private/lab/holdout/rc1/: category-queue.csv (review-UI format; category, confidence and every suggestion column blank or
constant; mk2 from merchant_key_v2), link-queue.csv + link-candidates.jsonl (candidate pairs from the rf_pairs.py generator
logic, blank labels), pack-manifest.json. Stdout is counts only; any failure prints only the exception class.
Nobody (human agent or LLM) other than the user may open the outputs. Never overwrites an existing pack.
"""
from __future__ import annotations

import ast
import csv
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'src'))

GUIDE_PREFIX = '16c33e58'
OUT_NAMES = ('category-queue.csv', 'link-queue.csv', 'link-candidates.jsonl', 'pack-manifest.json')
CATEGORY_FIELDS = ['txn_id', 'account', 'split', 'statement_id', 'merchant_clean', 'mk2', 'category', 'confidence',
                   'review_reason', 'txn_date', 'posted_date', 'raw_description', 'amount', 'ledger_amount',
                   'corrected_category', 'corrected_merchant', 'reviewed', 'reviewer', 'notes', 'labelled_as']
LINK_FIELDS = ['pair_id', 'a_txn_id', 'a_account', 'a_date', 'a_amount', 'a_description',
               'b_txn_id', 'b_account', 'b_date', 'b_amount', 'b_description', 'label', 'reviewer']


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def func_sha(path: Path, name: str) -> str:
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return hashlib.sha256(ast.unparse(node).encode()).hexdigest()


def statement_of(row: dict) -> str:
    return row['statement_id'] or f"{row['account']}:{row['cycle_id']}"


def bank_amount(row: dict) -> Decimal:
    """Money-out negative, as in rf_pairs.py."""
    amount = Decimal(str(row['amount']))
    convention = row.get('sign_convention') or ''
    if convention.startswith('card-debit-positive'):
        return -amount
    if convention.startswith('chequing-credit-positive'):
        return amount
    raise ValueError('sign_convention')


def pair_endpoints(rows: list[dict]) -> list[dict]:
    """rf_pairs.py row construction: id, account, normalized amount, date = posted_date or txn_date."""
    out = []
    for r in rows:
        out.append({'id': r.get('txn_id') or r['id'], 'account': r['account'], 'amount': str(bank_amount(r)),
                    'date': r.get('posted_date') or r.get('txn_date'), 'split_key': r.get('split'),
                    'statement_id': r.get('statement_id') or f"{r['account']}:{r['cycle_id']}",
                    'raw_description': r['raw_description']})
    return out


def generate(rows: list[dict]) -> dict[tuple[str, str], dict]:
    """Candidate generator, logic-identical to private/lab/v5/realfull/rf_pairs.py (rule + hard negatives)."""
    cands: dict[tuple[str, str], dict] = {}
    rows = sorted(rows, key=lambda r: r['date'])
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            gap = (date.fromisoformat(b['date']) - date.fromisoformat(a['date'])).days
            if gap > 10:
                break
            x, y = Decimal(a['amount']), Decimal(b['amount'])
            if not x or not y:
                continue
            opposite = x * y < 0
            diff = abs(abs(x) - abs(y))
            same = a['account'] == b['account']
            if not same and opposite and diff == 0 and gap <= 5:
                kind = 'rule'
            elif not same and opposite and diff == 0:
                kind = 'hard_lag'
            elif not same and opposite and diff <= Decimal('0.02') * max(abs(x), abs(y)):
                kind = 'hard_near'
            elif same and diff == 0:
                kind = 'hard_same_account'
            else:
                continue
            key = tuple(sorted((a['id'], b['id'])))
            if key not in cands:
                cands[key] = {'a': a, 'b': b, 'kind': kind, 'lag_days': abs(gap)}
    return cands


def write_atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(path.name + '.tmp')
    with temp.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def csv_bytes(fields: list[str], rows: list[dict]) -> bytes:
    import io
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\r\n')
    writer.writeheader()
    writer.writerows(rows)
    return b'\xef\xbb\xbf' + stream.getvalue().encode('utf-8')


def build() -> None:
    from finlab.lab.diagnose import merchant_key_v2
    from finlab.lab.paths import data_root

    data = data_root()
    real = data / 'private' / 'real-v1'
    out = data / 'private' / 'lab' / 'holdout' / 'rc1'
    generator = data / 'private' / 'lab' / 'v5' / 'realfull' / 'rf_pairs.py'
    candidates_work = data / 'private' / 'lab' / 'v5' / 'realfull' / 'pair-candidates.jsonl'
    step0 = data / 'private' / 'lab' / 'v5' / 'step0'
    guide = REPO / 'docs' / 'category-guide.md'
    if out.exists() and any((out / name).exists() for name in OUT_NAMES):
        raise FileExistsError('pack_exists')
    guide_sha = sha_file(guide)
    if not guide_sha.startswith(GUIDE_PREFIX):
        raise ValueError('guide_sha')

    manifest_path = real / 'manifest.jsonl'
    statements = {r['id']: r['split'] for r in read_jsonl(manifest_path)}
    if not set(statements.values()) <= {'work', 'holdout'}:
        raise ValueError('manifest_split_values')
    ledger_files = sorted(p for p in (real / 'ledger').glob('*.jsonl'))
    rows: list[dict] = []
    per_file: dict[str, int] = {}
    for path in ledger_files:
        selected = [r for r in read_jsonl(path) if r['split'] == 'holdout']
        for r in selected:
            sid = r.get('statement_id')
            if sid is not None and statements.get(sid) != 'holdout':
                raise ValueError('statement_split_mismatch')
        per_file[path.name] = len(selected)
        rows += selected
    if not rows:
        raise ValueError('no_holdout_rows')
    if len({r['txn_id'] for r in rows}) != len(rows):
        raise ValueError('duplicate_txn_id')

    # Generator equivalence on WORK rows only: same code path must reproduce the stored work candidate set.
    work_rows = [json.loads(line) for name in ('train-tx.jsonl', 'dev.jsonl')
                 for line in (step0 / name).open(encoding='utf-8') if line.strip()]
    mine = {'|'.join(k) for k in generate(pair_endpoints(work_rows))}
    stored = {c['pair_id'] for c in read_jsonl(candidates_work)}
    if mine != stored:
        raise ValueError('generator_equivalence')

    # Category queue: blank category, constant confidence/reason, mk2 by code.
    cat_rows = []
    for r in rows:
        mk2 = merchant_key_v2(r['raw_description'])
        cat_rows.append({
            'txn_id': r['txn_id'], 'account': r['account'], 'split': 'holdout', 'statement_id': statement_of(r),
            'merchant_clean': mk2, 'mk2': mk2, 'category': '', 'confidence': 'low', 'review_reason': 'holdout_full_review',
            'txn_date': r['txn_date'] or '', 'posted_date': r['posted_date'] or '', 'raw_description': r['raw_description'],
            'amount': str(bank_amount(r)), 'ledger_amount': str(r['amount']), 'corrected_category': '',
            'corrected_merchant': '', 'reviewed': '', 'reviewer': '', 'notes': '', 'labelled_as': ''})
    cat_rows.sort(key=lambda c: (c['mk2'], c['txn_date'], c['txn_id']))

    # Link queue from the generator over holdout rows only.
    endpoints = pair_endpoints(rows)
    generated = generate(endpoints)
    link_rows, side = [], []
    for key in sorted(generated, key=lambda k: '|'.join(k)):
        c = generated[key]
        a, b = (c['a'], c['b']) if c['a']['id'] == key[0] else (c['b'], c['a'])
        pid = '|'.join(key)
        link_rows.append({'pair_id': pid, 'a_txn_id': a['id'], 'a_account': a['account'], 'a_date': a['date'],
                          'a_amount': a['amount'], 'a_description': a['raw_description'],
                          'b_txn_id': b['id'], 'b_account': b['account'], 'b_date': b['date'],
                          'b_amount': b['amount'], 'b_description': b['raw_description'], 'label': '', 'reviewer': ''})
        side.append({'pair_id': pid, 'txn_a': a['id'], 'txn_b': b['id'], 'kind': c['kind'], 'lag_days': c['lag_days'],
                     'statement_a': a['statement_id'], 'statement_b': b['statement_id']})

    out.mkdir(parents=True, exist_ok=True)
    blobs = {'category-queue.csv': csv_bytes(CATEGORY_FIELDS, cat_rows),
             'link-queue.csv': csv_bytes(LINK_FIELDS, link_rows),
             'link-candidates.jsonl': ''.join(json.dumps(s, sort_keys=True) + '\n' for s in side).encode('utf-8')}
    for name, blob in blobs.items():
        write_atomic(out / name, blob)

    groups = Counter(c['mk2'] for c in cat_rows)
    descriptions: dict[str, set[str]] = {}
    for c in cat_rows:
        descriptions.setdefault(c['mk2'], set()).add(' '.join(c['raw_description'].casefold().split()))
    diagnose = REPO / 'src' / 'finlab' / 'lab' / 'diagnose.py'
    manifest = {
        'schema': 'holdout-pack-rc1', 'built_utc': datetime.now(timezone.utc).isoformat(),
        'guide': {'file': 'docs/category-guide.md', 'sha256': guide_sha},
        'inputs': {'real_manifest_sha256': sha_file(manifest_path),
                   'ledger_files': {p.name: sha_file(p) for p in ledger_files},
                   'holdout_rows_per_ledger_file': per_file,
                   'work_generator_inputs': {name: sha_file(step0 / name) for name in ('train-tx.jsonl', 'dev.jsonl')},
                   'work_pair_candidates_sha256': sha_file(candidates_work)},
        'generator': {'path': str(generator).replace('\\', '/'), 'sha256': sha_file(generator),
                      'reimplemented_in': 'experiments/release/holdout_pack.py',
                      'equivalence_on_work_rows': {'pairs': len(stored), 'equal': True}},
        'code': {'holdout_pack_sha256': sha_file(Path(__file__).resolve()),
                 'merchant_key_v2_sha256': func_sha(diagnose, 'merchant_key_v2')},
        'outputs_initial_sha256': {name: hashlib.sha256(blob).hexdigest() for name, blob in blobs.items()},
        'counts': {'rows': len(cat_rows), 'groups_mk2': len(groups),
                   'groups_multi_description': sum(len(v) > 1 for v in descriptions.values()),
                   'statements': len({c['statement_id'] for c in cat_rows}),
                   'candidate_pairs': len(link_rows), 'pairs_by_kind': dict(Counter(s['kind'] for s in side)),
                   'rows_by_account': dict(Counter(c['account'] for c in cat_rows))},
        'suggestions': 'none: category blank, confidence constant low, review_reason constant'}
    write_atomic(out / 'pack-manifest.json', (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    print(json.dumps(manifest['counts'], sort_keys=True))


def main() -> int:
    try:
        build()
        return 0
    except BaseException as error:  # noqa: BLE001 - fixed message only; never row values or tracebacks
        print(f'{type(error).__name__}: holdout pack failed (details suppressed)')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
