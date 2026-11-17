"""Official Qwen3 reranker yes/no pair scoring, entirely local."""
import time
from pathlib import Path
from .common import DATA, parser, load, emit, query, metadata, guard

from experiments.opencat.reranker import PREFIX, SUFFIX, prompt, encode, probabilities

def main():
    p = parser()
    p.add_argument('--size', choices=['0.6b','4b'], required=True)
    p.add_argument('--precision', choices=['bf16','8bit','4bit'], default='bf16')
    p.add_argument('--max-length', type=int, default=1024)
    p.add_argument('--batch-candidates',type=int,default=8)
    a = p.parse_args()
    if a.batch_candidates<1: raise ValueError('Positive candidate batch required')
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
            scores=[]; margins=[]
            for offset in range(0,len(ep['candidates']),a.batch_candidates):
                chunk=ep['candidates'][offset:offset+a.batch_candidates]
                inputs = encode(tok,[prompt(ep,c) for c in chunk],a.max_length).to(model.device)
                logits = model(**inputs, logits_to_keep=1).logits[:, -1, :].float()
                margins.extend((logits[:,yes]-logits[:,no]).tolist())
                scores.extend(probabilities(logits,no,yes).tolist())
                del inputs,logits
            confidence = torch.tensor(margins).softmax(0).max().item()
            emit(f, ep, system, dict(zip([c['cat_id'] for c in ep['candidates']], scores)), confidence)
            count += len(scores)
            if count % 230 == 0: print(f'{system}: {count} pairs, {count/(time.perf_counter()-start):.3f} pairs/s', flush=True)
    elapsed = time.perf_counter()-start
    info = dict(runner='rerank.py', system=system, precision=a.precision, batch_candidates=a.batch_candidates,pairs=count, seconds=elapsed, pairs_per_second=count/elapsed, torch=torch.__version__, model=str(model_path), max_length=a.max_length)
    metadata(a, info)
    print(info, flush=True)

if __name__ == '__main__': main()
