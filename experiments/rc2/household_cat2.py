"""Slim household categorizer rc2: real lookup -> gated synthetic key lookup -> optional places tier -> TF-IDF LR at a frozen threshold.

Pickled by reference (module `household_cat2`); keep importable beside the pickle. Rows need id, raw_description, mk2.
The places tier reads `places_table` (mk2 -> (category, score)) for keys known at fit time and an optional runtime callable
`places_fn(mk2, raw_description) -> (category, score)` set after load (the places database is not part of the artifact).
Private (D-009): the lookup tables are derived from real household rows.
"""
from __future__ import annotations


class HouseholdCat2:
    version = 'household-cat-2'

    def __init__(self, model, syn_lookup: dict, allow_syn: set, places_table: dict, allow_pl: set, s: float, t: float, arm: str, cfg: tuple):
        self.lookup, self.conflict, self.tf, self.lr = model.lookup, model.conflict, model.tf, model.lr
        self.syn_lookup, self.allow_syn = syn_lookup, set(allow_syn)
        self.places_table, self.allow_pl, self.s, self.t = places_table, set(allow_pl), s, t
        self.arm, self.cfg = arm, cfg
        self.places_fn = None

    def __getstate__(self):
        d = dict(self.__dict__); d['places_fn'] = None
        return d

    def predict(self, rows: list[dict]) -> list[dict]:
        p = self.lr.predict_proba(self.tf.transform([r['raw_description'].lower() for r in rows]))
        out = []
        for i, r in enumerate(rows):
            k = r['mk2']
            seen = k in self.lookup or k in self.conflict
            if k in self.conflict:
                out.append({'label': None, 'conf': 0., 'source': 'conflict', 'seen': seen}); continue
            if k in self.lookup:
                out.append({'label': self.lookup[k], 'conf': 2., 'source': 'lookup', 'seen': seen}); continue
            sy = self.syn_lookup.get(k)
            if sy is not None and sy in self.allow_syn:
                out.append({'label': sy, 'conf': 1.5, 'source': 'synthetic_key', 'seen': seen}); continue
            if self.allow_pl:
                cat, sc = self.places_table.get(k, (None, 0.))
                if cat is None and self.places_fn:
                    cat, sc = self.places_fn(k, r['raw_description'])
                if cat in self.allow_pl and sc >= self.s:
                    out.append({'label': cat, 'conf': 1.2, 'source': 'places', 'seen': seen}); continue
            j = int(p[i].argmax()); label, conf = str(self.lr.classes_[j]), float(p[i][j])
            ok = conf >= self.t
            out.append({'label': label if ok else None, 'conf': conf, 'source': 'model' if ok else 'below', 'seen': seen})
        return out
