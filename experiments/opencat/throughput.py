"""Bounded batch search followed by authorized five-minute throughput runs."""
import gc,json,time,subprocess,sys
from pathlib import Path
import torch
from experiments.opencat.train.run import load_model,encode
D=Path('F:/projects/finance-models-data/opencat')
torch.set_num_threads(8)
folder=D/'s2c-owner/timing-pairs'
rows=[]
for shard in sorted(folder.glob('pairs-*.jsonl')):
 with shard.open(encoding='utf8') as f:
  for line in f:
   rows.append(json.loads(line))
   if len(rows)>=256:break
 if len(rows)>=256:break
for size in ['0.6b','4b']:
 tok,model=load_model(size,training=True); model.train()
 no,yes=[tok.convert_tokens_to_ids(t) for t in ('no','yes')]
 optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),lr=2e-4)
 trials=[]
 for batch in [8,16,32]:
  try:
   torch.cuda.reset_peak_memory_stats();start=time.monotonic()
   for step in range(3):
    rs=rows[:batch]; x=encode(tok,[r['prompt'] for r in rs]).to(model.device)
    logits=model(**x,logits_to_keep=1).logits[:,-1,[no,yes]].float()
    loss=torch.nn.functional.cross_entropy(logits,torch.tensor([r['label'] for r in rs],device=logits.device));loss.backward();optimizer.step();optimizer.zero_grad(set_to_none=True)
   torch.cuda.synchronize();seconds=time.monotonic()-start
   used=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True).strip())
   trial=dict(batch=batch,pairs_per_second=3*batch/seconds,peak_reserved=torch.cuda.max_memory_reserved(),device_used_mib=used,headroom_mib=12288-used);trials.append(trial);print(size,trial,flush=True)
   if used>10752:break
  except torch.cuda.OutOfMemoryError:
   print(size,batch,'OOM',flush=True);optimizer.zero_grad(set_to_none=True);torch.cuda.empty_cache();break
 good=[t for t in trials if t['headroom_mib']>=1536]
 if not good:raise RuntimeError('No headroom-safe batch')
 best=max(good,key=lambda t:t['pairs_per_second'])['batch']
 (D/f's2c-parity/tuning-{size}.json').write_text(json.dumps(dict(trials=trials,best=best),indent=2))
 del optimizer,model,logits,loss,x;gc.collect();torch.cuda.empty_cache()
 subprocess.run([sys.executable,'-m','experiments.opencat.train.run','--size',size,'--pairs',str(folder),'--run-id','s2c-batched-'+size,'--pairs-budget','1000000','--max-minutes','5','--batch-pairs',str(best),'--vram-limit-gib','9'],check=True)
