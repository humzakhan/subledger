"""One local public 4B transfer pilot, resumable within a persisted ten-hour deadline."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path('F:/projects/finance-models-data/opencat')
RUN = ROOT / 'runs/s3-4b-transfer-c'
CONTROL = ROOT / 'runs/s3b-r4-c'
REPORT = Path('reports/opencat/s3-4b-transfer.md')
STATE = ROOT / 'runs/s3-4b-transfer-c-job.json'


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


def command(mode, args, log):
    with log.open('a', encoding='utf-8') as stream:
        return subprocess.run([sys.executable, '-u', '-m', 'experiments.opencat.transfer_execute', mode, *map(str,args)], stdout=stream, stderr=subprocess.STDOUT).returncode


def report(state):
    from experiments.opencat.eval.score import load_episodes, load_predictions, without_replicates
    from experiments.opencat.eval.metrics import metric_values
    from experiments.opencat.eval.bootstrap import Prepared, paired_metrics
    episodes = load_episodes(ROOT/'edev-v1/select/episodes.jsonl')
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
    delta = paired_metrics(episodes, *[Prepared(episodes,p) for p in predictions], B=2000, seed=20261116, pair_context=episodes)['top1']
    receipt = json.loads((RUN/'receipt.json').read_text())
    receipts = [x['receipt'] for x in state['attempts'] if x.get('receipt')]
    seconds = sum(x['seconds'] for x in receipts)
    wall = sum(x['wall_seconds'] for x in state['attempts'])
    peak = max(x['peak_vram_reserved_bytes'] for x in receipts)
    n = receipt['total_pairs']
    verdict = 'PASS' if delta['point_estimate'] >= .02 else 'FAIL'
    result = dict(pairs=n, training_seconds=seconds, process_wall_seconds=wall, pairs_per_hour=n*3600/seconds, peak_reserved_bytes=peak, values=values, k0=kvals, delta=without_replicates(delta), verdict=verdict)
    write_json(RUN/'transfer-metrics.json',result)
    lines = ['# S3 4B transfer: recipe C', '', f'Gate: **{verdict}** (requires all-episode top-1 delta >= +2.0 percentage points).', '',
        '4B NF4 double-quantized QLoRA; mix-pilot-v1 unchanged; seed 20261116; descriptions off; 135,000-pair / 600-minute cap; 512 max sequence length; 4,096 padded-token budget; batch 16, accumulation 1; checkpointing; r16/alpha32, seven default projections; AdamW LR 0.0002. CUDA day0-env. 9 GiB allocator cap and approximately 85% GPU duty pacing.', '',
        f'Pairs trained: {n:,}; training wall {seconds/3600:.3f} h; process wall {wall/3600:.3f} h; {n*3600/seconds:,.1f} pairs/h. Peak reserved VRAM {peak/2**30:.3f} GiB; peak allocated {max(x["peak_vram_allocated_bytes"] for x in receipts)/2**30:.3f} GiB.', '',
        '| Metric | 4B | C (0.6B) |', '|---|---:|---:|']
    for label, key, vals in [('Top-1 all','top1',values),('Top-1 k0','top1',kvals),('R@3 k0','top3',kvals),('Rename drop (original minus renamed)','rename_robustness',values)]:
        lines.append(f'| {label} | {100*vals[0][key]["value"]:.2f}% | {100*vals[1][key]["value"]:.2f}% |')
    lines += ['', f'Paired all top-1 delta vs C: {100*delta["point_estimate"]:+.2f} pp; CI90 [{100*delta["ci90"][0]:+.2f}, {100*delta["ci90"][1]:+.2f}] pp. Ledger-clustered bootstrap: 2,000 draws, seed 20261116; n={delta["n"]}, ledgers={delta["ledger_n"]}.', '',
        'Caveats: one seed; local 3080 Ti versus cloud C hardware/CUDA variation; no private-domain evidence or S4 overall verdict. Rename drop uses the eval metric sign (lower is better). Pacing targets average duty, not an instantaneous utilization ceiling. Memory values are PyTorch allocator peaks, not whole-device VRAM. The time cap includes setup/recovery after the first short measurement. No new tests or extra validation.', '',
        f'Run: `{RUN.as_posix()}`. Exact config, attempt history, logs, checkpoints, scoring metadata and machine-readable metrics are retained there (job history alongside run).']
    REPORT.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(result), flush=True)


def main():
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    if STATE.exists():
        state = json.loads(STATE.read_text())
    else:
        if RUN.exists():
            raise FileExistsError('Run exists without job state')
        state = dict(started=time.time(), deadline=time.time()+600*60, attempts=[], status='training')
        write_json(STATE,state)
    if state['status']=='complete':
        return
    REPORT.write_text('# S3 4B transfer: recipe C\n\nStatus: running; metrics and gate pending.\n\n135,000 pairs or 600 minutes; 4B QLoRA, descriptions off, seed 20261116, token budget 4096, batch 16, checkpointing, r16/alpha32, 9 GiB cap, approximately 85% GPU duty pacing.\n\nRun: `'+RUN.as_posix()+'`. This file is replaced by the measured report after scoring.\n',encoding='utf-8')
    while state['status']=='training':
        remaining=(state['deadline']-time.time())/60
        receipt = json.loads((RUN/'receipt.json').read_text()) if (RUN/'receipt.json').exists() else None
        if receipt and (receipt['total_pairs']>=135000 or remaining<=0):
            state['status']='scoring'; write_json(STATE,state); break
        if remaining<=0 or len(state['attempts'])>=4:
            raise RuntimeError('Training budget/recovery exhausted without a completed receipt')
        resume = (RUN/'checkpoint/state.pt').exists() or (RUN/'checkpoint.previous/state.pt').exists()
        if RUN.exists() and not resume:
            raise RuntimeError('Run has no resumable checkpoint; inspect training log')
        args=['--size','4b','--pairs',ROOT/'mix-pilot-v1','--run-id',RUN.name,'--max-minutes',remaining,'--pairs-budget',135000,'--batch-pairs',16,'--grad-accum',1,'--token-budget',4096,'--gradient-checkpointing','--descriptions-off','--seed',20261116,'--vram-limit-gib',9,'--checkpoint-minutes',10]
        # Measure the first ten updates in the same pilot, then resume them.
        if not resume: args += ['--max-steps',10]
        else: args += ['--resume']
        start=time.monotonic()
        code=command('--train-worker',args,ROOT/'runs/s3-4b-transfer-c.train.log')
        receipt=json.loads((RUN/'receipt.json').read_text()) if (RUN/'receipt.json').exists() else None
        state['attempts'].append(dict(returncode=code,wall_seconds=time.monotonic()-start,receipt=receipt))
        write_json(STATE,state)
        if code:
            raise RuntimeError('Training failed; inspect log, then relaunch to resume within deadline')
    if not (RUN/'select.metadata.json').exists():
        if (RUN/'select.jsonl').exists():
            raise RuntimeError('Partial scoring output requires explicit recovery; retained unchanged')
        code=command('--score-worker',['--size','4b','--adapter',RUN/'checkpoint','--set',ROOT/'edev-v1/select','--descriptions-off','--batch-size',4,'--out',RUN/'select.jsonl'],RUN/'score.log')
        if code: raise RuntimeError('Scoring failed; see score.log')
    report(state)
    state['status']='complete'; write_json(STATE,state)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--train-worker': worker()
    elif len(sys.argv)>1 and sys.argv[1]=='--score-worker': score_worker()
    else: main()
