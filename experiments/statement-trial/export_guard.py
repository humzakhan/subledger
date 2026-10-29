"""Fail closed on prohibited lineage anywhere in a local export tree."""
from __future__ import annotations

import argparse
import codecs
import hashlib
import json
import re
from pathlib import Path

FORBIDDEN = re.compile(r'private(?:[/\\]|\b)|real-v1|holdout|variants', re.I)
APPROVED_VERSIONS = frozenset({'v3-full', 'v3.1-pilot', 'v3.1-full'})


def verify(root: Path) -> dict:
    if root.is_symlink():
        raise ValueError('export_symlink_guard')
    root = root.resolve()
    if (root.name != 'export' or root.parent.name not in APPROVED_VERSIONS
            or FORBIDDEN.search(str(root))):
        raise ValueError('export_root_guard')
    count = size = 0
    manifest_path = root / 'llm/SHA256.json'
    if (manifest_path.is_symlink() or not manifest_path.resolve().is_relative_to(root)
            or not manifest_path.is_file() or manifest_path.stat().st_size > 16 * 1024**2):
        raise ValueError('export_manifest_guard')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if not isinstance(manifest, dict) or any(
            not isinstance(key, str) or not isinstance(value, str)
            or not re.fullmatch(r'[0-9a-f]{64}', value) for key, value in manifest.items()):
        raise ValueError('export_manifest_guard')
    actual = set()
    for path in root.rglob('*'):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('export_symlink_guard')
        relative = path.relative_to(root).as_posix()
        if FORBIDDEN.search(relative):
            raise ValueError('export_path_guard')
        if not path.is_file():
            continue
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            decoder = codecs.getincrementaldecoder('utf-8')()
            tail = ''
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
                # Decode JSON escapes too: a prohibited path cannot hide in \u002f.
                text = tail + decoder.decode(block)
                text = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), text)
                if FORBIDDEN.search(text):
                    raise ValueError('export_content_guard')
                tail = text[-128:]
            decoder.decode(b'', final=True)
        if path != manifest_path:
            key = path.relative_to(root / 'llm').as_posix()
            if manifest.get(key) != digest.hexdigest():
                raise ValueError('export_hash_guard')
            actual.add(key)
        count += 1
        size += path.stat().st_size
    if actual != set(manifest):
        raise ValueError('export_inventory_guard')
    return {'pass': True, 'files': count, 'bytes': size}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    try:
        print(json.dumps(verify(parser.parse_args().root)))
    except Exception as exc:
        print(json.dumps({'pass': False, 'exception_type': type(exc).__name__}))
        raise SystemExit(1)
