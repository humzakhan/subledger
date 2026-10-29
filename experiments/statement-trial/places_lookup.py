"""Offline bounded SQLite place lookup; exact place and chain results stay distinct."""
from __future__ import annotations
import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, asdict
from pathlib import Path
from rapidfuzz.fuzz import ratio
from normalize import repair

VERSION = 'places-lookup-1'

def norm_key(text: str) -> str:
    if len(text)>8192: raise ValueError('name/descriptor length bound')
    text=repair(text).casefold()
    text=''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c))
    text=re.sub(r"['’`ʼ]",'',text)
    text=re.sub(r'&|\band\b|\bet\b',' and ',text)
    return ' '.join(re.sub(r'[^\w\s]',' ',text).split())

def descriptor_key(text: str) -> str:
    # Adopt the existing normalizer's prefix/store-no rules while preserving
    # numeric business names (e.g. 7-Eleven, 99 Ranch) and all city names.
    text=repair(text)
    text=re.sub(r'^(?:(?:purchase|pos|debit|refund|credit|recurring)\s+)+','',text,flags=re.I)
    text=re.sub(r'^(?:paypal\s*(?:inst\s+xfer\s*)?\*?\s*|pp\s*\*\s*|sq\s*\*\s*|tst\s*\*\s*|sp\s+|doordash\s*\*\s*|uber\s*eats\s*\*\s*)+','',text,flags=re.I)
    text=re.sub(r'\b(?:store|loc(?:ation)?)\s*#?\s*\d+\b|#\s*\d+\b',' ',text,flags=re.I)
    return norm_key(text)

@dataclass(frozen=True)
class Hit:
    """Confidence is name similarity, not a posterior or tax/evidence certainty."""
    place_id: int|None
    source_id: str|None
    name: str|None
    l3: str|None
    confidence: float
    margin: float
    reason: str
    candidates: int
    top1_id: int|None
    top1_l3: str|None

