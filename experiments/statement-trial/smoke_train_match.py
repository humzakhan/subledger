"""Public pilot matcher; only inference-visible pair fields become features."""
from __future__ import annotations

import time
import argparse
import json
import os
import socket
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import precision_recall_fscore_support

from smoke_common import write, sha
from matcher_contract import features, PairGuard, VERSION


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, default=Path('/mnt/f/projects/finance-models-data/synthetic/v3-pilot'))
    args = parser.parse_args()
    root = args.data_root.resolve()
    if not root.is_relative_to(Path('/mnt/f/projects/finance-models-data/synthetic')) or root.name.startswith('v3-pilot.before-world'):
        raise ValueError('matcher training/output must use a writable public data root')
    def load(split: str) -> list[dict]:
        path = root / 'tasks/matcher' / (split + '.jsonl')
        if path.resolve() != path or path.stat().st_size > 250_000_000:
            raise ValueError('matcher input file boundary')
        result = []
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                if len(line) > 2_000_000 or len(result) >= 300_000:
                    raise ValueError('matcher input resource bound')
                result.append(json.loads(line))
        return result
    start = time.monotonic()
    splits = {s: load(s) for s in ('train', 'val', 'test', 'ood_test')}
    guard = PairGuard()
    for data in splits.values():
        for r in data:
            if r['label'] == 'positive':
                guard.add_link(r['left'], r['right'])
    for data in splits.values():
        for r in data:
            if r['label'] == 'negative' and r['negative_hardness'] == 'hard' and abs(features(r)['calendar_day_lag']) > 10:
                raise ValueError('hard-negative date gap exceeds ten days')
            if not guard.accept(r['left'], r['right'], r['label']):
                raise ValueError('deduplicated matcher tasks contain repeated pair')
    train = splits['train']
    dictionaries = [features(r) for r in train]
    vectorizer = DictVectorizer(sparse=False)
    x = vectorizer.fit_transform(dictionaries)
    y = np.array([r['label'] == 'positive' for r in train])
    model = LGBMClassifier(n_estimators=160, learning_rate=0.05, num_leaves=15, max_depth=6,
                           min_child_samples=12, n_jobs=2, random_state=128, verbosity=-1,
                           class_weight='balanced')
    model.fit(x, y)
    report = {'model': 'LightGBM engineered pair features; train-only balanced class weights; fixed probability threshold 0.5',
              'contract': VERSION, 'train_n': len(train), 'conflicting_train_feature_signatures': 0,
              'notes': ['Business-day lag uses the Canadian bank calendar; calendar-day lag is separately visible.',
                        'IDs, labels, reasons, hardness and link_id are excluded from model inputs.',
                        'Raw row/account IDs are not learned; account equality, account types and signed directions are features.',
                        'Case groups pair each positive scenario with its sampled negatives; negative-type FPR is also reported separately.',
                        'Linked FX, partial refunds, delayed payments and repeated-amount candidates are included; ambiguous negatives remain excluded.'],
              'guards': {'pair_label_conflicts': 0, 'feature_label_conflicts': 0, 'duplicate_pairs': 0}, 'splits': {}}
    for split in ('val', 'test', 'ood_test'):
        data = splits[split]
        target = np.array([r['label'] == 'positive' for r in data])
        pred = model.predict_proba(vectorizer.transform([features(r) for r in data]))[:, 1] >= 0.5
        precision, recall, f1, _ = precision_recall_fscore_support(target, pred, average='binary', zero_division=0)
        hard = np.array([r['label'] == 'negative' and r['negative_hardness'] == 'hard' for r in data])
        report['splits'][split] = {'n': len(data), 'precision': float(precision), 'recall': float(recall), 'f1': float(f1),
                                 'hard_negative_n': int(hard.sum()),
                                 'hard_negative_false_positive_rate': float(pred[hard].mean()) if hard.any() else None,
                                 'tp': int((pred & target).sum()), 'fp': int((pred & ~target).sum()),
                                 'fn': int((~pred & target).sum())}
        report['splits'][split]['by_case_type'] = {}
        for case in sorted({r.get('case_type', 'ordinary_transfer') for r in data}):
            mask = np.array([r.get('case_type', 'ordinary_transfer') == case for r in data])
            p, rec, score, _ = precision_recall_fscore_support(target[mask], pred[mask], average='binary', zero_division=0)
            hm = hard & mask
            report['splits'][split]['by_case_type'][case] = {
                'n': int(mask.sum()), 'positive_n': int((target & mask).sum()),
                'precision': float(p), 'recall': float(rec), 'f1': float(score),
                'hard_negative_n': int(hm.sum()),
                'hard_negative_false_positive_rate': float(pred[hm].mean()) if hm.any() else None}
        report['splits'][split]['by_negative_type'] = {}
        for case in sorted({r.get('negative_case_type') for r in data if r.get('negative_case_type')}):
            mask = hard & np.array([r.get('negative_case_type') == case for r in data])
            report['splits'][split]['by_negative_type'][case] = {
                'hard_negative_n': int(mask.sum()),
                'false_positive_rate': float(pred[mask].mean()) if mask.any() else None}
    report.update(wall_seconds=time.monotonic() - start, provenance={
        'contract': VERSION,
        'inputs': {s: sha(root / 'tasks/matcher' / (s + '.jsonl')) for s in splits},
        'code_sha256': {Path(__file__).name: sha(Path(__file__))},
        'offline': {'HF_HUB_OFFLINE': os.environ.get('HF_HUB_OFFLINE'),
                    'TRANSFORMERS_OFFLINE': os.environ.get('TRANSFORMERS_OFFLINE'),
                    'network_namespace': os.readlink('/proc/self/ns/net'),
                    'interfaces': [name for _, name in socket.if_nameindex()]}})
    import joblib
    artifact = root / 'models/matcher-v6.joblib'
    artifact.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({'model': model, 'vectorizer': vectorizer, 'contract': VERSION}, artifact)
    report['model_artifact'] = {'path': str(artifact), 'sha256': sha(artifact)}
    report['provenance']['code_sha256']['matcher_contract.py'] = sha(Path(__file__).parent / 'matcher_contract.py')
    write(root / 'reports/smoke_match.json', report)
    print(json.dumps({'train_n': len(train), 'splits': report['splits']}), flush=True)


if __name__ == '__main__':
    main()
