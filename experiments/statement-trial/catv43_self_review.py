"""Separate Q6 informational review; never reads precision_sample.jsonl."""
from catv43_common import *
import sys

EXPECTED_REVIEW_SHA='092ec12f4b95119dedc14369a983a5a50d65841a9e8644c9ec1899c792126a9b'
BAD: dict[str,dict[int,str]]={
 'val':{36:'ATWATER MONTREAL does not visibly identify the fast-food brand supporting its source-path label; descriptor-only interpretation is ambiguous.'},
 'not_in_db_control':{14:'Cafe No. 9 Catering may denote a catering supplier rather than an ordinary coffee transaction; the coffee keyword alone does not resolve the service context.'},
 'test_fr_qc':{34:'Poulet Rouge appears more consistent with fast-food service than the inherited restaurant leaf; this is a plausibility flag, not independently fetched business truth.'},
}

def main() -> None:
    path=OUT/'reports/review_rows.json';rows=json.loads(path.read_text(encoding='utf-8'))
    if '--show' in sys.argv:
        print('Q6 SELF REVIEW SHA',sha(path),flush=True)
        for split in sys.argv[sys.argv.index('--show')+1:]:
            for i,r in enumerate(rows[split],1):
                print(json.dumps({'split':split,'ordinal':i,'id':r['id'],'descriptor':r['descriptor'],'l3':r['l3'],
                  'amount':r['amount'],'currency':r['currency'],'account':r['account_type'],'client':r['client_type'],
                  'path':r.get('acceptance_path')},ensure_ascii=False),flush=True)
        return
    if sha(path)!=EXPECTED_REVIEW_SHA:raise ValueError('requires actually-read frozen Q6 sample')
    judgments=[]
    for split,items in BAD.items():
        for ordinal,reason in items.items():
            r=rows[split][ordinal-1]
            judgments.append({'split':split,'ordinal':ordinal,'id':r['id'],'descriptor':r['descriptor'],'l3':r['l3'],'amount':r['amount'],'currency':r['currency'],'reason':reason})
    n=sum(map(len,rows.values()))
    write(OUT/'reports/self_review.json',{'sample_sha256':EXPECTED_REVIEW_SHA,'seed':SEED+9,'sample_rows':n,
      'per_split':{s:len(v) for s,v in rows.items()},'agent_read_complete':True,
      'row_ids_reviewed':[r['id'] for values in rows.values() for r in values],
      'unrealistic':judgments,'unrealistic_rate':len(judgments)/n,'status':'informational only; cannot satisfy R6b',
      'notes':'Implementation agent actually read all 240 separate Q6 rows. Judgments concern descriptor/label/amount/context plausibility, not independently established merchant facts. '+('This development draw prompted further source exclusions; it is not the final Q6 receipt.' if '--development' in sys.argv else 'No label/amount/render changes follow this final sample.')+' Independent precision_sample.jsonl was not read or judged.'})
    print('INFORMATIONAL Q6',len(judgments),'/',n,flush=True)

if __name__=='__main__':main()
