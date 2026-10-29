"""Register the incremental v3.4 pilot; read fictional synthetic parents only."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('F:/projects/finance-models-data/synthetic')

def main() -> None:
    root = DATA / 'v3.4-full'
    pilot = root / 'batches/pilot-001'
    if (pilot / 'registration.json').exists():
        raise ValueError('pilot already registered')
    parent = DATA / 'v3.3b-full'
    frozen = {str(p.relative_to(parent)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in parent.rglob('*') if p.is_file()}
    plan = json.loads((DATA / 'v3.2-full/plan.json').read_text(encoding='utf-8'))
    gates = json.loads((parent / 'reports/population_gates.json').read_text())
    short = set(gates['households_below_12'])
    selected = []
    for split, count in [('ood_test', 4), ('test', 8), ('val', 8), ('train', 30)]:
        candidates = [h for h in plan['households'] if h['split'] == split]
        candidates.sort(key=lambda h: (h['hid'] not in short, hashlib.sha256(
            ('2026102834:' + h['hid']).encode()).hexdigest()))
        selected.extend(h['hid'] for h in candidates[:count])
    pilot.mkdir(parents=True)
    (root / 'frozen_parent.json').write_text(json.dumps({'parent': str(parent),
        'files': frozen}, indent=2) + '\n', encoding='utf-8')
    (pilot / 'registration.json').write_text(json.dumps({'schema': 'v34-pilot-1',
        'households': sorted(selected), 'stop_after_independent_sample': True,
        'seed': 2026102834}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'registered_households': len(selected), 'parent_files_hashed': len(frozen)}))

if __name__ == '__main__':
    main()
