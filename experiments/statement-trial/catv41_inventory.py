"""Bounded metadata inventory, never discovers private paths."""
import json
import sqlite3
from pathlib import Path
import catv4_common as c

def main():
    tax=json.loads((c.OUT/'contracts/taxonomy_v2.json').read_text())
    groups={}
    for k,v in tax['l3'].items():groups.setdefault(v['l2'],[]).append(k)
    print(json.dumps(groups,indent=2))
    with sqlite3.connect('file:/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite?mode=ro',uri=True) as db:
        print('SCHEMA',db.execute('pragma table_info(places)').fetchall())
        print('SAMPLE',db.execute('select id,name,l3,confidence from places limit 3').fetchall())
    for name in ('merchant_parents','nonmerchant_parents'):
        with (c.OUT/(name+'.jsonl')).open() as f:print(name,f.readline()[:2200])

if __name__=='__main__':main()
