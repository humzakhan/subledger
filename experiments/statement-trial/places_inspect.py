from __future__ import annotations
import csv, gzip, io, json
from collections import Counter
from places_sources import ROOT
doc=ROOT/'raw/documentation/2026-10-27'
data=(doc/'fsq-places-os-categories.csv').read_bytes()
text=gzip.decompress(data).decode() if data.startswith(b'\x1f\x8b') else data.decode()
(doc/'fsq-categories-decoded.csv').write_text(text,encoding='utf-8')
rows=list(csv.DictReader(io.StringIO(text)))
print('FSQ',len(rows),'sample',rows[:3],flush=True)
print('FSQ roots',Counter(r['category_label'].split('>')[0].strip() for r in rows),flush=True)
print('FSQ fields',rows[0].keys(),flush=True)
print('OV first children',Counter(r['taxonomy'].split(' > ')[0]+' / '+(r['taxonomy'].split(' > ')+['general'])[1] for r in csv.DictReader((doc/'basic_categories.csv').open())),flush=True)
if (ROOT/'reports/source_categories.json').exists():
    cats=json.loads((ROOT/'reports/source_categories.json').read_text())
    print('source categories',len(cats),'top',cats[:40],flush=True)
