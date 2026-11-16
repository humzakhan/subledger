"""Batched local base/adapter scoring. Sealed scoring remains in the ticketed harness."""
import argparse
import json
from pathlib import Path
from experiments.opencat.baselines.common import guard, emit
from experiments.opencat.eval.manifest import verify, sha256
from experiments.opencat.eval.score import load_episodes
from experiments.opencat.reranker import prompt, probabilities
from experiments.opencat.train.run import encode, load_model

def main():
    p=argparse.ArgumentParser(); p.add_argument('--size',choices=['0.6b','4b'],required=True); p.add_argument('--adapter',type=Path)
    p.add_argument('--set',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--max-episodes',type=int); p.add_argument('--batch-size',type=int,default=4)
    p.add_argument('--ticket',type=Path)
    a=p.parse_args(); folder=guard(a.set); man=verify(folder)
    system='s2c-'+a.size+('-'+sha256(guard(a.adapter)/'adapter_model.safetensors')[:12] if a.adapter else '-base')
    if man['sealed']:
        from experiments.opencat.eval.ticket import consume
        if a.max_episodes: raise ValueError('Sealed sets must be scored completely')
        consume(folder,guard(a.ticket) if a.ticket else None,[system])
    out=guard(a.out)
    if out.is_relative_to(folder) or a.batch_size<1: raise ValueError('Invalid output or batch size')
    rows=load_episodes(folder/'episodes.jsonl'); rows=rows[:a.max_episodes] if a.max_episodes else rows
    import torch
    tok,model=load_model(a.size,a.adapter); model.eval(); yes,no=[tok.convert_tokens_to_ids(s) for s in ('yes','no')]
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f, torch.inference_mode():
        for ep in rows:
            scores=[]
            for i in range(0,len(ep['candidates']),a.batch_size):
                cats=ep['candidates'][i:i+a.batch_size]; inputs=encode(tok,[prompt(ep,c) for c in cats]).to(model.device)
                logits=model(**inputs,logits_to_keep=1).logits[:,-1,:].float(); scores.extend(probabilities(logits,no,yes).tolist())
            emit(f,ep,system,dict(zip([c['cat_id'] for c in ep['candidates']],scores)),None)
    out.with_suffix('.metadata.json').write_text(json.dumps(dict(episodes=len(rows),set_sha256=sha256(folder/'manifest.json'),adapter=str(a.adapter),size=a.size,seq_length=512,prefix_reuse=False)),encoding='utf-8')
    print(json.dumps(dict(episodes=len(rows))))

if __name__=='__main__': main()
