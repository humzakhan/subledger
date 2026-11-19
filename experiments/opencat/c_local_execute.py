"""Local public recipe C hardware reproducibility check; bounded, offline and resumable."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path('F:/projects/finance-models-data/opencat')
RUN = ROOT / 'runs/s3-c-local'
CONTROL = ROOT / 'runs/s3b-r4-c'
REPORT = Path('reports/opencat/s3-c-local.md')
STATE = ROOT / 'runs/s3-c-local-job.json'


def write_json(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2), encoding='utf-8')
    os.replace(temp, path)


def worker():
    import torch
    from experiments.opencat.train import run as train
    # Reserve headroom; pace each update to approximately 85% GPU duty cycle.
    torch.cuda.set_per_process_memory_fraction(9 * 2**30 / torch.cuda.get_device_properties(0).total_memory)
    original = torch.optim.AdamW.step
    last = time.monotonic()
    def paced_step(self, *args, **kwargs):
        nonlocal last
        result = original(self, *args, **kwargs)
        torch.cuda.synchronize()
        active = time.monotonic() - last
        time.sleep(active * .15 / .85)
        last = time.monotonic()
        return result
    torch.optim.AdamW.step = paced_step
    sys.argv = ['train', *sys.argv[2:]]
    train.main()


def score_worker():
    import torch
    from experiments.opencat.score import run as score
    torch.cuda.set_per_process_memory_fraction(9 * 2**30 / torch.cuda.get_device_properties(0).total_memory)
    original = score.load_model
    def load(*args, **kwargs):
        tok, model = original(*args, **kwargs)
        forward = model.forward
        def paced(*a, **kw):
            start = time.monotonic()
            result = forward(*a, **kw)
            torch.cuda.synchronize()
            time.sleep((time.monotonic()-start)*.15/.85)
            return result
        model.forward = paced
        return tok, model
    score.load_model = load
    sys.argv = ['score', *sys.argv[2:]]
    score.main()


def command(mode, args, log, deadline):
    with log.open('a', encoding='utf-8') as stream:
        process=subprocess.Popen([sys.executable, '-u', '-m', 'experiments.opencat.c_local_execute', mode, *map(str,args)], stdout=stream, stderr=subprocess.STDOUT)
        state = json.loads(STATE.read_text())
        state['worker_pid'] = process.pid
        state['worker_mode'] = mode
        write_json(STATE, state)
        try:
            return process.wait(timeout=max(1,deadline-time.time()))
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
            return 124


def report(state):
    from experiments.opencat.eval.score import load_episodes, load_predictions, without_replicates
    from experiments.opencat.eval.metrics import metric_values
    from experiments.opencat.eval.bootstrap import Prepared, paired_metrics
    episodes = load_episodes(ROOT/'edev-v1/select/episodes.jsonl')
    if len(episodes) != 5120: raise ValueError('Expected frozen 5120-episode select')
    predictions = []
    for path in (RUN/'select.jsonl', CONTROL/'select.jsonl'):
        systems = load_predictions([path], episodes)
        if len(systems) != 1:
            raise ValueError('Expected exactly one system per output')
        pred = next(iter(systems.values()))
        if set(pred) != {e['episode_id'] for e in episodes}:
            raise ValueError('Complete identical select coverage required')
        predictions.append(pred)
    values = [metric_values(episodes, p, episodes) for p in predictions]
    k0 = [e for e in episodes if e['k']==0]
    kvals = [metric_values(k0, p, episodes) for p in predictions]
    prepared = [Prepared(episodes, p) for p in predictions]
    all_delta = paired_metrics(episodes, *prepared, B=2000, seed=20261116, pair_context=episodes)
    k0_delta = paired_metrics(k0, *prepared, B=2000, seed=20261116, pair_context=episodes)
    deltas = {name: without_replicates(value) for name, value in (
        ('top1_all', all_delta['top1']), ('top1_k0', k0_delta['top1']),
        ('recall3_k0', k0_delta['top3']), ('rename_drop', all_delta['rename_robustness']))}
    receipt = json.loads((RUN/'receipt.json').read_text())
    if receipt['total_pairs'] != 135000:
        raise ValueError('Exactly 135000 trained pairs required')
    receipts = [x['receipt'] for x in state['attempts'] if x.get('receipt')]
    seconds = sum(x['seconds'] for x in receipts)
    wall = sum(x['wall_seconds'] for x in state['attempts'])
    peak = max(x['peak_vram_reserved_bytes'] for x in receipts)
    result = dict(available_pairs=state['available_pairs'], pairs=receipt['total_pairs'],
        pair_order='Sorted shards, stored row order, first 135000, single pass, no shuffle; resume skips completed batches',
        training_seconds=seconds, process_wall_seconds=wall,
        pairs_per_hour=135000*3600/seconds, peak_reserved_bytes=peak,
        values=values, k0=kvals, deltas=deltas, comparison='local minus Beam C; reproducibility check, no gate')
    write_json(RUN/'metrics.json', result)
    lines = ['# S3 recipe C: local hardware reproducibility', '',
        'Reproducibility check only; no acceptance gate. Deltas are local minus Beam C.', '',
        'Qwen3-Reranker-0.6B LoRA; frozen mix-pilot-v1 first 135,000 pairs in stored order; seed 20261116; descriptions off; six-hour total deadline. Sequence 512; padded-token budget 4,096; batch 16; accumulation 1; gradient checkpointing; r16/alpha32, seven default projections; AdamW LR 0.0002. Local day0-env, 9 GiB allocator cap, approximately 85% duty pacing, checkpoints every 30 minutes plus final checkpoint.', '',
        f'Trained pairs: 135,000; training wall {seconds/3600:.3f} h; process wall {wall/3600:.3f} h; peak reserved VRAM {peak/2**30:.3f} GiB.', '',
        '| Metric | Local C | Beam C | Delta (pp) | CI90 (pp) |',
        '|---|---:|---:|---:|---:|']
    for label, key, vals, name in (
        ('Top-1 all','top1',values,'top1_all'), ('Top-1 k0','top1',kvals,'top1_k0'),
        ('R@3 k0','top3',kvals,'recall3_k0'),
        ('Rename drop (original minus renamed)','rename_robustness',values,'rename_drop')):
        d = deltas[name]
        lines.append(f'| {label} | {100*vals[0][key]["value"]:.2f}% | {100*vals[1][key]["value"]:.2f}% | {100*d["point_estimate"]:+.2f} | [{100*d["ci90"][0]:+.2f}, {100*d["ci90"][1]:+.2f}] |')
    lines += ['', 'Frozen E-dev-select v1: 5,120 episodes, descriptions off. Paired ledger-clustered bootstrap: 2,000 draws, seed 20261116, shared full episode context for rename pairs. Rename drop is lower-is-better.', '',
        'One seed; hardware/CUDA differences may affect results. Public data only; no private or E-test evidence. No new tests or extra validation runs. Allocator peaks do not measure whole-device memory; pacing targets average duty.', '',
        f'Adapter retained at `{(RUN/"checkpoint").as_posix()}`; config, receipts, scoring metadata, logs and metrics remain in the local run directory.']
    REPORT.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    plan = Path('planning/plans/2026-11-19-opencat-c-local.md')
    with plan.open('a', encoding='utf-8') as stream:
        stream.write('\n## 9. Results\n\nCompleted 135,000 pairs; see [report](../../reports/opencat/s3-c-local.md). Adapter retained locally.\n\n## 10. Expected vs actual\n\n| Expected | Actual | Outcome |\n|---|---|---|\n| 135,000 pairs | 135,000 | Complete |\n| Four paired delta CI90s; no gate | See report | Measured |\n\n## 11. Deviations and follow-ups\n\nNo additional validation runs. Hardware reproducibility only.\n')
    print(json.dumps(result), flush=True)


def main():
    import gzip
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    if STATE.exists():
        state = json.loads(STATE.read_text())
    else:
        if RUN.exists(): raise FileExistsError('Run exists without state')
        folder = ROOT/'mix-pilot-v1'
        count = 0
        for shard in sorted([*folder.glob('pairs-*.jsonl'), *folder.glob('pairs-*.jsonl.gz')]):
            opener = gzip.open if shard.suffix == '.gz' else open
            with opener(shard, 'rb') as stream: count += sum(1 for _ in stream)
        if count < 135000: raise ValueError(f'Insufficient frozen pairs: {count}; no data built')
        state = dict(started=time.time(), deadline=time.time()+6*3600, available_pairs=count, attempts=[], score_attempts=0, status='training', pid=os.getpid())
        write_json(STATE,state)
    if state['status']=='complete': return
    state['pid']=os.getpid(); write_json(STATE,state)
    while state['status']=='training':
        remaining=(state['deadline']-time.time())/60
        receipt=json.loads((RUN/'receipt.json').read_text()) if (RUN/'receipt.json').exists() else None
        if receipt and receipt['total_pairs'] >= 135000:
            state['status']='scoring'; write_json(STATE,state); break
        if remaining<=0 or len(state['attempts'])>=4:
            state['status']='incomplete'; write_json(STATE,state)
            raise RuntimeError('Training deadline/retries exhausted; no reproducibility result')
        resume=(RUN/'checkpoint/state.pt').exists() or (RUN/'checkpoint.previous/state.pt').exists()
        if RUN.exists() and not resume: raise RuntimeError('No resumable checkpoint; inspect log')
        args=['--size','0.6b','--pairs',ROOT/'mix-pilot-v1','--run-id',RUN.name,'--max-minutes',remaining,'--pairs-budget',135000,'--batch-pairs',16,'--grad-accum',1,'--token-budget',4096,'--gradient-checkpointing','--descriptions-off','--seed',20261116,'--vram-limit-gib',9,'--checkpoint-minutes',30]
        if resume: args += ['--resume']
        start=time.monotonic()
        code=command('--train-worker',args,RUN.parent/'s3-c-local.train.log',state['deadline'])
        receipt=json.loads((RUN/'receipt.json').read_text()) if (RUN/'receipt.json').exists() else None
        state['attempts'].append(dict(returncode=code,wall_seconds=time.monotonic()-start,receipt=receipt))
        write_json(STATE,state)
        if code: time.sleep(10)
    if state['status']=='scoring':
        while not (RUN/'select.metadata.json').exists() and state['score_attempts'] < 3:
            if time.time() >= state['deadline']: raise RuntimeError('Deadline reached before scoring completed')
            # Retain incomplete output before a bounded fresh scoring attempt.
            if (RUN/'select.jsonl').exists():
                os.replace(RUN/'select.jsonl',RUN/f"select.partial-{state['score_attempts']}.jsonl")
            state['score_attempts']+=1; write_json(STATE,state)
            code=command('--score-worker',['--size','0.6b','--adapter',RUN/'checkpoint','--set',ROOT/'edev-v1/select','--descriptions-off','--batch-size',16,'--out',RUN/'select.jsonl'],RUN/'score.log',state['deadline'])
            if code: time.sleep(10)
        if not (RUN/'select.metadata.json').exists(): raise RuntimeError('Scoring retry budget exhausted')
        state['status']='reporting'; write_json(STATE,state)
    if state['status']=='reporting':
        report(state)
        state['status']='publishing'; write_json(STATE,state)
    if state['status']=='publishing':
        # Publish only this task's report, never unrelated working-tree changes.
        subprocess.run(['git','add','--',str(REPORT), 'planning/plans/2026-11-19-opencat-c-local.md'],check=True)
        changed=subprocess.run(['git','diff','--cached','--quiet','--',str(REPORT), 'planning/plans/2026-11-19-opencat-c-local.md']).returncode
        if changed:
            subprocess.run(['git','commit','--only','-m','opencat: record S3 recipe C local reproducibility result','-m','Co-Authored-By: GPT Sol <noreply@openai.com>','--',str(REPORT), 'planning/plans/2026-11-19-opencat-c-local.md'],check=True)
        subprocess.run(['git','push','-q','origin','HEAD:main'],check=True)
        state['status']='complete'; write_json(STATE,state)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--train-worker': worker()
    elif len(sys.argv)>1 and sys.argv[1]=='--score-worker': score_worker()
    else: main()
