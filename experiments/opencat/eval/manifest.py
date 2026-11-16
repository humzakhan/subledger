"""Content inventory; operational ticket files are deliberately excluded."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root: Path) -> dict[str, Any]:
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlinks are not allowed in frozen sets')
        if not path.is_file() or path.name in {'manifest.json', 'tickets.jsonl', '.tickets.lock'}:
            continue
        rows = None
        if path.suffix == '.jsonl':
            with path.open(encoding='utf-8') as stream:
                rows = sum(1 for line in stream if line.strip())
        result[path.relative_to(root).as_posix()] = {'sha256': sha256(path), 'rows': rows}
    return result


def freeze(set_dir: str | Path, seed: int, note: str, *, sealed: bool = False) -> dict[str, Any]:
    root = Path(set_dir)
    manifest = {'version': 1, 'files': inventory(root), 'seed': seed, 'note': note,
                'created_time': datetime.now(timezone.utc).isoformat(), 'sealed': sealed}
    with (root / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
    return manifest


def verify(set_dir: str | Path) -> dict[str, Any]:
    root = Path(set_dir)
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('version') != 1 or type(manifest.get('sealed')) is not bool:
        raise ValueError('Invalid manifest')
    if manifest['files'] != inventory(root):
        raise ValueError('Frozen set inventory changed')
    return manifest
