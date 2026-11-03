"""Shared helpers for the fresh-N test tooling (register, pack, freeze, score). Counts and hashes only; no row values.

Layout (all under <lab>/fresh/<set>/): register.json -> category-queue.csv, link-queue.csv, link-candidates.jsonl,
pack-manifest.json -> gold-freeze.json -> score.started, score.json, SPENT.
"""
from __future__ import annotations

import ast
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

REPO = Path(__file__).resolve().parents[2]
for extra in (REPO / 'src', REPO / 'experiments' / 'release'):
    sys.path.insert(0, str(extra))

from finlab.lab.fresh import SET_RE, earlier_sets, statement_tokens, training_blocked_statements  # noqa: E402,F401

EXPECTED_MODELS = ('business-cat-rc1', 'household-cat-rc2', 'matcher-rc2')
CODE_ROOTS = ('household_cat2', 'matcher_m2', 'realfull_match', 'matcher_rule', 'train_v6', 'realfull_cat2', 'finlab.lab.diagnose')
CODE_DIRS = ('experiments/rc2', 'experiments/v5', 'experiments/v6', 'experiments/statement-trial', 'experiments/release')
CATEGORIES = ['Income', 'Internal transfer', 'Credit card payment', 'Groceries',
              'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail',
              'Housing', 'Utilities & telecom', 'Subscriptions & software',
              'Entertainment', 'Travel', 'Health & pharmacy', 'Personal care',
              'Education', 'Insurance', 'Fees & interest', 'Government & taxes',
              'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other']
LABELS = [*CATEGORIES, 'unsure']
LINK_LABELS = ('yes', 'no', 'unsure')
KNOWN_SPLITS = ('work', 'holdout', 'train', 'dev')  # a manifest statement in one of these is never fresh
REGISTER, FREEZE, MARKER, SCORE, SPENT = 'register.json', 'gold-freeze.json', 'score.started', 'score.json', 'SPENT'
PACK_FILES = ('category-queue.csv', 'link-queue.csv', 'link-candidates.jsonl', 'pack-manifest.json')


def roots() -> tuple[Path, Path, Path]:
    """(data_root, real_root, lab_root); FINLAB_DATA_ROOT / FINLAB_REAL_ROOT override for fixtures."""
    from finlab.lab.paths import data_root, lab_root, real_root
    return data_root(), real_root(), lab_root()


def set_dir(lab: Path, name: str) -> Path:
    if not SET_RE.fullmatch(name):
        raise ValueError('set_name')
    return lab / 'fresh' / name


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, strict=True))


def write_atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(path.name + '.tmp')
    with temp.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def write_once(path: Path, value: dict) -> None:
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8')
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def statement_date(row: dict) -> str:
    """Statement date from metadata only: period_end, else statement_date, else cycle_close (as ledger.py)."""
    value = row.get('period_end') or row.get('statement_date') or row.get('cycle_close')
    if not value:
        raise ValueError('statement_date_missing')
    return str(value)[:10]


CATEGORY_IMMUTABLE = ('txn_id', 'account', 'split', 'statement_id', 'merchant_clean', 'mk2', 'txn_date', 'posted_date',
                      'raw_description', 'amount', 'ledger_amount')
LINK_IMMUTABLE = ('pair_id', 'a_txn_id', 'a_account', 'a_date', 'a_amount', 'a_description',
                  'b_txn_id', 'b_account', 'b_date', 'b_amount', 'b_description')


def immutable_hash(rows: list[dict], fields: tuple[str, ...]) -> str:
    """sha256 of the columns a reviewer must not change (rows sorted by first field), so labels are the only edits."""
    ordered = sorted(([r[f] for f in fields] for r in rows), key=lambda v: v[0])
    return hashlib.sha256(json.dumps(ordered, ensure_ascii=False).encode('utf-8')).hexdigest()


def is_read_only(path: Path) -> bool:
    st = path.stat()
    attrs = getattr(st, 'st_file_attributes', None)
    return bool(attrs & stat.FILE_ATTRIBUTE_READONLY) if attrs is not None else not st.st_mode & 0o222


