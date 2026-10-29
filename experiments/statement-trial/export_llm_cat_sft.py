"""Desktop-only fictional SFT extension; no inference, private reads or uploads.

Run with the cached research Python environment, PYTHONPATH=src, and --tokenizer
pointing to its local 4B tokenizer. Output is exclusive and never overwrites v4.
Single-turn benchmark inputs and {l2,l3} outputs; compact and full prompts.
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

SYNTH = Path('F:/projects/finance-models-data/synthetic')
BENCH = Path('F:/projects/finance-models-data/bench/bench-v1')
FIELDS = ('descriptor', 'amount', 'currency', 'sign', 'date', 'account_type', 'country', 'language')
SEED = 20261029
FT_CAT_SYSTEM_COMPACT = (
    'Categorize the financial transaction. Return only a JSON object with '
    'exactly the keys "l2" and "l3", using the learned taxonomy labels.'
)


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
    parser.add_argument('--output', type=Path, default=SYNTH / 'llm-v5.1-cat-sft')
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
    for split, target in (('train', 28300), ('val', 3531)):
        rng = random.Random(SEED + (split == 'val'))
        buckets: dict[str, list[dict]] = {}
        populations: Counter[str] = Counter()
        eligible = excluded = 0
        # Bounded per-leaf reservoirs, followed by round-robin allocation.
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
                leaf = row['l3']
                populations[leaf] += 1
                bucket = buckets.setdefault(leaf, [])
                index = rng.randrange(populations[leaf])
                if len(bucket) < 400:
                    bucket.append(row)
                elif index < 400:
                    bucket[index] = row
        selected = []
        leaves = sorted(buckets)
        rng.shuffle(leaves)
        while len(selected) < target:
            before = len(selected)
            for leaf in leaves:
                if buckets[leaf] and len(selected) < target:
                    selected.append(buckets[leaf].pop())
            if len(selected) == before:
                raise ValueError('insufficient stratified reservoir')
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

    def audit(items: list[dict]) -> dict:
        multiple = total = lost = 0
        for item in items:
            assistants = [m for m in item['messages'] if m['role'] == 'assistant']
            multiple += len(assistants) > 1
            sizes = [len(tokenizer.encode(m['content'], add_special_tokens=False)) for m in assistants]
            total += sum(sizes)
            lost += sum(sizes[:-1])
        return {'examples': len(items), 'multi_assistant_examples': multiple,
                'assistant_content_tokens': total, 'lost_assistant_content_tokens': lost,
                'lost_share': lost / total if total else 0}

    records: dict[str, list[dict]] = {}
    summaries: dict[str, dict] = {}
    sidecars: dict[str, list[dict]] = {}
    audits = {}
    preview = []
    for split in ('train', 'val'):
        added, provenance, lengths = [], [], []
        variant_stats = {}
        full_count = 300 if split == 'train' else 37
        # Round-robin order gives the small FULL slice broad L3 coverage.
        for index, row in enumerate(samples[split]):
            variant = 'full' if index < full_count else 'compact'
            if row['l3'] not in taxonomy['l3'] or taxonomy['l3'][row['l3']]['l2'] != row['l2']:
                raise ValueError('invalid taxonomy leaf/parent')
            item = {'messages': [
                {'role': 'system', 'content': pack['cat_system'] if variant == 'full' else FT_CAT_SYSTEM_COMPACT},
                {'role': 'user', 'content': json.dumps({k: row.get(k) for k in FIELDS}, ensure_ascii=False)},
                {'role': 'assistant', 'content': json.dumps({'l2': row['l2'], 'l3': row['l3']}, ensure_ascii=False)}]}
            size = length(item)
            if size >= 16000:
                raise ValueError('example exceeds token bound')
            if sum(lengths) + size > (10_000_000 if split == 'train' else 1_247_751):
                raise ValueError('added token budget exceeded')
            added.append(item)
            lengths.append(size)
            stat = variant_stats.setdefault(variant, {'examples': 0, 'tokens': 0, 'max_tokens': 0, 'l3_counts': {}})
            stat['examples'] += 1
            stat['tokens'] += size
            stat['max_tokens'] = max(stat['max_tokens'], size)
            stat['l3_counts'][row['l3']] = stat['l3_counts'].get(row['l3'], 0) + 1
            provenance.append({'ids': [row['id']], 'source_split': split, 'variant': variant,
                               'tokens': size, 'identity_keys': sorted(keys(row))})
        if split == 'train':
            preview = random.Random(SEED + 20).sample(added, 20)
        summaries[split] = {'categorization_examples': len(added), 'labeled_rows': len(added),
                            'added_tokens': sum(lengths), 'added_max_tokens': max(lengths),
                            'variants': variant_stats}
        sidecars[split] = provenance
        records[split] = added
        audits[split] = {'added': audit(added)}
    tails = {}
    for name, kwargs in (('thinking_disabled', {'enable_thinking': False}), ('default_no_reasoning', {})):
        rendered = tokenizer.apply_chat_template(preview[0]['messages'], tokenize=False,
                                                add_generation_prompt=False, **kwargs)
        tails[name] = rendered[rendered.rfind('<|im_start|>assistant'):]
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
        audits[split]['base'] = audit(originals)
        audits[split]['combined'] = audit(originals + records[split])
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
    manifest = {'version': 'llm-v5.1-cat-sft-1', 'assistant_audit': audits, 'rendered_tails': tails, 'compact_system': FT_CAT_SYSTEM_COMPACT, 'status': 'BUILT_PENDING_PARENT_REVIEW',
        'seed': SEED, 'generator_sha256': sha(Path(__file__)), 'inputs': inputs,
        'tokenizer': {'model': 'Qwen/Qwen3.5-4B', 'local_files': tokenizer_hashes,
                      'method': 'apply_chat_template, enable_thinking=False, add_generation_prompt=False'},
        'splits': summaries, 'exclusions': exclusions,
        'leakage': {'scored_rows_bound': len(matched), 'closure_passes': passes,
                    'benchmark_row_overlap': 0, 'benchmark_correlation_key_overlap': 0,
                    'added_train_val_key_overlap': 0},
        'required_training_max_seq_length': 16384, 'never_truncate': True,
        'batch_shape': 'single transaction -> single {l2,l3} object',
        'original_ready': ready, 'original_export_status': old_manifest['status'],
        'gaps': ['Original READY supersedes stale review-pending export status; known v4 defects retained.',
                 'No fine-tuning or model-quality evaluation. Parent owns independent review.',
                 'FULL uses exact benchmark system; COMPACT requires separate bench registry variant.',
                 'No test/unseen-layout files copied; continue using immutable v4 holdouts.'],
        'files': {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    dump(output / 'manifest.json', manifest)
    print(json.dumps({'output': str(output), 'splits': summaries, 'leakage': manifest['leakage']}, indent=2))


if __name__ == '__main__':
    main()
