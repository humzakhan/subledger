"""Preserve the unfinished work-only attempt before account partition correction."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_common import ROOT, atomic_json, read_jsonl, safe_error


def archive(root: Path) -> None:
    root = root.resolve()
    if any((root / 'labels' / f).exists() for f in ('categories.jsonl', 'review.csv', 'review_holdout.csv')):
        raise FileExistsError('final_labels_exist')
    destination = root / 'step4-work-attempt-01'
    destination.mkdir(exist_ok=False)
    cache = root / 'labels' / 'model-checkpoints.jsonl'
    values = read_jsonl(cache) if cache.exists() else []
    seconds = sum(v['seconds'] for v in values)
    candidates = [root / 'labels' / n for n in ('categorization-freeze.json', 'model-checkpoints.jsonl')]
    candidates += [root / 'ledger' / 'receipt.json']
    candidates += [root / 'ledger' / (a + '.' + ext) for a in
                   ('amex-credit-card', 'tangerine-credit-card', 'tangerine-chequing')
                   for ext in ('csv', 'jsonl')]
    moved = 0
    for path in candidates:
        if not path.exists():
            continue
        target = destination / path.relative_to(root)
        if not path.resolve().is_relative_to(root) or not target.resolve().is_relative_to(destination):
            raise ValueError('archive_boundary')
        target.parent.mkdir(parents=True, exist_ok=True)
        path.rename(target)
        moved += 1
    atomic_json(destination / 'aggregate.json', {'prompt_results': len(values),
                'inference_seconds': seconds, 'files': moved, 'holdout_started': False,
                'reason': 'work_metadata_account_partition'})
    print('archived_attempt', moved, len(values), round(seconds, 2), sep='\t')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--fictional-check', action='store_true')
    args = parser.parse_args()
    try:
        if args.fictional_check:
            import tempfile
            import fictional_step4
            from ledger_common import atomic_jsonl
            fictional_step4.SYNTHETIC.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=fictional_step4.SYNTHETIC) as d:
                root = Path(d)
                atomic_json(root / 'ledger' / 'receipt.json', {})
                atomic_json(root / 'labels' / 'categorization-freeze.json', {})
                atomic_jsonl(root / 'labels' / 'model-checkpoints.jsonl', [{'seconds': 1.0}])
                archive(root)
                assert not (root / 'ledger' / 'receipt.json').exists()
        else:
            archive(args.root)
        return 0
    except Exception as exc:
        safe_error(exc, 'archive_step4_attempt')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
