"""Private work-only evaluation. Stdout is restricted to counts and error classes.

Never run another module's CLI here. Server streams are discarded, not logged.
All record-level artifacts are written exclusively below OUT.
"""
from __future__ import annotations
import collections
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import threading
import time
import urllib.request
import warnings
from datetime import date
from decimal import Decimal

ROOT = Path('F:/projects/finance-models-data/private/real-v1')
OUT = ROOT / 'eval-20261030'
REPO = Path(__file__).resolve().parents[2]
EXPECTED = '8d3dd9054bc6cd40eda6654250e116f5ced813e5ca20562bfcc0bb15b28db5db'
sys.path.insert(0, str(REPO / 'src'))
logging.disable(logging.CRITICAL)
warnings.filterwarnings('ignore')

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def read(p: Path):
    return json.loads(p.read_text(encoding='utf-8'))

def write(name: str, value) -> None:
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, default=str)+'\n', encoding='utf-8')

def api(path: str, body=None, timeout=900):
    req = urllib.request.Request('http://127.0.0.1:18081/'+path,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.loads(f.read(32*1024*1024))

def decimal(v):
    try:
        d=Decimal(str(v))
        return d if d.is_finite() else None
    except Exception: return None

def rows_from_map(value: dict) -> list[dict]:
    grouped = {}
    for k, cell in value.items():
        m=re.fullmatch(r'accounts\.(\d+)\.transactions\.(\d+)\.(date|posting_date|amount|sign|description)', k)
        if m and isinstance(cell,dict):
            grouped.setdefault((int(m[1]),int(m[2])),{})[m[3]]=cell.get('value')
    result=[]
    for (account,index), r in sorted(grouped.items()):
        amount=decimal(r.get('amount'))
        signed=None if amount is None or r.get('sign') not in ('+','-') else abs(amount)*(1 if r['sign']=='+' else -1)
        try: day=date.fromisoformat(r.get('date'))
        except Exception: day=None
        result.append(dict(r, account=account,index=index, signed=signed,day=day))
    return result

def matching(gold: list, pred: list, mode='exact') -> list[tuple[int,int]]:
    def fits(g,p):
        if g['day'] is None or p['day'] is None or g['signed'] is None or p['signed'] is None: return False
        delta=abs((g['day']-p['day']).days)
        if mode=='exact': return delta<=1 and g['signed']==p['signed']
        if mode=='sign': return delta<=1 and abs(g['signed'])==abs(p['signed']) and g['signed']!=p['signed']
        if mode=='date': return delta>1 and delta<=7 and g['signed']==p['signed']
        return delta<=1 and g['signed']!=p['signed'] and (g['signed']>=0)==(p['signed']>=0)
    edges=[[j for j,p in enumerate(pred) if fits(g,p)] for g in gold]
    owner={}
    def augment(i, seen):
        for j in edges[i]:
            if j in seen: continue
            seen.add(j)
            if j not in owner or augment(owner[j],seen): owner[j]=i; return True
        return False
    for i in range(len(gold)): augment(i,set())
    return [(i,j) for j,i in owner.items()]

def score(gold, pred):
    pairs=matching(gold,pred); usedg={i for i,j in pairs}; usedp={j for i,j in pairs}
    hist=dict(dropped_rows=len(gold)-len(pairs),invented_rows=len(pred)-len(pairs),
              sign_flips=0,wrong_amounts=0,date_shifts=0,duplicated_rows=0)
    g=[r for i,r in enumerate(gold) if i not in usedg]; p=[r for i,r in enumerate(pred) if i not in usedp]
    for mode,key in [('sign','sign_flips'),('date','date_shifts'),('amount','wrong_amounts')]:
        ps=matching(g,p,mode); hist[key]=len(ps)
        gi={i for i,j in ps}; pj={j for i,j in ps}
        g=[r for i,r in enumerate(g) if i not in gi]; p=[r for j,r in enumerate(p) if j not in pj]
    seen=collections.Counter((r['day'],r['signed']) for r in gold)
    emitted=collections.Counter((r['day'],r['signed']) for r in pred if r['day'] is not None and r['signed'] is not None)
    hist['duplicated_rows']=sum(max(0,n-max(1,seen[k])) for k,n in emitted.items())
    return dict(gold_rows=len(gold),predicted_rows=len(pred),matched=len(pairs),hist=hist)

def reconcile(ex, pred):
    sections=ex['account_sections'] or [{'id':None}]
    ok=True; eligible=True
    for index,section in enumerate(sections):
        vals={s['field']:decimal(s.get('value')) for s in ex['summary'] if s.get('section')==section['id']}
        opening=vals.get('opening_balance',vals.get('previous_balance')); closing=vals.get('closing_balance')
        if opening is None or closing is None: eligible=False; continue
        rs=[r for r in pred if r['account']==index]
        if any(r['signed'] is None for r in rs) or opening+sum((r['signed'] for r in rs),Decimal(0))!=closing: ok=False
    if any(r['account']>=len(sections) for r in pred): ok=False
    return eligible,ok and eligible

def main():
    import yaml
    from finlab.bench.run import messages
    from finlab.bench.output import extract
    from finlab.bench.serve import command
    OUT.mkdir(parents=True,exist_ok=True)
    assert sha(ROOT/'manifest.jsonl')==EXPECTED
    records=[json.loads(s) for s in (ROOT/'manifest.jsonl').read_text().splitlines() if s.strip()]
    assert all(r['split'] in ('work','holdout') for r in records)
    work=[r for r in records if r['split']=='work']
    assert len({r['id'] for r in records})==len(records)
    exapi=runpy.run_path(str(Path(__file__).with_name('extract.py')))
    pack=read(Path('F:/projects/finance-models-data/bench/bench-v1/prompt.json'))
    cfg=yaml.safe_load(Path('F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml').read_text())['models']['qwen3.5-4b-ft-v53-full']
    assert sha(Path(cfg['model_file']))==cfg['sha256'] and sha(Path(cfg['lora_file']))==cfg['lora_sha256']
    existing=subprocess.run(['tasklist','/FI','IMAGENAME eq llama-server.exe','/FO','CSV','/NH'],capture_output=True,text=True)
    assert 'llama-server.exe' not in existing.stdout.lower()
    documents=[]; csvs=[]
    for i,r in enumerate(work):
        raw=(ROOT/r['raw_path']).resolve()
        assert raw.is_relative_to((ROOT/'raw').resolve()) and sha(raw)==r['sha256']
        ex=read(ROOT/'extracted'/r['bank']/r['account']/(r['id']+'.json'))
        assert ex['input_sha256']==r['sha256'] and ex['split']=='work'
        if r['kind']=='csv': csvs.append((r,ex)); continue
        lines=exapi['lines'](ex['evidence']['words'])
        text='\n'.join(f'REF{n+1000} '+exapi['text'](line) for n,line in enumerate(lines))
        gold=None
        # Frozen cycle assignment, not transaction-date slicing (posting may cross dates).
        candidates=[c for cr,c in csvs if cr['bank']==r['bank'] and cr['account']==r['account'] and cr.get('cycle_close')==r.get('cycle_close')]
        documents.append(dict(record=r,ex=ex,text=text,gold=gold))
    # Join after loading all CSVs; require unique exact frozen cycle.
    for d in documents:
        r=d['record']
        cs=[c for cr,c in csvs if cr['bank']==r['bank'] and cr['account']==r['account'] and (cr.get('cycle_close') or cr.get('statement_date'))==(r.get('cycle_close') or r.get('statement_date'))]
        assert len(cs)<=1
        if cs:
            d['gold']=[dict(day=date.fromisoformat(t['transaction_date']),signed=Decimal(t['amount'])) for t in cs[0]['transactions']]
    provenance=dict(manifest_sha256=EXPECTED,script_sha256=sha(Path(__file__)),prompt_sha256=sha(Path('F:/projects/finance-models-data/bench/bench-v1/prompt.json')),model_sha256=cfg['sha256'],adapter_sha256=cfg['lora_sha256'])
    previous=read(OUT/'provenance.json') if (OUT/'provenance.json').exists() else None
    if previous:
        assert all(previous[k]==provenance[k] for k in ('manifest_sha256','prompt_sha256','model_sha256','adapter_sha256'))
    write('provenance.json',provenance)
    print(json.dumps({'statements':len(documents),'csv_covered':sum(d['gold'] is not None for d in documents)}),flush=True)
    stop=threading.Event(); peak=dict(utilization_percent=0,memory_mib=0,samples=0)
    def sample():
        while not stop.wait(2):
            try:
                s=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
                u,m=map(int,s.stdout.strip().split(',')); peak['samples']+=1
                peak['utilization_percent']=max(peak['utilization_percent'],u); peak['memory_mib']=max(peak['memory_mib'],m)
            except Exception: peak['sampling_errors']=peak.get('sampling_errors',0)+1
    results=[]
    if (OUT/'statement-metrics.json').exists():
        results=[r for r in read(OUT/'statement-metrics.json') if r['failures']==0]
        assert previous and (previous['script_sha256']==provenance['script_sha256'] or all(r['arm']=='base' for r in results))
    started=time.monotonic(); server=None; thread=threading.Thread(target=sample)
    try:
        cmd=command(cfg,Path('F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe'))
        server=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        thread.start()
        for _ in range(180):
            try: api('health'); break
            except Exception:
                assert server.poll() is None
                time.sleep(1)
        else: raise TimeoutError()
        for arm,scale in [('base',0.0),('ft',1.0)]:
            api('lora-adapters',[{'id':0,'scale':scale}])
            adapters=api('lora-adapters')
            write(arm+'-adapter-state.json',adapters)
            assert isinstance(adapters,list) and len(adapters)==1 and adapters[0]['scale']==scale
            for i,d in enumerate(documents):
                if any(r['arm']==arm and r['statement_index']==i for r in results): continue
                assert time.monotonic()-started<75*60
                r=d['record']; state=None; predictions=[]; responses=[]; requests=0; strict=0; length=0; failures=0
                # Conservative byte bound leaves room for benchmark shots and output.
                # Whole native lines are retained. Continuation uses model state only.
                chunks=[]; current=[]; size=0
                for line in d['text'].splitlines():
                    if current and size+len(line.encode())>12000: chunks.append('\n'.join(current)); current=[]; size=0
                    current.append(line); size+=len(line.encode())+1
                if current: chunks.append('\n'.join(current))
                for ci,chunk in enumerate(chunks):
                    remaining=75*60-(time.monotonic()-started)
                    if remaining<=0: raise TimeoutError()
                    prompt='Extract every visible statement field.' if ci==0 else 'Extract the visible continuation using the explicit prior state.'
                    inp=prompt+'\nPrior state: '+json.dumps(state,ensure_ascii=False)+'\n'+(('' if state is None else json.dumps(state,ensure_ascii=False)+'\n'))+chunk
                    msgs=messages(pack,{'gold':{},'input':inp}); requests+=1
                    try:
                        response=api('v1/chat/completions',dict(model=cfg['model'],messages=msgs,temperature=0,seed=20261028,max_tokens=8192,chat_template_kwargs={'enable_thinking':False},lora=[{'id':0,'scale':scale}]),timeout=min(900,remaining))
                        choice=response['choices'][0]; out=extract(choice['message'].get('content') or '')
                        strict+=out['strict_json_valid']; length+=choice.get('finish_reason')=='length'
                        value=out['prediction'].get('answer',{})
                        if not isinstance(value,dict): value={}
                        rr=rows_from_map(value); predictions.extend(rr); responses.append(response)
                        state={k:c.get('value') for k,c in value.items() if isinstance(c,dict) and re.fullmatch(r'accounts\.\d+\.(account|currency|product)',k) and c.get('value') is not None}
                        state.update(date_convention='YYYY-MM-DD',start_index=max((x['index'] for x in predictions),default=-1)+1)
                    except Exception as e:
                        failures+=1; print(type(e).__name__+' file_index='+str(i),flush=True)
                eligible,rec=reconcile(d['ex'],predictions)
                metric=dict(arm=arm,bank=r['bank'],account=r['account'],statement_index=i,covered=d['gold'] is not None,requests=requests,strict=strict,length=length,failures=failures,reconcile_eligible=eligible,reconciled=rec and failures==0,chunks=len(chunks))
                if d['gold'] is not None: metric.update(score(d['gold'],predictions))
                write(f'{arm}-{i}.json',dict(predictions=predictions,responses=responses,metrics=metric))
                results.append(metric); write('statement-metrics.json',results)
                print(json.dumps({'completed':len(results),'requests':requests,'failures':failures}),flush=True)
                assert sha(ROOT/'manifest.jsonl')==EXPECTED
    finally:
        if server and server.poll() is None:
            server.terminate()
            try: server.wait(timeout=15)
            except subprocess.TimeoutExpired: server.kill(); server.wait(timeout=15)
        stop.set()
        if thread.ident: thread.join(timeout=10)
        write('runtime.json',dict(peak,wall_seconds=time.monotonic()-started,server_stopped=server is None or server.poll() is not None))

if __name__=='__main__':
    try: main()
    except BaseException as e:
        print(type(e).__name__+' file_index=0',flush=True)
        sys.exit(1)
