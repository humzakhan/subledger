"""Fictional public task shards; restart only an unfinished household group."""
from __future__ import annotations

import contextlib
import hashlib
from importlib.metadata import version
import json
import os
import sys
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import multiprocessing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v34_pilot_tasks as tasks
from descriptors import heldout_catalogue, normalized_descriptor

_WORKER_LENGTH: tasks.Length | None = None


def build_group(root: Path, local: dict, shard: Path, target: int) -> None:
    """One worker owns one shard; parent merges only after both workers exit."""
    if _WORKER_LENGTH is None:
        raise ValueError('forked local tokenizer state required')
    with tasks.Output(shard) as out:
        leakage = tasks.world_tasks(root, local, out)
        with open(os.devnull, 'w') as quiet, contextlib.redirect_stdout(quiet):
            tasks.llm_tasks(root, local, out, _WORKER_LENGTH, target)
    out.manifest(_WORKER_LENGTH, leakage, {'tier': 'synthetic', 'overlength_dropped': 0,
        'task_coverage': out.task_coverage, 'negative_coverage': out.negative_coverage,
        'document_task_counts': out.document_task_counts})


def build(root: Path, checkpoint: Path, target: int = 25_000) -> dict:
    global _WORKER_LENGTH
    length = tasks.Length()
    _WORKER_LENGTH = length
    tokenizer_packages = {name: version(name) for name in ('transformers', 'tokenizers')}
    plan = tasks.read(root / 'plan.json')
    frozen_assignments={}
    for path in (root/'staging/tasks/llm').glob('*.jsonl'):
        for row in tasks.jsonl(path):
            source,task=row['source_id'],row['document_task']
            if task not in tasks.TASKS or frozen_assignments.setdefault(source,task)!=task:raise ValueError('frozen document task assignment conflict')
    documents={d['id'] for d in plan['documents']}
    plan['_task_assignments']={**tasks.assigned_tasks(plan),**frozen_assignments}
    plan['_llm_selected_ids']=sorted(documents & frozen_assignments.keys())
    (root/'reports/llm_selection_lineage.json').write_text(tasks.dump({'frozen_selected_documents':len(frozen_assignments),'retained_selected_documents':len(plan['_llm_selected_ids']),'removed_account_document_ids':sorted(frozen_assignments.keys()-documents),'task_assignments_preserved':True})+'\n')
    task_source_sha256 = tasks.sha(HERE / 'v34_pilot_tasks.py')
    compatibility_path = root / 'reports/task_checkpoint_source_compatibility.json'
    compatibility = tasks.read(compatibility_path) if compatibility_path.exists() else {}
    if compatibility and (not compatibility.get('pass')
            or compatibility.get('new_task_source_sha256') != task_source_sha256
            or compatibility.get('new_sharded_builder_sha256') != tasks.sha(Path(__file__))
            or compatibility.get('new_checkpoint_name') != checkpoint.name):
        raise ValueError('task_source_compatibility_receipt_guard')
    _, reserved = heldout_catalogue(plan['seed'])
    from world import seed_for
    reserved_owners = {merchant: ('val','test','ood_test')[seed_for(plan['seed'],merchant,'merchant-owner') % 3]
                       for merchant in reserved}
    train_descriptors, reserved_descriptors = set(), set()
    total_rows = 0
    for spec in plan['households']:
        for row in tasks.jsonl(root / 'households' / spec['hid'] / 'ledger.jsonl'):
            key = normalized_descriptor(row['description'])
            if spec['split'] == 'train':
                if row.get('merchant_id') in reserved:
                    raise ValueError('reserved_merchant_train_guard')
                train_descriptors.add(key)
            elif row.get('merchant_id') in reserved:
                if spec['split'] != reserved_owners[row['merchant_id']]:
                    raise ValueError('reserved_merchant_owner_guard')
                reserved_descriptors.add(key)
            total_rows += 1
    if train_descriptors & reserved_descriptors:
        raise ValueError('reserved_descriptor_train_guard')
    all_train = sum(d['split'] == 'train' for d in plan['documents'])
    identity = hashlib.sha256(tasks.dump({'plan': tasks.sha(root / 'plan.json'),
        'builder': tasks.sha(Path(__file__)), 'evidence_resolver':tasks.sha(HERE/'v34_evidence.py'), 'date_parser':tasks.sha(HERE/'v34_extract.py'), 'descriptors':tasks.sha(HERE/'v34_descriptors.py'), 'tasks': tasks.sha(HERE / 'v34_pilot_tasks.py'),
        'contract': tasks.sha(HERE / 'matcher_contract.py'), 'tokenizer': length.files,
        'secondary_tokenizer': length.secondary_files, 'chunking': tasks.sha(HERE / 'chunking.py'),
        'schema': tasks.sha(HERE / 'tickmark-extract-3.schema.json'),
        'tokenizer_packages': tokenizer_packages, 'target': target, 'registered_selection':plan['_llm_selected_ids'], 'registered_assignments':{key:plan['_task_assignments'][key] for key in plan['_llm_selected_ids']}}).encode()).hexdigest()
    checkpoint.mkdir(parents=True, exist_ok=True)
    identity_path = checkpoint / 'identity.json'
    if identity_path.exists() and tasks.read(identity_path)['identity'] != identity:
        raise ValueError('task_checkpoint_identity_guard')
    identity_path.write_text(tasks.dump({'identity': identity}), encoding='utf-8')
    shard_roots = []
    # Native threads are bounded by v33_build before imports. Only the two
    # workers perform task construction while the parent waits; pending work is
    # capped at two. Fork shares the already loaded offline tokenizers read-only.
    completed = 0
    pending = set()
    def drain() -> None:
        nonlocal pending, completed
        done, pending = wait(pending, return_when=FIRST_COMPLETED)
        for future in done:
            future.result()
            completed += 1
            print(json.dumps({'completed_task_groups': completed,
                'total_task_groups': (len(plan['households']) + 24) // 25,
                'heavy_workers': 2, 'native_threads_per_worker': 1}), flush=True)
    with ProcessPoolExecutor(max_workers=2, mp_context=multiprocessing.get_context('fork')) as pool:
      for offset in range(0, len(plan['households']), 25):
        members = plan['households'][offset:offset + 25]
        ids = {h['hid'] for h in members}
        docs = [d for d in plan['documents'] if d['household'] in ids]
        local = {**plan, 'households': members, 'documents': docs}
        shard = checkpoint / f'group-{offset // 25:03d}'
        receipt = shard / 'manifest.json'
        valid = receipt.exists()
        if valid:
            existing = tasks.read(receipt)
            valid = all((shard / name).is_file() and tasks.sha(shard / name) == meta['sha256']
                        for name, meta in existing['files'].items())
            approved_reuse = compatibility.get('groups', {}).get(shard.name)
            if approved_reuse and not valid:
                raise ValueError('compatible_task_checkpoint_output_hash_guard')
            if existing['builder_sha256'] != task_source_sha256:
                if (not approved_reuse or not approved_reuse.get('all_input_hashes_match')
                        or not approved_reuse.get('all_output_hashes_match')
                        or approved_reuse['manifest_sha256'] != tasks.sha(receipt)
                        or existing['builder_sha256'] != compatibility.get('old_task_source_sha256')):
                    raise ValueError('unapproved_task_source_checkpoint_reuse')
        if not valid:
            train_count = sum(d['split'] == 'train' for d in docs)
            shard_target = max(1, round(target * train_count / all_train))
            pending.add(pool.submit(build_group, root, local, shard, shard_target))
            if len(pending) == 2:
                drain()
        else:
            completed += 1
        shard_roots.append(shard)
      while pending:
          drain()
    sources, fx, positives, hard, maximum_gap = {}, 0, 0, 0, 0
    positive_signatures = {split: set() for split in tasks.SPLITS}
    positive_counts, hard_counts, easy_counts = Counter(), Counter(), Counter()
    # Keep the original global feature-contradiction guard across shard borders.
    for shard in shard_roots:
        for split in tasks.SPLITS:
            for row in tasks.jsonl(shard / 'matcher' / (split + '.jsonl')):
                if row['label'] == 'positive':
                    positive_signatures[split].add(tasks.signature(row['left'], row['right']))
                    positive_counts[split] += 1
    for shard in shard_roots:
        for split in tasks.SPLITS:
            for row in tasks.jsonl(shard / 'matcher' / (split + '.jsonl')):
                if row.get('negative_hardness') == 'hard' and tasks.signature(row['left'], row['right']) not in positive_signatures[split]:
                    hard_counts[split] += 1
    from datetime import date
    task_coverage, negative_coverage, document_task_counts = Counter(), Counter(), Counter()
    with tasks.Output(root / 'tasks') as merged:
        for shard in shard_roots:
            shard_manifest = tasks.read(shard / 'manifest.json')
            sources.update(shard_manifest['input_sha256'])
            merged.stats.update(shard_manifest['stats'])
            task_coverage.update(shard_manifest.get('task_coverage', {}))
            negative_coverage.update(shard_manifest.get('negative_coverage', {}))
            document_task_counts.update(shard_manifest.get('document_task_counts', {}))
            for kind in ('llm', 'categorizer', 'matcher'):
                for split in tasks.SPLITS:
                    for row in tasks.jsonl(shard / kind / (split + '.jsonl')):
                        if kind == 'llm':
                            if row['input_tokens'] > 3072 or row['tokens'] > 8192:
                                raise ValueError('token_bound_guard')
                            label = row['task_type']
                        elif kind == 'categorizer':
                            label = row['label']
                            row['descriptor_seen_in_train'] = normalized_descriptor(row['descriptor']) in train_descriptors
                        else:
                            if row['label'] == 'negative' and tasks.signature(row['left'], row['right']) in positive_signatures[split]:
                                continue
                            if row.get('negative_hardness') == 'easy':
                                if easy_counts[split] >= max(0, hard_counts[split] - positive_counts[split]):
                                    continue
                                easy_counts[split] += 1
                            label = 'positive' if row['label'] == 'positive' else row['negative_hardness'] + '_negative'
                            positives += row['label'] == 'positive'
                            fx += row['label'] == 'positive' and row['case_type'] == 'fx_converted'
                            if label == 'hard_negative':
                                hard += 1
                                a, b = row['left'], row['right']
                                gap = abs((date.fromisoformat(a['posting_date'] or a['transaction_date']) -
                                           date.fromisoformat(b['posting_date'] or b['transaction_date'])).days)
                                maximum_gap = max(maximum_gap, gap)
                        merged.emit(kind, split, row, label)
        matcher_total = sum(merged.counts['matcher'].values())
        if sum(merged.counts['categorizer'].values()) != total_rows:
            raise ValueError('all_rows_guard')
        if matcher_total > 300_000 or hard * 2 < matcher_total or maximum_gap > 10 or fx * 20 < positives:
            raise ValueError('matcher_budget_or_mix_guard')
    merged.sources = sources
    report = merged.manifest(length, {'household_disjoint': True, 'all_ledger_rows_retained': True,
        'reserved_normalized_descriptor_absent_train': True, 'all_selected_source_groups_retained': True},
        {'tier': 'synthetic', 'overlength_dropped': 0, 'matcher_fx_positives': fx,
         'task_coverage': dict(task_coverage), 'negative_coverage': dict(negative_coverage),
         'document_task_counts': dict(document_task_counts),
         'sharded_builder_sha256': tasks.sha(Path(__file__)), 'checkpoint_identity': identity,
         'compatible_task_source_sha256': sorted({tasks.read(s / 'manifest.json')['builder_sha256'] for s in shard_roots}),
         'checkpoint_compatibility_receipt_sha256': tasks.sha(compatibility_path) if compatibility else None,
         'matcher_link_shortfalls': tasks.read(root / 'reports/matcher_link_shortfall_receipt.json') if (root / 'reports/matcher_link_shortfall_receipt.json').exists() else {},
         'tokenizer_packages': tokenizer_packages,
         'matcher_positives': positives, 'matcher_hard_negatives': hard, 'matcher_max_hard_gap_days': maximum_gap})
    return {'counts': report['counts'], 'token_lengths': report['token_lengths'],
            'fx_positives': fx, 'positives': positives, 'hard_negatives': hard, 'max_hard_gap_days': maximum_gap}
