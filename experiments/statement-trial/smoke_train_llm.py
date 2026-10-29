"""Offline public-only Qwen3.5 QLoRA smoke; training and base/adapter scoring."""
from __future__ import annotations

import argparse
from datetime import date
from collections import Counter
from contextlib import nullcontext
import gc
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
from decimal import Decimal, InvalidOperation
import re
import subprocess
import threading
import time
import unicodedata
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from jsonschema import Draft202012Validator, FormatChecker
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (AutoTokenizer, BitsAndBytesConfig, Qwen3_5ForCausalLM,
                          StoppingCriteria, StoppingCriteriaList, get_cosine_schedule_with_warmup)

from smoke_common import HERE, REPORTS, normalized_descriptor, provenance, rows, sha, write

MODEL = Path('/mnt/d/models/qwen35-4b')
ADAPTER = Path.home() / 'tickmark-train/adapter'
MAX_LENGTH = 2048


def row_key(row: dict) -> tuple:
    """Available primary date; exact Decimal value, with no rounding or year inference."""
    raw_date = row.get('transaction_date') or row.get('posting_date')
    normalized_date = raw_date
    if isinstance(raw_date, str) and re.fullmatch(r'\d{4}[-/]\d{2}[-/]\d{2}', raw_date):
        try:
            normalized_date = date.fromisoformat(raw_date.replace('/', '-')).isoformat()
        except ValueError:
            pass
    amount = row.get('amount')
    if isinstance(amount, str):
        spelling = unicodedata.normalize('NFKC', amount).strip().replace('\N{MINUS SIGN}', '-')
        if re.fullmatch(r'[+-]?\d+(?:\.\d+)?', spelling):
            try:
                amount = Decimal(spelling)
            except InvalidOperation:
                pass
    return normalized_date, amount, normalized_descriptor(row.get('description'))


class MemorySamples:
    def __init__(self) -> None:
        self.stop = threading.Event()
        self.samples: list[dict[str, Any]] = []
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.error: str | None = None
        self.start = time.monotonic()

    def run(self) -> None:
        while not self.stop.is_set():
            try:
                output = subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used,utilization.gpu',
                                                  '--format=csv,noheader,nounits'], text=True, timeout=5)
                used, util = map(int, output.strip().splitlines()[0].split(','))
                self.samples.append({'seconds': round(time.monotonic() - self.start, 2), 'used_mib': used, 'utilization_percent': util})
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                self.error = type(exc).__name__
            self.stop.wait(2)

    def __enter__(self) -> MemorySamples:
        self.thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.stop.set()
        self.thread.join(6)
        write(REPORTS / 'smoke_gpu_samples.json', {'samples': self.samples, 'error': self.error})


def chat(tokenizer: Any, messages: list[dict], *, prompt: bool) -> list[int]:
    return tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                                         add_generation_prompt=prompt, enable_thinking=False)


def tokenize(tokenizer: Any) -> tuple[dict, list[dict], list[dict]]:
    stats, prepared = {}, {}
    for split in ('train', 'val'):
        values, kept = [], []
        data = rows('llm', split)
        for i, example in enumerate(data):
            messages = example['messages']
            prefix = chat(tokenizer, messages[:-1], prompt=True)
            full = chat(tokenizer, messages, prompt=False)
            if full[:len(prefix)] != prefix:
                raise ValueError('chat template assistant prefix mismatch; refusing incorrect assistant loss mask')
            values.append(len(full))
            if len(full) <= MAX_LENGTH:
                if len(prefix) >= len(full):
                    raise ValueError('example has no assistant tokens')
                kept.append({'index': i, 'input_ids': full, 'prompt_length': len(prefix),
                             'expected': json.loads(messages[-1]['content'])})
        stats[split] = {'n': len(values), 'p50': float(np.percentile(values, 50)),
                        'p95': float(np.percentile(values, 95)), 'max': max(values),
                        'dropped_over_2048': len(values) - len(kept), 'kept': len(kept)}
        prepared[split] = kept
    stats['method'] = 'Real Qwen chat template including assistant, enable_thinking=False; NumPy linear percentiles'
    write(REPORTS / 'smoke_tokens.json', stats)
    print('TOKEN_LENGTHS', json.dumps(stats), flush=True)
    return stats, prepared['train'], prepared['val'][:200]


