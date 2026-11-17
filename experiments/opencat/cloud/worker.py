"""Cloud-only adapter for the unchanged batch-1 trainer and scorer."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

def main() -> None:
    root = Path('/volumes/s3b-public')
    data = root / 'data'
    sys.path.insert(0, str(root / 'code'))
    from huggingface_hub import snapshot_download
    snapshot_download('Qwen/Qwen3-Reranker-0.6B', local_dir=data/'base/Qwen3-Reranker-0.6B')
    from experiments.opencat.episodes import build
    build.DATA = data
    from experiments.opencat.train import run
    run.DATA = data
    # Source identity remains recorded without uploading .git or invoking local GPU code.
    original = subprocess.check_output
    subprocess.check_output = lambda args, **kw: os.environ['SOURCE_SHA'] if args == ['git','rev-parse','HEAD'] else original(args, **kw)
    start = time.monotonic()
    sys.argv = ['train', '--size', '0.6b', '--pairs', str(data/'mix-pilot-v1'),
        '--run-id', 's3b-smoke', '--pairs-budget', '2000', '--max-minutes', '15',
        '--batch-pairs', '16', '--grad-accum', '1', '--token-budget', '4096',
        '--gradient-checkpointing', '--descriptions-off', '--seed', '20261116']
    run.main()
    receipt = json.loads((data/'runs/s3b-smoke/receipt.json').read_text())
    receipt['process_wall_seconds'] = time.monotonic()-start
    (root/'smoke-result.json').write_text(json.dumps(receipt, indent=2))

if __name__ == '__main__': main()
