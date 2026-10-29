"""Offline targeted generation on the frozen 106-example public smoke cohort.

Regenerate full extraction and QA for BOTH models; reuse unchanged summary and
reconciliation outputs. No weights or target schema change, and no retraining.
"""
from __future__ import annotations

from copy import deepcopy
import gc
import json
import os
import re
import time

import torch
from peft import PeftModel, prepare_model_for_kbit_training
from transformers import AutoTokenizer, BitsAndBytesConfig, Qwen3_5ForCausalLM

from smoke_common import REPORTS, TASKS, HERE, sha, write
from smoke_train_llm import ADAPTER, MODEL, MemorySamples, chat, evaluate, output_metrics

ARCHIVE = REPORTS / 'smoke_round1'


def main() -> None:
    if any(os.environ.get(key) != '1' for key in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE')):
        raise RuntimeError('offline flags required')
    torch.set_num_threads(8)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False)
    prior = json.loads((ARCHIVE / 'smoke_llm.json').read_text())
    frozen = [json.loads(line) for line in (ARCHIVE / 'tasks/llm/val.jsonl').read_text().splitlines()]
    rebuilt = [json.loads(line) for line in (TASKS / 'llm/val.jsonl').read_text().splitlines()]
    headers = {}
    for example in rebuilt:
        found = re.search(r'<date_context>\n(.*?)\n</date_context>', example['messages'][1]['content'], re.S)
        if found:
            headers[example['source_id']] = found.group(1)
    indices = prior['base']['eval_source_indices']
    expected, changed, inputs, date_repairs = {}, [], [], 0
    for index in indices:
        example = frozen[index]
        messages = deepcopy(example['messages'])
        gold = json.loads(messages[-1]['content'])
        task = gold['task']
        if task == 'full_extraction':
            messages[0]['content'] += (' Use a printed year; do not guess one. A single Date column maps to posting_date; '
                                       'transaction_date requires an explicit transaction-date column. Header context is for interpreting row dates only.')
            header = headers.get(example['source_id'], '') if example['page_task'] else ''
            if header:
                messages[1]['content'] = messages[1]['content'].replace('<document>',
                    'Printed header context for row dates only; do not extract metadata or summary from it:\n'
                    '<date_context>\n' + header + '\n</date_context>\n<document>', 1)
            supported = messages[1]['content']
            for row_index, row in enumerate(gold['transactions'] or []):
                for field in ('transaction_date', 'posting_date'):
                    value = row[field]
                    if value and not re.search(r'(?<!\d)' + re.escape(value[:4]) + r'(?!\d)', supported):
                        row[field] = None
                        gold['unresolved'].append({'field': f'transactions[{row_index}].{field}',
                                                   'reason': 'year not printed in supplied excerpt or date context'})
                        date_repairs += 1
            messages[-1]['content'] = json.dumps(gold, ensure_ascii=False, separators=(',', ':'))
        elif task == 'question_answering':
            messages[0]['content'] += (' Transactions and summary are not requested. Never enumerate unresolved transaction-row fields. '
                                       'List unresolved requested answer/metadata fields only; return the complete JSON object and stop.')
        expected[index] = gold
        if task in ('full_extraction', 'question_answering'):
            prefix = chat(tokenizer, messages[:-1], prompt=True)
            target = tokenizer.encode(messages[-1]['content'], add_special_tokens=False)
            changed.append({'index': index, 'input_ids': prefix + target,
                            'prompt_length': len(prefix), 'expected': gold})
        inputs.append({'source_index': index, 'messages': messages, 'regenerated': task in ('full_extraction', 'question_answering')})
    write(REPORTS / 'smoke_fix_inputs.json', inputs)
    report = {'status': 'running', 'training_performed': False, 'cohort_n': len(indices),
              'regenerated_per_model': len(changed), 'reused_per_model': len(indices) - len(changed),
              'unsupported_gold_date_fields_repaired': date_repairs,
              'protocol': 'Frozen original cohort; full extraction and QA regenerated equally for base/adapter; other 62 cached outputs reused. Primary available ISO date, exact Decimal value, normalized descriptor; row F1 only on full extraction. Expanded output cap independent of training context length.',
              'inputs_sha256': sha(REPORTS / 'smoke_fix_inputs.json'),
              'original_val_sha256': sha(ARCHIVE / 'tasks/llm/val.jsonl'),
              'rebuilt_val_sha256': sha(TASKS / 'llm/val.jsonl'),
              'code_sha256': {p.name: sha(p) for p in (HERE / 'smoke_reevaluate.py', HERE / 'smoke_train_llm.py')},
              'schema_sha256': sha(HERE / 'tickmark-extract-1.schema.json')}
    write(REPORTS / 'smoke_fix_llm.json', report)
    start = time.monotonic()
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    with MemorySamples() as monitor:
        try:
            torch.cuda.reset_peak_memory_stats()
            base = Qwen3_5ForCausalLM.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False,
                dtype=dtype, device_map={'': 0}, attn_implementation='sdpa',
                quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                    bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype))
            base = prepare_model_for_kbit_training(base, use_gradient_checkpointing=False)
            base.get_input_embeddings().to(dtype=dtype)
            base.get_output_embeddings().to(dtype=dtype)
            model = PeftModel.from_pretrained(base, ADAPTER, local_files_only=True, is_trainable=False)
            for name in ('base', 'adapter'):
                generated = evaluate(model, tokenizer, changed, 'fix_' + name, base=name == 'base',
                                     batch_size=8, expanded_budget=True)
                replacements = {r['source_index']: r for r in json.loads((REPORTS / ('smoke_predictions_fix_' + name + '.json')).read_text())}
                old = json.loads((ARCHIVE / ('smoke_predictions_' + name + '.json')).read_text())
                merged = [replacements.get(r['source_index'], r) for r in old]
                predictions = [r['prediction'] for r in merged]
                metrics = output_metrics([expected[r['source_index']] for r in merged], predictions)
                report[name] = {**metrics, 'regeneration': generated}
                write(REPORTS / ('smoke_predictions_corrected_' + name + '.json'), merged)
                write(REPORTS / 'smoke_fix_llm.json', report)
                gc.collect()
                torch.cuda.empty_cache()
            report['status'] = 'complete'
        except Exception as exc:
            report.update(status='failed', failure={'type': type(exc).__name__, 'message': str(exc)})
            raise
        finally:
            report['wall_seconds'] = time.monotonic() - start
            report['peak_torch_allocated_bytes'] = torch.cuda.max_memory_allocated()
            report['peak_nvidia_smi_mib'] = max((s['used_mib'] for s in monitor.samples), default=None)
            write(REPORTS / 'smoke_fix_llm.json', report)


if __name__ == '__main__':
    main()
