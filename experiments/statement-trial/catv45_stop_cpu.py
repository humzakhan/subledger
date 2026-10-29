import os,signal
from pathlib import Path
names={b'catv45_pipeline.py',b'catv45_metadata.py',b'catv45_baselines.py',b'catv45_new_gates.py',b'catv45_extra_audit.py',b'catv45_diagnostics.py',b'catv45_audit.py'}
found=[]
for d in Path('/proc').iterdir():
 if not d.name.isdigit():continue
 try:args=(d/'cmdline').read_bytes().split(b'\0')
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if any(x.split(b'/')[-1] in names for x in args):found.append(int(d.name))
for pid in found:
 try:os.kill(pid,signal.SIGTERM)
 except ProcessLookupError:pass
print('stopped own v45 CPU stages',found)