class PlacesLookup:
    def __init__(self, path: Path, threshold: float|None=None, margin: float|None=None, *, control: bool=False, use_native_cache: bool=True) -> None:
        actual=path.resolve();cache_file=path.with_suffix('.cache.json')
        if use_native_cache and cache_file.exists():
            info=json.loads(cache_file.read_text())
            approved=Path('/home/humza/tickmark-train/places-build/places_v1.sqlite')
            if info.get('canonical_path')!=str(actual) or info.get('native_path')!=str(approved):
                raise ValueError('unexpected native cache location')
            def identity(p: Path) -> list[int]:
                s=p.stat();return [s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino,s.st_dev]
            if identity(actual)!=info['canonical_identity'] or identity(approved)!=info['native_identity']:
                raise ValueError('native cache snapshot changed; rebuild cache explicitly')
            if info['canonical_sha256']!=info['native_sha256']:raise ValueError('cache hash mismatch')
            actual=approved
        self.storage_path=actual
        self.db=sqlite3.connect(actual.as_uri()+'?mode=ro',uri=True)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA query_only=ON')
        calibration=path.with_suffix('.lookup.json')
        settings=json.loads(calibration.read_text()) if calibration.exists() else {}
        self.threshold=float(settings.get('threshold',.95) if threshold is None else threshold)
        self.margin=float(settings.get('margin',.06) if margin is None else margin)
        if not (0<=self.threshold<=1.01 and 0<=self.margin<=1): raise ValueError('invalid lookup calibration')
        self.control=control
        self.city_regions={}
        # Locality vocabulary is source metadata, not calibration/test labels.
        for i,r in enumerate(self.db.execute('SELECT city_key, region_key FROM localities')):
            if i>=1_000_000:
                self.db.close()
                raise ValueError('locality vocabulary resource bound')
            self.city_regions.setdefault(r[1],set()).add(r[0])
        self.regions=set(self.city_regions)

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> PlacesLookup: return self
    def __exit__(self,*args: object) -> None: self.close()

    def parse(self, descriptor: str) -> tuple[str,str,str]:
        key=descriptor_key(descriptor); words=key.split(); city=''; region=''
        # Split suffix only when both region and the longest source-known city
        # are observed. Region-only suffix is weak; do not strip a merchant token.
        for n in (2,1):
            if len(words)>n and (r:=' '.join(words[-n:])) in self.regions:
                for size in range(min(8,len(words)-n-1),0,-1):
                    c=' '.join(words[-n-size:-n])
                    if c in self.city_regions[r]:
                        return ' '.join(words[:-n-size]),c,r
        return key,city,region

    def candidates(self, descriptor: str) -> list[tuple[float,sqlite3.Row]]:
        name,city,region=self.parse(descriptor)
        tokens=[t for t in name.split() if len(t)>=2][:12]
        if not tokens: return []
        # Quote FTS tokens as literals. Limit query breadth and VM steps even for
        # generic names; over-broad searches fail closed, never partial winners.
        tokens=[re.sub(r'[^\w]','',t) for t in tokens]
        expr=' AND '.join('"'+t+'"'+('*' if i==len(tokens)-1 and len(t)>=3 else '') for i,t in enumerate(tokens))
        query='norm_key : ('+expr+')'
        if city: query+=' AND city_key : "'+city+'"'
        if region: query+=' AND region_key : "'+region+'"'
        params=[query]
        excluded=' AND p.control_holdout=0' if self.control else ''
        sql='''SELECT p.* FROM place_fts f JOIN places p ON p.id=f.rowid
               WHERE place_fts MATCH ?'''+excluded+' LIMIT 129'
        steps=0
        def bound() -> int:
            nonlocal steps
            steps+=1
            return int(steps>200)  # 200k VM operations per candidate query
        self.db.set_progress_handler(bound,1000)
        try:
            rows=self.db.execute(sql,params).fetchall()
        except sqlite3.OperationalError as exc:
            if 'interrupted' not in str(exc): raise
            if steps<=200:raise KeyboardInterrupt('lookup interrupted externally') from exc
            return []
        finally:
            self.db.set_progress_handler(None,0)
        if len(rows)>128: return []
        scored=[]
        for row in rows:
            aliases=[row['norm_key']]+json.loads(row['alt_norm_keys'])
            score=max(ratio(name,a)/100 for a in aliases)
            # Meaningful long prefixes cover statement truncation, with no
            # location-derived label bonus. Identical branches keep zero margin.
            for a in aliases:
                if len(name)>=12 and a.startswith(name) and len(name)/max(1,len(a))>=.5:
                    score=max(score,.96)
            scored.append((score,row))
        return sorted(scored,key=lambda x:(-x[0],x[1]['id']))

    def match(self, descriptor: str) -> Hit:
        rows=self.candidates(descriptor)
        if not rows: return Hit(None,None,None,None,0.,0.,'no_bounded_candidates',0,None,None)
        score,row=rows[0]; margin=score-(rows[1][0] if len(rows)>1 else 0.)
        reason='matched'
        if row['l3']=='unmapped': reason='unmapped_category'
        elif row['category_disagreement']: reason='source_category_disagreement'
        elif score<self.threshold: reason='low_score'
        elif margin<self.margin: reason='ambiguous_place'
        accepted=reason=='matched'
        return Hit(row['id'] if accepted else None,row['source_id'] if accepted else None,
          row['name'] if accepted else None,row['l3'] if accepted else None,score,margin,reason,len(rows),row['id'],row['l3'])

    def chain(self, descriptor: str) -> dict|None:
        """Category-only alias knowledge; never presented as an exact place."""
        key,_,_=self.parse(descriptor)
        rows=self.db.execute('SELECT * FROM chains WHERE norm_key=? LIMIT 32',(key,)).fetchall()
        categories={r['legacy_category'] for r in rows}
        if len(categories)!=1:return None
        return {'kind':'chain_category_only','legacy_category':next(iter(categories)),
                'name':rows[0]['name'],'license':rows[0]['license'],'exact_place':False}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('database',type=Path);parser.add_argument('descriptor')
    args=parser.parse_args()
    with PlacesLookup(args.database) as lookup:
        print(json.dumps(asdict(lookup.match(args.descriptor)),ensure_ascii=False))
