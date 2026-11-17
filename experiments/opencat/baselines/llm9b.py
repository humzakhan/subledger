"""H3-style local llama.cpp ranking; fixed hash subset, at most 3,000 episodes."""
import hashlib
import json
import re
import subprocess
import time
import urllib.request
from .common import DATA, parser, load, emit, query, metadata, guard

SYSTEM = ('You categorize one business transaction. You are given its raw descriptor and a numbered list of candidate categories with short definitions. '
          'Use only the evidence shown; do not invent facts about the merchant beyond what the descriptor and common knowledge of the brand support. '
          'Rank every candidate from best to worst. Answer with all candidate numbers only, separated by commas.')

def main():
    p = parser()
    p.add_argument('--port', type=int, default=18089)
    p.add_argument('--subset-size',type=int,default=3000)
    a = p.parse_args()
    if not 1<=a.subset_size<=3000: raise ValueError('Subset must be 1..3000')
    rows, done = load(a,'llm9b')
    from collections import defaultdict
    strata=defaultdict(list)
    for e in rows: strata[(e['source'],e['taxonomy_id'],e['k'],bool(e['rename_of']))].append(e)
    # Equal per-stratum quotas; distribute the remainder in seeded stratum order.
    keys=sorted(strata,key=lambda k:hashlib.sha256(('20261116:'+str(k)).encode()).hexdigest())
    rows=[]
    for i,k in enumerate(keys):
        rows.extend(sorted(strata[k],key=lambda e:hashlib.sha256(('20261116:'+e['episode_id']).encode()).hexdigest())[:a.subset_size//len(keys)+(i<a.subset_size%len(keys))])
    rows.sort(key=lambda e:hashlib.sha256(('20261116:order:'+e['episode_id']).encode()).hexdigest())
    subset = a.out.with_suffix('.subset.json')
    ids = [e['episode_id'] for e in rows]
    if subset.exists() and json.loads(subset.read_text()) != ids: raise ValueError('Subset changed')
    subset.write_text(json.dumps(ids,indent=2)+'\n')
    binary = guard(DATA/'runtime/llama.cpp/b11972/llama-server.exe')
    model = guard(DATA/'models/qwen3.5-9b/Qwen3.5-9B-Q4_K_M.gguf')
    if not model.exists() or not binary.exists(): raise FileNotFoundError('Existing local Qwen3.5-9B Q4_K_M and llama.cpp b11972 required; no download attempted')
    import socket
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1',a.port)) == 0: raise RuntimeError('Port in use; will not reuse another server')
    # Local model requests must never inherit an outbound HTTP proxy.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    start=time.monotonic()
    with a.out.with_suffix('.server.log').open('ab') as log:
        proc = subprocess.Popen([str(binary),'-m',str(model),'-c','8192','-ngl','99','--host','127.0.0.1','--port',str(a.port),'--parallel','1','-t','8','--jinja','--no-warmup'],stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(240):
                if proc.poll() is not None: raise RuntimeError('llama.cpp exited during startup')
                try:
                    with opener.open(f'http://127.0.0.1:{a.port}/health',timeout=2) as response:
                        if response.status == 200: break
                except OSError: time.sleep(1)
            else: raise TimeoutError('Server startup timed out')
            with a.out.open('a',encoding='utf-8') as f:
                for ep in rows:
                    if ep['episode_id'] in done: continue
                    candidates = ep['candidates']
                    rank = []
                    for _ in range(min(3,len(candidates))):
                        remaining = [i for i in range(len(candidates)) if i not in rank]
                        listing = '\n'.join(f"{i+1}. {candidates[i]['label']}: {candidates[i]['description']}" for i in remaining)
                        grammar = 'root ::= ' + ' | '.join(json.dumps(str(i+1)) for i in remaining)
                        body = dict(messages=[dict(role='system',content=SYSTEM.replace('Rank every candidate from best to worst. Answer with all candidate numbers only, separated by commas.', 'Choose the single best candidate. Answer with its number only.')),dict(role='user',content=query(ep)+'\nCandidates:\n'+listing+'\nBest candidate number:')],temperature=0,seed=0,max_tokens=8,grammar=grammar,chat_template_kwargs={'enable_thinking':False})
                        req = urllib.request.Request(f'http://127.0.0.1:{a.port}/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'})
                        with opener.open(req,timeout=300) as response: answer = json.load(response)['choices'][0]['message']['content']
                        pick = int(answer.strip())-1
                        if pick not in remaining: raise ValueError('Invalid constrained choice')
                        rank.append(pick)
                    scores = {c['cat_id']:0.0 for c in candidates}
                    scores.update({candidates[i]['cat_id']:float(len(rank)-j) for j,i in enumerate(rank)})
                    emit(f,ep,'llm9b',scores,None)
        finally:
            proc.terminate()
            try: proc.wait(timeout=20)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
    metadata(a,dict(runner='llm9b.py',subset_seed=20261116,subset_sha256=hashlib.sha256(subset.read_bytes()).hexdigest(),seconds=time.monotonic()-start,runtime='llama.cpp b11972',model=str(model),precision='Q4_K_M',subset_count=len(rows),p_correct='null; ordinal ranking has no calibrated probability'))

if __name__ == '__main__': main()
