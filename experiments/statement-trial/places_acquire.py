"""Remote predicate-filtered Overture extraction, bounded DuckDB resources."""
from __future__ import annotations
import json
import sys
import time
import xml.etree.ElementTree as ET
import duckdb
from places_sources import ROOT, fetch, sha, write, source_version

DOC = ROOT / 'raw/documentation/2026-10-27'

def main() -> None:
    version = source_version()
    raw = ROOT / 'raw/overture' / version
    raw.mkdir(parents=True, exist_ok=True)
    prefix = f'release/{version}/theme=places/type=place/'
    url = 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=' + prefix
    listing = fetch(url, raw / 'objects.xml')
    tree = ET.fromstring(listing)
    ns = {'s': 'http://s3.amazonaws.com/doc/2006-03-01/'}
    if tree.findtext('s:IsTruncated', namespaces=ns) != 'false':
        raise ValueError('unexpected paginated place listing')
    objects = [{'key': c.findtext('s:Key', namespaces=ns), 'size': int(c.findtext('s:Size', namespaces=ns)),
                'etag': c.findtext('s:ETag', namespaces=ns)} for c in tree.findall('s:Contents', ns)]
    urls = ['https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/' + o['key'] for o in objects if o['key'].endswith('.parquet')]
    write(raw / 'remote_objects.json', {'listing_url': url, 'objects': objects})
    con = duckdb.connect(str(ROOT / 'staging.duckdb'))
    con.execute("SET threads=4; SET memory_limit='6GB'; SET max_temp_directory_size='40GB'")
    con.execute('INSTALL httpfs; LOAD httpfs; SET http_timeout=120; SET http_retries=2')
    con.read_parquet(urls, hive_partitioning=False).create_view('remote_places', replace=True)
    schema = con.execute('DESCRIBE remote_places').fetchall()
    write(raw / 'schema.json', schema)
    print('version', version, 'objects', len(urls), 'schema', schema, flush=True)
    if '--schema' in sys.argv:
        return
    # bbox covers continental CA/US + Alaska and Hawaii. Country is mandatory;
    # dateline-positive Alaska islands covered by second box. Remote row-group pruning.
    predicate = """((bbox.xmin BETWEEN -180 AND -50 AND bbox.ymin BETWEEN 18 AND 84)
       OR (bbox.xmin BETWEEN 170 AND 180 AND bbox.ymin BETWEEN 50 AND 72))
       AND list_contains(['CA','US'], addresses[1].country)"""
    target = raw / 'ca_us.parquet'
    started = time.monotonic()
    if not target.exists():
        con.execute(f"COPY (SELECT * FROM remote_places WHERE {predicate}) TO '{target}.part' (FORMAT PARQUET, COMPRESSION ZSTD)")
        (raw / 'ca_us.parquet.part').replace(target)
    counts = con.execute('SELECT addresses[1].country, operating_status, count(*) FROM read_parquet(?) GROUP BY ALL', [str(target)]).fetchall()
    # Counts before country filtering from parquet metadata do not require world rows.
    global_count = con.execute('SELECT sum(num_rows) FROM parquet_file_metadata(?)', [urls]).fetchone()[0]
    write(raw / 'acquisition.json', {'source': 'Overture Maps places', 'version': version,
        'urls': urls, 'predicate': predicate, 'global_rows_metadata': global_count,
        'filtered_counts': counts, 'sha256': sha(target), 'bytes': target.stat().st_size,
        'elapsed_seconds': time.monotonic() - started, 'duckdb': duckdb.__version__})
    cats = con.execute('SELECT taxonomy.primary, count(*) n FROM read_parquet(?) GROUP BY ALL ORDER BY n DESC', [str(target)]).fetchall()
    write(ROOT / 'reports/source_categories.json', cats)
    print('done', counts, 'bytes', target.stat().st_size, flush=True)
    con.close()

if __name__ == '__main__':
    main()
