"""Ambiguity-aware lookup with a transitive frozen holdout blocklist."""
from __future__ import annotations
from collections import defaultdict
from catpatch2_frozen_lookup import Hit
from catpatch3_normalize import normalize,alias_keys

class Lookup:
    def __init__(self,brands: list[dict], ambiguous: list[dict]|None=None, blocked: set[str]|None=None) -> None:
        self.blocked=set(blocked or ())
        self.alias=defaultdict(set)
        for b in brands:
            for a in b['aliases']:
                for k in alias_keys(a):self.alias[k].add(b['category'])
        for b in ambiguous or []:
            self.blocked.update(k for a in b['aliases'] for k in alias_keys(a))
        self.by_start=defaultdict(list)
        for k in self.alias:
            if len(k)>=8:self.by_start[k[:4]].append(k)

    def match(self,text: str) -> Hit:
        keys=alias_keys(text)
        if keys & self.blocked:return Hit(None,0.,'heldout_or_ambiguous')
        cats={c for k in keys for c in self.alias.get(k,())}
        if cats:return Hit(next(iter(cats)) if len(cats)==1 else None,1. if len(cats)==1 else 0.,'alias' if len(cats)==1 else 'ambiguous')
        # Retain the baseline's substantial-prefix policy with collision checks.
        k=normalize(text).replace(' ','')
        if len(k)>=8:
            for candidate in self.by_start.get(k[:4],()):
                if (candidate.startswith(k) and len(k)/len(candidate)>=.60) or (k.startswith(candidate) and len(candidate)/len(k)>=.65):
                    if candidate in self.blocked:return Hit(None,0.,'heldout_or_ambiguous')
                    cats.update(self.alias[candidate])
        return Hit(next(iter(cats)),.97,'prefix') if len(cats)==1 else Hit(None,0.,'ambiguous' if cats else 'miss')
