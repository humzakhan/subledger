"""Bounded one-server light evaluation of fictional frozen benchmark rows."""
from __future__ import annotations
import json
import os
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import yaml
from pilot import RUN
from finlab.bench.run import messages
from finlab.bench.output import extract
from finlab.bench.serve import command
from finlab.train import together as t

BENCH=Path('F:/projects/finance-models-data/bench/bench-v1')
OLD=RUN.parent/'together-v51-20261029'

def gpu() -> tuple[int,int,int]:
    result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=5)
    return tuple(map(int,result.stdout.strip().split(',')))

def main() -> None:
    launched=datetime.fromisoformat(next(e['utc'] for e in t.history(RUN) if e['action']=='launch-intent'))
    frozen=t.read(BENCH/'manifest.json')
    t.require(t.digest(BENCH/'manifest.json')==t.frozen(RUN)['bench_manifest_sha256'], 'Benchmark manifest changed')
    for name in ('cat.jsonl','core300.jsonl','full.jsonl','prompt.json'):
        t.require(t.digest(BENCH/name)==frozen['files'][name], 'Benchmark file changed')
    full=list(t.rows(BENCH/'full.jsonl')); core=list(t.rows(BENCH/'core300.jsonl'))
    ids=set(t.read(OLD/'r6-cat-summary.json')['ids'])
    cats=[r for r in t.rows(BENCH/'cat.jsonl') if r['id'] in ids]
    qa=[r for r in full if r['slice']['task']=='qa']
    maps=sorted((r for r in core if isinstance(r['gold']['answer'],dict)),key=lambda r:t.hashlib.sha256(r['id'].encode()).hexdigest())[:60]
    selected=cats+qa+maps
    t.require([r['id'] for r in selected]==[r['id'] for r in t.read(RUN.parent/'together-v52-pilot-20261029/eval-selection.json')], 'Pilot-2 selection differs')
    t.require(len(cats)==40 and len(maps)==60, 'Incomplete eval selection')
    t.write(RUN/'eval-selection.json', [{'id':r['id'],'cohort':'cat' if r in cats else ('qa' if r in qa else 'field_map')} for r in selected])
    util,mem,total=gpu()
    t.write(RUN/'gpu-before.json',dict(utilization=util,memory_mib=mem,total_mib=total))
    # User updated the budget to ~90% device utilization; load is recorded,
    # never used to refuse/abort evaluation. Keep one owned server only.
    existing=subprocess.run(['tasklist','/FI','IMAGENAME eq llama-server.exe','/FO','CSV','/NH'],capture_output=True,text=True,check=True)
    t.require('llama-server.exe' not in existing.stdout.lower(), 'Existing llama-server; do not stack')
    config=yaml.safe_load((OLD/'r6-registry.yaml').read_text())['models']['qwen3.5-4b-ft']
    config['lora_file']=str(RUN/'pilot-f16.gguf')
    config['model']='qwen3.5-4b-ft-v53'
    t.require(t.digest(Path(config['model_file']))==config['sha256'], 'Base GGUF hash mismatch')
    receipt=t.read(RUN/'pilot-f16.receipt.json')
    t.require(t.digest(Path(config['lora_file']))==receipt['output_sha256'], 'Adapter GGUF hash mismatch')
    binary=Path('F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe')
    cmd=command(config,binary)
    t.require('--parallel' in cmd and cmd[cmd.index('--parallel')+1]=='1', 'Concurrency must be one')
    t.require(not (RUN/'eval.jsonl').exists(), 'Eval output already exists')
    stop=threading.Event(); peaks={'utilization_percent':util,'memory_mib':mem,'samples':0}
    def sample() -> None:
        high_run=0
        while not stop.wait(1):
            try:
                u,m,_=gpu(); peaks['utilization_percent']=max(peaks['utilization_percent'],u); peaks['memory_mib']=max(peaks['memory_mib'],m); peaks['samples']+=1
                high_run=high_run+1 if u>95 else 0
                peaks['max_consecutive_above95_seconds']=max(peaks.get('max_consecutive_above95_seconds',0),high_run)
                if high_run>=120: peaks['reduce_batch_requested']=True
                if peaks['samples']%30==0: t.write(RUN/'gpu-live.json',dict(peaks))
            except (OSError,ValueError,subprocess.SubprocessError):
                pass
    thread=threading.Thread(target=sample)
    pack=t.read(BENCH/'prompt.json')
    with (RUN/'server.stdout.log').open('wb') as stdout, (RUN/'server.stderr.log').open('wb') as stderr:
        env=dict(os.environ)
        env.pop('CUDA_VISIBLE_DEVICES',None)
        server=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            thread.start()
            deadline=time.monotonic()+180
            while True:
                try:
                    with urllib.request.urlopen('http://127.0.0.1:18081/health',timeout=2) as response:
                        if response.status==200: break
                except OSError:
                    t.require(server.poll() is None and time.monotonic()<deadline,'Server startup failed')
                    time.sleep(1)
            with (RUN/'eval.jsonl').open('xb') as output:
                for row in selected:
                    t.require((datetime.now(timezone.utc)-launched).total_seconds()<110*60, 'Evaluation time budget reached; stop server and report partial rows')
                    body={'model':config['model'],'messages':messages(pack,row),'temperature':0,'seed':20261028,'max_tokens':8192,'chat_template_kwargs':{'enable_thinking':False}}
                    req=urllib.request.Request('http://127.0.0.1:18081/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
                    started=time.monotonic()
                    with urllib.request.urlopen(req,timeout=240) as response:
                        result=json.load(response)
                    choice=result['choices'][0]; raw=choice['message'].get('content') or ''
                    record=dict(id=row['id'],**extract(raw),raw_output=raw,finish_reason=choice['finish_reason'],usage=result.get('usage'),latency_s=time.monotonic()-started)
                    output.write(t.packed(record)+b'\n'); output.flush()
                    print(json.dumps({'row':row['id'],'finish':choice['finish_reason']}),flush=True)
                    if peaks.get('reduce_batch_requested') and not peaks.get('batch_reduced'):
                        server.terminate()
                        try: server.wait(timeout=15)
                        except subprocess.TimeoutExpired: server.kill(); server.wait(timeout=10)
                        cmd += ['--batch-size','128','--ubatch-size','128']
                        peaks['batch_reduced']=True
                        server=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
                        deadline=time.monotonic()+180
                        while True:
                            try:
                                with urllib.request.urlopen('http://127.0.0.1:18081/health',timeout=2) as response:
                                    if response.status==200: break
                            except OSError:
                                t.require(server.poll() is None and time.monotonic()<deadline,'Reduced-batch startup failed')
                                time.sleep(1)
        finally:
            server.terminate()
            try: server.wait(timeout=15)
            except subprocess.TimeoutExpired: server.kill(); server.wait(timeout=10)
            stop.set(); thread.join(timeout=5)
            t.write(RUN/'gpu-peaks.json',dict(peaks,server_pid=server.pid,server_stopped=server.poll() is not None))

if __name__=='__main__': main()
