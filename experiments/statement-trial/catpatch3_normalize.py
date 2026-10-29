"""Additional collision-aware alias forms; frozen descriptor normalization retained."""
from __future__ import annotations
import re,unicodedata
from catpatch2_frozen_normalize import normalize,repair,MOJIBAKE

VERSION='catpatch3-alias-1'
def alias_keys(text: str) -> set[str]:
    if len(text)>8192:raise ValueError('alias length bound')
    s=repair(text).casefold()
    s=''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))
    s=re.sub(r"['’`ʼ]",'',s)
    s=re.sub(r'&|\band\b|\bet\b',' and ',s)
    s=re.sub(r'[^\w\s]',' ',s)
    s=' '.join(s.split())
    variants={normalize(text),s}
    for v in list(variants):
        v=re.sub(r'(?:\s+(?:incorporated|inc|limited|ltd|llc|corp|corporation|ltee|limitee))+$','',v)
        variants.add(v)
        variants.add(re.sub(r'^(?:les|le|la|des|du|the)\s+','',v))
    return {re.sub(r'\s+','',v) for v in variants if len(re.sub(r'\s+','',v))>=3}
