"""Replace only the Canadian partition, preserving the existing US identities."""
import json
import math
import sqlite3
import subprocess
from pathlib import Path
from places_sources import ROOT, HERE, sha, write
from places_build import group_hash
from places_val_storage_fix import identity

NATIVE=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')

def main() -> None:
    out=ROOT/'reports/canada_fix'
    if not (out/'before_db.json').exists():raise ValueError('diagnostic must finish before replacement')
    marker=out/'merge_started.json'
    if marker.exists():raise FileExistsError('merge already started; inspect recovery state')
    write(marker,{'native':str(NATIVE),'code_sha256':sha(HERE/'places_ca_merge.py')})
    db=sqlite3.connect(NATIVE)
    db.executescript('PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA cache_size=-262144; PRAGMA temp_store=FILE;')
    db.execute("ATTACH DATABASE ? AS ca",(str(NATIVE.parent/'canada_shard.sqlite'),))
    offset=db.execute('SELECT max(id) FROM places').fetchone()[0]
    db.executescript('''CREATE TEMP TABLE old_ca AS SELECT id FROM places WHERE country='CA';
      DELETE FROM provenance WHERE place_id IN (SELECT id FROM old_ca);
      DELETE FROM category_disagreements WHERE place_id IN (SELECT id FROM old_ca) OR other_place_id IN (SELECT id FROM old_ca);
      DELETE FROM dedup_category_disagreements WHERE place_id IN (SELECT id FROM old_ca);
      DELETE FROM places WHERE id IN (SELECT id FROM old_ca);
      ALTER TABLE places ADD COLUMN operating_status TEXT CHECK(operating_status IS NULL OR operating_status='open');
      UPDATE places SET operating_status='open';''')
    columns=[r[1] for r in db.execute('PRAGMA table_info(places)')]
    select=','.join('id+?' if c=='id' else c for c in columns)
    db.execute('INSERT INTO places SELECT '+select+' FROM ca.places',(offset,))
    db.execute('INSERT INTO provenance SELECT place_id+?,source,source_id,source_version,license,source_records,dedup_distance_m FROM ca.provenance',(offset,))
    db.execute('INSERT INTO category_disagreements SELECT place_id+?,other_place_id+?,distance_m,l3,other_l3 FROM ca.category_disagreements',(offset,offset))
    db.execute('INSERT INTO dedup_category_disagreements SELECT place_id+?,source_id,canonical_category,member_category,distance_m FROM ca.dedup_category_disagreements',(offset,))
    db.commit()
    print('Canada partition replaced; rebuilding FTS',flush=True)
    db.executescript('''DROP TABLE place_fts;
      CREATE VIRTUAL TABLE place_fts USING fts5(norm_key,city_key,region_key,content='',prefix='3 4 5',tokenize='unicode61 remove_diacritics 2');
      INSERT INTO place_fts(rowid,norm_key,city_key,region_key) SELECT id,norm_key || ' ' || alt_norm_keys,city_key,region_key FROM places;
      DELETE FROM localities; INSERT INTO localities SELECT DISTINCT city_key,region_key FROM places WHERE city_key<>'';
      DELETE FROM control_cities; DELETE FROM control_businesses; UPDATE places SET control_holdout=0;''')
    n=db.execute('SELECT count(*) FROM places').fetchone()[0];held=0
    for city,count in sorted(db.execute('SELECT city_group,count(*) FROM places GROUP BY 1').fetchall(),key=lambda r:group_hash(r[0])):
        if held>=math.ceil(n*.05):break
        if city.endswith('|'):continue
        db.execute('INSERT INTO control_cities VALUES (?)',(city,));held+=count
    db.execute('UPDATE places SET control_holdout=1 WHERE city_group IN (SELECT city_group FROM control_cities)')
    for business,count in sorted(db.execute('SELECT business_group,count(*) FROM places WHERE control_holdout=0 GROUP BY 1').fetchall(),key=lambda r:group_hash(r[0])):
        if held>=math.ceil(n*.10):break
        db.execute('INSERT INTO control_businesses VALUES (?)',(business,));held+=count
    db.execute('UPDATE places SET control_holdout=1 WHERE business_group IN (SELECT business_group FROM control_businesses)')
    oldreport=json.loads((ROOT/'reports/build.json').read_text())
    write(out/'before_build.json',oldreport)
    shard=json.loads((out/'shard_build.json').read_text())
    oldca=sum(r[1] for r in json.loads((out/'before_prepared.json').read_text()))
    oldca_retained=sum(r[1] for r in json.loads((out/'before_db.json').read_text()))
    report={'retained_places':n,'countries':dict(db.execute('SELECT country,count(*) FROM places GROUP BY 1')),
      'status_counts':db.execute('SELECT country,operating_status,count(*) FROM places GROUP BY 1,2').fetchall(),
      'control_removed':held,'control_fraction':held/n,
      'unmapped_places':db.execute("SELECT count(*) FROM places WHERE l3='unmapped'").fetchone()[0],
      'ca_provinces':db.execute("SELECT region,count(*),sum(l3<>'unmapped') FROM places WHERE country='CA' GROUP BY 1 ORDER BY count(*) DESC").fetchall(),
      'prepared_valid_rows':oldreport['prepared_valid_rows']-oldca+shard['prepared_valid_rows'],
      'dedup_removed':oldreport['dedup_removed']-(oldca-oldca_retained)+shard['dedup_removed'],
      'l3_counts':dict(db.execute('SELECT l3,count(*) FROM places GROUP BY 1')),
      'license_counts':dict(db.execute('SELECT license,count(*) FROM places GROUP BY 1')),
      'category_disagreement_pairs':db.execute('SELECT count(*) FROM category_disagreements').fetchone()[0],
      'dedup_primary_category_disagreements':db.execute('SELECT count(*) FROM dedup_category_disagreements').fetchone()[0],
      'population_policy':'CA open or unknown (unknown retained as NULL); US existing open partition unchanged; closed=0 means no known closure, not proven open',
      'builder_sha256':sha(HERE/'places_build.py'),'merge_sha256':sha(HERE/'places_ca_merge.py')}
    report['l3_coverage']=1-report['unmapped_places']/n
    report['invalid_or_empty_name_or_geometry']=oldreport['invalid_or_empty_name_or_geometry']+shard['invalid_or_empty_name_or_geometry']
    db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',('pre_canada_build_report',json.dumps(oldreport)))
    for k,v in report.items():db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(v)))
    db.commit();db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.execute('PRAGMA journal_mode=DELETE');db.close()
    write(out/'merged.json',report)
    print('Publishing canonical DB',flush=True)
    digest=sha(NATIVE)
    part=ROOT/'places_v1.sqlite.part'
    command="$ErrorActionPreference='Stop'; Copy-Item -LiteralPath '\\\\wsl.localhost\\Ubuntu\\home\\humza\\tickmark-train\\places-build\\places_v1.sqlite' -Destination 'F:/projects/finance-models-data/reference/places/places_v1.sqlite.part'; (Get-FileHash -LiteralPath 'F:/projects/finance-models-data/reference/places/places_v1.sqlite.part' -Algorithm SHA256).Hash.ToLowerInvariant()"
    result=subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-WindowStyle','Hidden','-Command',command],capture_output=True,text=True,check=True)
    if result.stdout.strip().splitlines()[-1].strip()!=digest:raise ValueError('publication hash mismatch')
    part.replace(ROOT/'places_v1.sqlite')
    canonical=ROOT/'places_v1.sqlite'
    write(ROOT/'places_v1.cache.json',{'canonical_path':str(canonical.resolve()),'native_path':str(NATIVE),
      'canonical_identity':identity(canonical),'native_identity':identity(NATIVE),'canonical_sha256':digest,'native_sha256':digest,
      'purpose':'verified identical native WSL cache; one cache copy','extra_disk_bytes':NATIVE.stat().st_size})
    report.update(sqlite_sha256=digest,sqlite_bytes=NATIVE.stat().st_size,publication_copy_hash_verified=True)
    write(out/'merged.json',report)
    write(ROOT/'reports/build.json',{'version':'2026-10-21.0','taxonomy_sha256':sha(ROOT/'taxonomy_v2.yaml'),
      'raw_sha256':oldreport['raw_sha256'],'prior_build_report':'reports/canada_fix/before_build.json',**report})
    print({k:v for k,v in report.items() if k not in ('l3_counts','license_counts','ca_provinces')},flush=True)

if __name__=='__main__':main()
