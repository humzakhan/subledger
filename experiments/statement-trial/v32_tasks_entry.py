"""Reuse all v3.1 LLM/task contracts, with a >=12 emitted matcher-link floor."""
from __future__ import annotations
import argparse
import hashlib
import json
import logging
from pathlib import Path
import sys
from v32_build import install

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        install()
        import v32_task_compatibility
        v32_task_compatibility.main()
        import v32_pilot_tasks
        sys.modules['pilot_tasks'] = v32_pilot_tasks
        import v32_full_tasks
        if args.export:
            import v32_full_build
            result = v32_full_build.package(ROOT, provisional=False)
            # Explicitly record the actual matcher-adapter task source too.
            # package() pins the unchanged original LLM serialization contract;
            # the task manifest pins the complete v32 task-builder source.
        else:
            identity = hashlib.sha256((v32_pilot_tasks.sha(Path(v32_pilot_tasks.__file__)) + v32_pilot_tasks.sha(Path(v32_full_tasks.__file__))).encode()).hexdigest()[:20]
            result = v32_full_tasks.build(ROOT, ROOT.parent / '.v3.2-full-checkpoints' / ('tasks-v32-' + identity), target=25_000)
        print(json.dumps(result), flush=True)
        return 0
    except Exception as exc:
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        print(json.dumps({'pass': False, 'exception_type': type(exc).__name__,
                          'source': Path(tb.tb_frame.f_code.co_filename).name if tb else None,
                          'line': tb.tb_lineno if tb else None}), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
