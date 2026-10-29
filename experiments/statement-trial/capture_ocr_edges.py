"""Retired synthetic character edits: materialize real OCR for capture artifacts.

This compatibility entry point runs ocr_stage and publishes an index of actual
OCR artifacts. It never modifies OCR text or substitutes clean PDF transcripts.
The obsolete OCR-NOISE metadata is retained only as source provenance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ocr_stage import atomic_json, read_json, run_stage, synthetic_root


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--model-dir', type=Path)
    parser.add_argument('--cpu', action='store_true')
    parser.add_argument('--backend', choices=('rapidocr', 'easyocr'), default='rapidocr')
    parser.add_argument('--device', choices=('cpu', 'cuda', 'directml'))
    parser.add_argument('--fax-preprocess', choices=('none', 'median3'), default='none')
    args = parser.parse_args()
    root = synthetic_root(args.root)
    output = synthetic_root(args.output_root or root, writable=True)
    report = run_stage(root, output_root=output, limit=args.limit,
                       model_dir=args.model_dir, gpu=not args.cpu,
                       backend=args.backend, device='cpu' if args.cpu else args.device,
                       fax_preprocess=args.fax_preprocess)
    manifest = read_json(output / 'ocr/manifest.json')
    files = [entry['paths']['ocr'] for entry in manifest['captures'].values()]
    atomic_json(output / 'reports/capture_ocr_edges.json', dict(
        schema='capture-ocr-edge-release-2', engine_ocr=True,
        simulated_edits=False, count=len(files), files=files,
        alignment_files=[entry['paths']['aligned'] for entry in manifest['captures'].values()],
        source_metadata_policy='legacy OCR-NOISE simulation directives ignored',
        metrics_path='reports/ocr_metrics.json'))
    print(json.dumps(dict(capture_ocr_materialized=len(files),
                          zero_ocr_wrong_resolved=report['zero_ocr_wrong_resolved'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
