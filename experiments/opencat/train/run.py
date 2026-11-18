"""Local PEFT pair scorer, CE restricted to the yes/no logits."""
import argparse
import gzip
import json
import random
import subprocess
import time
import os
import shutil
from collections import Counter
from collections.abc import Iterator
from typing import Any
from pathlib import Path
from experiments.opencat.baselines.common import guard
from experiments.opencat.reranker import encode
from experiments.opencat.prompt_version import correct, receipt as prompt_receipt
from experiments.opencat.episodes.build import DATA, SEED
from experiments.opencat.eval.manifest import verify, sha256

def load_model(size: str, adapter: Path | None = None, training: bool = False, *, checkpointing: bool | None = None, rank: int = 16, alpha: int = 32, targets: list[str] | None = None) -> tuple[Any, Any]:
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
        if checkpointing is None: checkpointing=size=='4b'
        if size=='4b': model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=checkpointing)
        model.config.use_cache=False
        if checkpointing:
            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
            model.enable_input_require_grads()
    if adapter: model=PeftModel.from_pretrained(model,guard(adapter),is_trainable=training)
    elif training: model=get_peft_model(model,LoraConfig(r=rank,lora_alpha=alpha,target_modules=targets or ['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'],task_type='CAUSAL_LM'))
    return tok,model

