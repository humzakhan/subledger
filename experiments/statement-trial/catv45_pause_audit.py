"""Stop only this workstream's audit client and loopback model server."""
import os,signal,time
from pathlib import Path
for kind in ('audit','server'):
 matches=[]
 for d in Path('/proc').iterdir():
  if not d.name.isdigit():continue
  try:a=(d/'cmdline').read_bytes().split(b'\0')
  except (FileNotFoundError,ProcessLookupError,PermissionError):continue
  if kind=='audit' and any(x.endswith(b'/catv45_llm.py') for x in a):matches.append(int(d.name))
  if kind=='server' and a and a[0]==b'/mnt/d/models/llama.cpp/build/bin/llama-server' and b'8145' in a:matches.append(int(d.name))
 if len(matches)>1:raise RuntimeError('ambiguous own process match')
 for pid in matches:
  os.kill(pid,signal.SIGINT)
  for i in range(300):
   if not Path('/proc',str(pid)).exists():break
   time.sleep(.1)
  else:raise RuntimeError('own process did not stop')
 print('stopped',kind,matches,flush=True)
