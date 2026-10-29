"""Single-writer public SQLite builder with retained dedup/source evidence."""
from __future__ import annotations
import hashlib
import json
import math
import shutil
import sqlite3
import time
import sys
from collections import Counter, deque
from pathlib import Path
import duckdb
from places_sources import ROOT, WORK, HERE, sha, write, source_version
from places_lookup import norm_key

def group_hash(s: str) -> int:
    return int.from_bytes(hashlib.sha256(('places-split-20261027|'+s).encode()).digest()[:6],'big')

def distance(a: float,b: float,c: float,d: float) -> float:
    x=math.radians(d-b)*math.cos(math.radians((a+c)/2));y=math.radians(c-a)
    return 6371000*math.hypot(x,y)

def main() -> None:
    started=time.monotonic()
    canada='--canada-shard' in sys.argv
    version=source_version()
    raw=ROOT/'raw/overture'/version/'ca_us.parquet'
    finalpath=ROOT/('canada_shard.sqlite' if canada else 'places_v1.sqlite')
    dbpath=Path('/home/humza/tickmark-train/places-build')/('canada_shard.sqlite' if canada else 'places_v1.sqlite')
    dbpath.parent.mkdir(parents=True,exist_ok=True)
    if dbpath.exists() or finalpath.exists(): raise FileExistsError('immutable output exists')
    mapping=json.loads((ROOT/'taxonomy_mapping.json').read_text())['overture']
    con=duckdb.connect(str(ROOT/('canada_build.duckdb' if canada else 'build.duckdb')))
    con.execute("SET threads=4; SET memory_limit='6GB'; SET max_temp_directory_size='40GB'")
    con.create_function('norm_key',norm_key,['VARCHAR'],'VARCHAR')
    relation=con.read_parquet(str(raw))
    if canada: relation=relation.filter("addresses[1].country='CA'")
    relation.create_view('raw_places')
    con.execute('CREATE TABLE IF NOT EXISTS mapped_categories(category VARCHAR PRIMARY KEY,l3 VARCHAR)')
    con.execute('DELETE FROM mapped_categories')
    con.executemany('INSERT INTO mapped_categories VALUES (?,?)',list(mapping.items()))
    counts=dict((str(r[0]),r[1]) for r in con.execute('SELECT operating_status,count(*) FROM raw_places GROUP BY 1').fetchall())
    print('statuses',counts,flush=True)
    con.execute('''CREATE OR REPLACE TABLE prepared AS SELECT r.id source_id,names.primary name,
      to_json(names.common)::VARCHAR alt_names, norm_key(names.primary) norm_key,
      coalesce(addresses[1].locality,'') city,coalesce(addresses[1].region,'') region,
      addresses[1].country country,addresses[1].postcode postcode,
      bbox.ymin lat,bbox.xmin lon, taxonomy.primary category,
      to_json(taxonomy)::VARCHAR source_category_labels,coalesce(m.l3,b.l3,'unmapped') l3,
      r.confidence confidence,to_json(sources)::VARCHAR provenance,r.operating_status,
      to_json(list_distinct(list_transform(sources,lambda s: s.license)))::VARCHAR license,
      coalesce(brand.wikidata, norm_key(coalesce(brand.names.primary,names.primary))) business_group
      FROM raw_places r LEFT JOIN mapped_categories m ON r.taxonomy.primary=m.category
      LEFT JOIN mapped_categories b ON r.basic_category=b.category
      WHERE (operating_status='open' OR operating_status IS NULL) AND addresses[1].country IN ('CA','US')
      AND names.primary IS NOT NULL AND length(names.primary)<=8192
      AND bbox.ymin BETWEEN -90 AND 90 AND bbox.xmin BETWEEN -180 AND 180''')
    con.execute("DELETE FROM prepared WHERE norm_key='' ")
    n=con.execute('SELECT count(*) FROM prepared').fetchone()[0]
    print('prepared',n,'seconds',time.monotonic()-started,flush=True)
    db=sqlite3.connect(dbpath)
    db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
      PRAGMA cache_size=-131072; PRAGMA temp_store=FILE;
      CREATE TABLE places(id INTEGER PRIMARY KEY,source TEXT NOT NULL,source_id TEXT NOT NULL,
      name TEXT NOT NULL,alt_names TEXT NOT NULL,norm_key TEXT NOT NULL,alt_norm_keys TEXT NOT NULL,
      city TEXT,region TEXT,country TEXT NOT NULL CHECK(country IN ('CA','US')),postcode TEXT,
      lat REAL,lon REAL,source_category_ids TEXT,source_category_labels TEXT,l3 TEXT NOT NULL,
      confidence REAL,closed INTEGER NOT NULL CHECK(closed=0),license TEXT NOT NULL,source_version TEXT NOT NULL,
      city_key TEXT,region_key TEXT,city_group TEXT,business_group TEXT,city_fold INTEGER,business_fold INTEGER,
      control_holdout INTEGER NOT NULL DEFAULT 0,category_disagreement INTEGER NOT NULL DEFAULT 0,
      operating_status TEXT CHECK(operating_status IS NULL OR operating_status='open'));
      CREATE TABLE provenance(place_id INTEGER,source TEXT,source_id TEXT PRIMARY KEY,
        source_version TEXT,license TEXT,source_records TEXT,dedup_distance_m REAL);
      CREATE TABLE category_disagreements(place_id INTEGER,other_place_id INTEGER,distance_m REAL,l3 TEXT,other_l3 TEXT);
      CREATE TABLE chains(norm_key TEXT,name TEXT,legacy_category TEXT,license TEXT,source_sha256 TEXT);
      CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
      CREATE VIRTUAL TABLE place_fts USING fts5(norm_key,city_key,region_key,content='',prefix='3 4 5',tokenize='unicode61 remove_diacritics 2');
    ''')
    cursor=con.execute('SELECT * FROM prepared ORDER BY norm_key,lat,lon,source_id')
    names=[v[0] for v in cursor.description]
    previous=''; active=deque(maxlen=4096); next_id=0; merged=0; disagreements=0; candidate_overflows=0
    countries=Counter(); unmapped=Counter(); license_counts=Counter(); rows_seen=0
    while batch:=cursor.fetchmany(20000):
        for values in batch:
            r=dict(zip(names,values));rows_seen+=1
            if r['norm_key']!=previous: active.clear();previous=r['norm_key']
            while active and r['lat']-active[0]['lat']>.00091: active.popleft()
            matches=[]; conflicts=[]
            # Bound adversarial duplicate-name groups. Retain uncertain rows.
            if len(active)>=4096: candidate_overflows+=1
            else:
                for other in active:
                    if other['country']!=r['country']:continue
                    d=distance(r['lat'],r['lon'],other['lat'],other['lon'])
                    if d<=100:
                        if r['l3']==other['l3'] and r['l3']!='unmapped': matches.append((other['id'],d))
                        elif r['l3']!=other['l3']: conflicts.append((other['id'],d,other['l3']))
            if matches:
                pid,d=min(matches)
                merged+=1
                # Retain the original member's complete fields in raw immutable
                # parquet; provenance holds licenses/source links for every member.
            else:
                next_id+=1;pid=next_id;d=0.
                alt=json.loads(r['alt_names'] or '{}') or {}
                if not isinstance(alt,dict): alt={}
                alt_values=list(alt.values())
                altkeys=sorted({norm_key(v) for v in alt_values if isinstance(v,str) and len(v)<=8192})
                city=norm_key(r['city']);region=norm_key(r['region'])
                city_group=r['country']+'|'+region+'|'+city
                business=r['business_group'] or r['norm_key']
                item=(pid,'overture',r['source_id'],r['name'],json.dumps(alt_values,ensure_ascii=False),r['norm_key'],json.dumps(altkeys,ensure_ascii=False),
                  r['city'],r['region'],r['country'],r['postcode'],r['lat'],r['lon'],json.dumps([r['category']]),r['source_category_labels'],
                  r['l3'],r['confidence'],0,r['license'],version,city,region,city_group,business,
                  group_hash(city_group)%10,group_hash(business)%10,0,int(bool(conflicts)),r['operating_status'])
                db.execute('INSERT INTO places VALUES ('+','.join('?' for _ in item)+')',item)
                r['id']=pid;active.append(r)
                countries[r['country']]+=1;unmapped[r['l3']]+=1;license_counts[r['license']]+=1
            db.execute('INSERT INTO provenance VALUES (?,?,?,?,?,?,?)',(pid,'overture',r['source_id'],version,r['license'],r['provenance'],d))
            for other_id,dist,other_l3 in conflicts:
                db.execute('INSERT INTO category_disagreements VALUES (?,?,?,?,?)',(pid,other_id,dist,r['l3'],other_l3))
                db.execute('UPDATE places SET category_disagreement=1 WHERE id IN (?,?)',(pid,other_id))
                disagreements+=1
        db.commit()
        if rows_seen%200000<20000: print('sqlite',rows_seen,'retained',next_id,'merged',merged,flush=True)
    print('building indexes',flush=True)
    db.execute('INSERT INTO place_fts(rowid,norm_key,city_key,region_key) SELECT id,norm_key,city_key,region_key FROM places')
    db.commit()
    db.executescript('''CREATE INDEX place_exact ON places(norm_key,city_key,region_key);
      CREATE INDEX place_city_group ON places(city_group);
      CREATE INDEX place_business_group ON places(business_group);
      CREATE INDEX provenance_place ON provenance(place_id);
      CREATE INDEX chain_key ON chains(norm_key);
      CREATE TABLE localities AS SELECT DISTINCT city_key,region_key FROM places WHERE city_key<>'';
      CREATE INDEX locality_key ON localities(region_key,city_key);
      CREATE TABLE control_cities(city_group TEXT PRIMARY KEY);
      CREATE TABLE control_businesses(business_group TEXT PRIMARY KEY);
    ''')
    # Remove approximately 5% by whole cities, then whole businesses until >=10%.
    # The last group's indivisibility determines the reported overshoot.
    citycounts=sorted(db.execute('SELECT city_group,count(*) FROM places GROUP BY 1').fetchall(),key=lambda r:group_hash(r[0]))
    held=0
    for city,count in citycounts:
        if held>=math.ceil(next_id*.05):break
        # Missing city is not a valid held-out city group; leave it for businesses.
        if city.endswith('|'):continue
        db.execute('INSERT INTO control_cities VALUES (?)',(city,));held+=count
    db.execute('UPDATE places SET control_holdout=1 WHERE city_group IN (SELECT city_group FROM control_cities)')
    businesscounts=sorted(db.execute('SELECT business_group,count(*) FROM places WHERE control_holdout=0 GROUP BY 1').fetchall(),key=lambda r:group_hash(r[0]))
    for business,count in businesscounts:
        if held>=math.ceil(next_id*.10):break
        db.execute('INSERT INTO control_businesses VALUES (?)',(business,));held+=count
    db.execute('UPDATE places SET control_holdout=1 WHERE business_group IN (SELECT business_group FROM control_businesses)')
    db.execute('CREATE INDEX place_eval_split ON places(city_fold,business_fold,control_holdout)')
    # Import the existing public chain layer with its own coarser v3.1 labels.
    chains=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch3/lookup_brands.json')
    chain_sha=sha(chains);chainrows=0
    for brand in json.loads(chains.read_text()):
        for alias in sorted(set(brand['aliases'])):
            k=norm_key(alias)
            if k:
                db.execute('INSERT INTO chains VALUES (?,?,?,?,?)',(k,brand['name'],brand['category'],'BSD-3-Clause AND CC0-1.0',chain_sha));chainrows+=1
    report={'version':version,'status_counts_before_filtering':counts,'open_input':counts.get('open',0),
      'status_policy':'open or unknown; known temporary/permanent closures excluded; unknown is not open',
      'prepared_valid_rows':n,'invalid_or_empty_name_or_geometry':counts.get('open',0)+counts.get('None',0)-n,
      'retained_places':next_id,'dedup_removed':merged,'countries':dict(countries),
      'category_disagreement_pairs':disagreements,'dedup_candidate_overflows':candidate_overflows,
      'unmapped_places':unmapped.get('unmapped',0),'l3_coverage':1-unmapped.get('unmapped',0)/max(1,next_id),
      'l3_counts':dict(unmapped),'license_counts':dict(license_counts),'control_removed':held,
      'control_fraction':held/max(1,next_id),'chain_alias_rows':chainrows,'chain_sha256':chain_sha,
      'taxonomy_sha256':sha(WORK/'docs/taxonomy/taxonomy_v2.yaml'),
      'raw_sha256':sha(raw),'elapsed_seconds':time.monotonic()-started}
    for k,v in report.items(): db.execute('INSERT INTO metadata VALUES (?,?)',(k,json.dumps(v)))
    db.commit();db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.execute('PRAGMA journal_mode=DELETE');db.close();con.close()
    if canada:
        write(ROOT/'reports/canada_fix/shard_build.json',report)
        print('Canada shard complete',n,next_id,flush=True)
        return
    staged_sha=sha(dbpath)
    target_part=finalpath.with_suffix('.sqlite.part')
    shutil.copyfile(dbpath,target_part)
    if sha(target_part)!=staged_sha: raise ValueError('SQLite publication copy hash mismatch')
    target_part.replace(finalpath)
    report.update({'sqlite_bytes':finalpath.stat().st_size,'sqlite_sha256':staged_sha,
      'staging_path':str(dbpath),'publication_copy_hash_verified':True,
      'builder_sha256':sha(HERE/'places_build.py')})
    write(ROOT/'reports/build.json',report)
    print({k:v for k,v in report.items() if k not in {'l3_counts','license_counts'}},flush=True)

if __name__=='__main__':main()
