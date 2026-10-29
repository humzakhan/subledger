"""Sequential, resumable local media/task phases after the measured world gates.

At most two CPU workers, one GPU OCR process; this coordinator loads no engines.
All child exceptions/logs are confined to the fictional release report directory.
"""
from __future__ import annotations

import hashlib
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
PYTHON = Path('/home/humza/tickmark-train/.venv/bin/python')


def read(relative: str) -> dict:
    path = ROOT / relative
    if not path.resolve().is_relative_to(ROOT) or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('pipeline receipt bound')
    return json.loads(path.read_text())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--resume-from')
    args = parser.parse_args()
    acceptance = read('reports/household_acceptance.json')
    gates = read('reports/realism.json')['gates']
    if acceptance['accepted'] != 1000 or acceptance['rejected']:
        raise ValueError('1000 accepted households required before media')
    if len(gates) != 34 or any(g['status'] != 'pass' for g in gates):
        raise ValueError('34 passing realism gates required before media')
    if read('reports/split_audit.json')['pass'] is not True:
        raise ValueError('frozen split audit required before media')
    env = {**os.environ, 'OMP_NUM_THREADS':'1', 'OPENBLAS_NUM_THREADS':'1',
           'MKL_NUM_THREADS':'1', 'NUMEXPR_NUM_THREADS':'1',
           'TOKENIZERS_PARALLELISM':'false', 'HF_HUB_OFFLINE':'1', 'TRANSFORMERS_OFFLINE':'1'}
    phases = [
        ('source_snapshot', PYTHON, 'v32_source_snapshot.py', []),
        ('render', PYTHON, 'v32_entry.py', ['--mode','full','--workers','2','--stages','render']),
        ('render_verify', PYTHON, 'v32_entry.py', ['--mode','full','--workers','2','--stages','render_verify']),
        ('ocr', PYTHON, 'v32_entry.py', ['--mode','full','--workers','1','--ocr-device','cuda','--fax-preprocess','median3','--stages','ocr']),
        ('tasks', PYTHON, 'v32_tasks_entry.py', []),
        ('matcher_audit', PYTHON, 'v32_export_audit.py', []),
        ('export', PYTHON, 'v32_tasks_entry.py', ['--export']),
        ('post_task_realism', PYTHON, 'v32_realism_finalize.py', []),
        ('report', PYTHON, 'v32_report.py', []),
        ('markdown', PYTHON, 'v32_markdown.py', []),
        ('provenance', PYTHON, 'v32_provenance.py', []),
    ]
    receipt_path = ROOT / 'reports/pipeline_receipt.json'
    receipt = {'schema':'v32-sequential-pipeline-1', 'max_heavy_workers':2, 'max_GPU_OCR_processes':1,
               'native_threads':1, 'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'phases':{}}
    if args.resume_from:
        names = [phase[0] for phase in phases]
        if args.resume_from not in names:
            raise ValueError('unknown resume phase')
        previous = read('reports/pipeline_receipt.json')
        offset = names.index(args.resume_from)
        if any(previous['phases'].get(name, {}).get('pass') is not True for name in names[:offset]):
            raise ValueError('resume requires all preceding phases measured PASS')
        receipt['phases'] = previous['phases']
        receipt['resume_events'] = previous.get('resume_events', []) + [{
            'from_phase':args.resume_from, 'prior_source_sha256':previous['source_sha256'],
            'prior_phase_result':dict(previous['phases'].get(args.resume_from, {}))}]
        phases = phases[offset:]
    for name, python, script, args in phases:
        print(json.dumps({'phase':name, 'started':True}), flush=True)
        started = time.monotonic()
        # The v32 entry points redact profile exceptions. File logs contain only
        # fictional build metadata, and are never published to Git.
        with (ROOT / 'reports' / ('pipeline-' + name + '.log')).open('a') as log:
            code = subprocess.run([str(python),str(HERE / script),*args], env=env,
                                  stdout=log, stderr=log, check=False).returncode
        passed = code == 0
        if name in {'render','render_verify','ocr'}:
            passed = passed and read('reports/full_build_progress.json')['stages'][name]['pass'] is True
        elif name == 'matcher_audit':
            passed = passed and read('reports/matcher_emitted_links.json')['pass'] is True
        elif name == 'report':
            passed = passed and read('reports/v32_results.json')['all_automated_gates_pass'] is True
        receipt['phases'][name] = {'pass':passed, 'exit_code':code, 'seconds':round(time.monotonic()-started,2)}
        temp = receipt_path.with_suffix('.tmp')
        temp.write_text(json.dumps(receipt,indent=2)+'\n')
        temp.replace(receipt_path)
        print(json.dumps({'phase':name, **receipt['phases'][name]}), flush=True)
        if not passed:
            raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'pass':False,'exception_type':type(exc).__name__}),flush=True)
        raise SystemExit(1)
