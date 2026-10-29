"""One-time public Qwen download; no dataset access or model execution."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path('/mnt/d/models/qwen35-4b')
REPO = 'Qwen/Qwen3.5-4B'


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen('https://huggingface.co/api/models/' + REPO, timeout=60) as response:
        info = json.load(response)
    revision = info['sha']
    names = [r['rfilename'] for r in info['siblings'] if '/' not in r['rfilename'] and
             (r['rfilename'].endswith(('.json', '.jinja', '.safetensors', '.txt')) or
              r['rfilename'] in ('README.md', 'LICENSE'))]

    def fetch(name: str) -> tuple[str, dict]:
        target = ROOT / name
        if not target.exists():
            url = f'https://huggingface.co/{REPO}/resolve/{revision}/{name}'
            with urllib.request.urlopen(url, timeout=180) as response, target.with_suffix(target.suffix + '.part').open('wb') as out:
                while chunk := response.read(8 * 1024 * 1024):
                    out.write(chunk)
            target.with_suffix(target.suffix + '.part').replace(target)
        digest = hashlib.sha256()
        with target.open('rb') as stream:
            while chunk := stream.read(8 * 1024 * 1024):
                digest.update(chunk)
        print('prefetched', name, target.stat().st_size, flush=True)
        return name, {'sha256': digest.hexdigest(), 'bytes': target.stat().st_size}

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        files = dict(pool.map(fetch, names))
    (ROOT / 'smoke-model-manifest.json').write_text(json.dumps({
        'repo': REPO, 'revision': revision, 'license': info.get('cardData', {}).get('license'),
        'files': files}, indent=2) + '\n', encoding='utf-8')
    print('model revision', revision, flush=True)


if __name__ == '__main__':
    main()
