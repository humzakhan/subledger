"""Public pilot categorizer: frozen character TF-IDF plus available amount/account features."""
from __future__ import annotations

import time
import json
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
import numpy as np
import joblib
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.exceptions import ConvergenceWarning

from smoke_common import provenance, rows, sha, write


def features(row: dict) -> dict:
    return {key: row[key] for key in ('amount_sign', 'amount_bucket', 'account_type')}


def metrics(y: np.ndarray, predicted: np.ndarray, mask: np.ndarray) -> dict:
    if not mask.any():
        return {'n': 0, 'macro_f1': None, 'accuracy': None}
    return {'n': int(mask.sum()), 'macro_f1': float(f1_score(y[mask], predicted[mask], average='macro', zero_division=0)),
            'accuracy': float(accuracy_score(y[mask], predicted[mask]))}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path, default=Path('/mnt/f/projects/finance-models-data/synthetic/v3-pilot'))
    parser.add_argument('--save', type=Path, help='optional path for the fitted categorizer joblib bundle')
    args = parser.parse_args()
    root = args.data_root.resolve()
    if root.parent != Path('/mnt/f/projects/finance-models-data/synthetic') or root.name.startswith('v3-pilot.before-world'):
        raise ValueError('categorizer requires a writable public data root')
    start = time.monotonic()
    train = rows('categorizer', 'train', root)
    text = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), min_df=2, max_features=30000, sublinear_tf=True)
    context = DictVectorizer()
    x = hstack([text.fit_transform([r['descriptor'] for r in train]), context.fit_transform([features(r) for r in train])]).tocsr()
    model = LogisticRegression(solver='saga', max_iter=150, tol=1e-3, random_state=128, C=4)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', ConvergenceWarning)
        model.fit(x, [r['label'] for r in train])
    report = {'model': 'character TF-IDF (3-5) + amount_sign/amount_bucket/account_type; logistic regression',
              'train_n': len(train), 'train_categories': sorted(model.classes_.tolist()),
              'notes': ['Raw amounts are absent from public categorizer tasks; supplied sign and bucket used.',
                        'Macro-F1 uses the union of target/predicted categories in each reported slice.'],
              'warnings': [str(w.message) for w in caught], 'splits': {}}
    for split in ('val', 'test', 'ood_test'):
        data = rows('categorizer', split, root)
        xx = hstack([text.transform([r['descriptor'] for r in data]), context.transform([features(r) for r in data])]).tocsr()
        y, predicted = np.array([r['label'] for r in data]), model.predict(xx)
        seen = np.array([r['descriptor_seen_in_train'] for r in data], dtype=bool)
        heldout = np.array([r['merchant_holdout'] for r in data], dtype=bool)
        report['splits'][split] = {name: metrics(y, predicted, mask) for name, mask in
            [('all', np.ones(len(y), dtype=bool)), ('descriptor_seen_in_train_true', seen),
             ('descriptor_seen_in_train_false', ~seen), ('heldout_merchant', heldout)]}
    report.update(wall_seconds=time.monotonic() - start, provenance=provenance('categorizer', ('train', 'val', 'test', 'ood_test'), root))

    if args.save is not None:
        save_path = args.save.expanduser().resolve()
        save_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = save_path.with_name(save_path.name + '.tmp')
        labels = [str(label) for label in model.classes_]
        bundle = {
            'contract': 'categorizer-v1',
            'model': model,
            'text_vectorizer': text,
            'context_vectorizer': context,
            'label_map': {
                'label_to_index': {label: index for index, label in enumerate(labels)},
                'index_to_label': {index: label for index, label in enumerate(labels)},
            },
        }
        try:
            joblib.dump(bundle, temp_path, compress=3)
            temp_path.replace(save_path)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
        report['model_artifact'] = {
            'path': str(save_path), 'sha256': sha(save_path),
            'contract': bundle['contract'],
        }
    write(root / 'reports/smoke_cat.json', report)
    print(json.dumps({'train_n': len(train), 'splits': report['splits'],
                      'model_artifact': report.get('model_artifact')}), flush=True)


if __name__ == '__main__':
    main()
