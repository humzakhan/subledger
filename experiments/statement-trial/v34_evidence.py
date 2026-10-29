"""Resolve literal evidence within an example; never consult simulation truth."""
from __future__ import annotations
from copy import deepcopy
from datetime import date, timedelta
import re
from v34_extract import parse_date

CURRENCIES = {'CAD': r'\bCAD\b|Canadian dollars|dollars canadiens|CA\$|\$\s*CA\b',
              'USD': r'\bUSD\b|US dollars|United States dollars|dollars am[eé]ricains|US\$|\$\s*US\b',
              'MXN': r'\bMXN\b|Mexican pesos', 'JPY': r'\bJPY\b|Japanese yen'}

def numeric_date(raw: str, convention: str | None = None, start: str | None = None, end: str | None = None) -> str | None:
    parsed = parse_date(raw, None, None)
    if parsed:
        return parsed
    lo,hi = (date.fromisoformat(start),date.fromisoformat(end)) if start and end else (None,None)
    if lo and hi and 0 <= hi.year-lo.year <= 2:
        parsed=parse_date(raw,start,end,tolerance=14)
        if parsed:return parsed
    match = re.fullmatch(r'(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?', raw.strip())
    if not match:
        return None
    a,b=int(match[1]),int(match[2]);year=match[3]
    mode = 'DMY' if a > 12 else 'MDY' if b > 12 else convention
    modes=[mode] if mode else ['DMY'] if a==b else ['DMY','MDY']
    if year and len(year)==4:years=[int(year)]
    elif lo and hi and 0 <= hi.year-lo.year <= 2:
        years=sorted({y for y in (lo.year-1,lo.year,hi.year,hi.year+1) if 1 <= y <= 9999 and (not year or y%100==int(year))})
    else:return None
    candidates=[]
    for y in years:
        for order in modes:
            try:d=date(y,b if order=='DMY' else a,a if order=='DMY' else b)
            except ValueError:continue
            if year and len(year)==4 and len(modes)==1:return d.isoformat()
            if lo and hi and max(1,lo.toordinal()-14)<=d.toordinal()<=min(date.max.toordinal(),hi.toordinal()+14):candidates.append(d.isoformat())
    unique=set(candidates)
    return next(iter(unique)) if len(unique)==1 else None

def visible_bundle(bundle: dict, refs: set[str], state: dict, *, owned: set[str] | None = None) -> dict:
    result = deepcopy(bundle)
    result['_visible_state'] = dict(state)
    lines = {line['id']: line['text'] for page in bundle['_pages'] for line in page['lines'] if line['id'] in refs}
    full = '\n'.join(lines.values())
    body={ref:text for ref,text in lines.items() if ref in (owned or refs)}
    result['_flags']=[]
    if '[amount obscured]' in '\n'.join(body.values()):result['_flags'].append('damaged_amount')
    printed_pages={}
    for ref,text in body.items():
        for numerator,denominator in re.findall(r'\bPage\s+(\d+)\s+of\s+(\d+)\b',text,re.I):
            printed_pages.setdefault((numerator,denominator),set()).add(ref.split('l')[0])
    if any(len(pages)>1 for pages in printed_pages.values()):result['_flags'].append('duplicated_page')
    currency_refs = {code: [ref for ref, text in lines.items() if re.search(pattern, text, re.I)]
                     for code, pattern in CURRENCIES.items()}
    codes = [code for code, evidence in currency_refs.items() if evidence]
    for key, decision in result['_metadata_evidence'].items():
        raw = decision.get('raw')
        matches = [ref for ref, text in lines.items() if raw and raw.casefold() in text.casefold()]
        if matches and key in ('period_start','period_end'):
            value = result.get('fields',{}).get(key,(None,''))[0]
            if value and value[:4] not in raw:
                years=[ref for ref,text in lines.items() if re.search(r'(?<![0-9])'+value[:4]+r'(?![0-9])',text)]
                matches=list(dict.fromkeys(matches+years[:1])) if years else []
        if matches:
            decision['refs'] = matches[:1]
            if result['_metadata'].get(key) is None:
                value = result.get('fields',{}).get(key,(None,''))[0]
                if value is not None:
                    result['_metadata'][key] = value
            # Metadata canonicalization is restricted to already grounded values.
        if key == 'currency' and len(codes) == 1 and result.get('fields',{}).get('currency',(None,''))[0] == codes[0]:
            result['_metadata'][key] = codes[0]
            decision.update(refs=currency_refs[codes[0]][:1], status='read')
    for key,decision in result['_metadata_evidence'].items():
        if not decision.get('refs') or not set(decision['refs']) <= refs:result['_metadata'][key]=None
    for row in result['rows']:
        row_refs = [ref for ref in row.get('evidence_refs', []) if ref in refs]
        if not row_refs:
            continue
        text = ' '.join(lines[ref] for ref in row_refs)
        for key, decision in row.get('_field_evidence', {}).items():
            raw = decision.get('raw') or row.get('_raw_fields', {}).get(key)
            matches = [ref for ref in row_refs if raw and raw.casefold() in lines[ref].casefold()]
            if raw and raw.casefold() in text.casefold():
                matches = matches or row_refs
            if key.endswith('_date') and matches:
                value = numeric_date(raw, state.get('date_convention'), result['_metadata'].get('period_start'), result['_metadata'].get('period_end'))
                if value:
                    row[key] = value
                    support=matches
                    if value[:4] not in raw:
                        support=list(dict.fromkeys(matches+result['_metadata_evidence']['period_start'].get('refs',[])+result['_metadata_evidence']['period_end'].get('refs',[])))
                    decision.update(refs=support, status='read', reason=None)
                else:
                    row[key] = None
                    decision.update(refs=[], status='ambiguous', reason='ambiguous_date_convention_or_missing_year')
            elif key == 'account':
                if matches:
                    row[key] = raw
                    decision.update(refs=matches, status='read', reason=None)
                elif state.get('account_section') and raw and re.sub(r'[^A-Za-z0-9*]', '', raw).upper() == re.sub(r'[^A-Za-z0-9*]', '', state['account_section']).upper():
                    row[key] = state['account_section']
                    decision.update(refs=row_refs[:1], status='carried_printed_state', reason=None)
            elif key == 'currency' and matches:
                decision.update(refs=matches, status='read', reason=None)
            elif key == 'currency' and len(codes) == 1 and result.get('fields',{}).get('currency',(None,''))[0] == codes[0]:
                row[key] = codes[0]
                decision.update(refs=currency_refs[codes[0]][:1], status='read', reason=None)
        # Retain all rate discriminators, even when a column contains an amount.
    for item in result['summary']:
        category=item.get('rate_category')
        if category and re.sub(r'\s+','',category.casefold()) not in re.sub(r'\s+','',full.casefold()):
            item['rate_category']=None
            item['_rate_category_reason']='not_read_from_visible_rate_category'
        kind = item.get('rate_type')
        if not kind and item.get('field') in ('interest_rate','apr','annual_rate'):
            kind = 'interest_charged' if item.get('unit') == 'amount' else 'annual'
            item['rate_type'] = kind
        if item.get('field') == 'interest' and item.get('unit') == 'amount':
            item['field'] = 'interest_charged'
            item['rate_type'] = 'interest_charged'
        if kind:
            item['field'] = 'interest_charged' if kind == 'interest_charged' else 'daily_periodic_rate' if kind == 'daily_periodic' else 'annual_interest_rate'
            item['unit'] = 'amount' if kind == 'interest_charged' else 'percent'
    return result