def output_metrics(expected: list[dict], predictions: list[str]) -> dict:
    validator = Draft202012Validator(json.loads((HERE / 'tickmark-extract-1.schema.json').read_text()), format_checker=FormatChecker())
    parsed = valid = summary_correct = summary_total = qa_correct = qa_total = tp = fp = fn = 0
    by_task: dict[str, dict] = {}
    for gold, raw in zip(expected, predictions):
        try:
            pred = json.loads(raw)
            parsed += 1
        except (json.JSONDecodeError, ValueError):
            pred = None
        schema_ok = validator.is_valid(pred)
        valid += int(schema_ok)
        task = gold['task']
        counts = by_task.setdefault(task, {'n': 0, 'parsed': 0, 'schema_valid': 0})
        counts['n'] += 1
        counts['parsed'] += int(pred is not None)
        counts['schema_valid'] += int(schema_ok)
        obj = pred if isinstance(pred, dict) else {}
        summary = obj.get('summary') if isinstance(obj.get('summary'), list) else []
        for item in gold['summary'] or []:
            summary_total += 1
            summary_correct += int(any(isinstance(p, dict) and all(p.get(k) == item[k] for k in ('field', 'value', 'unit', 'account')) for p in summary))
        if task == 'question_answering':
            qa_total += 1
            answer = obj.get('answer')
            qa_correct += int(isinstance(answer, dict) and 'value' in answer and answer['value'] == gold['answer']['value'])

        def row_keys(records: Any) -> Counter:
            if not isinstance(records, list):
                return Counter()
            result: Counter = Counter()
            for row in records:
                if not isinstance(row, dict):
                    result[('__invalid__', repr(row))] += 1
                    continue
                if any(not isinstance(row.get(k), (str, type(None))) for k in ('transaction_date', 'posting_date', 'amount', 'description')):
                    result[('__invalid__', repr(row))] += 1
                else:
                    result[row_key(row)] += 1
            return result

        if task == 'full_extraction':
            truth_rows, pred_rows = row_keys(gold['transactions']), row_keys(obj.get('transactions'))
            matches = sum((truth_rows & pred_rows).values())
            tp += matches
            fp += sum(pred_rows.values()) - matches
            fn += sum(truth_rows.values()) - matches
    n = len(expected)
    return {'n': n, 'json_parse_rate': parsed / n if n else None, 'schema_valid_rate': valid / n if n else None,
            'summary_field_exact_match': summary_correct / summary_total if summary_total else None,
            'summary_correct': summary_correct, 'summary_total': summary_total,
            'transaction_row_precision': tp / (tp + fp) if tp + fp else 0.0,
            'transaction_row_recall': tp / (tp + fn) if tp + fn else 0.0,
            'transaction_row_f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
            'row_tp': tp, 'row_fp': fp, 'row_fn': fn,
            'question_answer_exact_match': qa_correct / qa_total if qa_total else None,
            'qa_correct': qa_correct, 'qa_total': qa_total, 'by_task': by_task}


