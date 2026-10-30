import argparse
import json
from pathlib import Path
from . import run

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument('recipe',type=Path); a=p.parse_args()
    try:
        print(json.dumps(run(a.recipe))); return 0
    except Exception:
        print('{"error":"training_refused_or_failed"}'); return 2

if __name__ == '__main__': raise SystemExit(main())
