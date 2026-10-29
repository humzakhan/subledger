"""Finalize dedup-member metadata before any split/calibration or final freeze."""
from __future__ import annotations
import json
import shutil
import sqlite3
import subprocess
import sys
from collections import defaultdict, Counter
from pathlib import Path
import duckdb
import pyarrow as pa
from places_sources import ROOT, HERE, sha, write
from places_lookup import norm_key

def main() -> None:
    canada='--canada-shard' in sys.argv
    if not canada and (ROOT/'evaluation').exists():raise ValueError('finalization must precede split/render/calibration')
    native=Path('/home/humza/tickmark-train/places-build')/('canada_shard.sqlite' if canada else 'places_v1.sqlite')
    reportpath=ROOT/('reports/canada_fix/shard_build.json' if canada else 'reports/build.json')
    report=json.loads(reportpath.read_text())
    db=sqlite3.connect(native);db.row_factory=sqlite3.Row
    db.executescript('PRAGMA cache_size=-131072; PRAGMA synchronous=NORMAL; PRAGMA temp_store=FILE;')
    db.executescript('''CREATE TABLE dedup_category_disagreements(place_id INTEGER,source_id TEXT,
      canonical_category TEXT,member_category TEXT,distance_m REAL);
      CREATE TABLE finalization(key TEXT PRIMARY KEY,value TEXT);''')
    # Only noncanonical dedup members are materialized, not the full source DB.
    members=[dict(r) for r in db.execute('''SELECT p.id,p.source_id canonical_source_id,
      p.source_category_ids canonical_categories,pr.source_id member_source_id,pr.dedup_distance_m
      FROM provenance pr JOIN places p ON p.id=pr.place_id WHERE pr.source_id<>p.source_id LIMIT 1000001''')]
    if len(members)>1_000_000:raise ValueError('dedup metadata resource cap')
    con=duckdb.connect(str(ROOT/('canada_build.duckdb' if canada else 'build.duckdb')),read_only=True)
    con.execute("SET threads=2; SET memory_limit='2GB'")
    observations=defaultdict(list)
    if members:
        con.register('members',pa.Table.from_pylist(members))
        for r in con.execute('''SELECT m.id,m.canonical_categories,m.member_source_id,m.dedup_distance_m,
          p.category,p.name,p.alt_names,p.license FROM members m JOIN prepared p ON p.source_id=m.member_source_id''').fetchall():
            observations[r[0]].append(r)
    conflicts=0;license_counts=Counter(report['license_counts'])
    for pid,values in observations.items():
        place=dict(db.execute('SELECT * FROM places WHERE id=?',(pid,)).fetchone())
        licenses=set(json.loads(place['license']) or []);aliases=set(json.loads(place['alt_names']))
        categories=set(json.loads(place['source_category_ids']));different=False
        for _,canonical,sid,distance,category,name,alt_json,license_json in values:
            licenses.update(json.loads(license_json) or [])
            aliases.add(name)
            alt=json.loads(alt_json or '{}') or {}
            if isinstance(alt,dict):aliases.update(v for v in alt.values() if isinstance(v,str))
            if category not in categories:
                different=True;conflicts+=1
                db.execute('INSERT INTO dedup_category_disagreements VALUES (?,?,?,?,?)',
                  (pid,sid,canonical,category,distance))
            categories.add(category)
        aliases.discard(place['name'])
        alias_keys=sorted({norm_key(a) for a in aliases if len(a)<=8192})
        combined_license=json.dumps(sorted(licenses),ensure_ascii=False)
        license_counts[place['license']]-=1;license_counts[combined_license]+=1
        db.execute('''UPDATE places SET license=?,alt_names=?,alt_norm_keys=?,source_category_ids=?,
          category_disagreement=max(category_disagreement,?) WHERE id=?''',
          (combined_license,json.dumps(sorted(aliases),ensure_ascii=False),
           json.dumps(alias_keys,ensure_ascii=False),json.dumps(sorted(categories,key=lambda x:x or '')),int(different),pid))
    con.close()
    # Contentless FTS cannot safely update aliases without the original indexed
    # text. Rebuild it from the definitive canonical rows once, before evaluation.
    db.executescript('''DROP TABLE place_fts;
      CREATE VIRTUAL TABLE place_fts USING fts5(norm_key,city_key,region_key,content='',
        prefix='3 4 5',tokenize='unicode61 remove_diacritics 2');
      INSERT INTO place_fts(rowid,norm_key,city_key,region_key)
        SELECT id,norm_key || ' ' || alt_norm_keys,city_key,region_key FROM places;''')
    report['license_counts']={k:v for k,v in license_counts.items() if v}
    report['dedup_primary_category_disagreements']=conflicts
    report['dedup_member_metadata_merged']=len(members)
    report['category_disagreement_places']=db.execute('''SELECT count(*) FROM (
      SELECT place_id FROM category_disagreements UNION SELECT other_place_id FROM category_disagreements
      UNION SELECT place_id FROM dedup_category_disagreements)''').fetchone()[0]
    report['finalizer_sha256']=sha(HERE/'places_finalize.py')
    for k in ('dedup_primary_category_disagreements','dedup_member_metadata_merged','category_disagreement_places','finalizer_sha256'):
        db.execute('INSERT INTO finalization VALUES (?,?)',(k,json.dumps(report[k])))
        db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(report[k])))
    db.execute('UPDATE metadata SET value=? WHERE key=?',(json.dumps(report['license_counts']),'license_counts'))
    db.commit();db.execute('VACUUM');db.close()
    if canada:
        write(reportpath,report)
        print('Canada metadata finalized',len(members),conflicts,flush=True)
        return
    old_sha=report['sqlite_sha256'];new_sha=sha(native)
    part=ROOT/'places_v1.sqlite.part'
    windows_source=r'\\wsl.localhost\Ubuntu\home\humza\tickmark-train\places-build\places_v1.sqlite'
    windows_dest='F:/projects/finance-models-data/reference/places/places_v1.sqlite.part'
    command=f"Copy-Item -LiteralPath '{windows_source}' -Destination '{windows_dest}'; (Get-FileHash -LiteralPath '{windows_dest}' -Algorithm SHA256).Hash.ToLowerInvariant()"
    result=subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',
      '-NoProfile','-NonInteractive','-WindowStyle','Hidden','-Command',command],capture_output=True,text=True,check=True)
    if result.stdout.strip().splitlines()[-1].strip()!=new_sha:raise ValueError('finalized Windows publication hash mismatch')
    part.replace(ROOT/'places_v1.sqlite')
    report.update({'sqlite_sha256':new_sha,'sqlite_bytes':(ROOT/'places_v1.sqlite').stat().st_size,
      'pre_finalization_sqlite_sha256':old_sha,'publication_copy_hash_verified':True,
      'publication_method':'Windows-native Copy-Item from WSL UNC; Windows Get-FileHash equals native source SHA-256'})
    write(ROOT/'reports/build.json',report)
    print('dedup metadata finalized',len(members),'primary category disagreements',conflicts,'bytes',report['sqlite_bytes'],flush=True)

if __name__=='__main__':main()
