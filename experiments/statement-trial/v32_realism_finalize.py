"""Recheck the sole realism gate that gains task-file inputs after export.

The other 33 measured gates are reused only after proving their complete world,
profile, checker and threshold inputs unchanged. No gate threshold is modified.
"""
from __future__ import annotations
import ast
import hashlib
import json
import shutil
import time
from pathlib import Path
from v32_build import install
install()
import v32_realism_gates as gates
import v32_world_calibration as calibration
from v32_ocr_stage import confined

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
PROFILES = ROOT.parent.parent / 'private/real-v1/profiles'
HERE = Path(__file__).resolve().parent


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def read(path: Path) -> dict:
    if not path.resolve().is_relative_to(ROOT) or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('realism receipt root or byte bound')
    return json.loads(path.read_text())


def main() -> None:
    started = time.monotonic()
    report_path = ROOT / 'reports/realism.json'
    previous_path = ROOT / 'reports/realism-pre-task.json'
    if not previous_path.exists():
        current = read(report_path)
        if current.get('measurement_mode'):
            raise ValueError('original pre-task realism receipt is missing')
        shutil.copyfile(report_path, previous_path)
    previous = read(previous_path)
    if len(previous['gates']) != 34 or any(g['status'] != 'pass' for g in previous['gates']):
        raise ValueError('all 34 pre-task gates must have passed')
    checker = HERE / 'v32_realism_gates.py'
    thresholds = HERE / 'realism_gates.yaml'
    if sha(checker) != previous['checker_sha256']:
        raise ValueError('checker changed since the measured gates')
    tree = ast.parse(checker.read_text(encoding='utf-8-sig'))
    task_readers = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)
        and any(isinstance(child, ast.Constant) and isinstance(child.value, str) and 'tasks/matcher' in child.value for child in ast.walk(node))}
    if task_readers != {'hard_negative_tight','_locked_report'}:
        raise ValueError('realism task dependency scope changed')
    # Reconstruct the original gate's exact input identity: the four known
    # aggregate profiles plus the pre-existing receipt/schema metadata. Never
    # parse or print profile content, or enumerate/open private originals.
    profiles = calibration.load_profiles(PROFILES)
    profile_paths = sorted([*(PROFILES / (name + '.json') for name in calibration.ALIASES),
                            PROFILES / '_receipt.json', PROFILES / '_schema.json'])
    if sorted(PROFILES.glob('*.json')) != profile_paths:
        raise ValueError('unexpected file in aggregate profile directory')
    if any(p.is_symlink() or p.stat().st_size > 4 * 1024 * 1024 for p in profile_paths):
        raise ValueError('aggregate identity input bound')
    paths = [ROOT / 'plan.json', ROOT / 'build_receipt.json', thresholds, checker, *profile_paths]
    identity = hashlib.sha256()
    for path in paths:
        identity.update(str(path).encode())
        with path.open('rb') as stream:
            while chunk := stream.read(1024 * 1024):
                identity.update(chunk)
    if identity.hexdigest() != previous['input_identity']:
        raise ValueError('pre-task gate inputs changed; full measurement required')
    plan = read(ROOT / 'plan.json')
    if profiles.input_hashes != plan['profile_input_sha256']:
        raise ValueError('aggregate profile identities changed')
    world = read(ROOT / 'build_receipt.json')['files_sha256']
    verified = 0
    for relative, expected in world.items():
        if relative.startswith('households/') or '/' not in relative:
            if sha(confined(ROOT, relative)) != expected:
                raise ValueError('world gate dependency changed; no cached measurement reuse')
            verified += 1
    cfg = gates.yaml.safe_load(thresholds.read_text(encoding='utf-8'))
    rule = next(g for g in cfg['gates'] if g['id'] == 'HARD-NEGATIVE-TIGHT')
    context = gates.Context(ROOT, None)
    updated = gates.hard_negative_tight(context, rule)
    report = dict(previous)
    report['gates'] = [updated if g['id'] == rule['id'] else g for g in previous['gates']]
    report['summary'] = {**previous['summary'],
        **{key:sum(g['status'] == status for g in report['gates']) for key,status in [('pass','pass'),('warning','warning'),('fail','fail'),('not_evaluable','not_evaluable')]},
        'not_evaluable_gates':[g['id'] for g in report['gates'] if g['status'] == 'not_evaluable']}
    task_inputs = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted((ROOT / 'tasks/matcher').glob('*.jsonl'))}
    if len(task_inputs) != 4:
        raise ValueError('all four matcher split files are required')
    receipt = {'schema':'v32-realism-incremental-receipt-1', 'pre_task_report_sha256':sha(previous_path),
        'unchanged_pre_task_input_identity':identity.hexdigest(), 'unchanged_world_gate_files_verified':verified,
        'gate_task_readers':sorted(task_readers), 'new_task_input_sha256':task_inputs,
        'rechecked_gates':[rule['id']], 'reused_gates':33, 'recheck_result':updated,
        'seconds':time.monotonic()-started, 'code_sha256':sha(Path(__file__))}
    report['measurement_mode'] = '33 previously measured gates with exact unchanged inputs; HARD-NEGATIVE-TIGHT re-executed on world and emitted pairs'
    report['input_identity'] = hashlib.sha256(json.dumps(receipt,sort_keys=True).encode()).hexdigest()
    report['post_task_receipt'] = receipt
    (ROOT / 'reports/realism-post-task-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    temp = report_path.with_suffix('.tmp')
    temp.write_text(json.dumps(report,indent=2)+'\n')
    temp.replace(report_path)
    print(json.dumps({'summary':report['summary'],'world_files_verified':verified,'seconds':receipt['seconds']}))
    if any(g['status'] != 'pass' for g in report['gates']):
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        print(json.dumps({'pass':False,'exception_type':type(exc).__name__,
            'source':Path(tb.tb_frame.f_code.co_filename).name if tb else None,
            'line':tb.tb_lineno if tb else None}),flush=True)
        raise SystemExit(1)
