"""Bounded fictional Together preparation and explicitly approved SDK operations."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import time
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Iterator

import typer

app = typer.Typer(help="Together LoRA tooling. Network commands are dry-run by default.")
SOURCE = Path('F:/projects/finance-models-data/synthetic/llm-v4-full')
SOURCE_V51 = SOURCE.parent / 'llm-v5.1-cat-sft'


class SourceVersion(str, Enum):
    """Frozen synthetic source contracts; arbitrary input paths are not accepted."""

    v4 = 'v4'
    v51 = 'v5.1'


RUN = Path('F:/projects/finance-models-data/training/together-20261029')
REVISIONS = {'4B': '851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a', '9B': 'c202236235762e1c871ad0ccb60c8ee5ba337b9a'}
JOBS = ('pilot-4b', 'full-4b', 'full-9b', 'retry-4b', 'retry-9b')


class GuardError(ValueError):
    """Safe, code-owned guard message."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise GuardError(message)


def packed(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise ValueError('Nonfinite JSON number')


def parse(raw: bytes) -> Any:
    return json.loads(raw.decode('utf-8', errors='strict'), object_pairs_hook=pairs, parse_constant=invalid_constant)


def safe(path: Path, root: Path) -> Path:
    require('private' not in str(path).lower() and not str(path).startswith(('\\\\', '//')), 'Forbidden input path')
    absolute = path.absolute()
    require(absolute.is_relative_to(root.absolute()), 'Input outside synthetic allowlist')
    for part in (absolute, *absolute.parents):
        if part.exists():
            require(not (part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), 'Reparse input rejected')
    require(absolute.resolve().is_relative_to(root.resolve()), 'Input escaped allowlist')
    return absolute


def rows(path: Path, *, combined: bool = False) -> Iterator[dict[str, Any]]:
    byte_limit, row_limit = (200_000_000, 55_000) if combined else (100_000_000, 30_000)
    require(path.stat().st_size <= byte_limit, 'Source exceeds file byte limit')
    with path.open('rb') as handle:
        for index in range(row_limit + 1):
            raw = handle.readline(2_000_001)
            if not raw:
                return
            require(index < row_limit and len(raw) <= 2_000_000, 'Row or line limit exceeded')
            row = parse(raw)
            require(isinstance(row, dict), 'Expected JSON object')
            yield row


def read(path: Path) -> Any:
    require(path.stat().st_size <= 100_000_000, 'Metadata too large')
    return parse(path.read_bytes())


def write(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('xb') as handle:
        handle.write(packed(value) + b'\n')
        handle.flush()
        os.fsync(handle.fileno())
    temporary.replace(path)


@contextmanager
def lock(run: Path) -> Iterator[None]:
    import msvcrt
    run.mkdir(parents=True, exist_ok=True)
    with (run / '.lock').open('a+b') as handle:
        handle.seek(0)
        if handle.read(1) == b'':
            handle.write(b'0'); handle.flush()
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def event(run: Path, action: str, **fields: Any) -> None:
    with (run / 'events.jsonl').open('ab') as handle:
        handle.write(packed({'utc': datetime.now(timezone.utc).isoformat(), 'action': action, **fields}) + b'\n')
        handle.flush(); os.fsync(handle.fileno())
    import sqlite3
    with sqlite3.connect(run/'ledger.sqlite') as connection:
        connection.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, utc TEXT NOT NULL, action TEXT NOT NULL, payload TEXT NOT NULL)')
        connection.execute('INSERT INTO events(utc,action,payload) VALUES (?,?,?)', (datetime.now(timezone.utc).isoformat(), action, packed(fields).decode('utf-8')))


def history(run: Path) -> list[dict[str, Any]]:
    path = run / 'events.jsonl'
    return list(rows(path)) if path.exists() else []


def chat(row: dict[str, Any]) -> list[dict[str, str]]:
    require(set(row) == {'messages'}, 'Ambiguous chat format')
    messages = row['messages']
    require(isinstance(messages, list) and len(messages) >= 2, 'Missing conversation')
    require(all(isinstance(m, dict) for m in messages), 'Invalid message object')
    roles = [m.get('role') for m in messages]
    alternating = roles[1:] if roles[0] == 'system' else roles
    require(len(alternating) % 2 == 0 and alternating == ['user', 'assistant'] * (len(alternating)//2), 'Invalid role order')
    for message in messages:
        require(set(message) == {'role', 'content'} and isinstance(message['content'], str) and bool(message['content'].strip()), 'Empty or invalid message')
    return messages


SYSTEM = 'Return JSON with one canonical answer field and answer_reason. For full extraction, summary and continuation, answer is a field map; for QA/reconciliation it is the requested string or null. Use schema llm-v4-field-map-1: field paths identify account and transaction indices. Each cell has string value and exact raw literal, or null value/raw with reason not_printed or illegible. Amounts are unsigned decimal strings with a separate balance-effect sign. Use only input and explicit prior state; never recover lost values from a balance.'

def source_messages(example: dict[str, Any]) -> list[dict[str, str]]:
    """Versioned v4 export conversion, copied from the frozen release builder."""
    return [
        {'role': 'system', 'content': SYSTEM},
        {'role': 'user', 'content': example['prompt'] + '\nPrior state: ' + json.dumps(example['prior_state'], ensure_ascii=False) + '\n' + example['input']},
        {'role': 'assistant', 'content': json.dumps({'answer': example['answer'], 'answer_reason': example['answer_reason']}, ensure_ascii=False, separators=(',', ':'))},
    ]


def preflight_impl(source: SourceVersion, run: Path, tokenizer_root: Path | None, attest: bool, max_seq: int | None) -> dict[str, Any]:
    require(attest, 'Supply --attest-fictional for this release')
    require(source in tuple(SourceVersion), 'Unsupported source version')
    combined = source == SourceVersion.v51
    inputs = [safe(SOURCE / name, SOURCE) for name in ('RELEASE_READY.json', 'export/manifest.json', 'splits.json')]
    input_hashes = {str(p): digest(p) for p in inputs}
    ready, export, splits = [read(p) for p in inputs]
    require(ready['status'] == 'READY' and ready['data'] == 'fictional synthetic only', 'READY fictional lineage missing')
    require(digest(inputs[2]) == export['splits_sha256'], 'Split hash mismatch')
    extension = None
    if combined:
        manifest_path = safe(SOURCE_V51 / 'manifest.json', SOURCE_V51)
        inputs.append(manifest_path); input_hashes[str(manifest_path)] = digest(manifest_path)
        extension = read(manifest_path)
        require(extension['version'] == 'llm-v5.1-cat-sft-1', 'Unexpected combined source contract')
        recorded = {str(Path(p).absolute()): h for p, h in extension['inputs'].items()}
        for path in inputs[:3]:
            require(recorded.get(str(path)) == input_hashes[str(path)], 'Recorded v4 input hash mismatch')
        leakage = extension['leakage']
        require(leakage.get('scored_rows_bound') == 1000, 'Missing cat-1k binding evidence')
        for key in ('benchmark_row_overlap', 'benchmark_correlation_key_overlap', 'added_train_val_key_overlap'):
            require(type(leakage.get(key)) is int and leakage[key] == 0, 'Missing or nonzero leakage evidence')
    reported_max = export.get('tokens', {}).get('max', 0)
    if extension:
        reported_max = max(reported_max, *(extension['splits'][s]['max_tokens'] for s in ('train', 'val')))
    limit = max_seq if max_seq is not None else (16384 if reported_max > 8192 else 8192)
    require(0 < limit <= 65536, 'Sequence limit must fit both models (<=65536)')
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    os.environ['RAYON_NUM_THREADS'] = '4'
    from transformers import AutoTokenizer
    from huggingface_hub import snapshot_download
    tokenizers = {}
    tokenizer_hashes = {}
    for model, revision in REVISIONS.items():
        directory = tokenizer_root / model if tokenizer_root else Path(snapshot_download(f'Qwen/Qwen3.5-{model}', revision=revision, allow_patterns=['tokenizer*', 'chat_template*', 'special_tokens_map.json', 'added_tokens.json']))
        tokenizers[model] = AutoTokenizer.from_pretrained(directory, local_files_only=True)
        tokenizer_hashes[model] = {p.name: digest(p) for p in directory.iterdir() if p.is_file()}
    require(tokenizer_hashes['4B'] == tokenizer_hashes['9B'], 'Tokenizers differ; separate projections required')
    require(tokenizer_hashes['4B'].get('tokenizer.json') == '5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42', 'Unexpected pinned tokenizer')
    for name, expected in {'chat_template.jinja': 'a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715', 'tokenizer_config.json': '316230d6a809701f4db5ea8f8fc862bc3a6f3229c937c174e674ff3ca0a64ac8'}.items():
        require(tokenizer_hashes['4B'].get(name) == expected, 'Unexpected pinned template/config')
    # Bind each export row to the original builder; no execution of source files.
    mapping = {r['id']: r for r in splits['statements']}
    require(len(mapping) == len(splits['statements']), 'Duplicate statement IDs')
    bindings: dict[str, list[tuple[str, int]]] = {'train': [], 'val': []}
    seen: dict[str, str] = {}
    total = 0
    for batch in range(5):
        path = safe(SOURCE / f'batches/{batch:03}/examples.jsonl', SOURCE)
        inputs.append(path)
        input_hashes[str(path)] = digest(path)
        for example in rows(path):
            total += 1; require(total <= 30000, 'Too many source examples')
            record = mapping[example['statement_id']]
            value = {'messages': source_messages(example)}
            fingerprint = hashlib.sha256(packed(value['messages'][:-1])).hexdigest()
            split = record['split']
            require(fingerprint not in seen or seen[fingerprint] == split, 'Cross-split input collision')
            seen[fingerprint] = split
            if split in bindings:
                require(record['layout'] not in (0, 1), 'Unseen-layout leakage')
                bindings[split].append((hashlib.sha256(packed(value)).hexdigest(), record['id']))
    require(total == 30000, 'Incomplete published sources')
    train_ids = [sid for _, sid in bindings['train']]
    groups = [train_ids[i:i+6] for i in range(0, len(train_ids), 6)]
    require(len(groups) == 3334 and all(len(g) == 6 and len(set(g)) == 1 for g in groups) and len({g[0] for g in groups}) == 3334, 'Invalid statement bundles')
    selected = set(sorted(range(len(groups)), key=lambda g: hashlib.sha256(f'20261029:{g}'.encode()).hexdigest())[:333])
    # Verify the live base exports too, then bind shuffled combined rows by multiset.
    if extension:
        for split in ('train', 'val'):
            path = safe(SOURCE / f'export/{split}.jsonl', SOURCE)
            inputs.append(path); input_hashes[str(path)] = digest(path)
            require(recorded.get(str(path)) == input_hashes[str(path)] == export['files'][path.name]['sha256'], 'Recorded v4 export hash mismatch')
            require([hashlib.sha256(packed(r)).hexdigest() for r in rows(path)] == [h for h, _ in bindings[split]], 'Live v4 source binding mismatch')
    stats = {}; files = {}; sidecar = []
    with lock(run):
        require(not (run / 'manifest.json').exists(), 'Run already frozen; choose a new run directory')
        for split in ('train', 'val'):
            path = safe(SOURCE_V51 / f'{split}.jsonl', SOURCE_V51) if combined else safe(SOURCE / f'export/{split}.jsonl', SOURCE)
            inputs.append(path)
            input_hashes[str(path)] = digest(path)
            require(input_hashes[str(path)] == (extension['files'][path.name] if extension else export['files'][path.name]['sha256']), 'Export hash mismatch')
            base_indices: dict[str, list[int]] = defaultdict(list)
            for i, (h, _) in reversed(list(enumerate(bindings[split]))):
                base_indices[h].append(i)
            cat_selected: set[int] = set()
            if extension and split == 'train':
                strata: dict[str, list[tuple[str, int]]] = defaultdict(list)
                remaining = Counter(h for h, _ in bindings[split])
                for i, row in enumerate(rows(path, combined=True)):
                    chat(row)
                    h = hashlib.sha256(packed(row)).hexdigest()
                    if remaining[h]:
                        remaining[h] -= 1
                    else:
                        variant = 'compact' if row['messages'][0]['content'] == extension['compact_system'] else 'full'
                        strata[variant].append((hashlib.sha256(f'20261029:{h}:{i}'.encode()).hexdigest(), i))
                require(sum(map(len, strata.values())) == extension['splits'][split]['categorization_examples'], 'Categorization count mismatch')
                target = round(1998 / 9)
                full_n = max(1, round(target * len(strata['full']) / sum(map(len, strata.values()))))
                for variant, n in (('full', full_n), ('compact', target - full_n)):
                    require(len(strata[variant]) >= n, 'Missing pilot categorization stratum')
                    cat_selected.update(i for _, i in sorted(strata[variant])[:n])
            lengths = []; pilot_lengths = []
            base_count = cat_count = pilot_cat = pilot_full = 0
            with (run / f'{split}.jsonl').open('xb') as output, (run / f'{split}.pilot.jsonl').open('xb') as pilot_output:
                for index, row in enumerate(rows(path, combined=combined)):
                    messages = chat(row)
                    h = hashlib.sha256(packed(row)).hexdigest()
                    matches = base_indices.get(h)
                    base_index = matches.pop() if matches else None
                    if not combined:
                        require(base_index == index, 'Source binding mismatch')
                    if base_index is None:
                        require(extension is not None and messages[0]['role'] == 'system' and messages[0]['content'] != SYSTEM, 'Unbound v4 row')
                        cat_count += 1
                    else:
                        base_count += 1
                    fingerprint = hashlib.sha256(packed(messages[:-1])).hexdigest()
                    require(fingerprint not in seen or seen[fingerprint] == split, 'Cross-split input collision')
                    seen[fingerprint] = split
                    encoded = tokenizers['4B'].apply_chat_template(messages, tokenize=True, add_generation_prompt=False, enable_thinking=False)
                    count = len(encoded['input_ids'] if hasattr(encoded, 'keys') else encoded)
                    require(count <= limit, 'Example exceeds selected max_seq_length')
                    lengths.append(count)
                    output.write(packed(row) + b'\n')
                    pilot_member = split == 'val' or (base_index is not None and base_index//6 in selected) or index in cat_selected
                    if pilot_member:
                        pilot_output.write(packed(row) + b'\n'); pilot_lengths.append(count)
                        if base_index is None:
                            pilot_cat += 1
                            pilot_full += messages[0]['content'] != extension['compact_system']
                    sidecar.append({'split': split, 'row': index, 'statement_id': bindings[split][base_index][1] if base_index is not None else None, 'kind': 'v4' if base_index is not None else 'categorization', 'pilot': pilot_member})
            require(base_count == len(bindings[split]) and not any(base_indices.values()), 'Export/source count mismatch')
            require(cat_count == (extension['splits'][split]['categorization_examples'] if extension else 0), 'Categorization count mismatch')
            stats[split] = {'rows': len(lengths), 'tokens': sum(lengths), 'max': max(lengths)}
            if split == 'train':
                stats['pilot'] = {'rows': len(pilot_lengths), 'tokens': sum(pilot_lengths), 'max': max(pilot_lengths)}
                stats['pilot'].update(categorization_rows=pilot_cat, full_prefix_rows=pilot_full)
            for name in (f'{split}.jsonl', f'{split}.pilot.jsonl'):
                p = run / name; files[name] = {'sha256': digest(p), 'bytes': p.stat().st_size}
        write(run / 'source-ids.json', sidecar)
        files['source-ids.json'] = {'sha256': digest(run/'source-ids.json')}
        require(all(digest(p) == input_hashes[str(p)] for p in inputs), 'Source changed during preflight')
        manifest = {'version': 'together-preflight-1', 'fictional_attestation': True, 'max_seq_length': limit, 'packing': True, 'stats': stats, 'files': files, 'inputs': input_hashes, 'tokenizers': tokenizer_hashes, 'revisions': REVISIONS, 'metadata_discrepancy': 'READY overrides subordinate review-pending status', 'gaps': ['near-duplicate human review and benchmark scored-ID audit required before launch', 'remote template/masking preview required']}
        manifest['source_version'] = source.value
        if extension:
            manifest['source_leakage'] = extension['leakage']
            manifest['source_status'] = extension['status']
            manifest['source_gaps'] = extension['gaps']
        write(run/'manifest.json', manifest)
        (run/'SHA256SUMS').write_text('\n'.join(f'{v["sha256"]}  {k}' for k,v in files.items()) + '\n' + digest(run/'manifest.json') + '  manifest.json\n', encoding='utf-8')
        return stats | {'max_seq_length': limit, 'manifest_sha256': digest(run/'manifest.json')}


def frozen(run: Path) -> dict[str, Any]:
    manifest = read(run/'manifest.json')
    sums = (run/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    require(digest(run/'manifest.json') + '  manifest.json' in sums, 'Manifest integrity mismatch')
    for name, info in manifest['files'].items():
        require(Path(name).name == name and digest(run/name) == info['sha256'], 'Frozen file changed')
    return manifest


def prices(manifest: dict[str, Any]) -> dict[str, str]:
    s = manifest['stats']; rate = Decimal('.34') / 1_000_000
    return {'pilot_usd': str(max(Decimal(4), rate*(s['pilot']['tokens'] + s['val']['tokens']))), 'full_per_model_usd': str(max(Decimal(4), rate*(3*s['train']['tokens'] + 3*s['val']['tokens'])))}


def config(manifest: dict[str, Any], job: str, learning_rate: float | None) -> dict[str, Any]:
    require(job in JOBS, 'Unknown named job')
    pilot = job == 'pilot-4b'
    lr = learning_rate if learning_rate is not None else (1e-4 if pilot else 1e-5)
    require(0 < lr < 1, 'Invalid learning rate')
    return dict(model='Qwen/Qwen3.5-' + ('9B' if job.endswith('9b') else '4B'), n_epochs=1 if pilot else 3, n_evals=1 if pilot else 3, n_checkpoints=1 if pilot else 3, max_seq_length=manifest['max_seq_length'], packing=True, batch_size=8, gradient_accumulation_steps=1, learning_rate=lr, lora=True, lora_r=32, lora_alpha=64, lora_dropout=.05, lora_trainable_modules='all-linear', warmup_ratio=.03, train_on_inputs='auto', training_method='sft', random_seed=20261029, weight_decay=0, max_grad_norm=1, early_stopping_enabled=False, train_vision=False)


def client() -> Any:
    path = Path('C:/Users/humza/.finlab-secrets/together.key')
    require(path.exists(), 'Together key is missing; create the protected local key file before executing')
    with path.open('r', encoding='utf-8') as handle:
        key = handle.readline(4097).strip()
        require(bool(key) and len(key) <= 4096 and not handle.read(1), 'Key must contain exactly one trimmed line')
    from together import Together
    return Together(api_key=key, timeout=60, max_retries=0)


def create_job(sdk: Any, cfg: dict[str, Any]) -> Any:
    # together==3.0.0 fine_tuning.create posts to '/fine-tunes' (missing '/v1') and gets
    # a 404 HTML page. Reuse the SDK request builder and post to the documented path.
    from together.lib.resources.fine_tuning import create_finetune_request
    from together.lib.types.fine_tuning import FinetuneResponse
    limits = sdk.fine_tuning.model_limits(model_name=cfg['model'])
    request, _, _ = create_finetune_request(model_limits=limits, **cfg)
    return sdk.post('/v1/fine-tunes', body=request.model_dump(exclude_none=True), cast_to=FinetuneResponse)


def live_intents(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # A launch intent is void only after a recorded remote check found no job with its suffix.
    void = {(e['job'], e['config_sha256']) for e in events if e['action'] == 'launch-absent-reconciled'}
    return [e for e in events if e['action'] == 'launch-intent' and (e['job'], e['config_sha256']) not in void]


def network(action: str, run: Path, job: str, pilot: bool, approve: bool, cap: str, lr: float | None, checkpoint: str, resume: bool) -> Any:
    manifest = frozen(run); cfg = config(manifest, job, lr)
    require(not pilot or job == 'pilot-4b', '--pilot requires --job pilot-4b')
    cost = prices(manifest)['pilot_usd' if job == 'pilot-4b' else 'full_per_model_usd']
    ceiling = Decimal(cap); require(ceiling.is_finite() and 0 < ceiling <= 185, 'Budget cap must be positive and <=185')
    if not approve:
        return {'dry_run': True, 'action': action, 'job': job, 'config': cfg, 'quote_usd': cost, 'budget_cap_usd': str(ceiling), 'config_note': 'launch-review config hash includes verified training_file and validation_file IDs'}
    if action in ('monitor', 'cancel'):
        require(action != 'monitor' or resume, 'Monitor requires --resume')
        with lock(run):
            mh = digest(run/'manifest.json')
            events = history(run)
            require(all(e.get('manifest', mh) == mh for e in events), 'Ledger belongs to another manifest')
            state = next((e for e in reversed(events) if e['action'] == 'job-created' and e['job'] == job), None)
            require(state is not None, 'No recorded remote job; resume never creates one')
            remote_id = state['remote_id']
        # Release the coordinator lock between polls so explicit cancellation works.
        with client() as sdk:
            if action == 'cancel':
                sdk.fine_tuning.cancel(remote_id)
                with lock(run):
                    event(run, 'cancel-requested', job=job, manifest=mh)
            deadline = time.monotonic() + 48*3600
            while True:
                result = sdk.fine_tuning.retrieve(remote_id)
                status = str(result.status).lower()
                with lock(run):
                    event(run, 'status', job=job, status=status, manifest=mh)
                if status in ('completed', 'cancelled', 'canceled', 'error', 'failed'):
                    return {'status': status, 'reservation_retained': True}
                require(time.monotonic() < deadline, 'Monitor deadline; remote work is not cancelled')
                time.sleep(60)
    with lock(run):
        events = history(run); mh = digest(run/'manifest.json')
        require(all(e.get('manifest', mh) == mh for e in events), 'Ledger belongs to another manifest')
        state = next((e for e in reversed(events) if e['action'] == 'job-created' and e['job'] == job), None)
        with client() as sdk:
            if action == 'upload':
                for split in ('train', 'val'):
                    name = f'{split}.pilot.jsonl' if job == 'pilot-4b' else f'{split}.jsonl'
                    require(not any(e['action'] == 'upload-intent' and e.get('name') == name for e in events), 'Prior upload intent exists; reconcile remotely before retry')
                    event(run, 'upload-intent', name=name, manifest=mh)
                    result = sdk.files.upload(file=run/name, purpose='fine-tune', check=False)
                    deadline = time.monotonic() + 3600
                    while True:
                        metadata = sdk.files.retrieve(result.id).model_dump(mode='json')
                        status = metadata.get('processing_status')
                        require(status not in ('FAILED', 'INVALID_FORMAT'), 'Remote file processing failed')
                        if status == 'COMPLETED':
                            break
                        require(time.monotonic() < deadline, 'Upload processing deadline; reconcile before retry')
                        time.sleep(60)
                    report = metadata.get('validation_report') or {}
                    require(report.get('valid') is True and report.get('nlines') == manifest['stats']['pilot' if split == 'train' and job == 'pilot-4b' else split]['rows'] and metadata.get('bytes') == manifest['files'][name]['bytes'], 'Remote file identity not verified')
                    event(run, 'file-verified', name=name, remote_id=result.id, manifest=mh)
                return {'uploaded': True}
            if action == 'reconcile':
                require(state is None, 'Job already recorded; nothing to reconcile')
                pending = [e for e in live_intents(events) if e['job'] == job]
                require(bool(pending), 'No unreconciled launch intent')
                suffixes = [e['config_sha256'][:24] for e in pending]
                remote = sdk.fine_tuning.list().data
                found = [j.id for j in remote if any(x in str(getattr(j, 'suffix', None) or '') + str(getattr(j, 'output_name', None) or '') for x in suffixes)]
                if found:
                    require(len(found) == 1 and len(pending) == 1, 'Ambiguous remote jobs; reconcile manually')
                    event(run, 'job-created', job=job, remote_id=found[0], manifest=mh, reconciled=True)
                    return {'job_id': found[0], 'reconciled': 'existing'}
                for e in pending:
                    event(run, 'launch-absent-reconciled', job=job, config_sha256=e['config_sha256'], remote_jobs_seen=len(remote), manifest=mh)
                return {'reconciled': 'absent', 'released_usd': str(sum(Decimal(e['reserved_usd']) for e in pending))}
            if action == 'launch':
                require(not any(e['job'] == job for e in live_intents(events)), 'Prior launch intent exists; run reconcile before retry')
                # These independent review gates must be explicitly recorded by the operator.
                approval = read(run/'launch-review.json')
                require(approval.get('manifest_sha256') == mh and approval.get('source_leakage_reviewed') is True and approval.get('remote_mask_preview_reviewed') is True and approval.get('pilot_gate_passed', job == 'pilot-4b') is True, 'Missing manifest-bound operator launch review')
                reserved = sum((Decimal(e['reserved_usd']) for e in live_intents(events)), Decimal(0))
                reservation = max(Decimal(5 if job == 'pilot-4b' else 41), Decimal(cost)*Decimal('1.10'))
                require(reserved + reservation + Decimal('15.98') <= ceiling, 'Campaign budget cap exceeded')
                for split in ('train', 'val'):
                    name = f'{split}.pilot.jsonl' if job == 'pilot-4b' else f'{split}.jsonl'
                    match = next((e for e in reversed(events) if e['action'] == 'file-verified' and e['name'] == name), None)
                    require(match is not None, 'Upload and verify files first')
                    cfg['training_file' if split == 'train' else 'validation_file'] = match['remote_id']
                ch = hashlib.sha256(packed(cfg)).hexdigest(); cfg['suffix'] = ch[:24]
                remote_quote = Decimal(str(approval['remote_quote_usd']))
                require(remote_quote.is_finite() and remote_quote >= 4 and remote_quote <= Decimal(cost)*Decimal('1.10'), 'Invalid remote quote or >10% above local projection')
                require(approval.get('config_sha256') == ch, 'Launch review must bind exact config SHA256')
                event(run, 'launch-intent', job=job, reserved_usd=str(reservation), config_sha256=ch, manifest=mh)
                result = create_job(sdk, cfg)
                event(run, 'job-created', job=job, remote_id=result.id, manifest=mh)
                return {'job_id': result.id}
            require(state is not None, 'No recorded remote job; resume never creates one')
            remote_id = state['remote_id']
            require(checkpoint in ('adapter', 'merged'), 'Checkpoint must be adapter or merged')
            require(str(sdk.fine_tuning.retrieve(remote_id).status).lower() == 'completed', 'Download requires completed job')
            import shutil
            require(shutil.disk_usage(run).free >= 80*1024**3, 'Download requires 80 GiB free')
            target = run/f'{job}-{checkpoint}.tar.zst'
            require(not target.exists(), 'Artifact already exists')
            with sdk.fine_tuning.with_streaming_response.content(ft_id=remote_id, checkpoint=checkpoint) as response:
                size = 0
                with target.open('xb') as handle:
                    for chunk in response.iter_bytes():
                        size += len(chunk); require(size <= 40*1024**3, 'Download exceeds 40 GiB')
                        handle.write(chunk)
            event(run, 'downloaded', job=job, checkpoint=checkpoint, sha256=digest(target), bytes=size, manifest=mh)
            return {'downloaded': target.name, 'authenticity': 'local receipt hash only; no extraction or execution'}


def report(action: Any) -> None:
    try:
        typer.echo(json.dumps(action(), indent=2, default=str))
    except (ValueError, OSError, KeyError, ImportError) as exc:
        typer.echo(json.dumps({'error': str(exc) if isinstance(exc, GuardError) else type(exc).__name__}))
        raise typer.Exit(2) from None
    except Exception:
        # SDK errors can contain credentials, signed URLs or response bodies.
        typer.echo('{"error":"SDK operation failed; intent retained, reconcile before retry"}')
        raise typer.Exit(3) from None


@app.command()
def preflight(source: SourceVersion = SourceVersion.v51, run_dir: Path = RUN, tokenizer_root: Path | None = None, attest_fictional: bool = False, max_seq_length: int | None = None, pilot: bool = False) -> None:
    """Freeze train/val and a deterministic whole-statement plus categorization pilot."""
    report(lambda: preflight_impl(source, run_dir, tokenizer_root, attest_fictional, max_seq_length))


@app.command()
def quote(run_dir: Path = RUN, pilot: bool = False) -> None:
    """Local Decimal billing projection, including masked prompt tokens."""
    def action() -> Any:
        with lock(run_dir):
            manifest = frozen(run_dir); result = prices(manifest)
            event(run_dir, 'quote', manifest=digest(run_dir/'manifest.json'), **result)
            return result | {'max_seq_length': manifest['max_seq_length'], 'packing': True, 'tokens': manifest['stats']}
    report(action)


def register(name: str) -> None:
    def command(run_dir: Path = RUN, job: str = 'pilot-4b', pilot: bool = False, approve_spend: bool = False, budget_cap_usd: str = '185', learning_rate: float | None = None, checkpoint: str = 'adapter', resume: bool = False) -> None:
        report(lambda: network(name, run_dir, job, pilot, approve_spend, budget_cap_usd, learning_rate, checkpoint, resume))
    command.__name__ = name
    app.command(name=name)(command)


for _name in ('upload', 'launch', 'reconcile', 'monitor', 'download', 'cancel'):
    register(_name)


@app.command('verify-download')
def verify_download(run_dir: Path = RUN, job: str = 'pilot-4b', checkpoint: str = 'adapter') -> None:
    """Verify receipt hashes only; never deserialize or extract model code."""
    def action() -> Any:
        require(job in JOBS and checkpoint in ('adapter', 'merged'), 'Invalid artifact selector')
        with lock(run_dir):
            frozen(run_dir)
            receipt = next((e for e in reversed(history(run_dir)) if e['action'] == 'downloaded' and e['job'] == job and e['checkpoint'] == checkpoint), None)
            require(receipt is not None, 'No completed download receipt')
            target = run_dir/f'{job}-{checkpoint}.tar.zst'
            require(digest(target) == receipt['sha256'] and target.stat().st_size == receipt['bytes'], 'Download integrity mismatch')
            return {'receipt_integrity': True, 'offline_load': 'not performed', 'provider_authenticity': 'not established'}
    report(action)
