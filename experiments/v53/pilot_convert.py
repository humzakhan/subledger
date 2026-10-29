"""CPU-only conversion using the pinned pilot-1 mirror recipe."""
import json
import os
import subprocess
from pathlib import Path
from pilot import RUN
from finlab.train import together as t

def main() -> None:
    old=RUN.parent/'together-v51-20261029'
    base=old/'hf-851bf6e'
    metadata=RUN/'merged-meta'
    for name in ('config.json','tokenizer.json','vocab.json','merges.txt','model.safetensors.index.json'):
        t.require(t.digest(metadata/name)==t.digest(base/name),'Same-job merged metadata mismatch')
    a=t.read(metadata/'tokenizer_config.json'); b=t.read(base/'tokenizer_config.json')
    t.require({k:v for k,v in a.items() if k!='chat_template'}=={k:v for k,v in b.items() if k!='chat_template'},'Tokenizer config mismatch')
    parity=t.read(RUN/'preview-parity.json')
    t.require(parity['verified'] is True,'Preview parity missing')
    receipt=json.loads((old/'r4-provenance.json').read_text(encoding='utf-8-sig'))
    receipt.update(together_merged_metadata_dir=str(metadata), together_preview_token_parity_sha256=t.digest(RUN/'preview-parity.json'),
        evidence_note='Same-job '+next(e['remote_id'] for e in t.history(RUN) if e['action']=='job-created')+' merged metadata compared with pinned HF metadata; six Together preview token sequences match pinned tokenizer. Registered base GGUF is independently hashed by converter.')
    t.write(RUN/'conversion-provenance.json',receipt)
    runtime=Path('F:/projects/finance-models-data/runtime/llama.cpp')
    cmd=[str(runtime/'conversion-r4/Scripts/python.exe'),'-m','finlab.bench.convert_adapter','--adapter',str(RUN/'adapter'),'--base',str(base),'--gguf','F:/projects/finance-models-data/models/qwen3.5-4b/Qwen3.5-4B-Q4_K_M.gguf','--provenance',str(RUN/'conversion-provenance.json'),'--source',str(runtime/'source-b11972'),'--output',str(RUN/'pilot-f16.gguf'),'--execute']
    with (RUN/'convert.log').open('wb') as log:
        subprocess.run(cmd,env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',PYTHONPATH=str(Path('src').resolve())),stdout=log,stderr=subprocess.STDOUT,check=True)
    print('Converted adapter; review convert.log and tensor completeness before evaluation.')

if __name__=='__main__': main()
