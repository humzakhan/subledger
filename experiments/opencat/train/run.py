"""Local PEFT pair scorer, CE restricted to the yes/no logits."""
import argparse
import json
import random
import subprocess
import time
import os
import shutil
from collections import Counter
from pathlib import Path
from experiments.opencat.baselines.common import guard
from experiments.opencat.baselines.rerank import PREFIX, SUFFIX
from experiments.opencat.episodes.build import DATA, SEED
from experiments.opencat.eval.manifest import verify, sha256

def encode(tok, texts, max_length=512):
    pre=tok.encode(PREFIX,add_special_tokens=False); suf=tok.encode(SUFFIX,add_special_tokens=False)
    body=[t[len(PREFIX):-len(SUFFIX)] for t in texts]
    ids=tok(body,truncation=True,max_length=max_length-len(pre)-len(suf),add_special_tokens=False)['input_ids']
    return tok.pad({'input_ids':[pre+x+suf for x in ids]},padding=True,return_tensors='pt')

def load_model(size, adapter=None, training=False):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel
    path=DATA/'base'/('Qwen3-Reranker-'+('0.6B' if size=='0.6b' else '4B'))
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True,padding_side='left')
    if tok.pad_token_id is None: tok.pad_token=tok.eos_token
    kw=dict(local_files_only=True,dtype=torch.bfloat16,device_map='auto',attn_implementation='sdpa')
    if size=='4b': kw['quantization_config']=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.bfloat16)
    model=AutoModelForCausalLM.from_pretrained(path,**kw)
    if training:
        if size=='4b': model=prepare_model_for_kbit_training(model)
        model.config.use_cache=False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        model.enable_input_require_grads()
    if adapter: model=PeftModel.from_pretrained(model,guard(adapter),is_trainable=training)
    elif training: model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
    return tok,model

def main():
    p=argparse.ArgumentParser(); p.add_argument('--size',choices=['0.6b','4b'],required=True); p.add_argument('--pairs',type=Path,required=True)
    p.add_argument('--run-id',required=True); p.add_argument('--max-minutes',type=float,default=15); p.add_argument('--pairs-budget',type=int,required=True)
    p.add_argument('--checkpoint-minutes',type=float,default=10); p.add_argument('--max-steps',type=int); p.add_argument('--resume',action='store_true'); p.add_argument('--seed',type=int,default=SEED)
    a=p.parse_args()
    if a.checkpoint_minutes<=0 or a.max_minutes<=0 or a.pairs_budget<1 or (a.max_steps is not None and a.max_steps<1): raise ValueError('Positive budgets required')
    if Path(a.run_id).name!=a.run_id or a.run_id in ('.','..'): raise ValueError('Simple run id required')
    import torch
    import peft, bitsandbytes, transformers
    random.seed(a.seed); torch.manual_seed(a.seed); torch.cuda.manual_seed_all(a.seed)
    folder=guard(a.pairs); verify(folder); out=guard(DATA/'runs'/a.run_id)
    config=vars(a)|dict(pairs=str(folder),git_sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),pairs_sha256=sha256(folder/'manifest.json'),torch=torch.__version__,peft=peft.__version__,bitsandbytes=bitsandbytes.__version__,transformers=transformers.__version__,seq_length=512)
    checkpoint=out/'checkpoint'; backup=out/'checkpoint.previous'
    if a.resume and not checkpoint.exists() and backup.exists(): os.replace(backup,checkpoint)
    state_path=checkpoint/'state.pt'
    if a.resume:
        old=json.loads((out/'config.json').read_text())
        for key in ('size','seed','pairs_sha256'):
            if old[key]!=config[key]: raise ValueError('Resume configuration mismatch')
    else:
        out.mkdir(parents=True,exist_ok=False); (out/'config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    tok,model=load_model(a.size,checkpoint if a.resume else None,True); model.train()
    optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),lr=2e-4)
    seen=steps=0
    if a.resume:
        state=torch.load(state_path,weights_only=False,map_location='cpu'); optimizer.load_state_dict(state['optimizer']); seen=state['pairs']; steps=state['steps']; torch.set_rng_state(state['rng']); torch.cuda.set_rng_state_all(state['cuda_rng'])
    yes,no=[tok.convert_tokens_to_ids(s) for s in ('yes','no')]
    start=time.monotonic(); initial=seen; position=0; last_checkpoint=start; lengths=Counter()
    torch.cuda.reset_peak_memory_stats()
    def save_checkpoint():
        staging=out/'checkpoint.staging'
        if staging.exists(): shutil.rmtree(staging)
        staging.mkdir(); model.save_pretrained(staging); tok.save_pretrained(staging)
        torch.save(dict(optimizer=optimizer.state_dict(),pairs=seen,steps=steps,rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state_all()),staging/'state.pt')
        if backup.exists(): shutil.rmtree(backup)
        if checkpoint.exists(): os.replace(checkpoint,backup)
        os.replace(staging,checkpoint)
        with (out/'checkpoints.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(dict(steps=steps,pairs=seen,elapsed_seconds=time.monotonic()-start))+'\n')

    try:
        for shard in sorted(folder.glob('pairs-*.jsonl')):
            with shard.open(encoding='utf-8') as f:
                for line in f:
                    position+=1
                    if position<=initial: continue
                    if seen>=a.pairs_budget or time.monotonic()-start>=a.max_minutes*60 or (a.max_steps and steps>=a.max_steps): break
                    row=json.loads(line); inputs=encode(tok,[row['prompt']]).to(model.device)
                    lengths[int(inputs['attention_mask'].sum())]+=1
                    logits=model(**inputs,logits_to_keep=1).logits[:,-1,[no,yes]].float()
                    loss=torch.nn.functional.cross_entropy(logits,torch.tensor([row['label']],device=logits.device))
                    loss.backward(); optimizer.step(); optimizer.zero_grad(set_to_none=True); seen+=1; steps+=1
                    if time.monotonic()-last_checkpoint>=a.checkpoint_minutes*60:
                        save_checkpoint(); last_checkpoint=time.monotonic()
            if seen>=a.pairs_budget or time.monotonic()-start>=a.max_minutes*60 or (a.max_steps and steps>=a.max_steps): break
    finally:
        save_checkpoint()
        elapsed=time.monotonic()-start
        receipt=dict(peak_vram_allocated_bytes=torch.cuda.max_memory_allocated(),peak_vram_reserved_bytes=torch.cuda.max_memory_reserved(),tokens_per_pair_histogram=dict(sorted(lengths.items())),pairs=seen-initial,total_pairs=seen,steps=steps,seconds=elapsed,pairs_per_hour=(seen-initial)*3600/max(elapsed,1e-9))
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8'); print(json.dumps(receipt))

if __name__=='__main__': main()
