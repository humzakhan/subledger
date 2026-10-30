"""CPU/static and free provider preflight only. No training creation path."""
import os, sys, json, math, re
from decimal import Decimal
from pathlib import Path
from collections import Counter, defaultdict
os.environ.update(USE_TORCH='0',USE_TF='0',CUDA_VISIBLE_DEVICES='',TOKENIZERS_PARALLELISM='false')
from finlab.train import together as t
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v52'))
import build as b
RUN=b.BASE/'training/v53-full-20261029'
OLD=b.BASE/'training/v52-20261029-r4'

def static():
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(b.SOURCE/'hf-851bf6e',local_files_only=True)
 manifest=t.read(RUN/'manifest.json'); old=t.read(OLD/'manifest.json')
 for name in ('train.jsonl','val.jsonl','source-rows.json'):
  t.require(t.digest(OLD/name)==old['files'][name],'v52 identity')
 meta=t.read(RUN/'source-rows.json'); original=t.read(OLD/'source-rows.json')
 bm=t.read(b.BENCH/'manifest.json')
 for name,h in bm['files'].items(): t.require(b.sha(b.BENCH/name)==h,'benchmark identity')
 bench=b.rows(b.BENCH/'full.jsonl')+b.rows(b.BENCH/'core300.jsonl')+t.read(b.BENCH/'prompt.json')['few_shot']
 blocked={b.digest(r['input']) for r in bench}; groups={str(r['group']) for r in bench if 'l2' not in r['gold']}
 ids=t.read(b.SOURCE/'source-ids.json'); lookup={(r['split'],r['row']):r for r in ids}
 stats={}; sides=[]; seen={}; group_sets={}
 for split in ('train','val'):
  data=b.rows(RUN/f'{split}.jsonl'); provenance=[m for m in meta if m['split']==split]
  prior=b.rows(OLD/f'{split}.jsonl'); pm=[m for m in original if m['split']==split]
  keep={m['source_row']:r for r,m in zip(prior,pm) if m['kind']!='cat_full'}
  mix=defaultdict(lambda:dict(rows=0,tokens=0,max_tokens=0)); seen[split]=set(); group_sets[split]=set()
  buckets=defaultdict(list)
  t.require(len(data)==len(provenance),'sidecar alignment')
  for row,m in zip(data,provenance):
   messages=t.chat(row); t.require([v['role'] for v in messages]==['system','user','assistant'],'roles')
   k=b.kind(messages); t.require(k==m['kind'] and k!='cat_full','kind')
   answer=t.parse(messages[-1]['content'].encode())
   if k=='cat_compact': t.require(set(answer)=={'l2','l3'} and all(isinstance(v,str) for v in answer.values()),'category schema')
   else:
    t.require(set(answer)=={'answer','answer_reason'} and isinstance(answer['answer_reason'],(str,type(None))),'envelope')
    if k in ('qa_currency','qa_closing','reconciliation'): t.require(isinstance(answer['answer'],(str,type(None))),'scalar')
    else:
     t.require(isinstance(answer['answer'],dict),'map')
     for cell in answer['answer'].values(): t.require(set(cell)=={'value','raw','reason'} and all(isinstance(v,(str,type(None))) for v in cell.values()),'cell')
     if k=='continuation':
      state=json.loads(messages[1]['content'].split('Prior state: ',1)[1].split('\n',1)[0])
      indices=[int(x) for key,cell in answer['answer'].items() if cell['value'] is not None or cell['reason']=='illegible' for x in re.findall(r'transactions\.(\d+)\.',key)]
      t.require(indices and sorted(set(indices))==list(range(state['start_index'],max(indices)+1)),'continuation start/contiguity')
   if m['source_row'] in keep: t.require(row==keep.pop(m['source_row']),'retained row changed')
   h=b.digest(messages[1]['content']); sid=lookup[(split,m['source_row'])]['statement_id']
   t.require(h not in blocked and str(sid) not in groups and h not in seen[split],'overlap')
   seen[split].add(h); group_sets[split].add(m['group_hash'])
   rendered=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=False,enable_thinking=False)
   t.require(rendered.endswith('<|im_end|>\n'),'terminal EOS')
   n=len(tok.encode(rendered,add_special_tokens=False)); t.require(n<=16384,'length')
   mix[k]['rows']+=1; mix[k]['tokens']+=n; mix[k]['max_tokens']=max(n,mix[k]['max_tokens'])
   buckets[k].append((row,m))
  t.require(not keep,'missing retained row')
  # First 21 rows cover exactly three of each kind for remote preview.
  front=[item for k in sorted(buckets) for item in buckets[k][:3]]
  ordered=front+[item for k in sorted(buckets) for item in buckets[k][3:]]
  (RUN/f'{split}.jsonl').write_bytes(b''.join(t.packed(r)+b'\n' for r,m in ordered))
  sides.extend(m for r,m in ordered)
  stats[split]=dict(rows=len(data),mix=dict(mix),tokens=sum(v['tokens'] for v in mix.values()))
 t.require(not seen['train']&seen['val'] and not group_sets['train']&group_sets['val'],'split leakage')
 t.write(RUN/'source-rows.json',sides)
 for split in ('train','val'):
  for guard in ('benchmark_input_hash','benchmark_statement_id','benchmark_cat_descriptor','benchmark_cat_identity_closure','duplicate_input','train_correlation'):
   manifest['exclusions'].setdefault(split+'|'+guard,0)
 manifest.update(stats=stats,static_checks='PASS',benchmark_id_overlap=0,benchmark_input_overlap=0,train_val_input_overlap=0,train_val_group_overlap=0,
   retained_v52_manifest_sha256=t.digest(OLD/'manifest.json'),wrapper_sha256=t.digest(Path(__file__).with_name('build.py')))
 manifest['stats']['pilot']=dict(manifest['stats']['train'])
 manifest.update(max_seq_length=16384,packing=True,fictional_attestation=True)
 manifest['files']={n:dict(sha256=t.digest(RUN/n),bytes=(RUN/n).stat().st_size) for n in ('train.jsonl','val.jsonl','source-rows.json')}
 t.write(RUN/'manifest.json',manifest)
 (RUN/'SHA256SUMS').write_text(t.digest(RUN/'manifest.json')+'  manifest.json\n',encoding='utf8')
 print(json.dumps(stats))

