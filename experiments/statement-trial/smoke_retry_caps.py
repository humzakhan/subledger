"""One bounded cap-only retry, shared between base/adapter on the same cohort."""
from __future__ import annotations

import json
import os
import shutil
import time

import torch
from peft import PeftModel, prepare_model_for_kbit_training
from transformers import AutoTokenizer, BitsAndBytesConfig, Qwen3_5ForCausalLM

from smoke_common import REPORTS, HERE, sha, write
from smoke_train_llm import ADAPTER, MODEL, MemorySamples, chat, evaluate, output_metrics


def main() -> None:
    if any(os.environ.get(k) != '1' for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE')):
        raise RuntimeError('offline flags required')
    report = json.loads((REPORTS / 'smoke_fix_llm.json').read_text())
    if report['status'] != 'complete':
        raise RuntimeError('initial reevaluation must finish first')
    budgets = {}
    for name in ('base', 'adapter'):
        for r in json.loads((REPORTS / ('smoke_predictions_fix_' + name + '.json')).read_text()):
            try:
                json.loads(r['prediction'])
            except json.JSONDecodeError:
                if r['stop_reason'] == 'length' and r['prediction'].lstrip().startswith(('{', '[')):
                    budgets[r['source_index']] = min(4096, max(1024, 2 * r['max_new_tokens'] + 128))
    if not budgets:
        print('No cap-only failures require retry.', flush=True)
        return
    print('CAP_RETRY_SHARED_BUDGETS', budgets, flush=True)
    write(REPORTS / 'smoke_fix_before_cap_retry.json', report)
    shutil.copy2(REPORTS / 'smoke_gpu_samples.json', REPORTS / 'smoke_fix_gpu_samples_initial.json')
    inputs = json.loads((REPORTS / 'smoke_fix_inputs.json').read_text())
    expected = {e['source_index']: json.loads(e['messages'][-1]['content']) for e in inputs}
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False)
    examples = []
    for e in inputs:
        index = e['source_index']
        if index in budgets:
            prefix = chat(tokenizer, e['messages'][:-1], prompt=True)
            target = tokenizer.encode(e['messages'][-1]['content'], add_special_tokens=False)
            examples.append({'index': index, 'input_ids': prefix + target, 'prompt_length': len(prefix),
                             'expected': expected[index], 'output_budget': budgets[index]})
    torch.set_num_threads(8)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    started = time.monotonic()
    report['cap_retry'] = {'shared_indices_budgets': budgets, 'max_attempts': 1,
                           'code_sha256': {p.name: sha(p) for p in (HERE / 'smoke_retry_caps.py', HERE / 'smoke_train_llm.py')}}
    report['status'] = 'cap_retry_running'
    write(REPORTS / 'smoke_fix_llm.json', report)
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
                metrics = evaluate(model, tokenizer, examples, 'cap_' + name, base=name == 'base',
                                   batch_size=8, expanded_budget=True)
                replacement = {r['source_index']: r for r in json.loads((REPORTS / ('smoke_predictions_cap_' + name + '.json')).read_text())}
                for prefix in ('smoke_predictions_fix_', 'smoke_predictions_corrected_'):
                    path = REPORTS / (prefix + name + '.json')
                    records = json.loads(path.read_text())
                    merged = [replacement.get(r['source_index'], r) for r in records]
                    write(path, merged)
                    if prefix == 'smoke_predictions_corrected_':
                        score = output_metrics([expected[r['source_index']] for r in merged], [r['prediction'] for r in merged])
                report[name] = {**score, 'regeneration_initial': report[name]['regeneration'], 'cap_retry': metrics}
            report['status'] = 'complete'
        except Exception as exc:
            report.update(status='failed', failure={'type': type(exc).__name__, 'message': str(exc)})
            raise
        finally:
            elapsed = time.monotonic() - started
            report['wall_seconds'] += elapsed
            report['cap_retry']['wall_seconds'] = elapsed
            report['peak_torch_allocated_bytes'] = max(report['peak_torch_allocated_bytes'], torch.cuda.max_memory_allocated())
            report['peak_nvidia_smi_mib'] = max(report['peak_nvidia_smi_mib'], max((s['used_mib'] for s in monitor.samples), default=0))
            write(REPORTS / 'smoke_fix_llm.json', report)


if __name__ == '__main__':
    main()