def evaluate(model: Any, tokenizer: Any, examples: list[dict], name: str, *, base: bool,
             batch_size: int = 4, expanded_budget: bool = False) -> dict:
    model.eval()
    model.config.use_cache = True
    predictions, expected, budgets, records, generated = [], [], [], [], 0
    start = time.monotonic()
    context = model.disable_adapter() if base else nullcontext()
    class PerExampleBudget(StoppingCriteria):
        def __init__(self, width: int, limits: list[int]):
            self.width = width
            self.limits = torch.tensor(limits, device='cuda')

        def __call__(self, input_ids: torch.Tensor, scores: Any, **kwargs: Any) -> torch.Tensor:
            return input_ids.shape[1] - self.width >= self.limits

    # Group similar prompt lengths to reduce left padding; both models use identical examples/budgets.
    ordered = sorted(examples, key=(lambda e: len(e['input_ids']) - e['prompt_length'])
                     if expanded_budget else (lambda e: e['prompt_length']))
    with context, torch.inference_mode():
        for offset in range(0, len(ordered), batch_size):
            group = ordered[offset:offset + batch_size]
            prompts = [item['input_ids'][:item['prompt_length']] for item in group]
            limits = [min(MAX_LENGTH - len(p), math.ceil((len(e['input_ids']) - len(p)) * 1.25) + 64)
                      for p, e in zip(prompts, group)]
            if expanded_budget:
                limits = [min(4096, max(512,
                                        math.ceil((len(e['input_ids']) - len(p)) * 1.5) + 128))
                          for p, e in zip(prompts, group)]
                limits = [min(4096, int(e.get('output_budget', budget))) for e, budget in zip(group, limits)]
            width = max(map(len, prompts))
            batch = torch.full((len(group), width), tokenizer.pad_token_id, device='cuda', dtype=torch.long)
            mask = torch.zeros_like(batch)
            for i, prompt in enumerate(prompts):
                batch[i, -len(prompt):] = torch.tensor(prompt, device='cuda')
                mask[i, -len(prompt):] = 1
            result = model.generate(input_ids=batch, attention_mask=mask,
                                    do_sample=False, max_new_tokens=max(limits), use_cache=True,
                                    stopping_criteria=StoppingCriteriaList([PerExampleBudget(width, limits)]),
                                    pad_token_id=tokenizer.pad_token_id, eos_token_id=tokenizer.eos_token_id)
            for item, ids, budget in zip(group, result, limits):
                continuation = ids[width:width + budget].tolist()
                if tokenizer.eos_token_id in continuation:
                    continuation = continuation[:continuation.index(tokenizer.eos_token_id) + 1]
                predictions.append(tokenizer.decode(continuation, skip_special_tokens=True).strip())
                expected.append(item['expected'])
                budgets.append(budget)
                generated += len(continuation)
                records.append({'source_index': item['index'], 'prediction': predictions[-1],
                                'max_new_tokens': budget, 'generated_tokens': len(continuation),
                                'stop_reason': 'eos' if tokenizer.eos_token_id in continuation else 'length'})
            print('EVAL', name, min(offset + len(group), len(ordered)), '/', len(ordered),
                  'seconds', round(time.monotonic() - start, 1), flush=True)
            write(REPORTS / ('smoke_predictions_' + name + '.json'), records)
    elapsed = time.monotonic() - start
    write(REPORTS / ('smoke_predictions_' + name + '.json'), records)
    return {**output_metrics(expected, predictions), 'wall_seconds': elapsed, 'generated_tokens': generated,
            'generated_tokens_per_second': generated / elapsed,
            'max_new_tokens_min_max': [min(budgets), max(budgets)] if budgets else [],
            'eval_source_indices': [e['index'] for e in ordered],
            'output_tokens_p95': float(np.percentile([r['generated_tokens'] for r in records], 95)),
            'length_stops': sum(r['stop_reason'] == 'length' for r in records)}


