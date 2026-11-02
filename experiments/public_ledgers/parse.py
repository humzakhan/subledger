"""Step 3: raw pages -> D3 rows (parsed/<name>.jsonl) with drop counts.

Money: Decimal from the raw lexeme (Socrata text; ArcGIS JSON double parsed with parse_float=str), sign flipped so
purchases are negative and credits positive (v7 card convention). Dates: Delaware trans_dt ISO 'YYYY-MM-DDT00:00:00.000' (date part used); DC TRANSACTION_DATE is epoch ms of
local (US Eastern) midnight, converted after a +12h shift so the calendar date is the intended local day.
Drops (counted): no_vendor, zero_amount, bad_date, bad_amount, out_of_window. Control characters are removed and
whitespace collapsed; nothing else about the string is altered (retrieved text is data, never instructions).
Usage: python parse.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATA = Path('F:/projects/finance-models-data/v7/public_ledgers')
WINDOW = ('2023-10-01', '2026-12-31')
LICENCE = {'A': 'Public Domain (data.delaware.gov)', 'B': 'CC-BY-4.0 (DC Office of Contracting and Procurement)'}
CTRL = re.compile(r'[\x00-\x1f\x7f]')
# DC stores local midnight as epoch ms; US Eastern is UTC-5/-4, so shift by +12h before taking the date to land on the intended day.
DC_SHIFT = timedelta(hours=12)


def clean(s: object) -> str:
    return ' '.join(CTRL.sub(' ', str(s or '')).split())


def money(raw: object) -> str | None:
    try:
        d = Decimal(str(raw))
    except InvalidOperation:
        return None
    if not d.is_finite():
        return None
    return format(-d, 'f')  # purchase (positive in source) -> negative


def parse_source(key: str) -> dict:
    name = {'A': 'delaware_state_cards', 'B': 'dc_purchase_cards'}[key]
    raw = DATA / 'raw' / name
    man = json.loads((raw / 'manifest.json').read_text(encoding='utf-8'))
    drops, rows = Counter(), []
    for p in man['pages']:
        body = (raw / p['file']).read_bytes()
        assert hashlib.sha256(body).hexdigest() == p['sha256'], p['file']
        d = json.loads(body, parse_float=str)
        recs = d if key == 'A' else [f['attributes'] for f in d['features']]
        for r in recs:
            if key == 'A':
                vendor, unit, label, amt = r.get('merchant'), f"{clean(r.get('dept_name'))}|{clean(r.get('div_name'))}", r.get('cat_descr'), r.get('merchandise_amt')
                ds = str(r.get('trans_dt') or '')[:10]
            else:
                vendor, unit, label, amt = r.get('VENDOR_NAME'), clean(r.get('AGENCY')), r.get('MCC_DESCRIPTION'), r.get('TRANSACTION_AMOUNT')
                try:
                    ds = (datetime.fromtimestamp(int(r['TRANSACTION_DATE']) / 1000, timezone.utc) + DC_SHIFT).strftime('%Y-%m-%d')
                except (TypeError, ValueError, KeyError, OverflowError):
                    ds = ''
            vendor = clean(vendor)
            if not vendor:
                drops['no_vendor'] += 1; continue
            if not re.fullmatch(r'\d{4}-\d\d-\d\d', ds):
                drops['bad_date'] += 1; continue
            if not WINDOW[0] <= ds <= WINDOW[1]:
                drops['out_of_window'] += 1; continue
            m = money(amt)
            if m is None:
                drops['bad_amount'] += 1; continue
            if Decimal(m) == 0:
                drops['zero_amount'] += 1; continue
            label = clean(label)
            h = hashlib.sha256('|'.join([key, unit, ds, m, vendor, label]).encode()).hexdigest()[:24]
            rows.append(dict(source=key, licence=LICENCE[key], src_row_hash=h, unit=unit, posted_date=ds, amount=m,
                             raw_description=vendor, src_label=label, label_source='mcc' if key == 'B' else 'src_cat'))
    rows.sort(key=lambda r: (r['posted_date'], r['src_row_hash']))
    content_dup = Counter()
    for r in rows:  # identical content (same unit/date/vendor/amount/label) is common and plausibly genuine: keep, disambiguate by ordinal
        content_dup[r['src_row_hash']] += 1
        if content_dup[r['src_row_hash']] > 1:
            r['src_row_hash'] = hashlib.sha256(f"{r['src_row_hash']}#{content_dup[r['src_row_hash']]}".encode()).hexdigest()[:24]
    dup_content = sum(c - 1 for c in content_dup.values() if c > 1)
    out = DATA / 'parsed'
    out.mkdir(exist_ok=True)
    with (out / f'{name}.jsonl').open('w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')
    dup = len(rows) - len({r['src_row_hash'] for r in rows})
    labels = Counter(r['src_label'] for r in rows)
    lab_norm = Counter(re.sub(r'\s+', ' ', r['src_label'].upper()) for r in rows)
    rep = dict(source=key, api_count=man['api_count'], raw_rows=man['rows_downloaded'], kept=len(rows), drops=dict(drops),
               duplicate_hash_rows=dup, duplicate_share=round(dup / max(1, len(rows)), 5),
               identical_content_rows=dup_content, identical_content_share=round(dup_content / max(1, len(rows)), 4),
               date_min=rows[0]['posted_date'], date_max=rows[-1]['posted_date'], credits=sum(r['amount'][0] != '-' for r in rows),
               units=len({r['unit'] for r in rows}), distinct_src_label_raw=len(labels), distinct_src_label_casefold=len(lab_norm),
               max_vendor_len=max(len(r['raw_description']) for r in rows), non_decimal=0)
    (out / f'{name}.report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    (out / f'{name}.labels.json').write_text(json.dumps(dict(raw=labels.most_common(), casefold=lab_norm.most_common()), indent=1), encoding='utf-8')
    print(json.dumps(rep))
    return rep


if __name__ == '__main__':
    for k in (sys.argv[1:] or ['A', 'B']):
        parse_source(k)
