"""After download/conversion only: prepare hash-bound benchmark registry, no server."""
from pathlib import Path
import json, yaml
from finlab.train import together as t
ROOT=Path('F:/projects/finance-models-data/training')
RUN=ROOT/'v53-full-20261029'
BENCH=ROOT.parent/'bench/bench-v1'

def main():
 old=ROOT/'together-v51-20261029'
 c=yaml.safe_load((old/'r6-registry.yaml').read_text())['models']['qwen3.5-4b-ft']
 receipt=t.read(RUN/'full-f16.receipt.json')
 adapter=RUN/'full-f16.gguf'
 t.require(t.digest(adapter)==receipt['output_sha256'],'full adapter receipt')
 c.update(model='qwen3.5-4b-ft-v53-full',lora_file=str(adapter),lora_sha256=t.digest(adapter))
 subset=Path('bench/subsets/v53-full-scalar-qa.json')
 value=dict(version=1,partial=True,label='all 340 scalar QA questions',parent_set='full',parent_sha256=t.digest(BENCH/'full.jsonl'),ids=[r['id'] for r in t.rows(BENCH/'full.jsonl') if r['slice']['task']=='qa'])
 t.require(len(value['ids'])==340,'QA cohort changed')
 t.write(subset,value)
 c['subsets']={'full':dict(file=subset.name,sha256=t.digest(subset))}
 (RUN/'benchmark-registry.yaml').write_text(yaml.safe_dump({'models':{'qwen3.5-4b-ft-v53-full':c}}),encoding='utf8')
 print('Prepared core300 plus all scalar QA; no inference executed.')

if __name__=='__main__': main()
