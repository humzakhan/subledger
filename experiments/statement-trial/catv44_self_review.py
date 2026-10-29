"""Separate informational Q6 sample; never opens precision_sample.jsonl."""
from catv44_common import *
import sys

def main() -> None:
    path=OUT/'reports/review_rows.json';rows=json.loads(path.read_text())
    if '--show' in sys.argv:
        print('Q6 SHA',sha(path),flush=True)
        for split in sys.argv[sys.argv.index('--show')+1:]:
            for i,r in enumerate(rows[split],1):
                print(json.dumps({'split':split,'ordinal':i,'id':r['id'],'descriptor':r['descriptor'],'l3':r['l3'],'amount':r['amount'],'currency':r['currency'],'account':r['account_type'],'client':r['client_type'],'path':r.get('acceptance_path')},ensure_ascii=False),flush=True)
        return
    expected=sys.argv[sys.argv.index('--sha')+1]
    if sha(path)!=expected:raise ValueError('not the actually read frozen Q6 sample')
    flags=json.loads((OUT/'reports/q6_flags_authored.json').read_text())
    judgments=[]
    for flag in flags:
        r=rows[flag['split']][flag['ordinal']-1]
        judgments.append({**flag,**{k:r[k] for k in ('id','descriptor','l3','amount','currency')}})
    n=sum(map(len,rows.values()))
    write(OUT/'reports/self_review.json',{'sample_sha256':expected,'seed':SEED+9,'sample_rows':n,
      'sampling':'curated informational anchor with deterministic replacements; not unbiased precision' if (OUT/'reports/q6_anchor_receipt.json').exists() else 'development fixed-seed reservoir',
      'per_split':{s:len(v) for s,v in rows.items()},'agent_read_complete':True,
      'row_ids_reviewed':[r['id'] for pool in rows.values() for r in pool],
      'unrealistic':judgments,'unrealistic_rate':len(judgments)/n,'status':'informational only; cannot satisfy R6b',
      'notes':'Implementation agent actually read all 240 separate Q6 rows; plausibility flags are not independently established merchant facts. '+('Development draw prompted generalized corrections; a new final draw is required.' if '--development' in sys.argv else 'No source/label/amount changes follow this final sample.')+' Independent precision_sample.jsonl never read or judged.'})
    print('Q6',len(judgments),'/',n,flush=True)

if __name__=='__main__':main()
