"""Bounded direct remote Canada audit; public places only."""
import json
import sqlite3
from pathlib import Path
import duckdb
from places_sources import ROOT, write

def main() -> None:
    out = ROOT/'reports/canada_fix'
    out.mkdir(exist_ok=True)
    if not (out/'before_db.json').exists():
        with duckdb.connect(str(ROOT/'build.duckdb'),read_only=True) as prep:
            write(out/'before_prepared.json',prep.execute("SELECT region,count(*),count(*) FILTER(WHERE l3<>'unmapped') FROM prepared WHERE country='CA' GROUP BY 1").fetchall())
        with sqlite3.connect('/home/humza/tickmark-train/places-build/places_v1.sqlite') as db:
            write(out/'before_db.json',db.execute("SELECT region,count(*),sum(l3<>'unmapped') FROM places WHERE country='CA' GROUP BY 1 ORDER BY count(*) DESC").fetchall())
            write(out/'before_metadata.json',dict(db.execute('SELECT key,value FROM metadata')))
    con = duckdb.connect()
    con.execute("SET threads=4; SET memory_limit='6GB'; LOAD httpfs; SET http_timeout=120; SET http_retries=2")
    info = json.loads((ROOT/'raw/overture/2026-10-21.0/acquisition.json').read_text())
    con.read_parquet(info['urls'], hive_partitioning=False).create_view('remote')
    # Country-only scans address columns globally, independently of geographic pruning.
    queries = {
      'remote_country_first': "SELECT addresses[1].region,operating_status,count(*) FROM remote WHERE addresses[1].country='CA' GROUP BY ALL",
      'remote_ca_bbox': "SELECT addresses[1].country,addresses[1].region,operating_status,count(*) FROM remote WHERE bbox.xmin BETWEEN -141.1 AND -52.5 AND bbox.ymin BETWEEN 41.6 AND 83.2 GROUP BY ALL",
      'remote_country_ca_bbox': "SELECT addresses[1].region,operating_status,count(*) FROM remote WHERE addresses[1].country='CA' AND bbox.xmin BETWEEN -141.1 AND -52.5 AND bbox.ymin BETWEEN 41.6 AND 83.2 GROUP BY ALL",
    }
    for key,sql in queries.items():
        p=out/(key+'.json')
        if not p.exists():
            rows=con.execute(sql).fetchall();write(p,{'sql':sql,'rows':rows})
        print(key,json.loads(p.read_text())['rows'],flush=True)
    con.read_parquet(str(ROOT/'raw/overture/2026-10-21.0/ca_us.parquet')).create_view('raw')
    sql="SELECT addresses[1].region,operating_status,count(*) FROM raw WHERE addresses[1].country='CA' GROUP BY ALL"
    write(out/'raw_ca.json',{'sql':sql,'rows':con.execute(sql).fetchall()})
    con.close()

if __name__=='__main__':main()
