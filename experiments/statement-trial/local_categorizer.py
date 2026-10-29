"""CPU-only fictional TRAIN fit and exact cat-1k scoring; no test-informed tuning.

Run with Python 3.12 and scikit-learn/joblib/PyYAML installed; repository src
is added below. `train` writes a new artifact directory; `evaluate` requires its
manifest and verifies bytes before loading the locally authored joblib artifact.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import sys
import time
import warnings

for variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[variable] = '2'

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'src'))
from finlab.bench.common import DEFAULT, SEED, read, rows, sha, verify
from finlab.bench.score import summarize

DATA = Path('F:/projects/finance-models-data')
SOURCE = DATA / 'synthetic/categorizer-v4.5'
SUBSET = REPO / 'bench/subsets/cat-1k.json'
CONTRACT = 'local-cat-v45-raw-descriptor-1'


def checked(path: Path, base: Path) -> Path:
    resolved = path.resolve()
    if 'private' in str(path).casefold() or not resolved.is_relative_to(base.resolve()):
        raise ValueError('path outside allowed fictional/artifact root')
    if 'private' in str(resolved).casefold():
        raise ValueError('private path forbidden')
    return resolved


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def cohort() -> list[dict]:
    verify(DEFAULT)
    subset = read(SUBSET)
    if sha(DEFAULT / 'cat.jsonl') != subset['parent_sha256']:
        raise ValueError('subset parent mismatch')
    ids = subset['ids']
    if len(ids) != 1000 or len(set(ids)) != 1000:
        raise ValueError('expected exactly 1000 unique IDs')
    selected = {r['id']: r for r in rows(DEFAULT / 'cat.jsonl') if r['id'] in set(ids)}
    if set(selected) != set(ids):
        raise ValueError('missing benchmark rows')
    return [selected[k] for k in ids]


def source_rows(split: str, release: dict):
    paths = sorted((SOURCE / 'data' / split).glob('*.jsonl'))
    expected = {k for k in release['shards'] if k.startswith(split + '/')}
    if {split + '/' + p.name for p in paths} != expected:
        raise ValueError('shard inventory mismatch')
    for path in paths:
        path = checked(path, SOURCE)
        if sha(path) != release['shards'][split + '/' + path.name]:
            raise ValueError('source shard hash mismatch')
        yield from rows(path)


def keys(row: dict) -> set[tuple[str, str]]:
    result = {(k, str(v)) for k, v in row.get('group_ids', {}).items() if v is not None and v != ''}
    for k in ('repetition_group', 'source_id', 'place_id', 'chain_id'):
        if row.get(k) is not None and row[k] != '':
            result.add((k, str(row[k])))
    return result


def training_pool() -> tuple[list[dict], dict]:
    data = cohort()
    release = read(checked(SOURCE / 'RELEASE_READY.json', SOURCE))
    target = {r['id']: r for r in data}
    forbidden: set[tuple[str, str]] = set()
    found = set()
    for split in sorted({r['slice']['split'] for r in data}):
        for row in source_rows(split, release):
            identity = split + ':' + row['id']
            if identity in target:
                bench = target[identity]
                fields = json.loads(bench['input'])
                if row['descriptor'] != fields['descriptor'] or row['l3'] != bench['gold']['l3'] or row.get('repetition_group', row['id']) != bench['group']:
                    raise ValueError('benchmark source binding mismatch')
                forbidden.update(keys(row))
                found.add(identity)
    if found != set(target):
        raise ValueError('incomplete source binding')
    pool: list[dict] = []
    rng = random.Random(202610310)
    eligible = excluded = total = 0
    bare_ids = {r['id'].split(':', 1)[1] for r in data}
    descriptors = {json.loads(r['input'])['descriptor'].casefold() for r in data}
    for row in source_rows('train', release):
        total += 1
        if row['split'] != 'train':
            raise ValueError('non-TRAIN input')
        if row['id'] in bare_ids or keys(row) & forbidden or row['descriptor'].casefold() in descriptors:
            excluded += 1
            continue
        eligible += 1
        if len(pool) < 120000:
            pool.append(row)
        elif (index := rng.randrange(eligible)) < 120000:
            pool[index] = row
    overlap = sum(bool(keys(r) & forbidden) or r['id'] in bare_ids for r in pool)
    if overlap or not pool:
        raise ValueError('leakage or empty training pool')
    return pool, {'release': release, 'found': found, 'total': total, 'excluded': excluded, 'eligible': eligible, 'overlap': overlap}


def train(directory: Path) -> None:
    import joblib
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.multiclass import OneVsRestClassifier
    from threadpoolctl import threadpool_limits

    start = time.perf_counter()
    cpu_start = time.process_time()
    pool, provenance = training_pool()
    release, found, total, excluded, eligible, overlap = (provenance[k] for k in ('release', 'found', 'total', 'excluded', 'eligible', 'overlap'))
    taxonomy = read(SOURCE / 'contracts/taxonomy_v2.json')
    vector = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), max_features=20000, min_df=3, sublinear_tf=True, dtype=np.float32)
    model = OneVsRestClassifier(LogisticRegression(C=1, solver='liblinear', max_iter=100, tol=.01, random_state=202610279), n_jobs=1)
    fit_start = time.perf_counter()
    with threadpool_limits(limits=2), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        matrix = vector.fit_transform([r['descriptor'] for r in pool])
        model.fit(matrix, [r['l3'] for r in pool])
    bundle = {'contract': CONTRACT, 'vector': vector, 'model': model, 'l2': {k: v['l2'] for k, v in taxonomy['l3'].items()}}
    directory.mkdir(parents=True, exist_ok=False)
    artifact = directory / 'categorizer.joblib'
    joblib.dump(bundle, artifact, compress=3)
    manifest = {'contract': CONTRACT, 'model_sha256': sha(artifact), 'source_ready_sha256': sha(SOURCE / 'RELEASE_READY.json'),
                'taxonomy_sha256': sha(SOURCE / 'contracts/taxonomy_v2.json'), 'subset_sha256': sha(SUBSET),
                'scorer_sha256': sha(REPO / 'src/finlab/bench/score.py'), 'code_sha256': sha(Path(__file__)),
                'training_ids_sha256': hashlib.sha256('\n'.join(r['id'] for r in pool).encode()).hexdigest(),
                'training_shards': {k: v for k, v in release['shards'].items() if k.startswith('train/')},
                'features': 'raw descriptor only, char TF-IDF 3-5; no metadata, amounts or gold',
                'configuration': model.get_params(deep=False).__repr__(), 'train_cap': 120000, 'sample_seed': 202610310,
                'leakage': {'source_bound_bench_rows': len(found), 'train_population': total, 'excluded_rows': excluded,
                            'eligible_rows': eligible, 'sampled_rows': len(pool), 'retained_id_or_group_overlap': overlap,
                            'keys': 'all nonempty group_ids, repetition_group, source_id, place_id, chain_id; exact casefold descriptor'},
                'fit_seconds': time.perf_counter() - fit_start, 'wall_seconds': time.perf_counter() - start,
                'cpu_seconds': time.process_time() - cpu_start, 'warnings': [str(w.message) for w in caught],
                'versions': {k: importlib.metadata.version(k) for k in ('scikit-learn', 'numpy', 'scipy', 'joblib', 'threadpoolctl')},
                'python': sys.version, 'label_acceptance': release.get('review'), 'source_data_declaration': release.get('data')}
    manifest['estimated_cpu_energy_wh'] = manifest['wall_seconds'] * 65 / 3600
    manifest['energy_method'] = 'assumed 65W average CPU package during wall time; estimate, not metered; excludes setup'
    dump(directory / 'manifest.json', manifest)
    print(json.dumps(manifest), flush=True)


def evaluate(directory: Path, output: Path) -> None:
    import joblib
    from threadpoolctl import threadpool_limits
    start = time.perf_counter()
    manifest = read(directory / 'manifest.json')
    artifact = directory / 'categorizer.joblib'
    if sha(artifact) != manifest['model_sha256'] or manifest['contract'] != CONTRACT or sha(SUBSET) != manifest['subset_sha256']:
        raise ValueError('artifact/contract/subset mismatch')
    if sha(REPO / 'src/finlab/bench/score.py') != manifest['scorer_sha256']:
        raise ValueError('benchmark scorer changed since training freeze')
    for package, version in manifest['versions'].items():
        if importlib.metadata.version(package) != version:
            raise ValueError('dependency version mismatch: ' + package)
    data = cohort()
    bundle = joblib.load(artifact)  # Only this locally trained, hash-bound artifact is trusted.
    if bundle['contract'] != CONTRACT:
        raise ValueError('feature contract mismatch')
    t0 = time.perf_counter()
    with threadpool_limits(limits=2):
        predicted = bundle['model'].predict(bundle['vector'].transform([json.loads(r['input'])['descriptor'] for r in data]))
    seconds = time.perf_counter() - t0
    items = [(r, {'l3': str(p), 'l2': bundle['l2'][p]}) for r, p in zip(data, predicted)]
    result = {'model_path': str(artifact), 'model_sha256': sha(artifact), 'training': manifest,
              'subset_sha256': sha(SUBSET), 'bench_parent_sha256': sha(DEFAULT / 'cat.jsonl'),
              'bootstrap': {'seed': SEED, 'accuracy_draws': 400, 'macro_f1_draws': 200, 'cluster': 'bench row.group'},
              'all': summarize(items), 'slices': {}, 'coverage': 1.0, 'abstention_rate': 0.0,
              'policy': 'argmax, no confidence threshold; all 1000 rows scored',
              'inference_seconds': seconds, 'rows_per_second': len(data) / seconds,
              'top_error_classes': [{'gold': g, 'predicted': p, 'n': n} for (g, p), n in Counter((r['gold']['l3'], p['l3']) for r, p in items if r['gold']['l3'] != p['l3']).most_common(10)]}
    for split in sorted({r['slice']['split'] for r in data}):
        result['slices'][split] = summarize([(r, p) for r, p in items if r['slice']['split'] == split])
    result['evaluation_wall_seconds'] = time.perf_counter() - start
    result['evaluation_estimated_cpu_energy_wh'] = result['evaluation_wall_seconds'] * 65 / 3600
    result['target'] = {'l3': .79, 'point_pass': result['all']['l3_accuracy']['value'] >= .79}
    output.parent.mkdir(parents=True, exist_ok=True)
    dump(output.with_suffix('.json'), result)
    table = ['# Local v4.5 categorizer: exact cat-1k', '', '| Slice | n | L3 | 95% clustered CI | L3 macro-F1 |', '|---|---:|---:|---|---:|']
    for name, scores in [('all', result['all']), *result['slices'].items()]:
        m = scores['l3_accuracy']
        table.append(f"| {name} | {m['n']} | {m['value']:.4f} | {m['ci95'][0]:.4f}–{m['ci95'][1]:.4f} | {scores['l3_macro_f1']['value']:.4f} |")
    table.extend(['', f"Target >=0.79: {'PASS' if result['target']['point_pass'] else 'BELOW TARGET'}. Coverage 100%; abstention 0%.",
                  f"Inference {seconds:.3f}s; {result['rows_per_second']:.1f} rows/s (warm imports, vectorization + prediction).",
                  f"Artifact: `{artifact}`; SHA256 `{result['model_sha256']}`.",
                  '', 'Full provenance, leakage counts, dependencies, timing, estimated energy and top confusions are in the adjacent JSON.',
                  'One fixed fit; no holdout tuning. READY supersedes stale CATV45_NOTES: review 1.3% WRONG, 9.3% MINOR, accepted under disclosed relaxed 10% minor bar. No production or real-bank accuracy claim.'])
    output.with_suffix('.md').write_text('\n'.join(table) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('all', 'target', 'top_error_classes', 'rows_per_second')}), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('train', 'evaluate'))
    parser.add_argument('--artifact-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=REPO / 'bench/reports/local-categorizer-cat-1k')
    args = parser.parse_args()
    directory = checked(args.artifact_dir, DATA / 'models')
    if args.action == 'train':
        train(directory)
    else:
        evaluate(directory, checked(args.out, REPO / 'bench/reports'))


if __name__ == '__main__':
    main()
