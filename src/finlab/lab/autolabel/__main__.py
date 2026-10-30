"""Counts-only command line; exception text can contain private evidence."""
import argparse
import json
from pathlib import Path
from . import import_review, publish, run, status


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--labeler', choices=['fake', 'claude'], default='fake')
    p.add_argument('--max-calls', type=int, default=100)
    p.add_argument('--batch', type=int, default=40)
    p.add_argument('--model-a', default='sonnet')
    p.add_argument('--model-b', default='opus')
    p = sub.add_parser('import-review'); p.add_argument('queue', type=Path)
    p = sub.add_parser('publish'); p.add_argument('--version', required=True)
    sub.add_parser('status')
    args = parser.parse_args()
    try:
        if args.command == 'run':
            result = run(labeler=args.labeler, max_calls=args.max_calls, batch=args.batch,
                         model_a=args.model_a, model_b=args.model_b)
        elif args.command == 'import-review': result = import_review(args.queue)
        elif args.command == 'publish': result = publish(args.version)
        else: result = status()
        print(json.dumps(result, sort_keys=True)); return 0
    except Exception:
        print(json.dumps({'errors': 1})); return 1


if __name__ == '__main__':
    raise SystemExit(main())
