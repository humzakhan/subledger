"""Build release rc2: hard-link unchanged rc1 files, add hashed rc2 inputs, write manifests. Counts/hashes only on stdout.

Public part  F:/projects/finance-models-data/release/rc2/        (hard links to rc1 public files + manifest; real-derived files are
                                                                  recorded by sha256 only)
Private part F:/projects/finance-models-data/private/lab/release/rc2/   (hard links to rc1 private files + rc2 real-derived files)
rc1 sources are never modified. The manifest is deterministic (sorted keys, no timestamps); the builder builds it twice and compares.
Run: python experiments/rc2/build_rc2.py
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DATA = Path('F:/projects/finance-models-data')
PUB1, PUB2 = DATA / 'release/rc1', DATA / 'release/rc2'
PRV1, PRV2 = DATA / 'private/lab/release/rc1', DATA / 'private/lab/release/rc2'
CODE = ['experiments/rc2/prep.py', 'experiments/rc2/places_feat.py', 'experiments/rc2/cat_arms.py', 'experiments/rc2/household_cat2.py',
        'experiments/rc2/matcher_m2.py', 'experiments/rc2/train_rc2.py', 'experiments/rc2/build_rc2.py']
RC2_PRIVATE = ['folds.json', 'places-feat.jsonl', 'places-feat.manifest.json', 'v7-text.jsonl', 'prep.manifest.json']
VERSION = 'rc2-builder-1'


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def link(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        assert dst.stat().st_size == src.stat().st_size and os.path.samefile(src, dst) or sha(src) == sha(dst), 'dst_differs'
        return
    os.link(src, dst)


def manifest() -> tuple[dict, dict]:
    m1 = json.loads((PUB1 / 'manifest.json').read_text(encoding='utf-8'))
    p1 = json.loads((PRV1 / 'manifest.json').read_text(encoding='utf-8'))
    pub_files = {k: v for k, v in m1['files'].items() if k != 'DATASHEET.md'}
    prv_files = dict(p1['files'])
    rc2 = {f: {'bytes': (PRV2 / f).stat().st_size, 'sha256': sha(PRV2 / f)} for f in RC2_PRIVATE}
    code = {c: sha(ROOT / c) for c in CODE if (ROOT / c).exists()}
    common = {'builder': VERSION, 'release': 'rc2', 'parent': 'rc1', 'schema': 'release-manifest-1', 'code_sha256': code,
              'plan': 'planning/plans/2026-11-03-rc2-categorizer-matcher.md', 'plan_frozen_commit': '975be30',
              'rc1_public_manifest_sha256': sha(PUB1 / 'manifest.json'), 'rc1_private_manifest_sha256': sha(PRV1 / 'manifest.json'),
              'link_policy': 'unchanged rc1 files are hard links to the rc1 files (same volume); rc1 is never modified'}
    pub = {**common, 'part': 'public', 'files': pub_files, 'permissions': m1['permissions'], 'spent_tests': m1['spent_tests'],
           'rc2_real_derived_files_sha256_only': {f: v['sha256'] for f, v in rc2.items()},
           'note': 'rc2 adds no public data. Real-derived rc2 files (folds, places features, v7 text corpus) exist only in the private part; v7-text.jsonl is derived from fictional v7 rows but is stored privately beside the folds.'}
    prv = {**common, 'part': 'private', 'files': prv_files, 'rc2_files': rc2, 'note': 'PRIVATE: local only (D-009). Never copy to the public part, Notion, or any upload.',
           'holdout': p1['holdout'], 'permissions': p1['permissions'], 'inputs': p1['inputs']}
    return pub, prv


def build() -> dict:
    for f, meta in json.loads((PUB1 / 'manifest.json').read_text(encoding='utf-8'))['files'].items():
        if f != 'DATASHEET.md':
            link(PUB1 / f, PUB2 / f)
    for f in json.loads((PRV1 / 'manifest.json').read_text(encoding='utf-8'))['files']:
        link(PRV1 / f, PRV2 / f)
    a = manifest()
    b = manifest()
    ja = [json.dumps(x, sort_keys=True, indent=1) for x in a]
    jb = [json.dumps(x, sort_keys=True, indent=1) for x in b]
    assert ja == jb, 'manifests differ between two builds'
    (PUB2 / 'manifest.json').write_text(ja[0], encoding='utf-8', newline='\n')
    (PRV2 / 'manifest.json').write_text(ja[1], encoding='utf-8', newline='\n')
    ds = ROOT / 'docs/datasets/rc2.md'
    if ds.exists():
        (PUB2 / 'DATASHEET.md').write_bytes(ds.read_bytes())
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {'public_manifest_sha256': hashlib.sha256(ja[0].encode()).hexdigest(), 'private_manifest_sha256': hashlib.sha256(ja[1].encode()).hexdigest(),
            'public_files': len(a[0]['files']), 'private_files': len(a[1]['files']) + len(RC2_PRIVATE), 'two_builds_identical': True, 'head': head[:12]}


if __name__ == '__main__':
    print(json.dumps(build()))
