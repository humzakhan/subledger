"""Diagnose archived public predictions; no inference, private access or label tuning."""
from __future__ import annotations

from collections import Counter, defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path
import numpy as np
from transformers import AutoTokenizer

from smoke_common import REPORTS, sha, write
from smoke_train_llm import MODEL, output_metrics

ARCHIVE = REPORTS / 'smoke_round1'


def main() -> None:
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False)
    data = [json.loads(line) for line in (ARCHIVE / 'tasks/llm/val.jsonl').read_text().splitlines()]
    result: dict = {'schema': 'gate6-diagnosis-2', 'models': {}, 'fictional_mismatches': [],
                    'normalization': 'Available transaction_date else posting_date; year retained; exact Decimal value without quantization; NFKC/casefold word descriptors.',
                    'schema_sha256': sha(Path(__file__).parent / 'tickmark-extract-1.schema.json')}
    for name in ('base', 'adapter'):
        records = json.loads((ARCHIVE / ('smoke_predictions_' + name + '.json')).read_text())
        lengths, limits, ratios, full_lengths, full_limits, failures = [], [], [], [], [], []
        expected, predictions = [], []
        for record in records:
            item = data[record['source_index']]
            gold = json.loads(item['messages'][-1]['content'])
            raw, budget = record['prediction'], record['max_new_tokens']
            tokens = len(tokenizer.encode(raw, add_special_tokens=False))
            lengths.append(tokens)
            limits.append(budget)
            ratios.append(tokens / budget)
            expected.append(gold)
            predictions.append(raw)
            if gold['task'] == 'full_extraction':
                full_lengths.append(tokens)
                full_limits.append(budget)
            try:
                pred = json.loads(raw)
            except json.JSONDecodeError as exc:
                types = []
                if tokens >= budget - 3:
                    types.append('likely_truncation')
                if raw.startswith('```'):
                    types.append('markdown_fence')
                if 'escape' in exc.msg.lower():
                    types.append('invalid_escape')
                if not types:
                    types.append('other_json_syntax')
                failures.append({'source_index': record['source_index'], 'task': gold['task'],
                                 'types': types, 'error': str(exc), 'decoded_output_tokens': tokens,
                                 'limit': budget, 'tail': raw[-200:]})
                continue
            if name == 'adapter' and gold['task'] == 'full_extraction' and isinstance(pred, dict):
                for g in gold['transactions'] or []:
                    candidates = [r for r in pred.get('transactions') or [] if isinstance(r, dict)]
                    if not candidates:
                        continue
                    p = max(candidates, key=lambda r: SequenceMatcher(None, str(g['description']), str(r.get('description'))).ratio())
                    if p != g and len(result['fictional_mismatches']) < 3:
                        entry = {'source_index': record['source_index'], 'gold': g, 'predicted': p}
                        result['fictional_mismatches'].append(entry)
                        print('FICTIONAL_MISMATCH', json.dumps(entry, ensure_ascii=False), flush=True)
        result['models'][name] = {'cached_rescored': output_metrics(expected, predictions),
                                 'decoded_output_tokens_p95': float(np.percentile(lengths, 95)),
                                 'limit_p95': float(np.percentile(limits, 95)),
                                 'output_to_limit_ratio_p95': float(np.percentile(ratios, 95)),
                                 'full_extraction_output_tokens_p95': float(np.percentile(full_lengths, 95)),
                                 'full_extraction_limit_p95': float(np.percentile(full_limits, 95)),
                                 'full_extraction_near_limit_n': sum(n >= b - 3 for n, b in zip(full_lengths, full_limits)),
                                 'failure_types': dict(Counter(t for f in failures for t in f['types'])),
                                 'failures': failures,
                                 'length_method': 'Retokenized decoded text; original EOS/whitespace were not retained, so cap hits are inferred within three tokens.'}
    conflicts = {}
    for split in ('train', 'val', 'test'):
        signatures = defaultdict(Counter)
        for line in (ARCHIVE / 'tasks/matcher' / (split + '.jsonl')).read_text().splitlines():
            pair = json.loads(line)
            signatures[json.dumps([pair['left'], pair['right']], sort_keys=True)][pair['label']] += 1
        both = [c for c in signatures.values() if len(c) > 1]
        conflicts[split] = {'groups': len(both), 'positives': sum(c['positive'] for c in both),
                            'negatives': sum(c['negative'] for c in both)}
    result['identical_input_label_conflicts'] = conflicts
    write(REPORTS / 'smoke_diagnosis.json', result)
    print(json.dumps({k: {x: y for x, y in v.items() if x not in ('failures', 'cached_rescored')} for k, v in result['models'].items()}), flush=True)


if __name__ == '__main__':
    main()
