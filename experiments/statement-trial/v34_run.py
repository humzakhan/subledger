"""Sequential offline v3.4 stages, two rendering workers or one GPU OCR owner."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
    NUMEXPR_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', HF_HUB_OFFLINE='1',
    TRANSFORMERS_OFFLINE='1')
import argparse
import json
import hashlib
import sys
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.4-full/batches/pilot-001')

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('render', 'ocr', 'tasks', 'realism'))
    args = parser.parse_args()
    import v34_descriptors, v34_csvx, v34_pilot_render, v34_chunking, v34_layout
    sys.modules.update(descriptors=v34_descriptors, csvx=v34_csvx,
                       pilot_render=v34_pilot_render, chunking=v34_chunking, layout=v34_layout)
    if args.stage == 'realism':
        # The existing checker is the sole authorized reader of aggregate profiles.
        import v33_pilot_phase
        v33_pilot_phase.ROOT = ROOT
        sys.argv = [sys.argv[0], 'realism']
        v33_pilot_phase.main()
        return
    if args.stage == 'render':
        sys.argv = [sys.argv[0], '--root', str(ROOT), '--workers', '2']
        raise SystemExit(v34_pilot_render.main())
    if args.stage == 'ocr':
        import v34_ocr_stage
        result = v34_ocr_stage.run_stage(ROOT,
            model_dir=Path('/home/humza/statement-trial/ocr-prefetch/rapidocr5'),
            device='cuda', fax_preprocess='median3')
    else:
        import v34_full_tasks
        files = ('v34_full_tasks.py', 'v34_pilot_tasks.py', 'v34_descriptors.py', 'v34_evidence.py', 'v34_chunking.py', 'v34_pilot_render.py', 'v34_layout.py')
        identity = hashlib.sha256(b''.join(Path(__file__).with_name(n).read_bytes() for n in files)).hexdigest()[:16]
        result = v34_full_tasks.build(ROOT, ROOT / 'checkpoints' / ('tasks-' + identity), target=25000)
    print(json.dumps(result), flush=True)

if __name__ == '__main__':
    main()
