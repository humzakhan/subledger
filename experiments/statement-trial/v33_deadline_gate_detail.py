import json
from pathlib import Path
r=json.loads(Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/reports/population_gates.json').read_text())
print(r['gates']['evidenced_but_null'])
print(r['gates']['descriptor']['examples'][:8])
