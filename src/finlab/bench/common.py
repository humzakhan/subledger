"""Shared serialization and Tier A boundary."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

ROOT = Path('F:/projects/finance-models-data/bench')
DEFAULT = ROOT / 'bench-v1'
SYNTH = Path('F:/projects/finance-models-data/synthetic')
SEED = 20261028
REPO = Path(__file__).resolve().parents[3]


def guard(path: Path) -> Path:
    resolved = path.resolve()
    if 'private' in str(path).casefold() or 'private' in str(resolved).casefold():
        raise ValueError('private path segment forbidden')
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ValueError('benchmark inputs must remain in Tier A benchmark root')
    return resolved


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def rows(path: Path) -> Iterator[dict]:
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            if len(line) > 2_000_000:
                raise ValueError('oversized JSONL row')
            yield json.loads(line)


def write_rows(path: Path, values: list[dict]) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as stream:
        for value in values:
            stream.write(json.dumps(value, ensure_ascii=False) + '\n')


def verify(root: Path) -> dict:
    root = guard(root)
    manifest = read(root / 'manifest.json')
    for name, digest in manifest['files'].items():
        if sha(guard(root / name)) != digest:
            raise ValueError('frozen file hash mismatch: ' + name)
    return manifest


def select_rows(root: Path, name: str, config: dict) -> tuple[list[dict], dict]:
    """Select immutable, checksum-pinned benchmark IDs without changing frozen sets."""
    data = []
    for row in rows(guard(root / (name + '.jsonl'))):
        if len(data) >= 5000:
            raise ValueError('benchmark set exceeds 5,000-row bound')
        data.append(row)
    selection = config.get('subsets', {}).get(name)
    if selection is None:
        return data, {'label': name, 'partial': False, 'parent_total': len(data)}
    base = (REPO / 'bench/subsets').resolve()
    path = (base / selection['file']).resolve()
    if not path.is_relative_to(base) or 'private' in str(path).casefold():
        raise ValueError('subset must remain in repository benchmark subset directory')
    if path.stat().st_size > 2_000_000 or sha(path) != selection['sha256']:
        raise ValueError('subset file size or hash mismatch')
    subset = read(path)
    if (subset.get('version') != 1 or not isinstance(subset.get('partial'), bool)
        or not isinstance(subset.get('label'), str) or not subset['label']):
        raise ValueError('unsupported subset contract or invalid disclosure fields')
    if subset['parent_set'] != name or subset['parent_sha256'] != sha(guard(root / (name + '.jsonl'))):
        raise ValueError('subset parent identity mismatch')
    ids = subset['ids']
    if (not isinstance(ids, list) or not ids or len(ids) > len(data)
        or any(not isinstance(item, str) for item in ids) or len(set(ids)) != len(ids)
        or not set(ids) <= {row['id'] for row in data}):
        raise ValueError('subset IDs must be unique existing frozen IDs')
    if name != 'cat' and len(ids) < len(data) and not subset['partial']:
        raise ValueError('reduced extraction subsets must be marked partial')
    by_id = {row['id']: row for row in data}
    return [by_id[item] for item in ids], {
        'label': subset['label'], 'partial': subset['partial'],
        'parent_total': len(data), 'subset_sha256': selection['sha256'],
    }


def prediction_rows(path: Path) -> Iterator[dict]:
    """Read a fixed byte snapshot; tolerate only a live writer's incomplete tail."""
    bound = path.stat().st_size
    remaining = bound
    with path.open('rb') as stream:
        while remaining:
            raw = stream.readline(min(remaining, 2_000_001))
            if not raw: break
            remaining -= len(raw)
            if len(raw) > 2_000_000: raise ValueError('oversized prediction row')
            if not raw.endswith(b'\n'):
                if path.with_suffix('.lock').exists() or path.stat().st_size > bound: break
                raise ValueError('truncated prediction file requires operator inspection')
            yield json.loads(raw.decode('utf-8-sig'))
