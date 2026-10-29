"""Bind final view contract to the unchanged source-to-L3 mapping before freeze."""
from __future__ import annotations
import json
import sqlite3
import duckdb
from places_sources import ROOT, sha, write

def main() -> None:
    if (ROOT/'evaluation').exists():raise ValueError('contract publication must precede calibration')
    mapping=json.loads((ROOT/'taxonomy_mapping.json').read_text())['overture']
    with duckdb.connect(str(ROOT/'build.duckdb'),read_only=True) as con:
        original=dict(con.execute('SELECT category,l3 FROM mapped_categories').fetchall())
    if mapping!=original:raise ValueError('source mapping changed after build; cannot stamp contract')
    report=json.loads((ROOT/'reports/build.json').read_text())
    before_stamp_sha=report['sqlite_sha256']
    old=report['taxonomy_sha256'];new=sha(ROOT/'taxonomy_v2.yaml')
    with sqlite3.connect(ROOT/'places_v1.sqlite') as db:
        for k,v in {'initial_build_taxonomy_sha256':old,'taxonomy_sha256':new,
          'taxonomy_mapping_sha256':sha(ROOT/'taxonomy_mapping.json'),
          'contract_publication_note':'Budget/MCC/view metadata finalized before scoring; exact source-to-L3 mapping equals build input.'}.items():
            db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(v)))
    db.close()
    report.update({'initial_build_taxonomy_sha256':old,'taxonomy_sha256':new,
      'contract_stamp':'source-to-L3 mapping equality guard passed before scoring',
      'pre_contract_stamp_sqlite_sha256':before_stamp_sha,
      'publication_note':'Native/Windows copy hashes matched before the final view-contract metadata stamp; final public SQLite hash below includes that stamp. WSL staging retains the pre-stamp snapshot.',
      'sqlite_sha256':sha(ROOT/'places_v1.sqlite'),'sqlite_bytes':(ROOT/'places_v1.sqlite').stat().st_size})
    write(ROOT/'reports/build.json',report)
    print('bound final views; immutable SQLite SHA-256',report['sqlite_sha256'],flush=True)

if __name__=='__main__':main()
