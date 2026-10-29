"""Own local audit server; small KV budget leaves room for sibling GPU work."""
from pathlib import Path
import subprocess
import json
root=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6')
args=['/mnt/d/models/llama.cpp/build/bin/llama-server','-m','/mnt/d/models/qwen35-9b/Qwen3.5-9B-Q4_K_M.gguf',
      '--host','127.0.0.1','--port','8145','-np','2','-c','8192','-ngl','99','-t','4','-tb','4',
      '-b','512','-ub','128','--jinja','--chat-template-kwargs','{"enable_thinking":false}','--no-webui']
with (root/'audit/server.log').open('w') as log:
    process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
    (root/'audit/server_pid.json').write_text(json.dumps({'pid':process.pid,'args':args}))
    try:
        code=process.wait()
        if code:raise SystemExit(code)
    finally:
        if process.poll() is None:process.terminate();process.wait(timeout=30)
