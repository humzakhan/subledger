"""Slim household categorizer (rc1 D1): merchant-key lookup + char TF-IDF logistic regression at a fixed threshold.

Mirrors arm 'a' of experiments/v5/realfull_cat.py (Models + predict) with no e5 encoder and no per-row vector dependence,
so it scores unseen rows. Pickled by reference (module name `household_cat`); keep this file importable beside the pickle.
Rows need id, raw_description, mk2, gold (fit only).
"""
from __future__ import annotations

from collections import defaultdict

THRESHOLD = .95


class HouseholdCat:
    version = 'household-cat-1'

    def __init__(self, train: list[dict], threshold: float = THRESHOLD):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        hist = defaultdict(set)
        for r in train:
            hist[r['mk2']].add(r['gold'])
        self.threshold = threshold
        self.lookup = {k: next(iter(v)) for k, v in hist.items() if len(v) == 1}
        self.conflict = set(k for k, v in hist.items() if len(v) > 1)
        y = [r['gold'] for r in train]
        self.single = y[0] if len(set(y)) == 1 else None
        self.tf = self.lr = None
        if self.single is None:
            self.tf = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, max_features=20000)
            x = self.tf.fit_transform([r['raw_description'].lower() for r in train])
            self.lr = LogisticRegression(C=4., max_iter=2000).fit(x, y)

    def predict(self, rows: list[dict]) -> list[dict]:
        """Per row: label (None = abstain), confidence, source (conflict | lookup | model | below), seen."""
        pt = self.lr.predict_proba(self.tf.transform([r['raw_description'].lower() for r in rows])) if self.single is None else None
        out = []
        for i, r in enumerate(rows):
            k = r['mk2']
            seen = k in self.lookup or k in self.conflict
            if k in self.conflict:
                out.append({'label': None, 'conf': 0., 'source': 'conflict', 'seen': seen})
            elif k in self.lookup:
                out.append({'label': self.lookup[k], 'conf': 2., 'source': 'lookup', 'seen': seen})
            else:
                if pt is None:
                    label, conf = self.single, 1.
                else:
                    j = int(pt[i].argmax()); label, conf = self.lr.classes_[j], float(pt[i][j])
                ok = conf >= self.threshold
                out.append({'label': label if ok else None, 'conf': conf, 'source': 'model' if ok else 'below', 'seen': seen})
        return out
