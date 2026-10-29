import sqlite3,json
from pathlib import Path
p=Path('/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite')
with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
 db.row_factory=sqlite3.Row
 for lo,hi in [('funeral','funeram'),('wedding','weddinh'),('event','evenu')]:
  rows=[dict(r) for r in db.execute('SELECT * FROM places WHERE norm_key>=? AND norm_key<? LIMIT 100',(lo,hi))]
  print(lo,[(r['id'],r['name'],r['l3'],r['city'],r['region']) for r in rows if r['l3'] in ('family_service','event_venue')][:20])
  Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6/'+lo+'_support_candidates.json').write_text(json.dumps(rows))
