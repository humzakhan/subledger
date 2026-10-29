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
