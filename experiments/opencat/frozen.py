"""Read-only freeze guard for every data build."""
import json
from pathlib import Path
from experiments.opencat.eval.manifest import sha256

EXPECTED_FREEZE_SHA256 = 'a3be6d49e4d5bda4137736c397a30652eeb0d315ddf9cf30681531b35bd589ce'

def verify_frozen() -> str:
    root=Path(__file__).resolve().parents[2]
    path=root/'experiments/opencat/map/FROZEN.json'
    if sha256(path)!=EXPECTED_FREEZE_SHA256: raise ValueError('Freeze inventory changed')
    frozen=json.loads(path.read_text(encoding='utf-8'))
    for name, expected in frozen['sha256'].items():
        if sha256(root/name)!=expected: raise ValueError('Frozen contract changed: '+name)
    return sha256(path)
