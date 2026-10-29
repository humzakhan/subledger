from pathlib import Path
import json
p=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch2/tasks/categorizer/train.jsonl')
counts={}
with p.open() as f:
    for line in f:
        r=json.loads(line);t=r.get('name_tier','none')
        if counts.get(t,0)<5:
            print(t,r['descriptor'],r['label']);counts[t]=counts.get(t,0)+1
        if len(counts)==4 and min(counts.values())>=5:break
