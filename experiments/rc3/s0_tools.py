"""rc3 S0 helpers: confirm ticket writer and the private tagging exports. Aggregates only on stdout; tag files stay under private/lab/rc3/pilot/.
Run: uv run --quiet --extra lab-train python experiments/rc3/s0_tools.py ticket|export
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import shutil
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

PILOT = h.OUT / 'pilot'
FIELDS = ('id', 'raw_description', 'amount', 'direction', 'account_type', 'month')
SEED_UNFILED, SEED_STRAT = 20261114, 20261115


def ticket() -> None:
    (h.OUT / 'tickets').mkdir(parents=True, exist_ok=True)
    dst = h.OUT / 'tickets/01-baseline.json'
    if dst.exists():
        raise SystemExit('ticket exists; confirm use 1 is single-use')
    t = {'stage': 'confirm-use-1-baseline', 'use': '1 of 6', 'harness_file': 'experiments/rc3/harness.py', 'harness_blob': h.git_blob(Path(h.__file__)),
         'config_sha256': h.config_hash(), 'split_sha256': hashlib.sha256(h.SPLIT.read_bytes()).hexdigest(),
         'thresholds': {'CFG': h.CFG, 'MIN_PRIOR': h.MIN_PRIOR, 'FALLBACK_T': h.FALLBACK_T, 'COSTS': h.COSTS, 'method': 'rc2 A0p, thresholds/gates re-tuned on prior rows'},
         'written_utc': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    dst.write_text(json.dumps(t, indent=1, sort_keys=True), encoding='utf-8')
    shutil.copy2(h.__file__, dst.with_suffix('.harness.py'))  # keep the ticketed source recoverable (review H)
    print(json.dumps({'ticket_sha256': hashlib.sha256(dst.read_bytes()).hexdigest(), 'harness_blob': t['harness_blob']}))


def export() -> None:
    recs = json.loads((h.OUT / 'replay-recs-tune-rc2.json').read_text(encoding='utf-8'))
    rows = {r['id']: r for r in h.load_pool('tune')}
    unfiled = sorted(r['id'] for r in recs if r['action'] == 'ask')
    silent = sorted(r['id'] for r in recs if r['action'] == 'silent')
    a = random.Random(SEED_UNFILED).sample(unfiled, 150)
    rest = [i for i in unfiled if i not in set(a)]
    b = random.Random(SEED_STRAT).sample(silent, 150) + random.Random(SEED_STRAT).sample(rest, 150)
    PILOT.mkdir(parents=True, exist_ok=True)
    for name, ids in (('tag_unfiled150.jsonl', a), ('tag_strat300.jsonl', random.Random(SEED_STRAT + 1).sample(b, len(b)))):
        (PILOT / name).write_text(''.join(json.dumps({k: rows[i][k] for k in FIELDS}) + '\n' for i in ids), encoding='utf-8', newline='\n')
    print(json.dumps({'unfiled_pool': len(unfiled), 'silent_pool': len(silent), 'unfiled150': len(a), 'strat300': len(b), 'strat_unfiled_overlap_with_unfiled150': len(set(b) & set(a))}))


if __name__ == '__main__':
    {'ticket': ticket, 'export': export}[sys.argv[1]]()
