"""Aggregate-only CLI. Errors never echo input data or paths."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys

from finlab.lab.paths import check_path, lab_root
from . import MAX_BYTES, build, compare, read_rows


def load_profile(path: Path) -> dict:
    with check_path(path).open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('profile_limit')
    return json.loads(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('build')
    p.add_argument('--rows', type=Path, required=True)
    p.add_argument('--name', required=True)
    p.add_argument('--private', action='store_true')
    p.add_argument('--public-summary', action='store_true')
    p.add_argument('--output', type=Path)
    p = commands.add_parser('compare')
    p.add_argument('a', type=Path)
    p.add_argument('b', type=Path)
    p.add_argument('--format', choices=('markdown', 'json'), default='markdown')
    p = commands.add_parser('realism')
    p.add_argument('--real', type=Path, required=True)
    p.add_argument('--synthetic', type=Path, required=True)
    p.add_argument('--seed', type=int, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'build':
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', args.name):
                raise ValueError('name')
            result = build(read_rows(args.rows), private=args.private)
            # Public summary changes destination only, never suppression rules.
            if args.private and not args.public_summary:
                if args.output:
                    raise ValueError('private_output_fixed')
                output = lab_root() / 'profiles' / f'{args.name}.json'
            else:
                output = args.output or Path(f'{args.name}.json')
            output = check_path(output)
            output.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation protects existing profiles and input files.
            with output.open('x', encoding='utf-8') as stream:
                json.dump(result, stream, indent=2, allow_nan=False)
                stream.write('\n')
            print(json.dumps({'profiles_written': 1}))
        elif args.command == 'compare':
            result = compare(load_profile(args.a), load_profile(args.b))
            if args.format == 'json':
                print(json.dumps(result, allow_nan=False))
            else:
                print('| Feature | Metric | Distance |\n| --- | --- | ---: |')
                for item in result['features']:
                    print(f"| {item['feature']} | {item['metric']} | {item['distance']:.6f} |")
                print('\nTop 10 biggest gaps:\n\n| Feature | Metric | Distance |\n| --- | --- | ---: |')
                for item in result['top_gaps']:
                    print(f"| {item['feature']} | {item['metric']} | {item['distance']:.6f} |")
        else:
            from .realism import realism
            print(json.dumps(realism(read_rows(args.real), read_rows(args.synthetic), args.seed), allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, ImportError, ArithmeticError):
        print('profile_failed: invalid input, unavailable dependency, or output refused', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
