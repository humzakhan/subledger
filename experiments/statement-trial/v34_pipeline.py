"""Bounded sequential pilot stages; never starts a later household batch."""
from __future__ import annotations
import subprocess
import os
import signal
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.4-full/batches/pilot-001')

def main() -> None:
    for stage in ('render', 'ocr', 'tasks', 'finish', 'realism'):
        command = [sys.executable, str(HERE / 'v34_run.py'), stage]
        if stage == 'finish':
            command = [sys.executable, str(HERE / 'v34_finish.py')]
        with (ROOT / (stage + '.log')).open('w', encoding='utf-8') as log:
            with subprocess.Popen(command, cwd=HERE, stdout=log, stderr=subprocess.STDOUT,
                                  start_new_session=True) as process:
                try:
                    code = process.wait(timeout=14400)
                except BaseException:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                    raise
        print(f'{stage}: exit {code}', flush=True)
        if code and stage != 'realism':
            raise SystemExit(code)

if __name__ == '__main__':
    main()
