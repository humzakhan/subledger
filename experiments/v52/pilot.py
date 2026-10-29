"""One explicitly approved fictional v5.2 pilot. CPU preparation only."""
from __future__ import annotations

import json
import os
import platform
from collections import defaultdict
from pathlib import Path

os.environ.update(USE_TORCH='0', USE_TF='0', CUDA_VISIBLE_DEVICES='', TOKENIZERS_PARALLELISM='false')
from finlab.train import together as t

ROOT = Path('F:/projects/finance-models-data/training')
SOURCE = ROOT / 'v52-20261029-r4'
RUN = ROOT / 'together-v52-pilot-20261029'
TOKENIZER = Path(os.environ['TEMP']) / 'finlab-together-research/4B'
KINDS = ('cat_full', 'cat_compact', 'qa_currency', 'qa_closing', 'reconciliation', 'full_extraction', 'summary', 'continuation')


def build() -> None:
    from transformers import AutoTokenizer
    source = t.read(SOURCE / 'manifest.json')
    for name in ('train.jsonl', 'val.jsonl', 'source-rows.json'):
        t.require(t.digest(t.safe(SOURCE/name, ROOT)) == source['files'][name], 'Source hash mismatch')
    metadata = t.read(SOURCE/'source-rows.json')
    tok = AutoTokenizer.from_pretrained(TOKENIZER, local_files_only=True)
    RUN.mkdir(exist_ok=False)
    stats, files, sidecar = {}, {}, []
    dropped = defaultdict(int)
    for split in ('train', 'val'):
        provenance = [r for r in metadata if r['split'] == split]
        data = list(t.rows(SOURCE/f'{split}.jsonl'))
        t.require(len(data) == len(provenance), 'Sidecar length mismatch')
        buckets = defaultdict(list)
        for i, (row, meta) in enumerate(zip(data, provenance)):
            t.chat(row)
            if meta['kind'] in ('qa_currency', 'qa_closing', 'reconciliation'):
                answer = json.loads(row['messages'][-1]['content'])['answer']
                if len(row['messages'][-1]['content']) > 300 or answer is not None and (not isinstance(answer, str) or len(answer) > 300):
                    dropped[split] += 1
                    continue
            key = t.hashlib.sha256(f'20261029:{split}:{i}'.encode()).hexdigest()
            buckets[meta['kind']].append((key, i, row, meta))
        # Train: 200 full-prefix rows plus 700 of each other kind (~$3.5).
        quotas = {k: (200 if k == 'cat_full' else 700) for k in KINDS} if split == 'train' else {k: (30 if k in ('cat_full','cat_compact') else 32) for k in KINDS}
        selected = sorted(x for k in KINDS for x in sorted(buckets[k])[:quotas[k]])
        t.require(len(selected) == sum(quotas.values()), 'Insufficient stratum')
        lengths, mix = [], defaultdict(lambda: {'rows':0, 'tokens':0})
        path = RUN/f'{split}.pilot.jsonl'
        with path.open('xb') as out:
            for _, i, row, meta in selected:
                encoded = tok.apply_chat_template(row['messages'], tokenize=True, add_generation_prompt=False, enable_thinking=False)
                n = len(encoded['input_ids'] if hasattr(encoded, 'keys') else encoded)
                t.require(n <= 16384, 'Sequence overflow')
                lengths.append(n)
                mix[meta['kind']]['rows'] += 1; mix[meta['kind']]['tokens'] += n
                out.write(t.packed(row)+b'\n')
                sidecar.append(dict(meta, slice_source_index=i))
        stats[split] = {'rows':len(lengths), 'tokens':sum(lengths), 'max':max(lengths), 'mix':dict(mix)}
        files[path.name] = {'sha256':t.digest(path), 'bytes':path.stat().st_size}
    stats['pilot'] = stats['train']
    t.write(RUN/'source-rows.json', sidecar)
    files['source-rows.json'] = {'sha256':t.digest(RUN/'source-rows.json')}
    manifest = dict(version='v52-pilot-1', fictional_attestation=True, max_seq_length=16384, packing=True, stats=stats, files=files,
        source_manifest_sha256=t.digest(SOURCE/'manifest.json'), python=platform.python_version(),
        bench_manifest_sha256=t.digest(Path('F:/projects/finance-models-data/bench/bench-v1/manifest.json')),
        tokenizer_sha256={p.name:t.digest(p) for p in TOKENIZER.iterdir() if p.is_file()}, dropped_scalar_rows=dict(dropped),
        calibrated_projection_usd=.34*(stats['train']['tokens']*.83+stats['val']['tokens']*.86)/1e6)
    t.write(RUN/'manifest.json', manifest)
    (RUN/'SHA256SUMS').write_text(t.digest(RUN/'manifest.json')+'  manifest.json\n', encoding='utf8')
    print(json.dumps({'stats':stats,'projection':manifest['calibrated_projection_usd']}))


if __name__ == '__main__':
    build()
