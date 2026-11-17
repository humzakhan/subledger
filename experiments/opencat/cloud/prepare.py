"""Explicit public-only Beam transfer inventory; never sync the checkout."""
import hashlib
import json
import tarfile
from pathlib import Path

REPO = Path('F:/projects/flab-main')
DATA = Path('F:/projects/finance-models-data/opencat')
OUT = DATA / 'runs/s3b-beam'
CODE = ['reranker.py', 'prompt_version.py', 'variants.py', 'train/run.py',
        'score/run.py', 'baselines/common.py', 'episodes/build.py', 'map/build.py',
        'eval/gate.py', 'eval/ticket.py', 'eval/manifest.py', 'eval/score.py', 'eval/metrics.py', 'eval/bootstrap.py']

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for name in CODE:
        files.append((REPO / 'experiments/opencat' / name, 'code/experiments/opencat/' + name))
    files.append((REPO / 'experiments/opencat/cloud/worker.py', 'code/experiments/opencat/cloud/worker.py'))
    for name in ('guide23','schedc','t2125','delaware-mcc','dc-mcc','ct-expcat','la-exptype'):
        files.append((REPO / 'experiments/opencat/taxonomy' / (name+'-v1.yaml'), 'code/experiments/opencat/taxonomy/'+name+'-v1.yaml'))
    for folder in ['mix-pilot-v1', 'edev-v1/select']:
        root = DATA / folder
        manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
        if manifest['sealed']: raise ValueError('Sealed input')
        for name in [*manifest['files'], 'manifest.json']:
            path = root / name
            if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
                raise ValueError('Unsafe input')
            files.append((path, 'data/' + folder + '/' + name))
    entries = []
    for path, target in files:
        if any(p.lower().startswith(('private', 'r1-dev', 'etest', 'fresh', 'v7', 'public_ledgers')) for p in path.parts):
            raise ValueError('Protected path')
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        entries.append(dict(path=str(path), target=target, sha256=digest, bytes=path.stat().st_size))
    (OUT / 'upload-manifest.json').write_text(json.dumps(entries, indent=2), encoding='utf-8')
    with tarfile.open(OUT / 'public.tar', 'w') as archive:
        for entry in entries:
            archive.add(entry['path'], arcname=entry['target'], recursive=False)
    print(json.dumps(dict(files=len(entries), bytes=sum(e['bytes'] for e in entries))))

if __name__ == '__main__': main()


