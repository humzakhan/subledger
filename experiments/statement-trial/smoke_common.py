"""Shared, public-only smoke I/O and deterministic scoring conventions."""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import unicodedata
from array import array
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PILOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3-pilot')
TASKS = PILOT / 'tasks'
REPORTS = PILOT / 'reports'
HERE = Path(__file__).resolve().parent
VERSION = 'gate6-smoke-2'


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class LoaderLimits:
    """Input/index/RSS bounds; RSS also includes the caller's feature matrices."""

    file_bytes: int = 16 * 1024**3
    line_bytes: int = 2 * 1024**2
    rows: int = 10_000_000
    index_bytes: int = 128 * 1024**2
    process_rss_bytes: int = 6 * 1024**3

    def __post_init__(self) -> None:
        if any(value <= 0 for value in vars(self).values()):
            raise ValueError('positive loader limits required')


def process_rss_bytes() -> int:
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
                'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        handle = ctypes.windll.kernel32.GetCurrentProcess
        handle.restype = wintypes.HANDLE
        get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        get_memory.restype = wintypes.BOOL
        if not get_memory(handle(), ctypes.byref(counters), counters.cb):
            raise OSError('rss measurement unavailable')
        return int(counters.WorkingSetSize)
    with Path('/proc/self/statm').open(encoding='ascii') as stream:
        return int(stream.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')


class StreamingRows(Sequence[dict[str, Any]]):
    """Reiterable JSONL sequence: compact offsets, one decoded row at a time.

    A caller retaining all rows or building matrices still owns those allocations.
    RSS is checked every 1024 rows, not enforced by an OS sandbox.
    """

    def __init__(self, path: Path, limits: LoaderLimits = LoaderLimits()) -> None:
        self.path, self.limits = path, limits
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limits.file_bytes:
            raise ValueError('task file resource guard')
        self.signature = (path.stat().st_size, path.stat().st_mtime_ns)
        self.offsets = array('Q')
        with path.open('rb') as stream:
            while True:
                offset = stream.tell()
                line = stream.readline(limits.line_bytes + 1)
                if not line:
                    break
                if len(line) > limits.line_bytes:
                    raise ValueError('task line resource guard')
                if not line.strip():
                    continue
                if (len(self.offsets) >= limits.rows
                        or (len(self.offsets) + 1) * self.offsets.itemsize > limits.index_bytes):
                    raise ValueError('task index resource guard')
                self.offsets.append(offset)
                if len(self.offsets) % 1024 == 0:
                    self._check()
        self._check()

    def _check(self) -> None:
        stat = self.path.stat()
        if (stat.st_size, stat.st_mtime_ns) != self.signature:
            raise ValueError('task changed during reading')
        if process_rss_bytes() > self.limits.process_rss_bytes:
            raise MemoryError('task process RSS limit exceeded')

    def __len__(self) -> int:
        return len(self.offsets)

    def __iter__(self) -> Iterator[dict[str, Any]]:
        self._check()
        with self.path.open('rb') as stream:
            for index, offset in enumerate(self.offsets):
                if index % 1024 == 0:
                    self._check()
                stream.seek(offset)
                value = json.loads(stream.readline(self.limits.line_bytes + 1))
                if not isinstance(value, dict):
                    raise ValueError('task row must be an object')
                yield value

    def __getitem__(self, index: int | slice) -> Any:
        if isinstance(index, slice):
            positions = range(*index.indices(len(self)))
            if len(positions) > 4096:
                raise ValueError('materialized slice resource guard')
            return [self[i] for i in positions]
        self._check()
        with self.path.open('rb') as stream:
            stream.seek(self.offsets[index])
            value = json.loads(stream.readline(self.limits.line_bytes + 1))
        if not isinstance(value, dict):
            raise ValueError('task row must be an object')
        return value


def rows(task: str, split: str, root: Path | None = None,
         *, limits: LoaderLimits | None = None) -> list[dict[str, Any]] | StreamingRows:
    if task not in {'llm', 'categorizer', 'matcher'} or split not in {'train', 'val', 'test', 'ood_test'}:
        raise ValueError('unsupported public task/split')
    path = (root / 'tasks' if root is not None else TASKS) / task / (split + '.jsonl')
    if path.resolve() != path or path.is_symlink() or not path.is_file():
        raise ValueError('task must be a regular file at the fixed public path')
    if task == 'categorizer':
        return StreamingRows(path, limits or LoaderLimits())
    if path.resolve() != path or path.stat().st_size > 250_000_000:
        raise ValueError('task must be a bounded regular file at the fixed public path')
    result = []
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if len(line) > 2_000_000 or len(result) >= 300_000:
                raise ValueError('public task resource bound exceeded')
            result.append(json.loads(line))
    return result


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    temp.replace(path)


def provenance(task: str, splits: tuple[str, ...], root: Path | None = None) -> dict[str, Any]:
    task_root = root / 'tasks' if root is not None else TASKS
    return {'contract': VERSION, 'inputs': {s: sha(task_root / task / (s + '.jsonl')) for s in splits},
            'code_sha256': {p.name: sha(p) for p in (HERE / 'smoke_common.py', HERE / ('smoke_train_' + {'llm': 'llm', 'matcher': 'match', 'categorizer': 'cat'}[task] + '.py'))},
            'offline': {'HF_HUB_OFFLINE': os.environ.get('HF_HUB_OFFLINE'),
                        'TRANSFORMERS_OFFLINE': os.environ.get('TRANSFORMERS_OFFLINE'),
                        'network_namespace': os.readlink('/proc/self/ns/net'),
                        'interfaces': [name for _, name in socket.if_nameindex()]}}


def normalized_descriptor(value: str | None) -> str:
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', value or '').casefold()))
