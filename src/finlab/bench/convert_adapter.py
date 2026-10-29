"""Offline, dry-run-first PEFT to GGUF conversion with explicit lineage evidence."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from .common import read, sha


def convert(adapter: Path, base: Path, gguf: Path, provenance: Path, source: Path, output: Path, execute: bool) -> None:
    receipt=read(provenance)
    config=read(adapter/'adapter_config.json')
    repo=receipt['base_repo']; revision=receipt['base_revision']
    if repo not in ('Qwen/Qwen3.5-4B','Qwen/Qwen3.5-9B') or not re.fullmatch('[0-9a-f]{40}',revision):
        raise ValueError('pinned supported instruct base required')
    if config.get('base_model_name_or_path')!=repo or config.get('revision') not in (None,revision):
        raise ValueError('adapter base/revision mismatch')
    if not receipt.get('training_revision_verified') or not receipt.get('gguf_lineage_verified') or not receipt.get('template_token_ids_parity_verified'):
        raise ValueError('operator training/base lineage and synthetic token parity evidence required')
    expected={'Qwen/Qwen3.5-4B':'00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4','Qwen/Qwen3.5-9B':'03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8'}
    if receipt['base_gguf_sha256']!=expected[repo]: raise ValueError('not the registered GGUF base')
    if sha(gguf)!=receipt['base_gguf_sha256']: raise ValueError('base GGUF hash mismatch')
    if config.get('peft_type')!='LORA' or config.get('use_dora') or config.get('modules_to_save') or config.get('use_rslora'):
        raise ValueError('unsupported adapter; use reviewed merge fallback')
    if config.get('bias','none')!='none': raise ValueError('trained bias requires merge fallback')
    weights=list(adapter.glob('*.safetensors'))
    if not weights: raise ValueError('missing safetensors weights')
    hashes={}
    required={'config.json','tokenizer.json','tokenizer_config.json'}
    files=receipt['metadata_sha256']
    for name in ('added_tokens.json','special_tokens_map.json','chat_template.jinja'):
        if ((base/name).exists() or (adapter/name).exists()) and name not in files:
            raise ValueError('unrecorded tokenizer/template metadata: '+name)
    if not required<=files.keys(): raise ValueError('missing pinned base metadata')
    for name,digest in files.items():
        if Path(name).name!=name: raise ValueError('unsafe metadata name')
        if sha(base/name)!=digest: raise ValueError('base metadata mismatch: '+name)
        # Export may omit unchanged files only with explicit training hash evidence.
        training=receipt['training_metadata_sha256'].get(name)
        if training!=digest or (adapter/name).exists() and sha(adapter/name)!=digest:
            raise ValueError('training tokenizer/config/template changed: '+name)
        hashes[name]=digest
    script=source/'convert_lora_to_gguf.py'
    cmd=[sys.executable,str(script),'--base',str(base),'--outtype','f16','--outfile',str(output),str(adapter)]
    print(subprocess.list2cmdline(cmd))
    result={'version':1,'executed':False,'command':cmd,'provenance_sha256':sha(provenance),
            'metadata_sha256':hashes,'base_gguf_sha256':receipt['base_gguf_sha256'],
            'inputs':{str(p):sha(p) for p in [adapter/'adapter_config.json',*weights]},'converter_sha256':sha(script)}
    if execute:
        if output.exists() or output.with_suffix('.receipt.json').exists(): raise ValueError('refusing overwrite')
        env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
        subprocess.run(cmd,check=True,env=env)
        result.update(executed=True,output_sha256=sha(output),converter_warnings_reviewed=False)
        output.with_suffix('.receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    else: print(json.dumps(result,indent=2))


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('adapter','base','gguf','provenance','source','output'): p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args(); convert(**vars(a))

if __name__=='__main__': main()
