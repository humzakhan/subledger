"""Serialized, durable JSONL run ledger; no row content."""
from __future__ import annotations
import argparse
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from finlab.lab.paths import lab_root
from finlab.lab.data import canonical, metadata

@contextmanager
def locked(path: Path) -> Iterator[None]:
    # OS releases the advisory lock after crashes; no stale sentinel to remove.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as stream:
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            if not stream.read(1):
                stream.write(b'0'); stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == 'nt':
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

def append(entry: dict) -> None:
    path = lab_root() / 'ledger.jsonl'
    with locked(path.with_suffix('.lock')):
        with path.open('ab') as stream:
            stream.write(canonical(entry) + b'\n')
            stream.flush(); os.fsync(stream.fileno())

def read(plan: str | None = None) -> list[dict]:
    path = lab_root() / 'ledger.jsonl'
    with locked(path.with_suffix('.lock')):
        if not path.exists():
            return []
        result = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    return [r for r in result if plan is None or r.get('plan_id') == plan]

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument('command', choices=['show']); p.add_argument('--plan')
    a = p.parse_args()
    print('run_id component n metric CI95 seconds status')
    for r in read(a.plan):
        m = r.get('headline') or {}
        print(r['run_id'], r['component'], r.get('n',0), m.get('value'), m.get('ci95'), round(r['wall_seconds'],2), r['status'])

if __name__ == '__main__':
    main()
