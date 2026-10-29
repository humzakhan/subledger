"""Aggregate-only CLI failure boundary for later v3.2 pipeline stages."""
from __future__ import annotations
import json
import logging
from pathlib import Path
from v32_build import install


def main() -> int:
    logging.disable(logging.CRITICAL)
    try:
        install()
        import v32_full_build
        v32_full_build.main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        # Never stringify profile-loader/schema exceptions or their local values.
        print(json.dumps({'passed': False, 'exception_type': type(exc).__name__,
                          'exception_source': Path(tb.tb_frame.f_code.co_filename).name if tb else None,
                          'exception_line': tb.tb_lineno if tb else None}), flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
