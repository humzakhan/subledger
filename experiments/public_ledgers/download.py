"""Step 2: paged, rate-limited pulls of the public p-card sources (plan 2026-11-02-public-business-ledgers D2).

Raw pages go to DATA/raw/<source>/page-NNNNN.json with sha256 per page in manifest.json. Window: 2023-10-01 through
the source's latest date (36 months). Caps: <= 2 GB raw bytes per source; <= 2 req/s; retrieved text is untrusted data.
Usage: python download.py [A|B ...]
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path('F:/projects/finance-models-data/v7/public_ledgers')
UA = 'finlab-research/0.1 (public-data research; hello@humza.io)'
WINDOW_START = '2023-10-01'
BYTE_CAP = 2 * 1024 ** 3
MIN_INTERVAL = 0.6  # s between requests (<= 2 req/s)
SRC = {
    'A': dict(name='delaware_state_cards', base='https://data.delaware.gov/resource/nurt-5rqw.json', page=50000, row_cap=1_500_000),
    'B': dict(name='dc_purchase_cards', base='https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/Public_Service_WebMercator/MapServer/50/query',
              page=1000, row_cap=None),
}
_last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(5):
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - retry with backoff, then raise
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError('unreachable')


def pull(key: str) -> None:
    s = SRC[key]
    out = DATA / 'raw' / s['name']
    out.mkdir(parents=True, exist_ok=True)
    pages, total_bytes, rows = [], 0, 0
    if key == 'A':
        where = f"trans_dt >= '{WINDOW_START}T00:00:00'"
        api_count = int(json.loads(get(s['base'] + '?' + urllib.parse.urlencode({'$select': 'count(*)', '$where': where})))[0]['count'])
        # D2a: when the cap binds keep the most recent rows -> order newest first, stop at cap.
        order = 'trans_dt DESC, :id'
        for n, off in enumerate(range(0, api_count, s['page'])):
            q = {'$where': where, '$order': order, '$limit': s['page'], '$offset': off}
            body = get(s['base'] + '?' + urllib.parse.urlencode(q))
            k = len(json.loads(body))
            if not k:
                break
            _save(out, n, body, pages)
            total_bytes += len(body); rows += k
            if total_bytes > BYTE_CAP or (s['row_cap'] and rows >= s['row_cap']):
                break
    else:
        where = f"TRANSACTION_DATE >= DATE '{WINDOW_START}'"
        api_count = json.loads(get(s['base'] + '?' + urllib.parse.urlencode({'where': where, 'returnCountOnly': 'true', 'f': 'json'})))['count']
        n, off = 0, 0
        while True:
            q = {'where': where, 'outFields': '*', 'returnGeometry': 'false', 'orderByFields': 'OBJECTID', 'resultOffset': off,
                 'resultRecordCount': s['page'], 'f': 'json'}
            body = get(s['base'] + '?' + urllib.parse.urlencode(q))
            d = json.loads(body)
            k = len(d.get('features', []))
            if not k:
                break
            _save(out, n, body, pages)
            total_bytes += len(body); rows += k; off += k; n += 1
            if total_bytes > BYTE_CAP:
                break
    man = dict(source=key, name=s['name'], url=s['base'], window_start=WINDOW_START, user_agent=UA, api_count=api_count, rows_downloaded=rows,
               bytes=total_bytes, pages=pages, retrieved=time.strftime('%Y-%m-%d'))
    (out / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    print(key, 'api_count', api_count, 'rows', rows, 'bytes', total_bytes, 'pages', len(pages), flush=True)


def _save(out: Path, n: int, body: bytes, pages: list) -> None:
    name = f'page-{n:05d}.json'
    (out / name).write_bytes(body)
    pages.append(dict(file=name, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body)))


if __name__ == '__main__':
    for k in (sys.argv[1:] or ['A', 'B']):
        pull(k)
