"""Desktop-only fictional SFT extension; no inference, private reads or uploads.

Run with the cached research Python environment, PYTHONPATH=src, and --tokenizer
pointing to its local 4B tokenizer. Output is exclusive and never overwrites v4.
The benchmark scores one {l2,l3} object; batching wraps those identical objects
in an ordered JSON array paired with an ordered array of benchmark input objects.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import unicodedata

from finlab.bench.common import read, rows, sha, dump, write_rows, REPO
from finlab.bench.run import messages

SYNTH = Path('F:/projects/finance-models-data/synthetic')
BENCH = Path('F:/projects/finance-models-data/bench/bench-v1')
FIELDS = ('descriptor', 'amount', 'currency', 'sign', 'date', 'account_type', 'country', 'language')
SEED = 20261029


def safe(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    if 'private' in str(path).casefold() or 'private' in str(resolved).casefold():
        raise ValueError('private input forbidden')
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('input outside allowlist')
    return resolved


def norm(value: object) -> str:
    return ' '.join(unicodedata.normalize('NFKC', str(value)).casefold().split())


def keys(row: dict) -> set[str]:
    result = {'id:' + row['id'], 'descriptor:' + norm(row['descriptor'])}
    for field in ('repetition_group', 'merchant_name', 'source_id', 'place_id', 'chain_id', 'audit_identity'):
        if row.get(field) is not None:
            result.add(field + ':' + norm(row[field]))
    # Business and normalized_name are aliases of the same payee identity.
    for field, value in row.get('group_ids', {}).items():
        if value is not None:
            result.add(('payee' if field in ('business', 'normalized_name') else field) + ':' + norm(value))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tokenizer', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=SYNTH / 'llm-v5-cat-sft')
    args = parser.parse_args()
    output = safe(args.output, SYNTH)
    if output.exists():
        raise ValueError('output already exists')
    cat = safe(SYNTH / 'categorizer-v4.5', SYNTH)
    original = safe(SYNTH / 'llm-v4-full', SYNTH)
    inputs: dict[str, str] = {}

    def bind(path: Path, root: Path) -> Path:
        path = safe(path, root)
        inputs[str(path)] = sha(path)
        return path

    cat_ready = read(bind(cat / 'RELEASE_READY.json', SYNTH))
    ready = read(bind(original / 'RELEASE_READY.json', SYNTH))
    if ready['status'] != 'READY' or cat_ready['status'] != 'READY':
        raise ValueError('READY required')
    old_manifest = read(bind(original / 'export/manifest.json', SYNTH))
    bind(original / 'splits.json', SYNTH)
    pack = read(bind(BENCH / 'prompt.json', BENCH))
    for name in ('run.py', 'common.py', 'score.py', 'freeze.py'):
        bind(REPO / 'src/finlab/bench' / name, REPO)
    subset = read(bind(REPO / 'bench/subsets/cat-1k.json', REPO))
    bench_path = bind(BENCH / 'cat.jsonl', BENCH)
    if sha(bench_path) != subset['parent_sha256']:
        raise ValueError('benchmark parent hash mismatch')
    scored = {r['id']: r for r in rows(bench_path) if r['id'] in set(subset['ids'])}
    if len(scored) != 1000:
        raise ValueError('expected all 1000 scored IDs')
    banned: set[str] = set()
    matched: set[str] = set()
    shards = sorted((cat / 'data').glob('*/*.jsonl'))
    for path in shards:
        bind(path, SYNTH)
        relative = path.relative_to(cat / 'data').as_posix()
        if sha(path) != cat_ready['shards'][relative]:
            raise ValueError('categorizer shard hash mismatch')
        if path.parent.name in ('train', 'val'):
            continue
        for row in rows(path):
            identity = path.parent.name + ':' + row['id']
            if identity in scored:
                if json.loads(scored[identity]['input']) != {k: row.get(k) for k in FIELDS}:
                    raise ValueError('benchmark source binding mismatch')
                matched.add(identity)
                banned.update(keys(row))
    if matched != set(scored):
        raise ValueError('missing scored source identities')
    # Connected closure covers aliases shared through intermediary source rows.
    passes = 0
    while True:
        before = len(banned)
        for path in shards:
            for row in rows(path):
                identity_keys = keys(row)
                if identity_keys & banned:
                    banned.update(identity_keys)
        passes += 1
        print('identity closure', passes, len(banned), flush=True)
        if len(banned) == before:
            break
        if passes >= 12:
            raise ValueError('identity closure did not converge')

    samples: dict[str, list[dict]] = {}
    exclusions: dict[str, dict] = {}
    for split, target in (('train', 6000), ('val', 748)):
        rng = random.Random(SEED + (split == 'val'))
        selected: list[dict] = []
        eligible = excluded = 0
        for path in shards:
            if path.parent.name != split:
                continue
            for row in rows(path):
                if row['split'] != split:
                    raise ValueError('split mismatch')
                if keys(row) & banned:
                    excluded += 1
                    continue
                eligible += 1
                index = rng.randrange(eligible)
                if len(selected) < target:
                    selected.append(row)
                elif index < target:
                    selected[index] = row
        if len(selected) != target:
            raise ValueError(f'insufficient eligible {split}: {eligible}')
        rng.shuffle(selected)
        samples[split] = selected
        exclusions[split] = {'eligible': eligible, 'excluded': excluded}
    train_keys = set().union(*(keys(r) for r in samples['train']))
    # Preserve val identity split; remove any conservative alias/descriptor collision.
    samples['val'] = [r for r in samples['val'] if not keys(r) & train_keys]
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    tokenizer_hashes = {p.name: sha(p) for p in args.tokenizer.iterdir() if p.is_file()}
    taxonomy = json.loads(pack['cat_system'].split('\n', 1)[1])

    def length(item: dict) -> int:
        encoded = tokenizer.apply_chat_template(item['messages'], tokenize=True,
                                               add_generation_prompt=False, enable_thinking=False)
        return len(encoded['input_ids'] if hasattr(encoded, 'keys') else encoded)

    records: dict[str, list[dict]] = {}
    summaries: dict[str, dict] = {}
    sidecars: dict[str, list[dict]] = {}
    preview = []
    for split in ('train', 'val'):
        added = []
        provenance = []
        lengths = []
        for start in range(0, len(samples[split]) - 3, 4):
            batch = samples[split][start:start + 4]
            for row in batch:
                if row['l3'] not in taxonomy['l3'] or taxonomy['l3'][row['l3']]['l2'] != row['l2']:
                    raise ValueError('invalid taxonomy leaf/parent')
            item = {'messages': messages(pack, {'gold': batch[0], 'input': json.dumps(
                [{k: r.get(k) for k in FIELDS} for r in batch], ensure_ascii=False)})}
            # Exact taxonomy prefix, with explicit array-wrapper instruction.
            item['messages'][-1]['content'] = ('Categorize each transaction in order. Return a JSON array of '
                'objects, each with l2 and l3, one object per transaction.\n' + item['messages'][-1]['content'])
            item['messages'].append({'role': 'assistant', 'content': json.dumps(
                [{'l2': r['l2'], 'l3': r['l3']} for r in batch], ensure_ascii=False)})
            size = length(item)
            if size >= 16000:
                raise ValueError('example exceeds 16000 token bound; never truncate')
            if split == 'train' and sum(lengths) + size > 17_000_000:
                break
            if split == 'val' and len(added) >= round(len(records['train']) * 2496 / 20004):
                break
            added.append(item)
            lengths.append(size)
            provenance.append({'ids': [r['id'] for r in batch], 'source_split': split,
                               'tokens': size, 'identity_keys': sorted(set().union(*(keys(r) for r in batch)))})
        if split == 'train':
            # Keep the added count separately before originals are mixed below.
            records['train'] = added
            preview = random.Random(SEED + 20).sample(added, 20)
        summaries[split] = {'categorization_examples': len(added), 'labeled_rows': len(added) * 4,
                            'added_tokens': sum(lengths), 'added_max_tokens': max(lengths)}
        sidecars[split] = provenance
        records[split] = added

    all_keys = {s: set().union(*(set(r['identity_keys']) for r in sidecars[s])) for s in sidecars}
    if all_keys['train'] & all_keys['val'] or any(v & banned for v in all_keys.values()):
        raise ValueError('nonzero identity overlap')
    for split in records:
        path = bind(original / f'export/{split}.jsonl', SYNTH)
        if sha(path) != old_manifest['files'][split + '.jsonl']['sha256']:
            raise ValueError('original hash mismatch')
        originals = list(rows(path))
        task_counts: Counter[str] = Counter()
        for item in originals:
            instruction = item['messages'][1]['content'].splitlines()[0]
            if instruction.startswith('Extract every visible'):
                task = 'full_extraction'
            elif instruction.startswith('Extract the visible account summaries'):
                task = 'summary_only'
            elif instruction.startswith('Extract the visible continuation'):
                task = 'continuation'
            elif instruction.startswith('Apply the signed transactions'):
                task = 'reconciliation'
            elif instruction.startswith(('What ', 'Quel ', 'Quelle ')):
                task = 'qa'
            else:
                raise ValueError('unknown original task instruction: ' + instruction)
            task_counts[task] += 1
        original_lengths = [length(r) for r in originals]
        summaries[split].update(original_examples=len(originals), original_tokens=sum(original_lengths),
            total_tokens=sum(original_lengths) + summaries[split]['added_tokens'],
            max_tokens=max(max(original_lengths), summaries[split]['added_max_tokens']),
            counts_per_task=dict(task_counts) | {'categorization': len(records[split])})
        records[split] = originals + records[split]
        random.Random(SEED).shuffle(records[split])
    # Verify no input changed during the run before publishing a new exclusive root.
    for filename, digest in inputs.items():
        if sha(Path(filename)) != digest:
            raise ValueError('input changed during export')
    output.mkdir()
    for split in records:
        write_rows(output / f'{split}.jsonl', records[split])
        write_rows(output / f'{split}-categorization-provenance.jsonl', sidecars[split])
    write_rows(output / 'eyeball-20.jsonl', preview)
    manifest = {'version': 'llm-v5-cat-sft-1', 'status': 'BUILT_PENDING_PARENT_REVIEW',
        'seed': SEED, 'generator_sha256': sha(Path(__file__)), 'inputs': inputs,
        'tokenizer': {'model': 'Qwen/Qwen3.5-4B', 'local_files': tokenizer_hashes,
                      'method': 'apply_chat_template, enable_thinking=False, add_generation_prompt=False'},
        'splits': summaries, 'exclusions': exclusions,
        'leakage': {'scored_rows_bound': len(matched), 'closure_passes': passes,
                    'benchmark_row_overlap': 0, 'benchmark_correlation_key_overlap': 0,
                    'added_train_val_key_overlap': 0},
        'required_training_max_seq_length': 16384, 'never_truncate': True,
        'batch_shape': 'ordered input array -> ordered array of benchmark {l2,l3} objects',
        'original_ready': ready, 'original_export_status': old_manifest['status'],
        'gaps': ['Original READY supersedes stale review-pending export status; known v4 defects retained.',
                 'No fine-tuning or model-quality evaluation. Parent owns independent review.',
                 'Exact benchmark system prefix; array wrapper added in user instruction for batching.',
                 'No test/unseen-layout files copied; continue using immutable v4 holdouts.'],
        'files': {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    dump(output / 'manifest.json', manifest)
    print(json.dumps({'output': str(output), 'splits': summaries, 'leakage': manifest['leakage']}, indent=2))


if __name__ == '__main__':
    main()
