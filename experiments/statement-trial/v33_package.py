from __future__ import annotations
import json,os,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent

def atomic(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, path)

def task_manifest(root: Path) -> dict:
    """Read the authored full-run provenance manifest under a separate byte bound."""
    path = root / 'tasks/manifest.json'
    if path.is_symlink() or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('task_manifest_byte_or_symlink_bound')
    with path.open(encoding='utf-8') as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError('task_manifest_object_required')
    return value

def package(root: Path, *, provisional: bool = True) -> dict:
    import export_guard
    import pilot_tasks as tasks
    manifest = task_manifest(root)
    ocr_manifest_path = root / 'ocr/manifest.json'
    runtime_handoff_path = root / 'reports/ocr_runtime_handoff.json'
    ocr_manifest = tasks.read(ocr_manifest_path) if ocr_manifest_path.exists() else {}
    runtime_handoff = tasks.read(runtime_handoff_path) if runtime_handoff_path.exists() else {}
    purpose = tasks.read(root / 'plan.json').get('dataset_purpose', 'world candidate')
    export = root / 'export/llm'
    export.mkdir(parents=True, exist_ok=True)
    for split in tasks.SPLITS:
        name = 'ood' if split == 'ood_test' else split
        destination = export / (name+'.jsonl')
        with destination.with_suffix('.jsonl.tmp').open('w', encoding='utf-8') as stream:
            for row in tasks.jsonl(root / 'tasks/llm' / (split+'.jsonl')):
                stream.write(tasks.dump({'messages': row['messages']})+'\n')
        os.replace(destination.with_suffix('.jsonl.tmp'), destination)
    shutil.copyfile(HERE / 'tickmark-extract-3.schema.json', export / 'schema.json')
    atomic(export / 'token_histograms.json', {'tokenizers': manifest['dual_token_lengths'],
        'tokenizer_4b_sha256': manifest['tokenizer_sha256'],
        'tokenizer_9b_sha256': manifest['secondary_tokenizer_sha256'],
        'recommended_sequence_length': manifest['recommended_sequence_length']})
    atomic(export / 'serving.json', {'serialization': 'tickmark-lines-1',
        'dataset_purpose': tasks.read(root / 'plan.json').get('dataset_purpose', 'world candidate'),
        'dataset_status': ('provisional-pilot' if provisional else 'pilot-review-candidate') if root.name == 'pilot-001' else 'candidate-for-review',
        'schema': 'tickmark-extract-3', 'pdfplumber': '0.11.10',
        'input_budget': 3072, 'max_rows_per_chunk': 12, 'sequence_length': 8192,
        'thinking': False, 'do_sample': False, 'num_beams': 1,
        'output_cap': 'min(8192-input_tokens,12288,max(1024,4*input_tokens)); input_tokens=max(4b,9b)',
        'intended_quantization': 'Q4_K_M', 'served_model_measurement': 'not_measured',
        'system': tasks.SYSTEM, 'prompts': tasks.PROMPTS,
        'capture_ocr_provenance': {
            'manifest_sha256': tasks.sha(ocr_manifest_path) if ocr_manifest else None,
            'engine_identity': ocr_manifest.get('current_engine_identity'),
            'runtime_manifest_sha256': runtime_handoff.get('runtime_manifest_sha256'),
            'fax_preprocess': ocr_manifest.get('preprocessing', {}).get('fax_preprocess', {}).get('profile')},
        'serialization_sha256': tasks.sha(HERE / 'chunking.py'),
        'tasks_sha256': tasks.sha(HERE / 'v33_pilot_tasks.py')})
    lines = ['# Tickmark fictional statement extraction v3.3', '',
        purpose,
        ('Provisional pilot dry run; a combined world rebuild and review are pending.' if provisional
         else 'Pilot review candidate; final gate disposition is recorded locally.') if root.name == 'pilot-001' else 'Full candidate pending final review.',
        'Fictional synthetic data; internal Tickmark use. Labels are simulation truth, not reviewed gold.',
        'UTF-8 JSONL: system, user, assistant messages. Strict tickmark-extract-3 JSON targets.',
        'Money uses decimal strings. Extract printed values only; code owns arithmetic.',
        'Unresolved fields are null with reasons. Capture text is actual OCR.',
        'Serving uses the pinned system/prompts in serving.json; thinking disabled; greedy decoding.',
        'Shared input budget: 3072 tokens with both local Qwen3.5-4B/9B tokenizers.',
        f'Recommended training sequence length: {manifest["recommended_sequence_length"]} tokens.',
        'Quantization intended for evaluation: Q4_K_M; deployed-model measurements pending.',
        'Native text: pdfplumber 0.11.10 visual lines; page joiner LF/form-feed/LF; [p1l1] line IDs.',
        'Frozen household/layout splits; code merges chunk evidence and deduplicates overlap.',
        'No upload or LLM training performed. SHA256.json inventories all other export files.', '',
        '| Split | Examples | p50 tokens | p95 | Maximum |', '| --- | ---: | ---: | ---: | ---: |']
    for split in tasks.SPLITS:
        stats = manifest['token_lengths'].get(split, {'p50': 0, 'p95': 0, 'max': 0})
        lines.append(f'| {split} | {manifest["counts"]["llm"].get(split,0)} | {stats["p50"]} | {stats["p95"]} | {stats["max"]} |')
    (export / 'README.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    atomic(export / 'SHA256.json', {p.name: tasks.sha(p) for p in export.iterdir()
                                   if p.is_file() and p.name != 'SHA256.json'})
    report = export_guard.verify(root / 'export')
    atomic(root / 'reports/export_guard.json', report)
    return report

