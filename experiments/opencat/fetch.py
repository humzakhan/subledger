"""Bounded public-ledger acquisition; restart the command to resume verified pages."""
from __future__ import annotations
import argparse
import hashlib
import gzip
from http.client import HTTPException
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path('F:/projects/finance-models-data/opencat')
UA = 'finlab-research/0.1 (public-data research)'
CAP = 3_000_000_000
CKAN = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/'
SOURCES = {
    'ct': ('https://data.ct.gov/resource/ajdm-rvz7.json', 'vendor,vendor_type,amount,payment_date,expense_category,department,payment_id', 'payment_date'),
    'la': ('https://controllerdata.lacity.org/resource/pggv-e4fn.json', 'vendor_name,dollar_amount,transaction_date,expenditure_type,account_name,department_name,description,transaction_id,currency', 'transaction_date'),
}
_last = 0.0

def atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)

def get(url: str, budget: int) -> bytes:
    global _last
    if budget <= 0:
        raise ValueError('source byte budget exhausted')
    for attempt in range(5):
        time.sleep(max(0, .55 - (time.monotonic() - _last)))
        _last = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'}), timeout=120) as response:
                if response.headers.get('Content-Encoding') == 'gzip':
                    with gzip.GzipFile(fileobj=response) as stream:
                        body = stream.read(min(budget, 40_000_000) + 1)
                else:
                    body = response.read(min(budget, 40_000_000) + 1)
                if len(body) > min(budget, 40_000_000):
                    raise ValueError('byte cap exceeded')
                return body
        except (OSError, TimeoutError, HTTPException, EOFError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError('unreachable')

def fetch(source: str) -> None:
    out = ROOT / 'raw' / source
    out.mkdir(parents=True, exist_ok=True)
    mp = out / 'manifest.json'
    man = json.loads(mp.read_text()) if mp.exists() else dict(version=1, source=source, retrieved=time.strftime('%Y-%m-%d'), user_agent=UA, pages=[], bytes=0, complete=False)
    if man['source'] != source or man['bytes'] > CAP:
        raise ValueError('invalid cached manifest identity or byte total')
    for p in man['pages']:
        body = (out / p['file']).read_bytes()
        if len(body) != p['bytes'] or hashlib.sha256(body).hexdigest() != p['sha256']:
            raise ValueError('cached page integrity failure')
    if man['complete']:
        return
    def save_manifest() -> None:
        atomic(mp, json.dumps(man, indent=2).encode())
    if source == 'toronto':
        if 'resources' not in man:
            body = get(CKAN + 'package_show?id=pcard-expenditures', CAP-man['bytes'])
            atomic(out / 'package.json', body)
            man['bytes'] += len(body)
            man['package_sha256'] = hashlib.sha256(body).hexdigest()
            man['resources'] = [r['id'] for r in json.loads(body)['result']['resources'] if r.get('datastore_active')]
            if not man['resources']:
                raise ValueError('no Toronto datastore resources')
            save_manifest()
        resources = man['resources']
    else:
        resources = [source]
    for resource in resources:
        done = [p for p in man['pages'] if p['resource'] == resource]
        if done and done[-1]['rows'] == 0:
            continue
        offset = sum(p['rows'] for p in done)
        while True:
            if source == 'toronto':
                q = dict(resource_id=resource, limit=10000, offset=offset, sort='_id asc', fields='_id,Division,Transaction Date,Merchant Name,Transaction Amt.,G/L Account Description')
                url = CKAN + 'datastore_search?' + urllib.parse.urlencode(q)
            else:
                base, fields, date = SOURCES[source]
                q = {'$select': fields + ',:id as source_id', '$where': f"{date} >= '2023-10-01T00:00:00' AND {date} < '2026-10-01T00:00:00'", '$order': ':id', '$limit':50000, '$offset':offset}
                url = base + '?' + urllib.parse.urlencode(q)
            body = get(url, CAP-man['bytes'])
            data = json.loads(body, parse_float=str)
            rows = data['result']['records'] if source == 'toronto' else data
            name = f'page-{len(man["pages"]):05d}.json'
            atomic(out / name, body)
            man['pages'].append(dict(file=name, resource=resource, offset=offset, rows=len(rows), bytes=len(body), sha256=hashlib.sha256(body).hexdigest(), url=url))
            man['bytes'] += len(body)
            save_manifest()
            if not rows:
                break
            offset += len(rows)
            print(source, 'downloaded rows', sum(p['rows'] for p in man['pages']), flush=True)
    man['complete'] = True
    save_manifest()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('sources', nargs='*', default=['ct','la','toronto'], choices=['ct','la','toronto'])
    for source in ap.parse_args().sources:
        fetch(source)
