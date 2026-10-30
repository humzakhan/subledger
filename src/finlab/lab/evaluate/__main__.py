"""Aggregate-only CLI; errors never include paths, data, or tracebacks."""
import argparse
from pathlib import Path
from .runner import evaluate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--component',choices=('categorizer','matcher','extraction','end_to_end'),required=True)
    parser.add_argument('--predictions',type=Path,required=True)
    parser.add_argument('--baseline',choices=('no_ml','places'))
    parser.add_argument('--root',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--keep-private-details',action='store_true')
    args = parser.parse_args()
    try:
        evaluate(args.component,args.predictions,root=args.root,out=args.out,baseline=args.baseline,keep_private_details=args.keep_private_details)
    except Exception:
        print('evaluation_failed; inspect inputs locally')
        return 1
    print('aggregate_reports_written')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
