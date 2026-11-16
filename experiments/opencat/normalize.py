"""Normalize public rows without displaying sealed Toronto content."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from fetch import ROOT, atomic

HERE = Path(__file__).parent
# Reuse the existing parser's whitespace/control-character contract; never run its CLI.
spec = importlib.util.spec_from_file_location('ledger_parse', HERE.parent / 'public_ledgers' / 'parse.py')
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
clean = legacy.clean
FIRST = {line.split()[0] for p in (HERE/'pii').glob('*.txt') for line in p.read_text().splitlines() if line.strip()}
BUSINESS = set('LLC INC INCORPORATED CORP CORPORATION LTD LIMITED CO COMPANY LLP LP PC PLLC STORE STORES SHOP SERVICES SERVICE SUPPLY SUPPLIES UNIVERSITY COLLEGE SCHOOL CITY COUNTY DEPARTMENT RESTAURANT HOTEL AIRLINES FOUNDATION ASSOCIATION CENTER CENTRE'.split())
BRANDS = set('AMAZON AMZN WALMART COSTCO TARGET STARBUCKS MCDONALDS MICROSOFT GOOGLE APPLE UBER LYFT FEDEX UPS USPS CANADAPOST HOMEDEPOT LOWES DELL STAPLES GRAINGER'.split())
META = {
 'ct': ('Connecticut','USD','Connecticut Office of the State Comptroller — Open Expenditures; Public Domain.'),
 'la': ('Los Angeles','USD','City of Los Angeles Controller — Checkbook L.A.; CC BY 4.0 https://creativecommons.org/licenses/by/4.0/'),
 'delaware': ('Delaware','USD','Delaware Department of Finance, Division of Accounting — State Employee Credit Card Transactions; Public Domain.'),
 'dc': ('District of Columbia','USD','DC Office of Contracting and Procurement — Purchase Card Transactions; CC BY 4.0 https://creativecommons.org/licenses/by/4.0/'),
 'toronto': ('Toronto','CAD','Contains information licensed under the Open Government Licence – Toronto. https://open.toronto.ca/open-data-licence/'),
}

def person(vendor: str) -> bool:
    tokens = re.findall(r'[A-Z]+', vendor.upper())
    if set(tokens) & (BUSINESS | BRANDS):
        return False
    return len(tokens) in (2,3) and all(t in FIRST for t in tokens)

def rows(source: str):
    if source in ('delaware','dc'):
        name = 'delaware_state_cards' if source == 'delaware' else 'dc_purchase_cards'
        path = Path('F:/projects/finance-models-data/v7/public_ledgers/parsed') / (name+'.jsonl')
        with path.open('rb') as handle:
            digest = hashlib.file_digest(handle, 'sha256').hexdigest()
        with path.open(encoding='utf-8') as f:
            for i,line in enumerate(f):
                yield json.loads(line, parse_float=str), digest, str(i)
    else:
        raw = ROOT/'raw'/source
        man = json.loads((raw/'manifest.json').read_text())
        if not man['complete']:
            raise ValueError('fetch is incomplete: '+source)
        for p in man['pages']:
            body = (raw/p['file']).read_bytes()
            if hashlib.sha256(body).hexdigest() != p['sha256']:
                raise ValueError('raw integrity failure')
            data = json.loads(body, parse_float=str)
            records = data['result']['records'] if source == 'toronto' else data
            for i,r in enumerate(records):
                yield r,p['sha256'],p['file']+':'+str(i)

def run(source: str) -> dict:
    target = ROOT/('etest-src' if source == 'toronto' else 'norm')
    target.mkdir(parents=True, exist_ok=True)
    path = target/(source+'.jsonl')
    tmp = path.with_suffix('.jsonl.tmp')
    drops, labels, types = Counter(), Counter(), Counter()
    vendors, units = set(), set()
    count = total = 0
    lo = hi = None
    with tmp.open('w',encoding='utf-8',newline='\n') as out:
        for r,digest,position in rows(source):
            total += 1
            if source in ('delaware','dc'):
                vendor,amount,date,label,unit = (r.get(k,'') for k in ('raw_description','amount','posted_date','src_label','unit'))
            elif source == 'ct':
                vendor,amount,date,label,unit = (r.get(k,'') for k in ('vendor','amount','payment_date','expense_category','department'))
                vt = clean(r.get('vendor_type')).casefold()
                types[vt] += 1
                if any(t in vt for t in ('individual','sole propriet','employee')):
                    drops['individual_vendor_type'] += 1
                    continue
                if not vt:
                    drops['missing_vendor_type'] += 1
                    continue
            elif source == 'la':
                vendor,amount,date,label,unit = (r.get(k,'') for k in ('vendor_name','dollar_amount','transaction_date','expenditure_type','department_name'))
                if clean(r.get('currency')).upper() not in ('USD','US DOLLAR','US DOLLARS'):
                    drops['unsupported_currency'] += 1
                    continue
            else:
                vendor,amount,date,label,unit = (r.get(k,'') for k in ('Merchant Name','Transaction Amt.','Transaction Date','G/L Account Description','Division'))
            vendor,label,unit = clean(vendor),clean(label),clean(unit)
            if not vendor:
                drops['no_vendor'] += 1
                continue
            if source != 'ct' and person(vendor):
                drops['person_name_heuristic'] += 1
                continue
            try:
                if not isinstance(amount,str):
                    raise ValueError('non-string amount')
                if not re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?', amount.strip()):
                    raise ValueError('unsupported monetary lexeme')
                value = Decimal(amount.replace(',','').strip())
                if not value.is_finite():
                    raise ValueError('nonfinite')
                if source not in ('delaware','dc'):
                    value = value.copy_negate()
                ds = str(date)[:10]
                parsed = None
                for fmt in ('%Y-%m-%d','%m/%d/%Y','%Y/%m/%d'):
                    try:
                        parsed = datetime.strptime(ds,fmt).date().isoformat()
                        break
                    except ValueError:
                        pass
                if parsed is None:
                    raise ValueError('bad date')
            except (InvalidOperation,ValueError):
                drops['bad_amount_or_date'] += 1
                continue
            if source != 'toronto' and not '2023-10-01' <= parsed <= '2026-09-30':
                drops['out_of_window'] += 1
                continue
            row = dict(row_id=hashlib.sha256((source+':'+digest+':'+position).encode()).hexdigest(), source=source, jurisdiction=META[source][0],ledger_unit=unit,date=parsed,vendor_raw=vendor,amount=format(value,'f'),currency=META[source][1],native_label=label,src_hash=digest)
            if source == 'la':
                row['native_label_2'] = clean(r.get('account_name'))
                row['descr_extra'] = clean(r.get('description'))
            out.write(json.dumps(row,ensure_ascii=False)+'\n')
            count += 1
            labels[label] += 1
            vendors.add(vendor)
            units.add(unit)
            lo = min(lo or parsed,parsed)
            hi = max(hi or parsed,parsed)
    tmp.replace(path)
    with path.open('rb') as f:
        sha = hashlib.file_digest(f,'sha256').hexdigest()
    atomic(path.with_suffix('.sha256'), (sha+'  '+path.name+'\n').encode())
    report = dict(input_rows=total,rows=count,drops=dict(drops),distinct_native_labels=len(labels),distinct_vendors=len(vendors),ledger_units=len(units))
    if source != 'toronto':
        report.update(date_min=lo,date_max=hi,sha256=sha,top20_native_labels=labels.most_common(20),vendor_types=dict(types),licence=META[source][2])
    atomic(target/(source+'.report.json'),json.dumps(report,indent=2).encode())
    print(source,json.dumps(report if source == 'toronto' else {k:v for k,v in report.items() if k not in ('top20_native_labels','vendor_types')}),flush=True)
    return report

def report_markdown() -> None:
    lines = ['# S2a fetch and normalization','', 'Generated from completed runs. Toronto is sealed; only counts are disclosed. No Toronto spans, labels, vendors or hashes are included.','']
    for source in META:
        p = ROOT/('etest-src' if source == 'toronto' else 'norm')/(source+'.report.json')
        if not p.exists():
            lines += ['## '+source,'Not completed.','']
            continue
        r = json.loads(p.read_text())
        lines += ['## '+source,'```json',json.dumps(r,indent=2),'```','',META[source][2],'']
    lines += ['Currency: Toronto posted amount is explicitly Canadian currency in CKAN field metadata. USD for US ledgers follows their domestic government accounting context; explicit ISO currency evidence for CT/Delaware/DC remains unconfirmed. LA requires its explicit USD currency field; missing/unsupported currency is dropped. No currency is inferred from a dollar symbol.','', 'PII filtering is a heuristic, not an anonymization guarantee; release privacy review remains required. Existing Delaware/DC parser output is reused without redownload. See README for contracts and limitations.']
    (HERE.parent.parent/'reports/opencat/s2a-fetch-normalize.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('sources',nargs='*',default=list(META),choices=list(META))
    for source in ap.parse_args().sources:
        run(source)
    report_markdown()
