import json
from pathlib import Path
p=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full/reports/matcher_filter.json');r=json.loads(p.read_text());print(r['households_below_12']);print({h:r['genuine_eligible_available'][h] for h in r['households_below_12']})
