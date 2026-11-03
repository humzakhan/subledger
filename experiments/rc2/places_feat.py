"""rc2 places features for REAL household descriptors (distinct mk2, train+dev). Aggregate stdout only.

For each distinct mk2 one representative description (lowest id) is looked up in the read-only places database with the
statement-trial lookup scoring (rapidfuzz ratio + prefix rule). Output (private): mk2 -> {cat, score, margin, n, l3}.
Run: uv run --quiet --extra lab-train --with rapidfuzz python experiments/rc2/places_feat.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/statement-trial'))
from places_lookup import PlacesLookup  # noqa: E402

DATA = Path('F:/projects/finance-models-data')
ROWS = DATA / 'private/lab/release/rc1/categorizer/household_rows.jsonl'
SQLITE = DATA / 'reference/places/places_v1.sqlite'
MAP = DATA / 'v6/map/overture_map.json'
OUT = DATA / 'private/lab/release/rc2/places-feat.jsonl'
VERSION = 'rc2-places-feat-1'
TIME_CAP = 5.0


def main() -> None:
    rows = [json.loads(l) for l in ROWS.read_text(encoding='utf-8').splitlines() if l.strip()]
    rep: dict = {}
    for r in sorted(rows, key=lambda r: r['id']):
        rep.setdefault(r['mk2'], r['raw_description'])
    cmap = json.loads(MAP.read_text(encoding='utf-8'))['map']
    lk = PlacesLookup(SQLITE, use_native_cache=False)
    lk.db.close()
    lk.db = sqlite3.connect(f'file:{SQLITE.as_posix()}?mode=ro&immutable=1', uri=True)
    lk.db.row_factory = sqlite3.Row
    lk.db.execute('PRAGMA query_only=ON')
    ca = lk.db.execute("select count(*) from places where country='CA'").fetchone()[0]
    assert ca > 1_500_000, 'not the post-Canada-fix build'
    out, t0, slow, via_key, gained = {}, time.time(), 0, 0, 0
    for i, (k, d) in enumerate(rep.items()):
        t1 = time.time()
        cands = lk.candidates(d)
        c2_ = lk.candidates(k) if k.strip() else []  # fallback: the cleaned merchant key
        a_ = cands[0][0] if cands else 0.
        if c2_ and c2_[0][0] > a_:
            cands, via_key = c2_, via_key + 1
        if cands and cands[0][0] >= .85 and cmap.get(cands[0][1]['l3']) not in (None, 'EXCLUDE') and not (a_ >= .85):
            gained += 1
        if time.time() - t1 > TIME_CAP:
            slow += 1
        if not cands:
            out[k] = {'cat': None, 'score': 0., 'margin': 0., 'n': 0, 'l3': None}
            continue
        s, row = cands[0]
        m = s - (cands[1][0] if len(cands) > 1 else 0.)
        c = cmap.get(row['l3'])
        out[k] = {'cat': None if c in (None, 'EXCLUDE') else c, 'score': round(s, 4), 'margin': round(m, 4), 'n': len(cands), 'l3': row['l3']}
        if i % 200 == 0:
            print(i, len(rep), round(time.time() - t0), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as fh:
        for k in sorted(out):
            fh.write(json.dumps({'mk2': k, **out[k]}, sort_keys=True) + '\n')
    sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    meta = {k: v for k, v in lk.db.execute("select key,value from metadata where key in ('version','raw_sha256','finalizer_sha256')")}
    (OUT.parent / 'places-feat.manifest.json').write_text(json.dumps(
        {'version': VERSION, 'sha256': sha, 'keys': len(out), 'ca_rows': ca, 'places_meta': meta, 'map_sha256': hashlib.sha256(MAP.read_bytes()).hexdigest()}, indent=1), encoding='utf-8')
    n = len(out)
    cnt = lambda s: sum(1 for v in out.values() if v['score'] >= s and v['cat'])
    print(json.dumps({'keys': n, 'ca_rows': ca, 'with_candidates': sum(v['n'] > 0 for v in out.values()), 'mapped_ge_.85': cnt(.85), 'mapped_ge_.95': cnt(.95),
                      'slow_over_cap': slow, 'via_key_better': via_key, 'mapped_gained_by_key': gained, 'seconds': round(time.time() - t0, 1), 'sha256': sha[:16]}))


if __name__ == '__main__':
    main()
