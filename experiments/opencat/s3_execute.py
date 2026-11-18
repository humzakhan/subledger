"""Sequential public S3 execution; never opens private, test or calibration sets."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path('F:/projects/finance-models-data/opencat')
SELECT=ROOT/'edev-v1/select'
DAY=ROOT/'day0-v2prompt'
RUNS=ROOT/'runs'

def run(module, args, log):
    with log.open('w',encoding='utf-8') as stream:
        command=[sys.executable,'-m','experiments.opencat.'+module,*map(str,args)]
        print(json.dumps(dict(starting=module,args=list(map(str,args)),log=str(log))),flush=True)
        start=time.monotonic()
        result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode: raise RuntimeError(f'{module} failed; see {log}')
    return time.monotonic()-start

def day0():
    for size,batch in [('0.6b',30),('4b',8)]:
        target=DAY/f'rerank-{size}.jsonl'
        if target.with_suffix('.metadata.json').exists():continue
        if target.exists():raise RuntimeError('Incomplete Day-0 output; explicit resume required')
        run('baselines.rerank',['--size',size,'--batch-candidates',batch,'--set',SELECT,'--out',target],DAY/f'{size}.log')
    target=DAY/'llm9b.jsonl'
    if not target.exists():run('baselines.llm9b',['--subset-size',512,'--set',SELECT,'--out',target],DAY/'llm9b.log')
    for suffix in ['.jsonl','.metadata.json']:
        shutil.copyfile(ROOT/'day0-v1'/('tfidf'+suffix),DAY/('tfidf'+suffix))
    assert json.loads((DAY/'llm9b.subset.json').read_text())==json.loads((ROOT/'day0-v1/llm9b.subset.json').read_text())
    from experiments.opencat.baselines.day0_v1_report import main
    report=Path('reports/opencat/s0d-day0-v2prompt.md');main(DAY,report)
    old=json.loads((ROOT/'day0-v1/day0-tables.json').read_text())['rows']
    new=json.loads((DAY/'day0-tables.json').read_text())['rows']
    lookup={(r['system'],r['slice']):r for r in old}
    text=report.read_text(encoding='utf-8').replace('# Day-0 edev-v1 select','# Day-0 edev-v1 select: prompt-v2',1)
    text+='\n## Prompt-v1 to prompt-v2 deltas\n\n| System | Slice | Top-1 delta pp | R@3 delta pp |\n|---|---|---:|---:|\n'
    for r in new:
        a=lookup[r['system'],r['slice']]
        text+=f"| {r['system']} | {r['slice']} | {100*(r['top1']-a['top1']):+.2f} | {100*(r['top3']-a['top3']):+.2f} |\n"
    from experiments.opencat.prompt_version import receipt
    text+='\nPrompt contract: `'+json.dumps(receipt())+'`. TF-IDF predictions reused unchanged.\n'
    report.write_text(text,encoding='utf-8')

def train(run_id, pairs, budget, minutes, tokens, off=False):
    args=['--size','0.6b','--pairs',pairs,'--run-id',run_id,'--pairs-budget',budget,'--max-minutes',minutes,'--batch-pairs',16,'--grad-accum',1,'--token-budget',tokens,'--gradient-checkpointing','--vram-limit-gib',9]
    if off:args+=['--descriptions-off']
    wall=run('train.run',args,RUNS/(run_id+'.log'))
    result=json.loads((RUNS/run_id/'receipt.json').read_text())
    result['process_wall_seconds']=wall
    (RUNS/run_id/'receipt.json').write_text(json.dumps(result,indent=2))
    if budget==275000 and result['total_pairs']!=budget:raise RuntimeError('Pilot ended short of pair budget')
    return result

def report(pilots):
    from experiments.opencat.s3_report import write
    write(pilots)

def main():
    DAY.mkdir(exist_ok=True)
    if '--wait-day0-06' in sys.argv:
        deadline=time.monotonic()+3600
        while not (DAY/'rerank-0.6b.metadata.json').exists():
            if time.monotonic()>deadline:raise TimeoutError('Existing Day-0 0.6B job did not finish')
            time.sleep(15)
    day0()
    verification=ROOT/'prompt-v2-verification.json'
    deadline=time.monotonic()+7200
    while not verification.exists():
        if time.monotonic()>deadline:raise TimeoutError('Prompt verification did not finish within two hours')
        time.sleep(15)
    calibration=train('s3-v2-calibration-4096',ROOT/'mix-pilot-v1',2000000,10,4096)
    # 4096 is retained even if a larger budget would fit; raising is optional.
    (RUNS/'s3-v2-settings.json').write_text(json.dumps(dict(token_budget=4096,calibration=calibration,discarded=True),indent=2))
    for name in ['checkpoint','checkpoint.previous']:
        target=(RUNS/'s3-v2-calibration-4096'/name).resolve()
        if not target.is_relative_to(RUNS.resolve()):raise ValueError('Unsafe cleanup')
        if target.exists():shutil.rmtree(target)
    pilots=[]
    for name,pairs,off in [('P0',ROOT/'mix-pilot-v1',False),('L1',ROOT/'mix-pilot-v1',True),('L2a',ROOT/'s3-v2-pairs-random',False),('L2b',ROOT/'s3-v2-pairs-confusable',False)]:
        if name in ('L2a','L2b'):
            deadline=time.monotonic()+7200
            while not (pairs/'manifest.json').exists():
                if time.monotonic()>deadline:raise TimeoutError('Derived negatives did not finish within two hours')
                time.sleep(15)
        run_id='s3-v2-'+name.lower();tokens=4096
        try:result=train(run_id,pairs,275000,1440,tokens,off)
        except RuntimeError:
            log=(RUNS/(run_id+'.log')).read_text(encoding='utf-8')
            if 'out of memory' not in log.lower():raise
            tokens//=2;run_id+='-retry2048'
            result=train(run_id,pairs,275000,1440,tokens,off)
        if not (pairs/'manifest.json').exists():raise RuntimeError('Derived pairs incomplete')
        target=RUNS/run_id/'select.jsonl'
        args=['--size','0.6b','--adapter',RUNS/run_id/'checkpoint','--set',SELECT,'--out',target]
        if off:args+=['--descriptions-off']
        run('score.run',args,RUNS/run_id/'score.log')
        paths=[p['predictions'] for p in pilots[:1]]+[str(target)]
        run('eval.score',['--set',SELECT,'--pred',*paths,'--out',RUNS/run_id/'eval'],RUNS/run_id/'eval.log')
        pilots.append(dict(name=name,run_id=run_id,receipt=result,predictions=str(target),adapter=str(RUNS/run_id/'checkpoint'),token_budget=tokens))
        (RUNS/'s3-v2-pilots.json').write_text(json.dumps(pilots,indent=2))
        report(pilots)

if __name__=='__main__':main()
