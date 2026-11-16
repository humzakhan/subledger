"""Generate random fictional scale inputs in a temporary directory; never committed data.
Run as: python experiments/opencat/eval/fixtures/make_scale.py
"""
import json
from pathlib import Path
import tempfile
import time
import subprocess
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from experiments.opencat.eval import manifest


def generate(parent: Path) -> Path:
    root = Path(tempfile.mkdtemp(prefix='scale-', dir=parent))
    data = root / 'set'
    data.mkdir()
    rng = np.random.default_rng(20261116)
    candidates = [{'cat_id':f'c{i}', 'label':f'Fiction {i}', 'description':'Fictional category'} for i in range(12)]
    streams = [(data/f'system-{i}.jsonl').open('w',encoding='utf-8') for i in range(3)]
    try:
        with (data/'episodes.jsonl').open('w',encoding='utf-8') as stream:
            for i in range(20000):
                base = i-400 if i % 800 >= 400 else i
                gold = f'c{base % 12}'
                e = dict(episode_id=f'e{i}', ledger_id=f'fiction-ledger-{i%400}',
                    source=f'fiction-source-{i%3}', jurisdiction='FICTION', taxonomy_id='fiction-tax',
                    taxonomy_kind=('canonical','native','renamed','unseen')[i%4], k=int(rng.integers(0,3)),
                    rename_of=f'e{base}' if base != i else None, vendor_key=f'fiction-vendor-{i}',
                    unseen_vendor=bool(rng.integers(0,2)), candidates=candidates, gold_cat_id=gold,
                    tags=[f'fiction-tag-{i%3}'])
                stream.write(json.dumps(e)+'\n')
                for j, target in enumerate(streams):
                    scores = rng.random(12)
                    if rng.random() < .65+j*.08:
                        scores[int(gold[1:])] = 2
                    p = dict(episode_id=f'e{i}',system=f'fiction-system-{j}',
                        scores=dict(zip((c['cat_id'] for c in candidates), scores.tolist())),
                        p_correct=float(rng.random()))
                    target.write(json.dumps(p)+'\n')
    finally:
        for stream in streams:
            stream.close()
    manifest.freeze(data,20261116,'Random fictional scale check')
    return root


def main() -> None:
    parent = Path(__file__).resolve().parents[1] / 'smoke-output'
    parent.mkdir(parents=True, exist_ok=True)
    root = generate(parent)
    start = time.perf_counter()
    result = subprocess.run([sys.executable,'-m','experiments.opencat.eval.score','--set',str(root/'set'),
        '--pred',*(str(root/'set'/f'system-{i}.jsonl') for i in range(3)), '--out',str(root/'report')],
        cwd=Path(__file__).resolve().parents[4], check=True)
    elapsed = time.perf_counter()-start
    print(json.dumps({'wall_seconds':elapsed,'root':str(root),'exit':result.returncode}))

if __name__ == '__main__':
    main()
