"""Content-free command-line boundary."""
import argparse
from pathlib import Path
from .runner import replay


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--predictions', type=Path)
    parser.add_argument('--thresholds', type=float, nargs='+', default=(0.5, 0.7, 0.9))
    parser.add_argument('--root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        replay(args.predictions, root=args.root, thresholds=tuple(args.thresholds), out=args.out)
    except Exception:
        print('replay_failed; inspect inputs locally')
        return 1
    print('aggregate_reports_written')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
