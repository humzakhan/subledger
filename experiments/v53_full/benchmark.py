"""Run the two frozen CLI cohorts with one owned server and GPU telemetry."""
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
import yaml
from finlab.bench.serve import command
from finlab.train import together as t

RUN = Path('F:/projects/finance-models-data/training/v53-full-20261029')

def main():
    registry = RUN/'benchmark-registry.yaml'
    model = 'qwen3.5-4b-ft-v53-full'
    cfg = yaml.safe_load(registry.read_text())['models'][model]
    for key, hashkey in (('model_file','sha256'),('lora_file','lora_sha256')):
        t.require(t.digest(Path(cfg[key]))==cfg[hashkey], 'Model hash mismatch')
    tasks = subprocess.run(['tasklist','/FI','IMAGENAME eq llama-server.exe','/FO','CSV','/NH'],capture_output=True,text=True,check=True)
    t.require('llama-server.exe' not in tasks.stdout.lower(), 'Existing server; do not stack')
    cmd = command(cfg, Path('F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe'))
    env = dict(os.environ)
    env.pop('CUDA_VISIBLE_DEVICES',None)
    peaks = dict(utilization_percent=0,memory_mib=0,samples=0)
    stop = threading.Event()
    reduce = threading.Event()
    def sample():
        high_since = None
        while not stop.wait(2):
            try:
                raw = subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=5)
                u,m = map(int,raw.stdout.strip().split(','))
                peaks['samples']+=1
                peaks['utilization_percent']=max(peaks['utilization_percent'],u)
                peaks['memory_mib']=max(peaks['memory_mib'],m)
                high_since = (high_since or time.monotonic()) if u>95 else None
                if high_since and time.monotonic()-high_since>=120:
                    reduce.set()
                    high_since=None
                t.write(RUN/'gpu-live.json',dict(peaks))
            except (OSError,ValueError,subprocess.SubprocessError):
                peaks['sampling_errors']=peaks.get('sampling_errors',0)+1
    started=time.monotonic()
    thread=threading.Thread(target=sample)
    server=None
    def shutdown():
        if server and server.poll() is None:
            server.terminate()
            try: server.wait(timeout=15)
            except subprocess.TimeoutExpired: server.kill(); server.wait(timeout=10)
    with (RUN/'server.stdout.log').open('wb') as out, (RUN/'server.stderr.log').open('wb') as err:
        def start():
            process=subprocess.Popen(cmd,stdout=out,stderr=err,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
            deadline=time.monotonic()+180
            try:
                while True:
                    try:
                        with urllib.request.urlopen('http://127.0.0.1:18081/health',timeout=2) as response:
                            if response.status==200: return process
                    except OSError:
                        t.require(process.poll() is None and time.monotonic()<deadline,'Server startup failed')
                        time.sleep(1)
            except BaseException:
                process.terminate(); process.wait(timeout=15)
                raise
        try:
            server=start(); thread.start()
            for cohort in ('core300','full'):
                tick=time.monotonic()
                with (RUN/f'bench-{cohort}.log').open('wb') as log:
                    child=subprocess.Popen([sys.executable,'-m','finlab','bench','run','--model',model,'--set',cohort,'--registry',str(registry),'--concurrency','1'],stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
                    try:
                        while child.poll() is None:
                            if reduce.is_set():
                                shutdown()
                                # Lower GPU layers after sustained >95%; only one server at a time.
                                old=int(cmd[cmd.index('-ngl')+1])
                                cmd[cmd.index('-ngl')+1]=str(max(0,old-8))
                                cmd += ['--batch-size','128','--ubatch-size','64'] if '--batch-size' not in cmd else []
                                server=start(); reduce.clear()
                                peaks['reductions']=peaks.get('reductions',0)+1
                            time.sleep(2)
                        t.require(child.returncode==0,'Benchmark CLI failed; inspect local log')
                    finally:
                        if child.poll() is None: child.terminate(); child.wait(timeout=15)
                peaks[cohort+'_wall_seconds']=time.monotonic()-tick
        finally:
            shutdown(); stop.set()
            if thread.ident: thread.join(timeout=10)
            t.write(RUN/'gpu-peaks.json',dict(peaks,wall_seconds=time.monotonic()-started,server_stopped=server is None or server.poll() is not None))
    with (RUN/'score.log').open('wb') as log:
        subprocess.run([sys.executable,'-m','finlab','bench','score'],stdout=log,stderr=subprocess.STDOUT,check=True,env=env)

if __name__=='__main__': main()
