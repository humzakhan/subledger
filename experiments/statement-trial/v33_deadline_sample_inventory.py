import json
from collections import Counter
from pathlib import Path
r=json.loads(Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/reports/review_sample_index.json').read_text())
print(Counter((x['format'],x['task']) for x in r['examples']))
