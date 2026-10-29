"""Manifest-only labels with strict row-local capture support."""
import re
import unicodedata

META=('account','currency','product','period_start','period_end','opening_balance','closing_balance','annual_rate','daily_rate','interest_charged','fees','credit_limit','minimum_payment','due_date','overdraft_enabled')

def row_ref(key: str) -> str:
    if key=='institution': return 'REF9000'
    if key in ('language','country'): return 'REF9001'
    parts=key.split('.')
    a=int(parts[1])+1
    if parts[2]=='transactions': return f'REF{a}{100+int(parts[3]):03}'
    return f'REF{a}0{META.index(parts[2])+1:02}'

def normalize(s: str) -> str:
    return ' '.join(unicodedata.normalize('NFC',s).split())

def supported(literal: str, text: str, capture: bool) -> bool:
    needle=normalize(literal)
    if capture and len(needle)<=2:
        return needle in text.split()
    return needle in normalize(text)

def evidence_line(entry: dict, text: str, capture: bool) -> str:
    if not capture: return text
    ref=entry.get('row_ref')
    if ref=='__state__': return text.splitlines()[0] if text else ''
    if not ref: return ''
    lines=[line for line in text.splitlines() if ref in line.split()]
    return lines[0] if len(lines)==1 else ''

def field_supported(entry: dict, text: str, capture: bool) -> bool:
    return supported(entry['literal'],evidence_line(entry,text,capture),capture)

def label(fields: dict, manifest: dict, text: str, capture: bool, keys=None) -> dict:
    result={}
    for key in fields if keys is None else keys:
        entry=manifest.get(key)
        if entry is None:
            result[key]={'value':None,'raw':None,'reason':'not_printed'}
        elif field_supported(entry,text,capture):
            result[key]={'value':entry['value'],'raw':entry['literal'],'reason':None}
        else:
            result[key]={'value':None,'raw':None,'reason':'illegible'}
    return result
