"""Recover committed aggregate build metadata after interrupted publication only."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from places_sources import ROOT, sha, write

def main() -> None:
    report=ROOT/'reports/build.json'
    if report.exists():raise FileExistsError(report)
    native=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')
    with sqlite3.connect(native.resolve().as_uri()+'?mode=ro',uri=True) as db:
        metadata={k:json.loads(v) for k,v in db.execute('SELECT key,value FROM metadata')}
    db.close()
    metadata.update({'sqlite_bytes':native.stat().st_size,'sqlite_sha256':sha(native),
      'staging_path':str(native),'publication_copy_hash_verified':False,
      'publication_recovery':'All SQL and metadata were committed; interrupted only shutil.sendfile copy. Native DB retained; no row construction rerun.',
      'builder_source_note':'Source-version path guard authored after build launch; transformation/source version unchanged. Final evaluator has its own frozen code hashes.'})
    write(report,metadata)
    print('recovered',metadata['retained_places'],'places',metadata['countries'],metadata['sqlite_bytes'],'bytes',flush=True)

if __name__=='__main__':main()
