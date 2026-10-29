#!/usr/bin/env python3
"""Local WORK-only held-out descriptor realism gate; aggregates to orchestrator only.

Never print scores, strings, vocabularies, account IDs or errors containing data.
The full and calibrated comparisons share a frozen, bounded classifier recipe.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import time
from typing import Any

# Bound native parallelism before importing numerical libraries.
for _name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_name] = '4'

DATA_ROOT = Path('F:/projects/finance-models-data' if os.name == 'nt' else '/mnt/f/projects/finance-models-data')
OUTPUT_ROOT = DATA_ROOT / 'synthetic/_orchestrator_only/gate4b'
VERSION = 'gate4b-ngram-3.1-1'
SEED = 4131
MAX_PER_CLASS = 16000
MAX_FEATURES = 1024
RSS_LIMIT = 3 * 1024**3


def bounded_json(path: Path, root: Path, max_bytes: int = 32 * 1024**2) -> Any:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size > max_bytes:
        raise ValueError('public_input_guard')
    return json.loads(path.read_text(encoding='utf-8'))


def keep_sample(sample: list, row: dict, seen: int, rng: random.Random) -> None:
    if len(sample) < MAX_PER_CLASS:
        sample.append(row)
    else:
        index = rng.randrange(seen)
        if index < MAX_PER_CLASS:
            sample[index] = row


def sample_sha256(rows: list[dict]) -> str:
    """Fingerprint exact classifier inputs without publishing strings or IDs."""
    digest = hashlib.sha256()
    for row in rows:
        digest.update(json.dumps([row['description'], row['group'], row['label']],
                                 ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        digest.update(b'\n')
    return digest.hexdigest()


def load_train_descriptors(root: Path) -> tuple[dict[str, list[dict]], dict]:
    """Read only plan-proven train households; bounded class-wise reservoirs."""
    from gate4_realism import jsonl
    plan = bounded_json(root / 'plan.json', root)
    specs = plan['households']
    if not isinstance(specs, list) or len(specs) > 10000:
        raise ValueError('household_count_guard')
    samples: dict[str, list[dict]] = {'full': [], 'calibrated': []}
    counts: Counter = Counter()
    rngs = {name: random.Random(SEED + i) for i, name in enumerate(samples)}
    for spec in specs:
        if spec.get('split') != 'train':
            continue
        hp = root / 'households' / spec['hid']
        if hp.is_symlink() or not hp.resolve().is_relative_to((root / 'households').resolve()):
            raise ValueError('household_path_guard')
        world = bounded_json(hp / 'world.json', root, 2 * 1024**2)
        if world.get('hid') != spec['hid']:
            raise ValueError('household_identity_guard')
        selected = {a['id'] for a in world.get('accounts', [])
                    if a.get('product') in ('credit_card', 'chequing') and a.get('currency') == 'CAD'}
        calibrated = world.get('profile_source', '').startswith('real:')
        counts['train_households'] += 1
        for raw in jsonl(hp / 'ledger.jsonl'):
            if raw.get('account') not in selected:
                continue
            description = raw.get('description') or ''
            if not isinstance(description, str) or len(description) > 4096:
                raise ValueError('descriptor_size_guard')
            row = {'description': description, 'group': 'synthetic:' + spec['hid'], 'label': 1}
            for name in ('full', 'calibrated') if calibrated else ('full',):
                counts[name + '_eligible_rows'] += 1
                keep_sample(samples[name], row, counts[name + '_eligible_rows'], rngs[name])
    return samples, dict(counts)


def classify(real: list[dict], synthetic: list[dict]) -> dict:
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import roc_auc_score
    from threadpoolctl import threadpool_limits
    from gate4_realism import auc_confidence_interval
    from smoke_common import process_rss_bytes

    rows = real + synthetic
    y = np.array([r['label'] for r in rows], dtype=np.int8)
    groups = np.array([r['group'] for r in rows])
    real_groups = sorted({r['group'] for r in real})
    syn_groups = sorted({r['group'] for r in synthetic})
    folds = min(4, len(real_groups), len(syn_groups))
    if folds < 2:
        return {'status': 'not_evaluable', 'pass': False, 'auc': None, 'auc_ci95': [None, None]}
    rng = random.Random(SEED)
    rng.shuffle(real_groups)
    rng.shuffle(syn_groups)
    fold_by_group = {group: index % folds for pool in (real_groups, syn_groups) for index, group in enumerate(pool)}
    assignment = np.array([fold_by_group[g] for g in groups])
    predictions = np.full(len(rows), np.nan)
    for fold in range(folds):
        if process_rss_bytes() > RSS_LIMIT:
            raise MemoryError('classifier_rss_guard')
        train = np.flatnonzero(assignment != fold)
        test = np.flatnonzero(assignment == fold)
        if set(groups[train]) & set(groups[test]):
            raise ValueError('group_leakage_guard')
        if len(set(y[train])) < 2 or len(set(y[test])) < 2:
            raise ValueError('class_fold_guard')
        # Vocabulary/IDF are fitted on training data in this outer fold only.
        vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(2, 5),
            min_df=2, max_features=MAX_FEATURES, sublinear_tf=True, dtype=np.float32)
        xtrain = vectorizer.fit_transform(rows[i]['description'] for i in train).toarray()
        xtest = vectorizer.transform(rows[i]['description'] for i in test).toarray()
        if xtrain.nbytes + xtest.nbytes > 256 * 1024**2 or process_rss_bytes() > RSS_LIMIT:
            raise MemoryError('classifier_matrix_guard')
        model = HistGradientBoostingClassifier(max_iter=80, learning_rate=.08,
            max_leaf_nodes=15, max_depth=6, min_samples_leaf=20, l2_regularization=1,
            class_weight='balanced', early_stopping=False, random_state=SEED)
        with threadpool_limits(limits=4):
            model.fit(xtrain, y[train])
            predictions[test] = model.predict_proba(xtest)[:, 1]
        del model, xtrain, xtest, vectorizer
    if not np.isfinite(predictions).all():
        raise ValueError('incomplete_oof_guard')
    auc = float(roc_auc_score(y, predictions))
    return {'status': 'evaluated', 'auc': auc, 'threshold': .75, 'pass': auc <= .75,
            **auc_confidence_interval(y, predictions, groups, seed=SEED + 1),
            'folds': folds, 'real_work_rows': len(real), 'synthetic_train_rows': len(synthetic),
            'real_account_groups': len(real_groups), 'synthetic_household_groups': len(syn_groups)}


def run(synthetic_root: Path, *, run_id: str | None = None) -> Path:
    """Write only aggregate JSON inside OUTPUT_ROOT; refuse duplicate run IDs."""
    from gate4_realism import load_real
    from smoke_common import sha, write, process_rss_bytes
    root = synthetic_root.resolve()
    if root.parent != (DATA_ROOT / 'synthetic').resolve() or root.name not in {
            'v3-full', 'v3.1-pilot', 'v3.1-full', 'v31-desc-train-20261026'}:
        raise ValueError('synthetic_root_guard')
    identity = run_id or root.name + '-baseline'
    if not identity or len(identity) > 80 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' + '.' for c in identity):
        raise ValueError('run_id_guard')
    output = OUTPUT_ROOT / (identity + '.json')
    # Reject redirected publication before creating anything.
    if OUTPUT_ROOT.resolve() != OUTPUT_ROOT.absolute() or OUTPUT_ROOT.is_symlink():
        raise ValueError('output_path_guard')
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise ValueError('run_already_published')
    lock = output.with_suffix('.lock')
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    start = time.monotonic()
    try:
        real_by_type, real_counts = load_real(DATA_ROOT / 'private/real-v1')
        real = []
        real_seen = 0
        rng = random.Random(SEED)
        for bucket in real_by_type.values():
            for row in bucket:
                if len(row['description']) > 4096:
                    raise ValueError('descriptor_size_guard')
                real_seen += 1
                keep_sample(real, {'description': row['description'], 'group': 'real:' + row['group'],
                                   'label': 0}, real_seen, rng)
        del real_by_type
        synthetic, counts = load_train_descriptors(root)
        results = {name: classify(real, rows) for name, rows in synthetic.items()}
        import sklearn
        report = {'schema': VERSION, 'results': results, 'counts': counts,
                  'real_work_counts': real_counts, 'real_eligible_rows': real_seen,
                  'recipe': {'seed': SEED, 'max_rows_per_class': MAX_PER_CLASS, 'max_features': MAX_FEATURES,
                    'ngrams': [2, 5], 'classifier': 'HistGradientBoostingClassifier',
                    'max_iter': 80, 'learning_rate': .08, 'max_leaf_nodes': 15, 'max_depth': 6,
                    'min_samples_leaf': 20, 'l2_regularization': 1, 'class_weight': 'balanced',
                    'early_stopping': False, 'max_threads': 4, 'rss_guard_bytes': RSS_LIMIT,
                    'split': 'synthetic train households only; outer account/household grouped folds',
                    'sampling': 'independent seeded reservoirs by comparison; no tuning'},
                  'provenance': {'synthetic_plan_sha256': sha(root / 'plan.json'),
                                 'real_sample_sha256': sample_sha256(real),
                                 'synthetic_sample_sha256': {name: sample_sha256(rows) for name, rows in synthetic.items()},
                                 'code_sha256': sha(Path(__file__)),
                                 'real_loader_sha256': sha(Path(__file__).with_name('gate4_realism.py')),
                                 'sklearn_version': sklearn.__version__},
                  'wall_seconds': time.monotonic() - start, 'final_rss_bytes': process_rss_bytes(),
                  'privacy': 'WORK rows only; aggregate outputs; no holdout evaluation or exported vocabulary'}
        write(output, report)
        return output
    except Exception as error:
        write(OUTPUT_ROOT / (identity + '.error.json'), {'status': 'error', 'exception_type': type(error).__name__})
        raise
    finally:
        lock.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic-root', type=Path, default=DATA_ROOT / 'synthetic/v3-full')
    parser.add_argument('--run-id')
    args = parser.parse_args()
    try:
        run(args.synthetic_root, run_id=args.run_id)
        # Deliberately no scores or score-dependent exit status in the shared UI.
        print(json.dumps({'status': 'complete', 'restricted_report_written': True}))
        return 0
    except KeyboardInterrupt:
        print(json.dumps({'status': 'interrupted'}))
        return 130
    except Exception as error:
        print(json.dumps({'status': 'error', 'exception_type': type(error).__name__}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
