"""Public-only pinned Qwen download and local environment inventory."""
import importlib.metadata as md
import json
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download
from catpatch3_setup import sha, write

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-llm-fallback')
MODEL = 'Qwen/Qwen3.5-4B'

def main():
    import torch
    ROOT.mkdir(exist_ok=True)
    write(ROOT/'packages.json', {d.metadata['Name']:d.version for d in md.distributions()})
    info = HfApi().model_info(MODEL, files_metadata=True)
    names = [s.rfilename for s in info.siblings if s.rfilename.endswith('.safetensors') or s.rfilename in ('config.json','generation_config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','vocab.json','merges.txt','model.safetensors.index.json','README.md','LICENSE','LICENSE.txt')]
    total = sum(s.size or 0 for s in info.siblings if s.rfilename in names)
    if total > 12_000_000_000: raise ValueError('model download exceeds 12GB cap')
    print('ENV',torch.__version__,md.version('transformers'),torch.cuda.is_available(),flush=True)
    print('DOWNLOAD',MODEL,info.sha,total,names,flush=True)
    local = ROOT/'model'
    snapshot_download(MODEL, revision=info.sha, allow_patterns=names, local_dir=local, max_workers=2)
    manifest = {'model_id':MODEL,'revision':info.sha,'license':info.card_data.get('license'), 'url':'https://huggingface.co/'+MODEL,'files':{n:{'sha256':sha(local/n),'bytes':(local/n).stat().st_size} for n in names},'cuda':torch.cuda.is_available(),'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    if manifest['license'] != 'apache-2.0': raise ValueError('unexpected model license')
    write(ROOT/'model_manifest.json',manifest)
    print('READY',json.dumps(manifest),flush=True)

if __name__ == '__main__': main()
