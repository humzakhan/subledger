"""Stage/province accounting and unchanged taxonomy structural audit."""
import json
import sqlite3
from collections import Counter,defaultdict
from contextlib import closing
import duckdb
import yaml
import pyarrow as pa
from places_sources import ROOT,write,sha
from places_ca_eval import province,NATIVE

def main() -> None:
    out=ROOT/'reports/canada_fix';counts=defaultdict(Counter)
    for region,status,n in json.loads((out/'remote_country_first.json').read_text())['rows']:
        counts[province(region)]['remote_country']+=n
    for region,status,n in json.loads((out/'remote_country_ca_bbox.json').read_text())['rows']:
        counts[province(region)]['remote_country_ca_bbox']+=n
    for region,status,n in json.loads((out/'raw_ca.json').read_text())['rows']:
        p=province(region);counts[p]['fetch_filter']+=n
        counts[p]['known_closed']+=n if status in ('permanently_closed','temporarily_closed') else 0
        counts[p]['after_closed_removal']+=n if status is None or status=='open' else 0
        counts[p]['old_status_filter']+=n if status=='open' else 0
    for region,n,mapped in json.loads((out/'before_prepared.json').read_text()):
        counts[province(region)]['old_normalized']+=n
    for region,n,mapped in json.loads((out/'before_db.json').read_text()):
        counts[province(region)]['old_dedup']+=n
    with duckdb.connect(str(ROOT/'canada_build.duckdb'),read_only=True) as con:
        for region,n,mapped in con.execute("SELECT region,count(*),count(*) FILTER(WHERE l3<>'unmapped') FROM prepared GROUP BY 1").fetchall():
            counts[province(region)]['normalized']+=n
    with closing(sqlite3.connect(NATIVE)) as db:
        for region,n,mapped in db.execute("SELECT region,count(*),sum(l3<>'unmapped') FROM places WHERE country='CA' GROUP BY 1"):
            counts[province(region)]['dedup']+=n;counts[province(region)]['mapped']+=mapped
        country_stats=db.execute("SELECT country,count(*),sum(l3<>'unmapped'),sum(operating_status IS NULL) FROM places GROUP BY 1").fetchall()
        # Every CA source member must be eligible in the immutable raw slice.
        members=db.execute("SELECT count(*) FROM provenance pr JOIN places p ON p.id=pr.place_id WHERE p.country='CA'").fetchone()[0]
        if members>2_000_000:raise ValueError('Canada member audit resource bound')
        source_ids=[r[0] for r in db.execute("SELECT pr.source_id FROM provenance pr JOIN places p ON p.id=pr.place_id WHERE p.country='CA'")]
        invalid=db.execute("SELECT count(*) FROM places WHERE country NOT IN ('CA','US') OR closed<>0 OR operating_status NOT IN ('open')").fetchone()[0]
    with duckdb.connect() as con:
        con.execute("SET threads=2; SET memory_limit='3GB'")
        con.register('members',pa.table({'source_id':source_ids}))
        con.read_parquet(str(ROOT/'raw/overture/2026-10-21.0/ca_us.parquet')).create_view('raw')
        invalid_members=con.execute("""SELECT count(*) FROM members m LEFT JOIN raw r ON r.id=m.source_id
          WHERE r.id IS NULL OR r.addresses[1].country<>'CA' OR r.operating_status IN ('permanently_closed','temporarily_closed')""").fetchone()[0]
    tax=yaml.safe_load((ROOT/'taxonomy_v2.yaml').read_text())
    errors=[]
    for key,node in tax['l3'].items():
        if node['l1'] not in tax['l1'] or node['l2'] not in tax['l2'] or tax['l2'][node['l2']]['l1']!=node['l1']:errors.append(key+':parents')
        if node.get('budget') not in tax['budget_categories'] or not node.get('bookkeeping'):errors.append(key+':views')
    write(out/'stages.json',{'province_aliases':'exact normalized known province names/codes only; malformed labels unresolved, missing kept separate',
      'provinces':dict(counts),'totals':dict(sum(counts.values(),Counter())),
      'ca_provenance_members':members,'ca_missing_or_closed_source_members':invalid_members,
      'invalid_country_or_known_closed':invalid,'country_stats':country_stats,
      'taxonomy':{'counts':{k:len(tax[k]) for k in ('l1','l2','l3')},'errors':errors,'sha256':sha(ROOT/'taxonomy_v2.yaml')}})
    print(json.dumps({'totals':dict(sum(counts.values(),Counter())),'countries':country_stats,'taxonomy_errors':errors}),flush=True)

if __name__=='__main__':main()
