"""Official Qwen3 reranker yes/no pair scoring, entirely local."""
import time
from pathlib import Path
from .common import DATA, parser, load, emit, query, metadata, guard

PREFIX = '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
SUFFIX = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'

def main():
    p = parser()
    p.add_argument('--size', choices=['0.6b','4b'], required=True)
    p.add_argument('--precision', choices=['bf16','8bit','4bit'], default='bf16')
    p.add_argument('--max-length', type=int, default=1024)
    a = p.parse_args()
    system = 'rerank-'+a.size
    rows, done = load(a, system)
    if all(ep['episode_id'] in done for ep in rows):
        print(f'{system}: all {len(rows)} episodes already complete; keeping timing metadata', flush=True)
        return
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
    torch.set_num_threads(8)
    if not torch.cuda.is_available(): raise RuntimeError('CUDA PyTorch required for Day-0 GPU measurements')
    model_path = guard(DATA/'opencat/base'/('Qwen3-Reranker-'+('0.6B' if a.size=='0.6b' else '4B')))
    tok = AutoTokenizer.from_pretrained(model_path, padding_side='left', local_files_only=True)
    kw = dict(dtype=torch.bfloat16, device_map='auto', local_files_only=True, attn_implementation='sdpa')
    if a.precision != 'bf16':
        kw['quantization_config'] = BitsAndBytesConfig(load_in_8bit=a.precision=='8bit', load_in_4bit=a.precision=='4bit', bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(model_path, **kw).eval()
    pre, suf = [tok.encode(s, add_special_tokens=False) for s in (PREFIX, SUFFIX)]
    yes, no = [tok.convert_tokens_to_ids(s) for s in ('yes','no')]
    count = 0
    start = time.perf_counter()
    with a.out.open('a', encoding='utf-8') as f, torch.inference_mode():
        for ep in rows:
            if ep['episode_id'] in done: continue
            pairs = [f"<Instruct>: Given a business transaction, judge whether the category fits it\n<Query>: {query(ep)}\n<Document>: {c['label']}: {c['description']}" for c in ep['candidates']]
            ids = tok(pairs, padding=False, truncation=True, max_length=a.max_length-len(pre)-len(suf), add_special_tokens=False)['input_ids']
            inputs = tok.pad({'input_ids':[pre+x+suf for x in ids]}, padding=True, return_tensors='pt').to(model.device)
            # Only materialize the final position vocabulary, keeping episode batching bounded.
            logits = model(**inputs, logits_to_keep=1).logits[:, -1, :].float()
            margin = logits[:,yes]-logits[:,no]
            scores = margin.sigmoid().tolist()
            confidence = margin.softmax(0).max().item()
            emit(f, ep, system, dict(zip([c['cat_id'] for c in ep['candidates']], scores)), confidence)
            count += len(scores)
            if count % 230 == 0: print(f'{system}: {count} pairs, {count/(time.perf_counter()-start):.3f} pairs/s', flush=True)
    elapsed = time.perf_counter()-start
    info = dict(runner='rerank.py', system=system, precision=a.precision, pairs=count, seconds=elapsed, pairs_per_second=count/elapsed, torch=torch.__version__, model=str(model_path), max_length=a.max_length)
    metadata(a, info)
    print(info, flush=True)

if __name__ == '__main__': main()