def train(model: Any, examples: list[dict], dtype: torch.dtype) -> dict:
    from bitsandbytes.optim import AdamW8bit
    model.train()
    model.config.use_cache = False
    optimizer = AdamW8bit([p for p in model.parameters() if p.requires_grad], lr=2e-4)
    steps = math.ceil(len(examples) / 16)
    scheduler = get_cosine_schedule_with_warmup(optimizer, math.ceil(steps * 0.03), steps)
    order = list(range(len(examples)))
    random.Random(128).shuffle(order)
    losses, logs = [], []
    optimizer.zero_grad(set_to_none=True)
    torch.cuda.synchronize()
    start, tokens, assistant_tokens = time.monotonic(), 0, 0
    step = 0
    for pos, index in enumerate(order):
        item = examples[index]
        ids = torch.tensor([item['input_ids']], device='cuda')
        prefix = item['prompt_length']
        positions = torch.arange(prefix - 1, ids.shape[1] - 1, device='cuda')
        target = ids[:, prefix:]
        group_size = min(16, len(examples) - (pos // 16) * 16)
        with torch.autocast('cuda', dtype=dtype):
            output = model(input_ids=ids, attention_mask=torch.ones_like(ids), logits_to_keep=positions, use_cache=False)
            loss = F.cross_entropy(output.logits.reshape(-1, output.logits.shape[-1]), target.reshape(-1))
        if not torch.isfinite(loss):
            raise FloatingPointError('non-finite assistant training loss')
        loss_value = loss.item()
        (loss / group_size).backward()
        losses.append(loss_value)
        tokens += ids.numel()
        assistant_tokens += target.numel()
        del output, loss, ids, target, positions
        if (pos + 1) % 16 == 0 or pos + 1 == len(order):
            torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad(set_to_none=True)
            step += 1
            if step % 10 == 0 or step == 1 or step == steps:
                log = {'step': step, 'examples': pos + 1, 'loss': float(np.mean(losses[-min(160, len(losses)):])),
                       'learning_rate': scheduler.get_last_lr()[0], 'wall_seconds': time.monotonic() - start}
                logs.append(log)
                write(REPORTS / 'smoke_training_progress.json', {'logs': logs, 'microbatch_losses': losses})
                print('TRAIN', json.dumps(log), flush=True)
    torch.cuda.synchronize()
    elapsed = time.monotonic() - start
    model.save_pretrained(ADAPTER)
    del optimizer, scheduler
    gc.collect()
    torch.cuda.empty_cache()
    window = min(160, max(1, len(losses) // 4))
    return {'examples': len(examples), 'optimizer_steps': steps, 'loss_logs': logs,
            'loss_first_window': float(np.mean(losses[:window])), 'loss_last_window': float(np.mean(losses[-window:])),
            'loss_decreases': bool(np.mean(losses[-window:]) < np.mean(losses[:window])), 'no_nan': True,
            'wall_seconds': elapsed, 'input_tokens': tokens, 'assistant_tokens': assistant_tokens,
            'tokens_per_second': tokens / elapsed, 'assistant_tokens_per_second': assistant_tokens / elapsed,
            'adapter_path': str(ADAPTER), 'adapter_files_sha256': {p.name: sha(p) for p in ADAPTER.iterdir() if p.is_file()}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--tokenize-only', action='store_true')
    args = parser.parse_args()
    if os.environ.get('HF_HUB_OFFLINE') != '1' or os.environ.get('TRANSFORMERS_OFFLINE') != '1':
        raise RuntimeError('offline environment is required')
    torch.set_num_threads(8)
    torch.manual_seed(128)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id
    stats, training, validation = tokenize(tokenizer)
    if args.tokenize_only:
        return
    if not training or not validation:
        raise ValueError('no retained training/validation examples')
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    report: dict[str, Any] = {'status': 'running', 'tokens': stats, 'settings': {
        'quantization': 'nf4', 'double_quantization': True, 'compute_dtype': str(dtype),
        'lora_r': 16, 'lora_alpha': 32, 'lora_dropout': 0.05, 'target_modules': 'all-linear',
        'max_sequence_length': 2048, 'batch_size': 1, 'gradient_accumulation': 16,
        'gradient_checkpointing': True, 'learning_rate': 2e-4, 'schedule': 'cosine', 'warmup_fraction': 0.03,
        'epochs': 1, 'loss': 'assistant tokens only, including assistant end marker', 'optimizer': 'AdamW8bit',
        'evaluation': 'first 200 retained val; batch 8 by expected output size; greedy; output cap up to 4096 independent of training sequence length; no schema-constrained decoding'},
        'model': json.loads((MODEL / 'smoke-model-manifest.json').read_text()),
        'versions': {p: importlib.metadata.version(p) for p in ('torch', 'transformers', 'peft', 'bitsandbytes', 'accelerate', 'datasets')},
        'provenance': provenance('llm', ('train', 'val')),
        'metric_contract': {'rows': 'full-extraction-only micro multiset F1; available transaction_date else posting_date, exact Decimal value with Unicode-minus normalization and no rounding, NFKC/casefold word-normalized description; all missing/extra rows scored',
                            'summary': 'gold field/value/unit/account tuples exact; missing/invalid JSON is incorrect',
                            'qa': 'answer.value exact including explicit null; absent answer is incorrect'}}
    write(REPORTS / 'smoke_llm.json', report)
    started = time.monotonic()
    with MemorySamples() as monitor:
        try:
            torch.cuda.reset_peak_memory_stats()
            model = Qwen3_5ForCausalLM.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False,
                dtype=dtype, device_map={'': 0}, attn_implementation='sdpa',
                quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                    bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype))
            model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True,
                gradient_checkpointing_kwargs={'use_reentrant': False})
            # PEFT promotes frozen embeddings to fp32; bf16 retains their precision while saving >1 GiB.
            model.get_input_embeddings().to(dtype=dtype)
            model.get_output_embeddings().to(dtype=dtype)
            model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05,
                target_modules='all-linear', bias='none', task_type='CAUSAL_LM'))
            report['trainable_parameters'] = sum(p.numel() for p in model.parameters() if p.requires_grad)
            report['base'] = evaluate(model, tokenizer, validation, 'base', base=True, batch_size=8, expanded_budget=True)
            write(REPORTS / 'smoke_llm.json', report)
            report['training'] = train(model, training, dtype)
            write(REPORTS / 'smoke_llm.json', report)
            report['adapter'] = evaluate(model, tokenizer, validation, 'adapter', base=False, batch_size=8, expanded_budget=True)
            report['status'] = 'complete'
        except Exception as exc:
            report['status'] = 'failed'
            report['failure'] = {'type': type(exc).__name__, 'message': str(exc)}
            raise
        finally:
            report['wall_seconds'] = time.monotonic() - started
            report['peak_torch_allocated_bytes'] = torch.cuda.max_memory_allocated()
            report['peak_torch_reserved_bytes'] = torch.cuda.max_memory_reserved()
            report['peak_nvidia_smi_mib'] = max((s['used_mib'] for s in monitor.samples), default=None)
            write(REPORTS / 'smoke_llm.json', report)


if __name__ == '__main__':
    main()