def batches(folder: Path, tok: Any, batch_pairs: int, loss: str, bucket_pairs: int) -> Iterator[list[list[dict[str, Any]]]]:
    """Bounded length buckets; listwise groups survive shard boundaries."""
    def groups():
        group=[]; previous=None
        for shard in sorted([*folder.glob('pairs-*.jsonl'),*folder.glob('pairs-*.jsonl.gz')]):
            opener=gzip.open if shard.suffix=='.gz' else open
            with opener(shard,'rt',encoding='utf-8') as stream:
                for line in stream:
                    row=json.loads(line)
                    row['prompt'], row['direction_swaps'] = correct(row['prompt'])
                    if loss=='pointwise': yield [row]; continue
                    if group and row['episode_id']!=previous:
                        yield group; group=[]
                    group.append(row); previous=row['episode_id']
                    if len(group)>8: raise ValueError('Listwise group exceeds eight pairs')
        if group: yield group
    def emit(bucket):
        # Preserve the frozen mix order; token budget controls padding memory.
        batch=[]
        for group in bucket:
            if len(group)>batch_pairs: raise ValueError('Microbatch cannot hold a group')
            if batch and sum(map(len,batch))+len(group)>batch_pairs:
                yield batch; batch=[]
            batch.append(group)
        if batch: yield batch
    bucket=[]; count=0
    for group in groups():
        bucket.append(group); count+=len(group)
        if count>=bucket_pairs:
            yield from emit(bucket); bucket=[]; count=0
    if bucket: yield from emit(bucket)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--size',choices=['0.6b','4b'],required=True); p.add_argument('--pairs',type=Path,required=True)
    p.add_argument('--run-id',required=True); p.add_argument('--max-minutes',type=float,default=15); p.add_argument('--pairs-budget',type=int,required=True)
    p.add_argument('--checkpoint-minutes',type=float,default=10); p.add_argument('--max-steps',type=int); p.add_argument('--resume',action='store_true'); p.add_argument('--seed',type=int,default=SEED)
    p.add_argument('--vram-limit-gib',type=float)
    p.add_argument('--batch-pairs',type=int,default=16); p.add_argument('--grad-accum',type=int,default=1)
    p.add_argument('--token-budget',type=int); p.add_argument('--descriptions-off',action='store_true')
    p.add_argument('--bucket-pairs',type=int,default=1024); p.add_argument('--loss',choices=['pointwise','listwise'],default='pointwise')
    p.add_argument('--lora-r',type=int,default=16); p.add_argument('--lora-alpha',type=int,default=32)
    p.add_argument('--lora-targets',nargs='+',default=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'])
    p.add_argument('--gradient-checkpointing',action=argparse.BooleanOptionalAction,default=None)
    a=p.parse_args()
    if a.token_budget is not None and (a.token_budget<512 or a.loss!='pointwise'): raise ValueError('Token budget requires pointwise loss and at least 512 tokens')
    if min(a.batch_pairs,a.grad_accum,a.bucket_pairs,a.lora_r,a.lora_alpha)<1: raise ValueError('Positive batch/LoRA settings required')
    if a.checkpoint_minutes<=0 or a.max_minutes<=0 or a.pairs_budget<1 or (a.max_steps is not None and a.max_steps<1): raise ValueError('Positive budgets required')
    if Path(a.run_id).name!=a.run_id or a.run_id in ('.','..'): raise ValueError('Simple run id required')
    import torch
    torch.set_num_threads(8)
    if a.vram_limit_gib is not None:
        total=torch.cuda.get_device_properties(0).total_memory
        if not 0<a.vram_limit_gib*1024**3<=total: raise ValueError('Invalid VRAM limit')
        torch.cuda.set_per_process_memory_fraction(a.vram_limit_gib*1024**3/total)
    import peft, bitsandbytes, transformers
    random.seed(a.seed); torch.manual_seed(a.seed); torch.cuda.manual_seed_all(a.seed)
    folder=guard(a.pairs); folder=folder.parent if folder.name=='manifest.json' else folder; verify(folder); out=guard(DATA/'runs'/a.run_id)
    config=vars(a)|prompt_receipt()|dict(pairs=str(folder),git_sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),pairs_sha256=sha256(folder/'manifest.json'),torch=torch.__version__,peft=peft.__version__,bitsandbytes=bitsandbytes.__version__,transformers=transformers.__version__,seq_length=512,prompt_sha256=sha256(Path(__file__).parents[1]/'reranker.py'))
    provenance=json.loads((folder/'provenance.json').read_text(encoding='utf-8'))
    if provenance.get('prompt_sha256',config['prompt_sha256'])!=config['prompt_sha256']: raise ValueError('Pair prompt contract mismatch')
    checkpoint=out/'checkpoint'; backup=out/'checkpoint.previous'
    if a.resume and not checkpoint.exists() and backup.exists(): os.replace(backup,checkpoint)
    state_path=checkpoint/'state.pt'
    if a.resume:
        old=json.loads((out/'config.json').read_text())
        for key in ('size','seed','pairs_sha256','batch_pairs','grad_accum','bucket_pairs','loss','lora_r','lora_alpha','lora_targets','gradient_checkpointing','prompt_sha256','token_budget','descriptions_off','prompt_version','prompt_version_sha256'):
            if old.get(key)!=config[key]: raise ValueError('Resume configuration mismatch')
    else:
        out.mkdir(parents=True,exist_ok=False); (out/'config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    tok,model=load_model(a.size,checkpoint if a.resume else None,True,checkpointing=a.gradient_checkpointing,rank=a.lora_r,alpha=a.lora_alpha,targets=a.lora_targets); model.train()
    if 'input_pairs_manifest_sha256' in provenance:
        loader_counts=Counter(); loader_n=0
        for diagnostic_batch in batches(folder,tok,a.batch_pairs,a.loss,a.bucket_pairs):
            for group in diagnostic_batch:
                for row in group:
                    if loader_n<10000:
                        loader_counts[json.dumps(row['stratum'])]+=1; loader_n+=1
            if loader_n>=10000: break
        (out/'loader-first-10000.json').write_text(json.dumps(dict(pairs=loader_n,strata=dict(loader_counts)),indent=2),encoding='utf-8')
        print(json.dumps(dict(loader_first_10000_pairs=loader_n,strata=dict(loader_counts))),flush=True)
    optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),lr=2e-4)
    seen=steps=0
    if a.resume:
        state=torch.load(state_path,weights_only=False,map_location='cpu'); optimizer.load_state_dict(state['optimizer']); seen=state['pairs']; steps=state['steps']; torch.set_rng_state(state['rng']); torch.cuda.set_rng_state_all(state['cuda_rng'])
    yes,no=[tok.convert_tokens_to_ids(s) for s in ('yes','no')]
    start=time.monotonic(); initial=seen; position=0; last_checkpoint=start; lengths=Counter(); padded_tokens=Counter(); microbatch_pairs=Counter(); consumed_strata=Counter(); diagnostic_n=0
    torch.cuda.reset_peak_memory_stats()
    def save_checkpoint():
        staging=out/'checkpoint.staging'
        if not staging.resolve().is_relative_to(out.resolve()) or staging.is_symlink(): raise ValueError('Unsafe checkpoint staging path')
        if staging.exists(): shutil.rmtree(staging)
        staging.mkdir(); model.save_pretrained(staging); tok.save_pretrained(staging)
        torch.save(dict(optimizer=optimizer.state_dict(),pairs=seen,steps=steps,rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state_all()),staging/'state.pt')
        if not backup.resolve().is_relative_to(out.resolve()) or backup.is_symlink(): raise ValueError('Unsafe checkpoint backup path')
        if backup.exists(): shutil.rmtree(backup)
        if checkpoint.exists(): os.replace(checkpoint,backup)
        os.replace(staging,checkpoint)
        with (out/'checkpoints.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(dict(steps=steps,pairs=seen,elapsed_seconds=time.monotonic()-start))+'\n')

    def stopped():
        return seen>=a.pairs_budget or time.monotonic()-start>=a.max_minutes*60 or (a.max_steps and steps>=a.max_steps)
    pending=[]; pending_pairs=0; final_loss=None; direction_swaps=0
    def optimize():
        nonlocal seen,steps,pending,pending_pairs,diagnostic_n,final_loss,direction_swaps
        # Weight each microbatch by its actual examples (or groups), including tails.
        denominator=sum(len(g) if a.loss=='listwise' else sum(map(len,g)) for g in pending)
        loss_sum=0.0
        microbatches=[]
        for groups in pending:
            if not a.token_budget:
                microbatches.append(groups); continue
            chunk=[]; longest=0
            for group in groups:
                row=group[0]
                text=row['prompt']
                if a.descriptions_off:
                    from experiments.opencat.variants import without_description
                    text=without_description(text)
                length=encode(tok,[text])['input_ids'].shape[1]
                if chunk and max(longest,length)*(len(chunk)+1)>a.token_budget:
                    microbatches.append(chunk); chunk=[]; longest=0
                chunk.append(group); longest=max(longest,length)
            if chunk: microbatches.append(chunk)
        for groups in microbatches:
            rows=[r for group in groups for r in group]
            for row in rows:
                if diagnostic_n<10000:
                    consumed_strata[json.dumps(row.get('stratum',['unknown']))]+=1; diagnostic_n+=1
            direction_swaps += sum(r['direction_swaps'] for r in rows)
            texts=[r['prompt'] for r in rows]
            if a.descriptions_off:
                from experiments.opencat.variants import without_description
                texts=[without_description(t) for t in texts]
            inputs=encode(tok,texts).to(model.device)
            padded=inputs['input_ids'].numel()
            if a.token_budget and padded>a.token_budget: raise ValueError('Padded token budget exceeded')
            padded_tokens[padded]+=1; microbatch_pairs[len(rows)]+=1
            for n in inputs['attention_mask'].sum(1).tolist(): lengths[int(n)]+=1
            logits=model(**inputs,logits_to_keep=1).logits[:,-1,[no,yes]].float()
            if a.loss=='pointwise':
                loss=torch.nn.functional.cross_entropy(logits,torch.tensor([r['label'] for r in rows],device=logits.device),reduction='sum')
            else:
                offset=0; losses=[]
                for group in groups:
                    labels=[r['label'] for r in group]
                    if labels.count(1)!=1: raise ValueError('One positive required per group')
                    margins=logits[offset:offset+len(group),1]-logits[offset:offset+len(group),0]
                    losses.append(torch.nn.functional.cross_entropy(margins[None,:],torch.tensor([labels.index(1)],device=logits.device)))
                    offset+=len(group)
                loss=torch.stack(losses).sum()
            (loss/denominator).backward()
            loss_sum+=loss.detach().item()
        optimizer.step(); optimizer.zero_grad(set_to_none=True)
        seen+=pending_pairs; steps+=1; pending=[]; pending_pairs=0
        final_loss=loss_sum/denominator
        if steps%100==0: print(json.dumps(dict(steps=steps,pairs=seen,seconds=time.monotonic()-start,loss=final_loss)),flush=True)
    try:
        for groups in batches(folder,tok,a.batch_pairs,a.loss,a.bucket_pairs):
            count=sum(map(len,groups)); position+=count
            if position<=initial: continue
            if position-count<initial: raise ValueError('Resume batch boundary mismatch')
            if stopped(): break
            if seen+pending_pairs+count>a.pairs_budget:
                if a.loss!='pointwise': break
                groups=groups[:a.pairs_budget-seen-pending_pairs]
                count=sum(map(len,groups))
            pending.append(groups); pending_pairs+=count
            if len(pending)>=a.grad_accum:
                optimize()
                if time.monotonic()-last_checkpoint>=a.checkpoint_minutes*60:
                    save_checkpoint(); last_checkpoint=time.monotonic()
        if pending: optimize()
    finally:
        save_checkpoint()
        elapsed=time.monotonic()-start
        receipt=prompt_receipt()|dict(direction_swaps=direction_swaps,padded_tokens_per_microbatch_histogram=dict(sorted(padded_tokens.items())),microbatch_pairs_histogram=dict(sorted(microbatch_pairs.items())),final_loss=final_loss,first_10000_consumed_pairs=dict(consumed_strata),diagnostic_pairs=diagnostic_n,peak_vram_allocated_bytes=torch.cuda.max_memory_allocated(),peak_vram_reserved_bytes=torch.cuda.max_memory_reserved(),tokens_per_pair_histogram=dict(sorted(lengths.items())),pairs=seen-initial,total_pairs=seen,steps=steps,seconds=elapsed,pairs_per_hour=(seen-initial)*3600/max(elapsed,1e-9))
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8'); print(json.dumps(receipt))

if __name__=='__main__': main()
