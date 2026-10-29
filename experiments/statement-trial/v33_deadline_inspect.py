import json
from pathlib import Path
root=Path('/mnt/f/projects/finance-models-data/synthetic')
p=root/'v3.3-full/tasks/llm/train.jsonl'
with p.open() as f:
 r=json.loads(next(f));print({k:v for k,v in r.items() if k!='messages'});print(r['messages'][1]['content'][:700])
