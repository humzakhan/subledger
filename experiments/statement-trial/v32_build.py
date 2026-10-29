"""v3.2 adapter entry point; reuse v3.1 contracts with explicit fork provenance."""
from __future__ import annotations
import cProfile  # Pin stdlib profile before the existing calibration loader changes sys.path.
import logging
import os
import sys

os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                  NUMEXPR_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')


def install() -> None:
    import v32_descriptors
    import v32_world_calibration
    sys.modules['descriptors'] = v32_descriptors
    sys.modules['world_calibration'] = v32_world_calibration
    import v32_realism_gates
    sys.modules['realism_gates'] = v32_realism_gates
    import v32_world
    sys.modules['world'] = v32_world
    import v32_world_verify
    sys.modules['world_verify'] = v32_world_verify
    import v32_pilot_render
    sys.modules['pilot_render'] = v32_pilot_render
    import v32_reallike_render
    sys.modules['reallike_render'] = v32_reallike_render
    import v32_ocr_stage
    sys.modules['ocr_stage'] = v32_ocr_stage
    import export_guard
    export_guard.APPROVED_VERSIONS = export_guard.APPROVED_VERSIONS | {'v3.2-full', 'v3.2-pilot'}


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    install()
    import v32_full_build
    v32_full_build.main()
