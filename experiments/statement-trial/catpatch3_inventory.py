import json, importlib.metadata as md
from pathlib import Path
import torch
from catpatch3_setup import ROOT,OLD,write
print('torch',torch.__version__,'cuda',torch.cuda.is_available(),flush=True)
print('packages',{k:md.version(k) if md.packages_distributions().get(k) else 'unknown' for k in ('transformers','sentence_transformers','huggingface_hub')},flush=True)
raw=json.loads((OLD/'nsi-raw.json').read_text())
print('sample matchNames',[(i.get('id'),i.get('matchNames')) for p in raw for i in p['data']['items'] if i.get('matchNames')][:4],flush=True)
cat=json.loads((OLD/'brands.json').read_text())
print('brand',cat['brands'][0],flush=True)
report=json.loads((OLD/'reports/eval.json').read_text())
print('baseline aggregates',{k:report[k].get('all',report[k]) for k in ('F1','F2','F3','F4','F5') if k not in ('F3','F5')},flush=True)
