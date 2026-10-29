"""Conservative public brand lookup; collisions never choose an arbitrary label."""
from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict
from normalize import normalize, compact

@dataclass(frozen=True)
class Hit:
    category: str | None
    confidence: float
    method: str

class Lookup:
    def __init__(self, brands: list[dict], ambiguous: list[dict] | None = None) -> None:
        self.blocked={compact(a) for b in (ambiguous or []) for a in b['aliases']}
        self.exact: dict[str,set[str]]=defaultdict(set)
        self.alias: dict[str,set[str]]=defaultdict(set)
        for b in brands:
            self.exact[normalize(b['name'])].add(b['category'])
            for name in b['aliases']:
                k=compact(name)
                if k:self.alias[k].add(b['category'])
        self.by_start: dict[str,list[str]]=defaultdict(list)
        for k in self.alias:
            if len(k)>=8:self.by_start[k[:4]].append(k)

    def match(self, text: str) -> Hit:
        norm=normalize(text); key=norm.replace(' ','')
        if key in self.blocked:return Hit(None,0.,'ambiguous')
        labels=self.exact.get(norm)
        if labels is not None:
            return Hit(next(iter(labels)) if len(labels)==1 else None,1.0 if len(labels)==1 else 0.,'exact' if len(labels)==1 else 'ambiguous')
        labels=self.alias.get(key)
        if labels is not None:
            return Hit(next(iter(labels)) if len(labels)==1 else None,.99 if len(labels)==1 else 0.,'alias' if len(labels)==1 else 'ambiguous')
        labels=set()
        if len(key)>=8:
            for candidate in self.by_start.get(key[:4],[]):
                # Only bounded trailing wrappers or substantial truncation; no fuzzy edit distance.
                if (candidate.startswith(key) and len(key)/len(candidate)>=.60) or (key.startswith(candidate) and len(candidate)/len(key)>=.65):
                    labels.update(self.alias[candidate])
        if len(labels)==1:return Hit(next(iter(labels)),.97,'prefix')
        return Hit(None,0.,'ambiguous' if labels else 'miss')
