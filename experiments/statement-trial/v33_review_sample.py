from __future__ import annotations
import json,hashlib,heapq,math
from collections import Counter
from pathlib import Path
ROOT=Path("/mnt/f/projects/finance-models-data/synthetic/v3.3-full/batches/pilot-001")
BASE=ROOT
SEED=2026102830

def read(path: Path) -> dict:
    if not any(path.resolve().is_relative_to(root) for root in (ROOT, BASE)):
        raise ValueError('report input escapes fictional release roots')
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('report JSON bound')
    return json.loads(path.read_text(encoding='utf-8'))

def records(path: Path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if len(line) > 4 * 1024 * 1024:
                raise ValueError('report JSONL row bound')
            yield json.loads(line)

def atomic(path: Path, value: object) -> None:
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)

def review_and_lengths() -> tuple[dict, dict]:
    # One deterministic hash-min example per format/task combination, then
    # split coverage, then hash-min fill. Selection never uses target quality.
    best = {}
    top = []
    lengths = {'4b': [], '9b': []}
    counts = Counter()
    for split in ('train', 'val', 'test', 'ood_test'):
        for row in records(ROOT / 'tasks/llm' / (split + '.jsonl')):
            score = int.from_bytes(hashlib.sha256(f'{SEED}:{row["id"]}'.encode()).digest(), 'big')
            counts[split] += 1
            for model in lengths:
                lengths[model].append(row['token_lengths'][model])
            for group in (('task_format', row['task_type'], row['input_format']), ('split', split)):
                if group not in best or score < best[group][0]:
                    best[group] = score, split, row
            item = (-score, row['id'], split, row)
            if len(top) < 30:
                heapq.heappush(top, item)
            elif item[0] > top[0][0]:
                heapq.heapreplace(top, item)
    chosen = {}
    for score, split, row in sorted(best.values(), key=lambda x: x[0]):
        chosen[row['id']] = (score, split, row)
    if len(chosen) > 30:
        raise ValueError('review stratum count exceeds preregistered sample size')
    for neg, _, split, row in sorted(top, reverse=True):
        if len(chosen) == 30:
            break
        chosen.setdefault(row['id'], (-neg, split, row))
    if len(chosen) != 30:
        raise ValueError('review sample is not 30')
    lines = ['# v3.3 pilot fixed-seed LLM review sample', '', f'Seed: {SEED}. Thirty task/format-stratified hash-selected examples. Selection does not use quality.',
             'Input is an excerpt (first 3500 characters); the assistant target is complete. Full source rows are retained in tasks/llm/<split>.jsonl.',
             'Fictional simulation labels; independent parent review pending. This report does not certify realism.', '']
    index = []
    for number, (_, split, row) in enumerate(sorted(chosen.values()), 1):
        messages = row['messages']
        user = next(m['content'] for m in messages if m['role'] == 'user')
        assistant = next(m['content'] for m in messages if m['role'] == 'assistant')
        identity = {'id': row['id'], 'split': split, 'format': row['input_format'], 'task': row['task_type'],
                    'source_sha256': row['source_sha256'], 'target_sha256': hashlib.sha256(assistant.encode()).hexdigest()}
        index.append(identity)
        lines += [f'## {number}. {row["id"]}', '', f'{split} / {row["input_format"]} / {row["task_type"]}; tokens {row["token_lengths"]}',
                  '', 'Input excerpt:', '', '```text', user[:3500], '```', '', 'Complete target:', '', '```json', assistant, '```', '']
    path = ROOT / 'reports/review_sample.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    atomic(ROOT / 'reports/review_sample_index.json', {'seed': SEED, 'examples': index, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    token_report = {'recommended_sequence_length': 8192, 'counts': dict(counts), 'models': {}}
    for model, values in lengths.items():
        values.sort()
        if not values:
            raise ValueError('missing lengths')
        token_report['models'][model] = {'examples': len(values), 'within_8192': sum(n <= 8192 for n in values),
            'fraction_within_8192': sum(n <= 8192 for n in values)/len(values),
            **{key: values[max(0, math.ceil(len(values) * p)-1)] for key,p in [('p50',.5),('p95',.95),('p99',.99)]}, 'max': values[-1]}
    atomic(ROOT / 'reports/token_length_distribution.json', token_report)
    return {'count': 30, 'path': str(path)}, token_report

if __name__=="__main__":
    print(json.dumps(review_and_lengths()))
