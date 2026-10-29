"""Incremental pilot inventory over frozen fictional v3.2 only."""
from __future__ import annotations
import os
import hashlib
import json
from collections import Counter
from pathlib import Path

BASE = Path('F:/projects/finance-models-data/synthetic/v3.2-full') if os.name=='nt' else Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
ROOT = BASE.parent / 'v3.3-full'
SEED = 2026102833

def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig'))

def rows(path: Path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            yield json.loads(line)

def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

def main() -> None:
    if (ROOT/'batches/pilot-001/registration.json').exists():
        print('Pilot registration already exists; no files changed.')
        return
    plan = read(BASE / 'plan.json')
    rank = lambda h: hashlib.sha256(f'{SEED}:{h["hid"]}'.encode()).hexdigest()
    # Include every small OOD stratum, then proportional frozen splits.
    selected = []
    for split, count in [('ood_test',4),('test',8),('val',8),('train',30)]:
        selected += sorted((h for h in plan['households'] if h['split'] == split), key=rank)[:count]
    ids = {h['hid'] for h in selected}
    pilot = ROOT / 'batches/pilot-001'
    write(pilot / 'registration.json', {'schema':'v33-incremental-pilot-1', 'seed':SEED,
        'frozen_base':str(BASE), 'households':sorted(ids), 'stop_after_independent_sample':True,
        'acceptance':{'maximum_wrong':3,'sample_size':30,'forbidden_wrong_classes':['arithmetic','hallucination','wrong_amount']}})
    empty = []
    total_accounts = 0
    for spec in plan['households']:
        hp = BASE / 'households' / spec['hid']
        world = read(hp / 'world.json')
        counts = Counter(row['account'] for row in rows(hp / 'ledger.jsonl'))
        total_accounts += len(world['accounts'])
        for account in world['accounts']:
            if counts[account['id']] == 0:
                # Do not infer cause from a zero count alone.
                empty.append({'household':spec['hid'],'account':account['id'], 'product':account['product'],
                    'opening':account['opening'], 'in_pilot':spec['hid'] in ids,
                    'cause':'requires_generator_audit', 'removed':False})
    write(ROOT / 'reports/empty_accounts.json', {'declared_accounts':total_accounts,'zero_row_accounts':len(empty),'accounts':empty})
    write(pilot / 'source_inventory.json', {'households':len(ids),'splits':dict(Counter(h['split'] for h in selected)),
        'base_plan_sha256':hashlib.sha256((BASE/'plan.json').read_bytes()).hexdigest(),
        'media_policy':'reuse only if world and render source identities unchanged', 'status':'preparation_only; no gates measured'})
    print(json.dumps({'pilot_households':len(ids),'zero_row_accounts':len(empty),'declared_accounts':total_accounts}))

if __name__ == '__main__':
    main()
