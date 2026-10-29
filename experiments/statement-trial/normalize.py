"""Deterministic public statement descriptor normalization, catpatch2-v1."""
from __future__ import annotations
import re
import unicodedata

VERSION = 'catpatch2-normalize-1'
CITIES = ('MONTREAL','MONTRÉAL','QUEBEC','QUÉBEC','TORONTO','OTTAWA','VANCOUVER','CALGARY','EDMONTON','WINNIPEG','HALIFAX','LAVAL','LONGUEUIL','SHERBROOKE','NEW YORK','LOS ANGELES','CHICAGO','SEATTLE','BOSTON','SAN FRANCISCO','AUSTIN','MIAMI','DENVER','PORTLAND','DALLAS','PHOENIX')
MOJIBAKE = re.compile(r'[ÃÂ�]|(?<=\w)\?(?=\w)')
CITY_SUFFIX = re.compile(r'\s+(?:'+'|'.join(sorted({''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)) for s in CITIES},key=len,reverse=True))+r')\s*$')

def repair(text: str) -> str:
    """Decode reversible UTF-8/cp1252 damage without corrupting valid accents."""
    for _ in range(2):
        if not re.search('[ÃÂ]', text): break
        changed=False
        def fix(m: re.Match[str]) -> str:
            nonlocal changed
            s=m.group()
            for codec in ('cp1252','latin1'):
                try:
                    candidate=s.encode(codec).decode('utf-8')
                except (UnicodeError,LookupError): continue
                if len(MOJIBAKE.findall(candidate))<len(MOJIBAKE.findall(s)):
                    changed=True; return candidate
            return s
        text=re.sub(r'[^\s]+',fix,text)
        if not changed: break
    return unicodedata.normalize('NFC',text)

def normalize(text: str) -> str:
    if len(text)>8192: raise ValueError('descriptor length bound')
    text=repair(text).casefold()
    text=''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c))
    text=re.sub(r'^(?:(?:purchase|pos|debit|refund|credit|recurring|withdrawal from)\s+)+','',text)
    text=re.sub(r'^(?:preapproved payment bill user payment:\s*)','',text)
    text=re.sub(r'^(?:paypal\s+(?:inst\s+xfer\s+)?\*?\s*|pp\s*\*\s*|sq\s*\*\s*|tst\s*\*\s*|sp\s+)+','',text)
    text=re.sub(r'^(?:doordash\s*\*\s*|uber\s*eats\s*\*\s*|interac\s+e-transfer\s+to\s+)','',text)
    text=re.sub(r'^uber\s*\*\s*trip\b.*$','uber',text)
    text=re.sub(r'^amzn\s+mktp\b.*$','amazon',text)
    text=re.sub(r'\b(?:web|ppd|ref(?:erence)?)\s*(?:id)?\s*[:#]?\s*[a-z0-9-]+.*$','',text)
    text=re.sub(r'\b(?:store|loc(?:ation)?)\s*#?\s*\d+\b|#\s*\d+\b',' ',text)
    text=re.sub(r'\s*\*[a-z0-9]*\d[a-z0-9]*\b',' ',text)
    text=re.sub(r'\b\d+[a-z0-9-]*\b',' ',text)
    text=re.sub(r'\b(?:qc|on|bc|ab|mb|ns|nb|sk|pe|nl|ca|ny|wa|tx|fl|il|ma|co|az|or|usa|canada)\s*$','',text)
    text=CITY_SUFFIX.sub('',text)
    text=re.sub(r'[^\w\s]','',text)
    return ' '.join(text.split())

def compact(text: str) -> str:
    return normalize(text).replace(' ','')
