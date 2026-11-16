"""Merge adapters into bf16 safetensors; inventory the result."""
import argparse
import json
from pathlib import Path
from experiments.opencat.baselines.common import guard
from experiments.opencat.eval.manifest import inventory
from experiments.opencat.episodes.build import DATA

def main():
    p=argparse.ArgumentParser(); p.add_argument('--size',choices=['0.6b','4b'],required=True); p.add_argument('--adapter',type=Path,required=True); p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    base=DATA/'base'/('Qwen3-Reranker-'+('0.6B' if a.size=='0.6b' else '4B')); out=guard(a.out); out.mkdir(parents=True,exist_ok=False)
    model=AutoModelForCausalLM.from_pretrained(base,dtype=torch.bfloat16,device_map='cpu',local_files_only=True)
    model=PeftModel.from_pretrained(model,guard(a.adapter)).merge_and_unload(safe_merge=True)
    model.save_pretrained(out,safe_serialization=True); AutoTokenizer.from_pretrained(base,local_files_only=True).save_pretrained(out)
    (out/'sha256.json').write_text(json.dumps(inventory(out),indent=2),encoding='utf-8')

if __name__=='__main__': main()
