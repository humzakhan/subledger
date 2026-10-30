import argparse
import json
from pathlib import Path
from . import run

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument('recipe',type=Path); p.add_argument('--unmapped',choices=['drop','other'],default='drop'); a=p.parse_args()
    try:
        result=run(a.recipe,unmapped=a.unmapped)
        print(json.dumps({'status':result['status'],'private':result['private'],'headline':result['headline']})); return 0
    except Exception:
        print('{"error":"training_refused_or_failed"}'); return 2

if __name__ == '__main__': raise SystemExit(main())
