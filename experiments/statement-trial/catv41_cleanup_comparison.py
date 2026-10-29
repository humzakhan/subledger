"""Remove task-owned comparison input links after read-only v4 scoring."""
from catv41_common import *

def main():
    root=OUT/'comparison_v4'
    if not (root/'reports/baselines.json').exists() or not (root/'reports/lookup_macro.json').exists():raise RuntimeError('comparison not finished')
    removed=[]
    for name in ('data','frozen_splits.json'):
        p=root/name
        if not p.is_symlink():continue
        if p.resolve()!=(V4/name).resolve():raise ValueError('unexpected comparison link')
        payload=p.read_bytes() if name=='frozen_splits.json' else None
        p.unlink()  # unlink only this explicitly verified symlink, never its target
        if payload is not None:p.write_bytes(payload)
        removed.append(name)
    write(OUT/'reports/comparison_cleanup.json',{'links_removed':removed,'v4_written':False,
      'v4_quality_sha256':sha(V4/'reports/quality.json'),'v4_frozen_sha256':sha(V4/'frozen_splits.json')})
    print('COMPARISON LINKS REMOVED',removed)

if __name__=='__main__':main()
