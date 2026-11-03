"""Shared helpers for the fresh-N test tooling (register, pack, freeze, score). Counts and hashes only; no row values.

Layout (all under <lab>/fresh/<set>/): register.json -> category-queue.csv, link-queue.csv, link-candidates.jsonl,
pack-manifest.json -> gold-freeze.json -> score.started, score.json, SPENT.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

REPO = Path(__file__).resolve().parents[2]
for extra in (REPO / 'src', REPO / 'experiments' / 'release'):
    sys.path.insert(0, str(extra))

SET_RE = re.compile(r'fresh-[1-9][0-9]{0,2}')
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
    """Statement date from metadata only: period_end, else statement_date."""
    value = row.get('period_end') or row.get('statement_date')
    if not value:
        raise ValueError('statement_date_missing')
    return str(value)[:10]


def earlier_sets(lab: Path, exclude: str | None = None) -> dict[str, dict]:
    """Every existing fresh set (its register.json), keyed by name, with a `spent` flag."""
    root = lab / 'fresh'
    out: dict[str, dict] = {}
    if root.is_dir():
        for child in sorted(root.iterdir()):
            if child.is_dir() and SET_RE.fullmatch(child.name) and child.name != exclude and (child / REGISTER).is_file():
                reg = json.loads((child / REGISTER).read_text(encoding='utf-8'))
                reg['spent'] = (child / SPENT).is_file()
                out[child.name] = reg
    return out


def training_blocked_statements(lab: Path, *, release_is_new: bool) -> set[str]:
    """Statement ids a training builder must exclude.

    Unspent fresh sets are always blocked. Spent sets are train-eligible only for a NEW release (rc3+); a builder for
    the frozen final passes release_is_new=False (the final models are in any case pinned by FINAL.json hashes).
    """
    blocked: set[str] = set()
    for reg in earlier_sets(lab).values():
        if release_is_new and reg['spent']:
            continue
        blocked |= {s['id'] for s in reg['statements']}
    return blocked


def verify_final(models_dir: Path) -> dict:
    """Check every FINAL.json file (sha256 and size) and each model manifest's artifact hash; return the FINAL.json value."""
    final = json.loads((models_dir / 'FINAL.json').read_text(encoding='utf-8'))
    if final.get('schema') != 'final-models-1' or not final.get('models'):
        raise ValueError('final_schema')
    for name, model in final['models'].items():
        folder = (models_dir / name).resolve()
        if folder.parent != models_dir.resolve():
            raise ValueError('final_path')
        actual = sorted(p.name for p in folder.iterdir() if p.is_file())
        if actual != sorted(model['files']):
            raise ValueError('final_files')
        for fname, info in model['files'].items():
            path = folder / fname
            if path.stat().st_size != info['bytes'] or sha_file(path) != info['sha256']:
                raise ValueError('final_hash')
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        for fname, info in (manifest.get('artifact') or {}).items():
            if model['files'].get(fname, {}).get('sha256') != info.get('sha256'):
                raise ValueError('final_manifest_artifact')
    return final


def fail(label: str, error: BaseException) -> int:
    print(f'{type(error).__name__}: {label} failed (details suppressed)')
    return 1
