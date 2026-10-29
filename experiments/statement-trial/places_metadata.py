"""Snapshot public category/license references; parse MCC reference documents."""
from __future__ import annotations
import json
import re
from pypdf import PdfReader
from places_sources import ROOT, fetch, sha, write

def main() -> None:
    doc = ROOT / 'raw/documentation/2026-10-27'
    urls = {
        'overture-guide.html': 'https://docs.overturemaps.org/guides/places/',
        'overture-explorer.html': 'https://docs.overturemaps.org/guides/places/taxonomy-explorer/',
        'fsq-categories.html': 'https://docs.foursquare.com/data-products/docs/categories',
        'fsq-notice.html': 'https://opensource.foursquare.com/places-notice-txt/',
        'apache-2.txt': 'https://www.apache.org/licenses/LICENSE-2.0.txt',
        'cdla-2.html': 'https://cdla.dev/permissive-2-0/',
        'fsq-category-notebook.js': 'https://api.observablehq.com/d/da51c7e6d46cd01e.js?v=4',
    }
    records = []
    for name, url in urls.items():
        try:
            data = fetch(url, doc / name)
            records.append({'url': url, 'path': str(doc / name), 'sha256': sha(doc / name)})
            print(name, len(data), flush=True)
        except (OSError, ValueError) as exc:
            print(name, str(exc), flush=True)
            records.append({'url': url, 'error': str(exc)})
    for name in ('visa', 'irs-mcc'):
        text = '\n'.join(p.extract_text() for p in PdfReader(doc / (name + '.pdf')).pages)
        (doc / (name + '.txt')).write_text(text, encoding='utf-8')
        print(name, 'text bytes', len(text), flush=True)
    write(ROOT / 'reports/extra_documentation.json', records)
    html = (doc / 'overture-explorer.html').read_text()
    print('csv links', re.findall(r'href=([^\s>]+\.csv[^\s>]*)', html), flush=True)
    js = (doc / 'fsq-category-notebook.js').read_text() if (doc / 'fsq-category-notebook.js').exists() else ''
    print('fsq attachments', js[:3000], flush=True)

if __name__ == '__main__':
    main()
