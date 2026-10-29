"""Record final release coverage and artifact handoff identities."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path('/mnt/f/projects/finance-models-data/synthetic/v3.3-full');REPO=Path('/mnt/f/projects/finance-models-lab')
def main():
 r=json.loads((ROOT/'reports/v33_results.json').read_text());index=json.loads((ROOT/'reports/review_sample_index.json').read_text());a=json.loads((ROOT/'reports/population_gates.json').read_text())
 assert len(index['examples'])==30
 assert index['sha256']==hashlib.sha256((ROOT/'reports/review_sample.md').read_bytes()).hexdigest()
 assert r['retained_examples']==a['population']['llm']
 text='\n## Final format coverage\n\n| Format | Retained examples |\n| --- | ---: |\n'+'\n'.join(f'| {k} | {v:,} |' for k,v in r['by_format'].items())+'\n\nFiltering removed most native/OCR examples; this candidate is overwhelmingly CSV. Review strata still include every task/format combination. It is not a replacement with equivalent format coverage to v3.2. Input designs and policies changed after review of v3.2 examples; the resulting synthetic holdouts are not untouched design holdouts.\n'
 for p in (ROOT/'reports/full_report.md',REPO/'experiments/statement-trial/V33_NOTES.md'):
  s=p.read_text(encoding='utf-8-sig')
  if '## Final format coverage' not in s:p.write_text(s+text,encoding='utf-8')
 p=REPO/'planning/plans/2026-10-28-llm-dataset-v3-3.md';s=p.read_text(encoding='utf-8-sig');s=s.replace('Filtering changes format/descriptor distributions.','Filtering changes format/descriptor distributions and removes most native/OCR examples. Holdout inputs/policies changed after v3.2 sample review; resulting synthetic holdouts are not untouched design holdouts.');p.write_text(s,encoding='utf-8')
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 receipt={'completed_utc':datetime.now(timezone.utc).isoformat(),'status':'stopped for independent review','independent_acceptance':'pending','retained_examples':r['retained_examples'],'dropped_examples':r['dropped_examples'],'review_sample_sha256':sha(ROOT/'reports/review_sample.md'),'full_report_sha256':sha(ROOT/'reports/full_report.md'),'results_sha256':sha(ROOT/'reports/v33_results.json'),'tasks_manifest_sha256':sha(ROOT/'tasks/manifest.json'),'failed_gates':[g for g in r['gates'] if g['result']=='FAIL']}
 (ROOT/'reports/handoff.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'by_format':r['by_format'],'gates':r['gates'],'handoff':receipt}),flush=True)
if __name__=='__main__':main()
