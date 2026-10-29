"""Record the actually-read prior Q6 draw and disclose content-informed curation."""
import ast
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
tree=ast.parse((here/'catv43_self_review.py').read_text(encoding='utf-8'))
values={}
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED_REVIEW_SHA' for t in node.targets):values['sha']=ast.literal_eval(node.value)
    if isinstance(node,ast.AnnAssign) and isinstance(node.target,ast.Name) and node.target.id=='BAD':values['bad']=ast.literal_eval(node.value)
old=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.3-before-Q6-policy-fix')
raw=(old/'reports/review_rows.json').read_bytes()
if hashlib.sha256(raw).hexdigest()!=values['sha']:raise ValueError('prior review hash mismatch')
rows=json.loads(raw);judgments=[]
for split,items in values['bad'].items():
    for ordinal,reason in items.items():
        r=rows[split][ordinal-1]
        judgments.append({'split':split,'ordinal':ordinal,'id':r['id'],'descriptor':r['descriptor'],'l3':r['l3'],'amount':r['amount'],'reason':reason})
report={'sample_sha256':values['sha'],'sample_rows':sum(map(len,rows.values())),'per_split':{s:len(v) for s,v in rows.items()},
 'agent_read_complete':True,'unrealistic':judgments,'unrealistic_rate':len(judgments)/240,
 'row_ids_reviewed':[r['id'] for v in rows.values() for r in v],
 'status':'prior informational development review; prompted disclosed source-policy corrections; cannot satisfy independent R6b'}
(old/'reports/self_review.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
out=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.3')
receipt={'prior_q6_sha256':values['sha'],'prior_rows_read':240,'prior_flags':len(judgments),
 'prior_review_path':'F:/projects/finance-models-data/synthetic/categorizer-v4.3-before-Q6-policy-fix/reports/self_review.json',
 'independent_R6b_read_or_judged':False,'registered_section5_unchanged':True,
 'evaluation_status':'content-informed development diagnostics; all five evaluation slices have lost untouched-final-holdout status',
 'corrections':'FOODS-only retail evidence, generic compound/brand names, retail tenants, print/packaging specificity, known name-only fast-food identities, source city/province contradictions',
 'structural_correction':'final amount contract guards plus declared range unions for transport tickets and delivery totals; prior readback found 16773 out-of-range rows before any completed baseline fit'}
(out/'reports/development_review_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
print('Prior Q6 recorded:',len(judgments),'/ 240; content-informed evaluation status disclosed.',flush=True)
