"""Fetch official, ungated category reference attachments only."""
from __future__ import annotations
import csv
import io
import re
from places_sources import ROOT, fetch, sha, write

def main() -> None:
    doc = ROOT / 'raw/documentation/2026-10-27'
    records = []
    for name in ('taxonomy', 'basic_categories', 'taxonomy_to_legacy_categories'):
        url = f'https://docs.overturemaps.org/taxonomy/2026-09-23.0/{name}.csv'
        path = doc / (name + '.csv')
        data = fetch(url, path)
        records.append({'url': url, 'path': str(path), 'sha256': sha(path)})
        print(name, data[:500], flush=True)
    js = (doc / 'fsq-category-notebook.js').read_text()
    url = re.search(r'https://static\.observableusercontent\.com/files/[a-z0-9]+', js).group()
    path = doc / 'fsq-places-os-categories.csv'
    data = fetch(url, path)
    records.append({'url': url, 'path': str(path), 'sha256': sha(path), 'origin': 'official FSQ documentation embedded notebook'})
    print('fsq', data[:700], flush=True)
    write(ROOT / 'reports/category_sources.json', records)
    basic = list(csv.DictReader(io.StringIO((doc / 'basic_categories.csv').read_text())))
    print('basic rows', len(basic), 'first', basic[:3], flush=True)
    print('basic names', [r for r in basic], flush=True)

if __name__ == '__main__':
    main()
