"""Record an actual separate Q6 read bound to its reviewed hash."""
from __future__ import annotations
import argparse
import json
import hashlib
from pathlib import Path
from catv46_common import OUT,SEED,write

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument('--reviewed-sha256',required=True)
    parser.add_argument('--flags-file',required=True)
    args=parser.parse_args()
    raw=(OUT/'reports/review_rows.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=args.reviewed_sha256:raise ValueError('Q6 must be re-read after population changes')
    sample=json.loads(raw)
    if len(sample)!=6 or any(len(rows)!=40 for rows in sample.values()):raise ValueError('incomplete Q6 draw')
    flags=json.loads(Path(args.flags_file).read_text())
    ids={r['id'] for rows in sample.values() for r in rows}
    if any(flag['id'] not in ids for flag in flags):raise ValueError('flag not in Q6 draw')
    write(OUT/'reports/self_review.json',{'seed':SEED+9,'sample_sha256':args.reviewed_sha256,
        'sample_rows':240,'per_split':{s:len(v) for s,v in sample.items()},
        'agent_read_complete':True,'row_ids_reviewed':sorted(ids),'unrealistic':flags,
        'unrealistic_rate':len(flags)/240,'status':'Actual implementation-agent informational read; no independent WRONG/MINOR judgment; R6b untouched.'})

if __name__=='__main__':main()
