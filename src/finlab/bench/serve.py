"""Dry-run-first local llama-server launcher; run only one server at a time."""
import argparse
import json
import subprocess
from pathlib import Path
from urllib.parse import urlparse
from .common import sha


def command(config: dict, binary: Path) -> list[str]:
    url=urlparse(config['base_url'])
    if url.hostname not in ('127.0.0.1','localhost'): raise ValueError('loopback required')
    cmd=[str(binary),'-m',config['model_file'],'--alias',config['model'],'-c',str(config['ctx']),'-ngl',str(config['ngl']),
         '--host','127.0.0.1','--port',str(url.port or 18081),'--parallel','1','-t','12','--jinja','--no-warmup']
    for key,flag in [('flash_attention','--flash-attn'),('cache_type_k','--cache-type-k'),('cache_type_v','--cache-type-v')]:
        if key in config: cmd += [flag,str(config[key])]
    if config.get('lora_file'): cmd += ['--lora',config['lora_file']]
    return cmd


def main() -> None:
    import yaml
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry',type=Path,default=Path('bench/models.yaml'))
    p.add_argument('--model',required=True)
    p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args(); c=yaml.safe_load(a.registry.read_text(encoding='utf-8-sig'))['models'][a.model]
    cmd=command(c,a.binary)
    print(subprocess.list2cmdline(cmd))
    if a.execute:
        if not c.get('verified'): raise ValueError('registry entry must be verified before launch')
        for path,digest in [(c['model_file'],c['sha256'])]+([(c['lora_file'],c.get('lora_sha256'))] if c.get('lora_file') else []):
            if not digest or sha(Path(path))!=digest: raise ValueError('model/adapter hash mismatch')
        subprocess.run(cmd,check=True)

if __name__=='__main__': main()
