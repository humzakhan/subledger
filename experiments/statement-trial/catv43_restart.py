"""Resnapshot generator metadata after interrupted attempt; parents unchanged."""
from catv43_common import *

frozen=json.loads((OUT/'frozen_splits.json').read_text())
for name,digest in frozen['parents'].items():
    if sha(OUT/(name+'.jsonl'))!=digest:raise ValueError('frozen parent changed')
if (OUT/'data').exists() or (NATIVE/'train_visible.sqlite').exists():raise ValueError('restart needs clean output/index')
old=frozen['code_sha256'];new={p.name:sha(p) for p in HERE.glob('catv43*.py')}
write(OUT/'reports/restart.json',{'reason':'external KeyboardInterrupt during partial render; no completed build, baselines or review sample',
  'archive':'categorizer-v4.3-interrupted-render-attempt1, outside release root',
  'parents_unchanged':True,'source_selection_unchanged':True,
  'metadata_fixes_before_restart':'explicit subscription billing country/region owns recorded tax scenario; distinguish sourced private taxi/parking/toll providers from public agency fare label_source',
  'old_code_sha256':old,'new_code_sha256':new})
frozen['code_sha256']=new
write(OUT/'frozen_splits.json',frozen)
print('Restart frozen; exact parents preserved, no baseline/review-informed changes.',flush=True)
