"""Batched local base/adapter scoring. Sealed scoring remains in the ticketed harness."""
import argparse
import json
import time
from pathlib import Path
from experiments.opencat.baselines.common import guard, emit
from experiments.opencat.eval.manifest import verify, sha256
from experiments.opencat.eval.score import load_episodes
from experiments.opencat.reranker import prompt, probabilities
from experiments.opencat.prompt_version import receipt as prompt_receipt
from experiments.opencat.train.run import encode, load_model

def main():
    start=time.monotonic()
    p=argparse.ArgumentParser(); p.add_argument('--size',choices=['0.6b','4b'],required=True); p.add_argument('--adapter',type=Path)
    p.add_argument('--set',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--max-episodes',type=int); p.add_argument('--batch-size',type=int)
    p.add_argument('--descriptions-off',action='store_true')
    p.add_argument('--ticket',type=Path)
    a=p.parse_args()
    if a.batch_size is None: a.batch_size = 16 if a.size == '0.6b' else 4
    folder=guard(a.set); man=verify(folder)
    if a.adapter:
        config_path = guard(a.adapter).parent/'config.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        if any(config.get(k) != v for k,v in prompt_receipt().items()): raise ValueError('Adapter prompt version mismatch')
        if config.get('descriptions_off', False) != a.descriptions_off: raise ValueError('Adapter description variant mismatch')
    system='s2c-'+a.size+('-'+sha256(guard(a.adapter)/'adapter_model.safetensors')[:12] if a.adapter else '-base')
    if man['sealed']:
        from experiments.opencat.eval.ticket import consume
        if a.max_episodes: raise ValueError('Sealed sets must be scored completely')
        consume(folder,guard(a.ticket) if a.ticket else None,[system])
    out=guard(a.out)
    if out.is_relative_to(folder) or a.batch_size<1: raise ValueError('Invalid output or batch size')
    rows=load_episodes(folder/'episodes.jsonl'); rows=rows[:a.max_episodes] if a.max_episodes else rows
    import torch
    torch.set_num_threads(8)
    tok,model=load_model(a.size,a.adapter); model.eval(); yes,no=[tok.convert_tokens_to_ids(s) for s in ('yes','no')]
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f, torch.inference_mode():
        for ep in rows:
            scores=[]
            for i in range(0,len(ep['candidates']),a.batch_size):
                cats=ep['candidates'][i:i+a.batch_size]
                texts=[prompt(ep,c) for c in cats]
                if a.descriptions_off:
                    from experiments.opencat.variants import without_description
                    texts=[without_description(t) for t in texts]
                inputs=encode(tok,texts).to(model.device)
                logits=model(**inputs,logits_to_keep=1).logits[:,-1,:].float(); scores.extend(probabilities(logits,no,yes).tolist())
            emit(f,ep,system,dict(zip([c['cat_id'] for c in ep['candidates']],scores)),None)
    out.with_suffix('.metadata.json').write_text(json.dumps(dict(prompt_receipt(),episodes=len(rows),set_sha256=sha256(folder/'manifest.json'),adapter=str(a.adapter),size=a.size,batch_size=a.batch_size,seconds=time.monotonic()-start,descriptions_off=a.descriptions_off,seq_length=512,prefix_reuse=False)),encoding='utf-8')
    print(json.dumps(dict(episodes=len(rows))))

if __name__=='__main__': main()
