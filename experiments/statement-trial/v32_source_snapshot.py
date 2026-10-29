"""Preserve exact frozen generator bytes, including documented later CLI edits."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
HERE = Path(__file__).resolve().parent


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    plan = json.loads((ROOT / 'plan.json').read_text())
    snapshots = ROOT / 'reports/generator_source_snapshots'
    differences = []
    for name, expected in plan['code_sha256'].items():
        if Path(name).name != name:
            raise ValueError('source snapshot basename guard')
        current = (HERE / name).read_bytes()
        target = snapshots / expected / name
        if sha(current) == expected:
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(current)
        else:
            differences.append({'source':name,'generation_sha256':expected,'current_sha256':sha(current)})
        if not target.is_file() or sha(target.read_bytes()) != expected:
            raise ValueError('exact frozen source bytes unavailable')
    receipt = {'schema':'v32-frozen-source-archive-1', 'generation_sources':plan['code_sha256'],
               'exact_archived_sources':len(plan['code_sha256']), 'later_source_changes':differences,
               'note':'Frozen generator bytes and actual later renderer/verifier/task hashes are distinct provenance scopes.'}
    (ROOT / 'reports/source-freeze-final.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'exact_archived_sources':receipt['exact_archived_sources'],'later_source_changes':differences}))


if __name__ == '__main__':
    main()
