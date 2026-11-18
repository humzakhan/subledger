"""Public-only round-3 control, executed inside Beam only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import gzip
import hashlib
import shutil

ROOT = Path('/volumes/s3b-public')
DATA = ROOT / 'data'

def main() -> None:
    sys.path.insert(0, str(ROOT / 'code'))
    from experiments.opencat.episodes import build
    from experiments.opencat.train import run
    build.DATA = run.DATA = DATA
    original = subprocess.check_output
    subprocess.check_output = lambda args, **kw: os.environ['SOURCE_SHA'] if args == ['git', 'rev-parse', 'HEAD'] else original(args, **kw)
    arm = os.environ.get('ARM', 'C')
    if arm not in ('C', 'L3-k0', 'L4-r60', 'L4-r0', 'L3-no-k8', 'L1-L2a', 'L7-r8', 'L7-r32', '4B-C'):
        raise ValueError('Unapproved arm')
    run_id = 's3b-' + arm.lower()
    public_out = DATA / 'runs' / run_id
    local = Path('/tmp/s3b-data')
    local.mkdir(exist_ok=True)
    if not (local/'base').exists(): (local/'base').symlink_to(DATA/'base', target_is_directory=True)
    (local/'runs').mkdir(exist_ok=True)
    build.DATA = run.DATA = local
    out = local/'runs'/run_id
    resume = public_out.exists() and (public_out/'checkpoint/state.pt').exists()
    if sys.argv[1] == 'train' and resume:
        shutil.copytree(public_out, out, ignore=shutil.ignore_patterns('snapshots', 'checkpoint.previous', 'checkpoint.staging'))
    replace = os.replace
    def checkpoint_replace(source, destination):
        replace(source, destination)
        destination = Path(destination)
        if destination.name == 'checkpoint' and destination.parent == out:
            snapshot = public_out/'snapshots'/str(time.time_ns())
            shutil.copytree(destination, snapshot)
            (snapshot/'COMPLETE.json').write_text(json.dumps(dict(arm=arm, state_bytes=(snapshot/'state.pt').stat().st_size)))
    os.replace = checkpoint_replace
    pairs = DATA / 'mix-pilot-v1'
    if arm != 'C':
        pairs = DATA / ('round3-pairs-' + arm.lower())
    if arm == 'L1-L2a':
        pairs = DATA / 's3-v2-pairs-random'  # L2a random negatives (public), trained descriptions-off like L1
    size = '4b' if arm == '4B-C' else '0.6b'
    if arm.startswith('L7-') or arm == '4B-C':
        pairs = DATA / 'mix-pilot-v1'  # L7: C's data, only LoRA rank changes (alpha = 2r)
    if sys.argv[1] == 'train' and arm != 'C' and not pairs.exists():
        from experiments.opencat.eval.manifest import verify, freeze, sha256
        verify(pairs)
        source = pairs
        pairs = DATA / ('round3-pairs-' + arm.lower())
        pairs.mkdir(exist_ok=False)
        count = 0
        with gzip.open(pairs/'pairs-00000.jsonl.gz', 'wt', encoding='utf-8') as target:
            for shard in sorted(source.glob('pairs-*.jsonl.gz')):
                with gzip.open(shard, 'rt', encoding='utf-8') as stream:
                    for line in stream:
                        row = json.loads(line)
                        k, kind = row['stratum'][2:4]
                        if arm == 'L3-k0' and k != 0: continue
                        if arm == 'L3-no-k8' and k == 8: continue
                        if arm == 'L4-r0' and kind == 'renamed': continue
                        if arm == 'L4-r60' and kind != 'renamed':
                            key = row['episode_id'].removesuffix('-renamed')
                            fraction = int(hashlib.sha256(('20261116:r60:'+key).encode()).hexdigest(),16)/2**256
                            if fraction >= 2/3: continue
                        target.write(line)
                        count += 1
                        if count == 135000: break
                if count == 135000: break
        if count != 135000: raise ValueError('Insufficient selected pairs')
        provenance = json.loads((source/'provenance.json').read_text())
        provenance.update(input_pairs_manifest_sha256=sha256(source/'manifest.json'), cloud_arm=arm,
            selection='Preserve mix order; filter k or seeded original acceptance 2/3 for expected 60% renamed; first 135000 pairs')
        (pairs/'provenance.json').write_text(json.dumps(provenance, indent=2))
        freeze(pairs, 20261116, 'Round 3 public arm derivation')
    if sys.argv[1] == 'train':
        from huggingface_hub import snapshot_download
        name = 'Qwen3-Reranker-4B' if size == '4b' else 'Qwen3-Reranker-0.6B'
        snapshot_download('Qwen/' + name, local_dir=DATA/'base'/name)
        sys.argv = ['train', '--size', size, '--pairs', str(pairs), '--run-id', run_id, '--pairs-budget', '135000', '--max-minutes', os.environ.get('MAX_MINUTES', '135'), '--batch-pairs', '16', '--grad-accum', '1', '--token-budget', '4096', '--gradient-checkpointing', '--descriptions-off', '--seed', '20261116']
        start = time.monotonic()
        if arm.startswith('L7-'):
            r = int(arm.removeprefix('L7-r'))
            sys.argv += ['--lora-r', str(r), '--lora-alpha', str(2 * r)]
        if resume: sys.argv.append('--resume')
        try:
            run.main()
        finally:
            if out.exists(): shutil.copytree(out, public_out, dirs_exist_ok=True)
        receipt = json.loads((out/'receipt.json').read_text())
        receipt['process_wall_seconds'] = time.monotonic()-start
        (out/'receipt.json').write_text(json.dumps(receipt, indent=2))
        (public_out/'receipt.json').write_text(json.dumps(receipt, indent=2))
        if receipt['total_pairs'] != 135000:
            raise RuntimeError('Incomplete pair budget')
    elif sys.argv[1] == 'score':
        from experiments.opencat.score import run as score
        if not (out/'checkpoint').exists():
            # Score-only container: restore the trained adapter from the volume.
            shutil.copytree(public_out, out, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('snapshots', 'checkpoint.previous', 'checkpoint.staging'))
        sys.argv = ['score', '--size', size, '--adapter', str(out/'checkpoint'), '--set', str(DATA/'edev-v1/select'), '--out', str(out/'select.jsonl'), '--descriptions-off']
        score.main()
        shutil.copytree(out, public_out, dirs_exist_ok=True)
    else:
        raise ValueError('Unknown stage')

if __name__ == '__main__':
    main()

