"""Compare raw UTF-8 registration bytes, avoiding PowerShell native decoding."""
import hashlib
from pathlib import Path
original=Path('/home/humza/tickmark-train/catv4-preregistered.md').read_bytes().replace(b'\r\n',b'\n')
current=Path('/mnt/f/projects/fml-catv4-wt/planning/plans/2026-10-27-categorizer-dataset-v4.md').read_bytes().replace(b'\r\n',b'\n')
def section(data: bytes) -> bytes:
    return data.split(b'## 5.')[1].split(b'## 6.')[0]
if section(original)!=section(current):raise ValueError('pre-registered section 5 changed')
print('Section 5 UTF-8 bytes identical:',hashlib.sha256(section(current)).hexdigest())
