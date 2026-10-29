"""Bounded first relabel pass; draft output cannot be published as a passed batch."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import hashlib
import json
from collections import Counter
from pathlib import Path
from v33_relabel import relabel

DATA=Path('/mnt/f/projects/finance-models-data/synthetic')
BASE=DATA/'v3.2-full'
ROOT=DATA/'v3.3-full/batches/pilot-001'

def main() -> None:
    ids=set(json.loads((ROOT/'registration.json').read_text())['households'])
    from v32_pilot_tasks import Length
    length=Length()
    counts=Counter()
    for split in ('train','val','test','ood_test'):
        output=ROOT/'staging/tasks/llm'/f'{split}.jsonl'
        output.parent.mkdir(parents=True,exist_ok=True)
        with (BASE/'tasks/llm'/f'{split}.jsonl').open() as source, output.with_suffix('.tmp').open('w') as dest:
            for line in source:
                row=json.loads(line)
                if row['household'] not in ids: continue
                new,changed=relabel(row)
                new['token_lengths']=length.both(new['messages'])
                new['tokens']=max(new['token_lengths'].values())
                new['v33_lineage']={'base_example_sha256':hashlib.sha256(line.encode()).hexdigest(),'relabeler_sha256':hashlib.sha256(Path(__file__).with_name('v33_relabel.py').read_bytes()).hexdigest(),'status':'draft_pending_world_fixes_and_gates'}
                dest.write(json.dumps(new,ensure_ascii=False,separators=(',',':'))+'\n')
                counts['examples']+=1
                counts['changed']+=changed
                counts['over_8192']+=new['tokens']>8192
        output.with_suffix('.tmp').replace(output)
        print(json.dumps({'split':split,**counts}),flush=True)
    (ROOT/'relabel_receipt.json').write_text(json.dumps({'status':'draft; not release ready',**counts},indent=2)+'\n')

if __name__=='__main__': main()
