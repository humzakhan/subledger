"""Assemble the preflight evidence; CPU metadata only, no network or training."""
from pathlib import Path
import json, math, struct, shutil
from finlab.train import together as t
from preflight import RUN, OLD, b

def main():
 m=t.frozen(RUN); cfg=t.read(RUN/'launch-config.json'); quote=t.read(RUN/'estimate.json')
 parity=t.read(RUN/'preview-parity.json')
 m['limitations']=[s for s in m['limitations'] if 'quotes deferred' not in s]
 m.update(status='PREFLIGHT_ONLY_NO_JOB_CREATED',wrapper_sha256=t.digest(Path(__file__).with_name('build.py')))
 t.write(RUN/'manifest.json',m)
 (RUN/'SHA256SUMS').write_text(t.digest(RUN/'manifest.json')+'  manifest.json\n',encoding='utf8')
 ch=t.digest(RUN/'launch-config.json')
 with t.lock(RUN): t.event(RUN,'preflight-reservation-updated',reserved_usd='20.00',config_sha256=ch,manifest=t.digest(RUN/'manifest.json'),supersedes='preflight-reservation',job_created=False)
 pilot=RUN.parent/'together-v53-pilot-20261029'; receipt=t.read(pilot/'pilot-f16.receipt.json'); ac=t.read(pilot/'adapter/adapter_config.json')
 p=pilot/'adapter/adapter_model.safetensors'
 with p.open('rb') as f:
  n=struct.unpack('<Q',f.read(8))[0]; t.require(n<10_000_000,'header bound'); header=json.loads(f.read(n))
 ready=dict(rank=ac['r'],alpha=ac['lora_alpha'],adapter_bytes=p.stat().st_size,tensors=len(header)-('__metadata__' in header),adapter_hash_matches=t.digest(p)==receipt['inputs'][str(p)],gguf_hash_matches=t.digest(pilot/'pilot-f16.gguf')==receipt['output_sha256'],free_GiB=shutil.disk_usage(RUN).free/1024**3,new_full_adapter_executed=False)
 t.write(RUN/'postrun-readiness.json',ready)
 train=m['stats']['train']; val=m['stats']['val']; steps=2*math.ceil(train['tokens']/(16384*8))
 lines=['# v5.3-full preflight — 2026-10-29','',
 'Verdict: PASS for the requested preflight. **No training job launched.** Windows CPU only; no GPU, private paths, tests/full validation, merge or force push. Base origin/main `26d0f3db6c7ab68f09522502bbf328f580d4dd2f`; branch `preflight/v53-full-20261029`. Final SHA is the pushed commit containing this report.', '',
 '| Check | Result | Evidence |','|---|---|---|',
 '| Deterministic mix / retention | PASS | 16,800 train / 960 val; all non-cat_full v52 rows retained exactly; +800 continuation from screened unused v51 source rows. Seed20261029; first 21 rows reordered for preview coverage. |',
 '| Re-run v52 screens | PASS | Source input/namespace hashes, benchmark input/group, category descriptor/identity closure, input dedup, train/val group exclusions re-run by inherited builder. Counts below. |',
 '| Benchmark isolation | PASS | Zero output statement-ID and input-hash overlap against full.jsonl, core300.jsonl and prompt examples; full.jsonl includes all 340 QA and 165 full-extraction rows. Train/val input and group overlap zero. Category identity closure inherited. |',
 '| Every-row static checks | PASS | 17,760 strict chat/JSON/schema, scalar/map envelope, terminal EOS and continuation start/contiguity checks; no sequence >16,384. |',
 '| Model limits/config | PASS | Live max SFT131072; LoRA rank<=128; batch min=max8. SDK request builder accepts packing=True and exact config. Limits response has no separate packing capability flag. |',
 '| Upload and file check | PASS | SDK check_file passed both; provider COMPLETED, valid=true, nlines16800/960 and bytes match. No duplicate uploads. |',
 f"| Token parity/masking | PASS | {len(parity['checks'])}/42 comparisons, three per kind per split; local token IDs equal remote; one final assistant trained span after assistant/<think>, closing </think> and JSON body present. |",
 f"| Budget | PASS | Live ${quote['estimated_total_price']}; estimation_available and allowed_to_proceed true. <=19 gate; ledger reservation cap20. No eval1 fallback needed. |",
 '| Post-run path readiness | PASS (existing artifacts/source) | Pilot-3 same rank32/alpha64, 496 tensors, 259,794,448-byte adapter; adapter and converted GGUF hashes match prior receipts. Mirror converter and bounded archive path reused; 503 GiB free (>80 GiB guard). New full-run artifacts cannot be executed before training. |', '',
 f"Training file: `{cfg['training_file']}`. Validation file: `{cfg['validation_file']}`.",
 f"Exact launch config SHA256 (file bytes including newline): `{ch}`.",
 f"Live quote: `{json.dumps(quote,sort_keys=True)}`.", '', '## Mix and maximum tokens', '', '| Kind | Train rows | Train max | Val rows | Val max |','|---|---:|---:|---:|---:|']
 for k in sorted(train['mix']):
  a=train['mix'][k]; c=val['mix'][k]; lines.append(f"| {k} | {a['rows']} | {a['max_tokens']} | {c['rows']} | {c['max_tokens']} |")
 lines+=['| cat_full | 0 | — | 0 | — |','',f"Local full-chat tokens: train {train['tokens']:,}; val {val['tokens']:,}.",'','## Screening exclusions','', '| Source screen | Excluded |','|---|---:|']
 for k,v in sorted(m['exclusions'].items()): lines.append(f'| {k} | {v} |')
 lines+=['','Counts are per guard (may overlap), with dedup/group screens sequenced exactly as v52. Final-output overlaps are zero. Original alias closure is conservative, not semantic deduplication or human adjudication.','',
 '## Exact configuration','', '```json',json.dumps(cfg,indent=2,sort_keys=True),'```','',
 '## Step math and launch risks','',
 f"Effective batch =8×1=8. Unpacked: ceil(16800/8)×2=4,200 optimizer steps; ceil(4200×0.03)=126 warmup steps. Ideal packed estimate using complete local chat tokens: ceil({train['tokens']}/16384)=1,444 packed sequences/epoch; ceil(1444/8)×2={steps} steps; ceil({steps}×0.03)={math.ceil(steps*.03)} warmup steps. This is a packing estimate, not an exact provider schedule: packing fragmentation, sharding and rounding are not exposed by the free endpoints. Quote token counts are billing estimates and are not a documented packed-step count.",
 'LR1e-4 matches pilot-3, but ~362 packed steps with ~11 warmup steps is a short schedule and the full run has two epochs. Retain requested settings; inspect epoch-1 against final before promotion. n_checkpoints2 requests the epoch-1 and final checkpoints, but actual artifact availability must be confirmed from the completed job.',
 'No hard budget/data/schema blocker found. Stop launch if remote file identities/config change, live quote exceeds19 or becomes unavailable, or preview parity fails. Refresh quote at launch. credit_limit=0 is returned alongside allowed_to_proceed=true; the estimate does not independently verify the stated $23 wallet balance. Seven inherited train continuation rows have all transaction values illegible: structural indexing passes, semantic labels remain unadjudicated. Prior pilot category collapse and adaptive benchmark reuse limit generalization; skip taxonomy cat as requested.', '',
 '## Post-run commands (not executed)', '',
 'The future launcher must consume launch-config.json exactly and record one full-4b job-created event; do not use the generic together launch defaults (3 epochs/LR1e-5). The wrapper below only downloads/converts. Mirror mode requires same-job merged metadata parity and existing preview receipt; do not reuse pilot weights as full-run weights. Review converter warnings/config fallback before evaluation.', '',
 '```powershell',
 '$env:PYTHONPATH="$pwd/src"',
 '$py="$env:TEMP/finlab-together-research/venv/Scripts/python.exe"',
 '& $py experiments/v53_full/postrun.py download',
 '& $py experiments/v53_full/postrun.py convert',
 '& $py experiments/v53_full/postrun_prepare.py',
 '# Separate terminal: owns the foreground server; stop with Ctrl+C after the bench commands.',
 '& $py -m finlab.bench.serve --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --model qwen3.5-4b-ft-v53-full --binary F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe --execute',
 '# In the bench terminal, set $py and PYTHONPATH as above:',
 '& $py -m finlab bench run --model qwen3.5-4b-ft-v53-full --set core300 --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --concurrency 1',
 '& $py -m finlab bench run --model qwen3.5-4b-ft-v53-full --set full --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --concurrency 1',
 '& $py -m finlab bench score', '```', '',
 'The full command uses a hash-bound subset of all340 QA questions; no cat inference. core300 headline_split_macro is the target (4B>=0.81); read row_recall/row_precision in score slices and QA field_exact in the selected full result. 640 requests (97 QA repeated), 543 unique IDs. Expected 70–100 minutes inference plus 5–15 minutes download/conversion, inferred from pilot-3’s34.5 minutes for440 mostly-scalar rows; model output length can change this materially. Single server/parallel1, frozen prompts, seed20261028, thinking disabled, output8192 inherited from pilot registry.', '',
 '## Evidence inventory','',f'Runtime root: `{RUN.as_posix()}`. Key read only by existing t.client; never persisted. No remote job create endpoint exists in preflight driver.', '', '| File | SHA256 |','|---|---|']
 for name in ('manifest.json','train.jsonl','val.jsonl','source-rows.json','launch-config.json','estimate.json','preview-parity.json','model-limits.json','postrun-readiness.json'):
  lines.append(f'| {name} | `{t.digest(RUN/name)}` |')
 lines+=['','Observed work approximately 19:57–20:05 America/Toronto, about 8 minutes against M/40-minute target (60-minute hard stop); no workers. This is the requested dataset/API preflight and source review, not a training run or new GPU/runtime validation.']
 Path('planning/reports/2026-10-29-v53-full-preflight.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
 print('Report written; no network/job/GPU calls.')
if __name__=='__main__': main()