def remote():
 from together.lib import check_file
 from transformers import AutoTokenizer
 from together.lib.resources.fine_tuning import create_finetune_request
 manifest=t.read(RUN/'manifest.json'); t.require(manifest['static_checks']=='PASS','static gate')
 cfg=dict(manifest['config'],model='Qwen/Qwen3.5-4B',train_on_inputs=False)
 with t.client() as sdk:
  limits=sdk.fine_tuning.model_limits(model_name=cfg['model']); t.write(RUN/'model-limits.json',limits.model_dump(mode='json'))
  for split,key in (('train','training_file'),('val','validation_file')):
   path=RUN/f'{split}.jsonl'; t.require(t.digest(path)==manifest['files'][path.name]['sha256'],'upload hash')
   check=check_file(path,purpose='fine-tune'); t.write(RUN/f'file-check-{split}.json',check)
   t.require(check['is_check_passed'],'Together file check')
   events=t.history(RUN); prior=[e for e in events if e['action']=='uploaded' and e['split']==split]
   if prior: fid=prior[-1]['remote_id']
   else:
    t.require(not any(e['action']=='upload-intent' and e['split']==split for e in events),'ambiguous upload; reconcile')
    t.event(RUN,'upload-intent',split=split)
    uploaded=sdk.files.upload(file=path,purpose='fine-tune',check=False)
    fid=uploaded.id; t.event(RUN,'uploaded',split=split,remote_id=fid)
   cfg[key]=fid
   metadata=sdk.files.retrieve(fid).model_dump(mode='json'); t.write(RUN/f'remote-{split}.json',metadata)
  for split in ('train','val'):
   metadata=t.read(RUN/f'remote-{split}.json'); report=metadata.get('validation_report') or {}
   t.require(metadata.get('processing_status')=='COMPLETED' and report.get('valid') is True and report.get('nlines')==manifest['stats'][split]['rows'] and metadata.get('bytes')==(RUN/f'{split}.jsonl').stat().st_size,'remote processing incomplete; rerun read stage')
  create_finetune_request(model_limits=limits,**cfg)
  t.write(RUN/'launch-config.json',cfg); ch=t.digest(RUN/'launch-config.json')
  tok=AutoTokenizer.from_pretrained(b.SOURCE/'hf-851bf6e',local_files_only=True)
  bs=list(range(33,127))+list(range(161,173))+list(range(174,256)); cs=bs[:]; n=0
  for byte in range(256):
   if byte not in bs: bs.append(byte); cs.append(256+n); n+=1
  decoder=dict(zip(map(chr,cs),bs))
  def decode(tokens): return b''.join(x.encode() if x.startswith('<') and x.endswith('>') else bytes(decoder[c] for c in x) for x in tokens).decode('utf8')
  checks=[]
  for split,key in (('train','training_file'),('val','validation_file')):
   preview=sdk.fine_tuning.preview(model=cfg['model'],training_file=cfg[key],top_k=21,train_on_inputs=False,training_method='sft').model_dump(mode='json')
   t.write(RUN/f'preview-{split}.json',preview)
   local=b.rows(RUN/f'{split}.jsonl')[:21]
   t.require(len(preview['rows'])==21,'preview cardinality')
   for i,row in enumerate(preview['rows']):
    text=decode(row['tokens']); spans=row['trained_spans']; start,end=spans[0]
    prefix=decode(row['tokens'][:start]); trained=decode(row['tokens'][start:end])
    ok=tok.encode(text,add_special_tokens=False)==row['input_ids'] and len(spans)==1 and prefix.endswith('<|im_start|>assistant\n<think>') and local[i]['messages'][-1]['content'] in trained and '</think>' in trained
    checks.append(dict(split=split,row=i,kind=b.kind(local[i]['messages']),verified=ok))
  parity=dict(verified=all(c['verified'] for c in checks),checks=checks); t.write(RUN/'preview-parity.json',parity)
  t.require(parity['verified'],'parity failed')
  args=dict(model=cfg['model'],training_file=cfg['training_file'],validation_file=cfg['validation_file'],n_epochs=2,n_evals=2,training_method={'method':'sft','train_on_inputs':False},training_type={'type':'Lora','lora_r':32,'lora_alpha':64,'lora_dropout':.05,'lora_trainable_modules':'all-linear'})
  quote=sdk.fine_tuning.estimate_price(**args).model_dump(mode='json'); t.write(RUN/'estimate.json',quote)
  price=Decimal(str(quote['estimated_total_price']))
  t.require(price.is_finite(),'invalid quote')
  if price>19:
   args['n_evals']=1; q1=sdk.fine_tuning.estimate_price(**args).model_dump(mode='json'); t.write(RUN/'estimate-eval1.json',q1)
  passed=quote.get('estimation_available') is True and quote.get('allowed_to_proceed') is True and price<=19
  with t.lock(RUN): t.event(RUN,'preflight-reservation',reserved_usd='20.00',config_sha256=ch,manifest=t.digest(RUN/'manifest.json'),budget_gate='PASS' if passed else 'FAIL',job_created=False)
  print(json.dumps(dict(file_ids={k:cfg[k] for k in ('training_file','validation_file')},quote=quote,config_sha256=ch,budget_pass=passed)))

if __name__=='__main__':
 t.require(len(sys.argv)==2 and sys.argv[1] in ('static','remote'),'only static/remote supported')
 try: {'static':static,'remote':remote}[sys.argv[1]]()
 except t.GuardError as exc:
  print(str(exc)); sys.exit(1)
 except Exception as exc:
  # SDK errors may contain credentials or signed URLs; emit only the type.
  print(type(exc).__name__); sys.exit(1)