def verify_final(models_dir: Path) -> dict:
    """Check FINAL.json against the folder: exactly the expected models, no unlisted subfolders or files, every file's sha256 and
    size, each model manifest's artifact hash, and matcher-rc2 rule_sha256 == matcher_rule.py. Returns FINAL.json plus
    `writable_files` (count of files not read-only; a warning, not a failure)."""
    final = json.loads((models_dir / 'FINAL.json').read_text(encoding='utf-8'))
    if final.get('schema') != 'final-models-1' or set(final.get('models', ())) != set(EXPECTED_MODELS):
        raise ValueError('final_schema')
    if sorted(p.name for p in models_dir.iterdir() if p.is_dir()) != sorted(EXPECTED_MODELS):
        raise ValueError('final_unlisted_folder')
    if sorted(p.name for p in models_dir.iterdir() if p.is_file()) != ['FINAL.json', 'README.txt']:
        raise ValueError('final_unlisted_file')
    writable = 0
    for name, model in final['models'].items():
        folder = (models_dir / name).resolve()
        if folder.parent != models_dir.resolve():
            raise ValueError('final_path')
        if sorted(p.name for p in folder.iterdir()) != sorted(model['files']):
            raise ValueError('final_files')
        for fname, info in model['files'].items():
            path = folder / fname
            if path.stat().st_size != info['bytes'] or sha_file(path) != info['sha256']:
                raise ValueError('final_hash')
            writable += not is_read_only(path)
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        for fname, info in (manifest.get('artifact') or {}).items():
            if model['files'].get(fname, {}).get('sha256') != info.get('sha256'):
                raise ValueError('final_manifest_artifact')
    matcher = json.loads((models_dir / 'matcher-rc2' / 'manifest.json').read_text(encoding='utf-8'))
    if matcher.get('rule_sha256') != sha_file(REPO / 'experiments' / 'release' / 'matcher_rule.py'):
        raise ValueError('matcher_rule_changed')
    if writable:
        print(f'warning: {writable} final model files are not read-only')
    return {**final, 'writable_files': writable}


def _resolve(name: str) -> list[Path]:
    """Repo files a dotted import name denotes (module plus package __init__ files); stdlib/third party resolve to nothing."""
    parts = name.split('.')
    if parts[0] == 'finlab':
        base = REPO / 'src'
        found = [base.joinpath(*parts[:i], '__init__.py') for i in range(1, len(parts))]
        found.append(base.joinpath(*parts[:-1], parts[-1] + '.py') if base.joinpath(*parts[:-1], parts[-1] + '.py').is_file()
                     else base.joinpath(*parts, '__init__.py'))
        return [p for p in found if p.is_file()]
    for directory in CODE_DIRS:
        path = REPO / directory / (parts[0] + '.py')
        if path.is_file():
            return [path]
    return []


def model_code_hashes() -> dict[str, str]:
    """sha256 of every repo module the final models execute: the import closure (static, via ast) of CODE_ROOTS, package __init__ files included but not expanded."""
    seen: dict[str, str] = {}
    todo = list(CODE_ROOTS)
    while todo:
        for path in _resolve(todo.pop()):
            rel = path.relative_to(REPO).as_posix()
            if rel in seen:
                continue
            seen[rel] = sha_file(path)
            if path.name == '__init__.py':
                continue  # package initialisers are hashed, but their imports are not model code
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
                if isinstance(node, ast.Import):
                    todo += [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    todo.append(node.module)
                    todo += [f'{node.module}.{a.name}' for a in node.names]
    return dict(sorted(seen.items()))


TOOLING = ('experiments/fresh/score.py', 'experiments/fresh/pack.py', 'experiments/fresh/common.py',
           'experiments/release/holdout_score_rc1.py', 'experiments/release/holdout_pack.py')


def tooling_hashes() -> dict[str, str]:
    return {rel: sha_file(REPO / rel) for rel in TOOLING}


def require_pinned(register: dict, final_json_sha256: str) -> None:
    """The register pins FINAL.json and the model code; both must be unchanged."""
    if register.get('final_json_sha256') != final_json_sha256:
        raise ValueError('final_json_changed')
    if register.get('model_code_sha256') != model_code_hashes():
        raise ValueError('model_code_changed')


def fail(label: str, error: BaseException) -> int:
    print(f'{type(error).__name__}: {label} failed (details suppressed)')
    return 1
