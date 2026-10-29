"""One loopback-only local Qwen server, four bounded slots."""
import subprocess
import sys
from pathlib import Path
args=['/mnt/d/models/llama.cpp/build/bin/llama-server','-m','/mnt/d/models/qwen35-9b/Qwen3.5-9B-Q4_K_M.gguf','--host','127.0.0.1','--port','8145','-np','4','-c','16384','-ngl','99','-t','4','-tb','4','-b','512','-ub','128','--jinja','--chat-template-kwargs','{"enable_thinking":false}','--no-webui']
if '--mtp' in sys.argv:args+=['--spec-type','draft-mtp','--spec-draft-n-max','3']
root=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.5');root.mkdir(exist_ok=True)
with (root/('server_mtp.log' if '--mtp' in sys.argv else 'server_restart.log')).open('w') as log:
 subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