def split_audit(root: Path, frozen_root: Path) -> dict:
    import pilot_tasks as tasks
    from descriptors import heldout_catalogue
    plan, frozen = tasks.read(root / 'plan.json'), tasks.read(frozen_root / 'plan.json')
    owners = {h['hid']: h for h in frozen['households']}
    accounts = {a['id']: a for a in frozen['account_assignments']}
    _, reserved = heldout_catalogue(plan['seed'])
    merchant_owners = {}
    for spec in plan['households']:
        old = owners[spec['hid']]
        for key in ('hid', 'seed', 'months', 'base_split', 'split', 'assignment', 'layer_seeds'):
            if spec[key] != old[key]:
                raise ValueError('frozen_household_identity_guard')
        for row in tasks.jsonl(root / 'households' / spec['hid'] / 'ledger.jsonl'):
            merchant = row.get('merchant_id')
            if merchant in reserved:
                if spec['split'] == 'train' or merchant_owners.setdefault(merchant, spec['split']) != spec['split']:
                    raise ValueError('frozen_merchant_family_guard')
    for account in plan['account_assignments']:
        if account != accounts[account['id']]:
            raise ValueError('frozen_account_assignment_guard')
    household_splits = {h['hid']: h['split'] for h in plan['households']}
    if 'household_acceptance' in plan:
        selected = {h['hid']: h['split'] for h in plan['frozen_household_selection']}
        rejected = {h['household']: h['split'] for h in plan['household_acceptance']['rejected']}
        if set(household_splits) & set(rejected) or {**household_splits, **rejected} != selected:
            raise ValueError('frozen_selection_no_substitution_guard')
    for doc in plan['documents']:
        if doc['split'] != household_splits[doc['household']] or doc['split'] != frozen['family_splits'][doc['layout_family']]:
            raise ValueError('frozen_parent_or_layout_guard')
    result = {'pass': True, 'households': len(plan['households']), 'parents': len(plan['documents']),
              'reserved_merchant_families': len(merchant_owners), 'ordinary_merchant_overlap_allowed': True,
              'frozen_plan_sha256': tasks.sha(frozen_root / 'plan.json')}
    atomic(root / 'reports/split_audit.json', result)
    return result