"""Single VAL-only storage fix: verify native replica, measure bounded VAL latency."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from places_sources import ROOT, sha, write
from places_lookup import PlacesLookup

def identity(path: Path) -> list[int]:
    s=path.stat();return [s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino,s.st_dev]

def bench(path: Path, rows: list[str]) -> dict:
    timings=[];hits=[]
    with PlacesLookup(path,0.,0.,use_native_cache=False) as lookup:
        for text in rows:
            start=time.perf_counter_ns();hit=lookup.match(text)
            timings.append((time.perf_counter_ns()-start)/1e6)
            hits.append([hit.top1_id,hit.top1_l3,hit.confidence,hit.margin,hit.reason])
    return {'n':len(rows),'mean_ms':sum(timings)/len(timings),
      'p95_ms':sorted(timings)[int(len(timings)*.95)-1],'predictions':hits}

def main() -> None:
    if (ROOT/'evaluation/frozen_final.json').exists():raise ValueError('no fixes after final freeze')
    output=ROOT/'evaluation/storage_fix.json'
    if output.exists():raise FileExistsError('single VAL fix already used')
    report=json.loads((ROOT/'reports/build.json').read_text())
    native=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')
    before=sha(native)
    if before!=report['pre_contract_stamp_sqlite_sha256']:raise ValueError('unexpected native staging snapshot')
    # Reproduce the two committed metadata-stamp transactions on the original
    # verified copy. This avoids another 22 GB transfer. Require byte equality.
    values={'initial_build_taxonomy_sha256':report['initial_build_taxonomy_sha256'],
      'taxonomy_sha256':report['taxonomy_sha256'],'taxonomy_mapping_sha256':sha(ROOT/'taxonomy_mapping.json'),
      'contract_publication_note':'Budget/MCC/view metadata finalized before scoring; exact source-to-L3 mapping equals build input.'}
    db=sqlite3.connect(native)
    for _ in range(2):
        for k,v in values.items():db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(v)))
        db.commit()
    db.close()
    native_sha=sha(native);canonical=ROOT/'places_v1.sqlite';canonical_sha=sha(canonical)
    if native_sha!=canonical_sha:raise ValueError('native replica differs from published snapshot')
    rows=[json.loads(line)['descriptor'] for _,line in zip(range(128),(ROOT/'evaluation/val.jsonl').open())]
    direct=bench(canonical,rows);cached=bench(native,rows)
    if direct['predictions']!=cached['predictions']:raise ValueError('storage-only change altered VAL predictions')
    direct.pop('predictions');cached.pop('predictions')
    write(canonical.with_suffix('.cache.json'),{'canonical_path':str(canonical.resolve()),'native_path':str(native),
      'canonical_identity':identity(canonical),'native_identity':identity(native),
      'canonical_sha256':canonical_sha,'native_sha256':native_sha,
      'purpose':'verified byte-identical native WSL lookup replica; canonical artifact remains on F:',
      'extra_disk_bytes':native.stat().st_size})
    write(output,{'fix_round':1,'basis':'initial full VAL F: run interrupted after at least 4000 descriptors due to slow storage throughput; no calibration threshold was produced',
      'diagnostic_population':'first 128 frozen VAL descriptors only; not test/control',
      'direct_f_drive':direct,'native_wsl_replica':cached,'identical_predictions':True,
      'canonical_sha256':canonical_sha,'native_sha256':native_sha,
      'changes':'native verified replica for reads and propagate external interruption; no scoring, mapping, rendering, split or target changes'})
    print(json.dumps({'direct_f_drive':direct,'native_wsl_replica':cached,'identical_sha256':native_sha}),flush=True)

if __name__=='__main__':main()
