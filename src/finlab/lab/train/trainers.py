"""Local weighted estimators. Imports are lazy; no network or shared caches."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]

def matcher_contract() -> Any:
    folder = REPO / 'experiments/statement-trial'
    if str(folder) not in sys.path:
        sys.path.insert(0,str(folder))
    import matcher_contract as contract
    return contract

class Trainer:
    def __init__(self, name: str, params: dict, seed: int):
        self.name, self.params, self.seed = name, params, seed

    def encode(self, rows: list[dict], *, fit: bool = False) -> Any:
        if self.name == 'tfidf':
            texts = [r['raw_description'] for r in rows]
            return self.vector.fit_transform(texts) if fit else self.vector.transform(texts)
        if self.name == 'lightgbm':
            values = [matcher_contract().features(r) for r in rows]
            return self.vector.fit_transform(values) if fit else self.vector.transform(values)
        # Adapted from catpatch3_model.Encoder: frozen local masked mean + L2,
        # query prefix, max_length=64; no descriptor caches or fixed legacy roots.
        import numpy as np
        import torch
        from transformers import AutoTokenizer, AutoModel
        torch.set_num_threads(2)
        path = self.params['encoder_path']
        if not hasattr(self,'_encoder'):
            self._tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
            self._encoder = AutoModel.from_pretrained(path, local_files_only=True, trust_remote_code=False).eval()
        tokenizer, encoder = self._tokenizer, self._encoder
        chunks = []
        with torch.inference_mode():
            for offset in range(0,len(rows),64):
                batch = tokenizer(['query: '+r['raw_description'] for r in rows[offset:offset+64]],padding=True,truncation=True,max_length=64,return_tensors='pt')
                out = encoder(**batch).last_hidden_state
                mask = batch['attention_mask'].unsqueeze(-1).to(out.dtype)
                chunks.append(torch.nn.functional.normalize((out*mask).sum(1)/mask.sum(1).clamp_min(1),dim=1).numpy())
        return np.concatenate(chunks)

    def fit(self, rows: list[dict], weights: list[float]) -> None:
        from sklearn.linear_model import LogisticRegression
        if self.name == 'tfidf':
            # Adapted from local_categorizer.py, character TF-IDF + logistic.
            from sklearn.feature_extraction.text import TfidfVectorizer
            self.vector = TfidfVectorizer(analyzer='char',ngram_range=(3,5),max_features=self.params.get('max_features',20000),sublinear_tf=True)
        if self.name == 'lightgbm':
            # Adapted from smoke_train_match.py; preserve matcher-pairs-6 features.
            from sklearn.feature_extraction import DictVectorizer
            from lightgbm import LGBMClassifier
            self.vector = DictVectorizer(sparse=False)
            contract = matcher_contract(); guard = contract.PairGuard()
            for r in rows:
                if r['label'] == 'positive': guard.add_link(r['left'],r['right'])
            for r in rows:
                if r['label']=='negative' and r.get('negative_hardness')=='hard' and abs(contract.features(r)['calendar_day_lag'])>10:
                    raise ValueError('hard_negative_lag')
                if not guard.accept(r['left'],r['right'],r['label']):
                    raise ValueError('duplicate_matcher_pair')
            self.model = LGBMClassifier(n_estimators=self.params.get('n_estimators',160),learning_rate=.05,num_leaves=15,max_depth=6,min_child_samples=12,n_jobs=2,random_state=self.seed,verbosity=-1,class_weight='balanced')
            labels = [r['label'] == 'positive' for r in rows]
        else:
            self.model = LogisticRegression(C=self.params.get('C',1),max_iter=self.params.get('max_iter',200),random_state=self.seed)
            labels = [r['gold'] for r in rows]
        self.model.fit(self.encode(rows,fit=True),labels,sample_weight=weights)

    def predict(self, rows: list[dict]) -> list[dict]:
        if not rows: return []
        probabilities = self.model.predict_proba(self.encode(rows))
        threshold = self.params.get('threshold',.5)
        result = []
        for row, probs in zip(rows,probabilities):
            index = int(probs.argmax()); confidence = float(probs[index])
            if self.name == 'lightgbm':
                positive = float(probs[list(self.model.classes_).index(True)])
                result.append({'pair_id':row['pair_id'],'label':positive >= threshold,'confidence':positive})
            else:
                result.append({'txn_id':row['txn_id'],'category':str(self.model.classes_[index]) if confidence >= threshold else None,'confidence':confidence})
        return result

    def __getstate__(self) -> dict:
        return {k:v for k,v in self.__dict__.items() if k not in {'_encoder','_tokenizer'}}

    def __call__(self, row: dict) -> dict:
        return self.predict([row])[0]
