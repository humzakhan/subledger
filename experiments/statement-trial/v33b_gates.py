"""v3.3b population gates and filter-only reports."""
import json
from collections import Counter,defaultdict
from datetime import datetime,timezone
from v33b_build import ROOT,SOURCE
from v33b_policy import violations,two_stores
from v33_deadline_build import SPLITS,records,read,dump,sha

def audit_new():
 bad=Counter();samples=defaultdict(list);n=0
 for split in SPLITS:
  for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
   n+=1
   for reason in violations(row):
    bad[reason]+=1
    if len(samples[reason])<30:samples[reason].append(row['id'])
  for row in records(ROOT/'tasks/matcher'/(split+'.jsonl')):
   if any(two_stores(row[s]['descriptor']) for s in ('left','right')):bad['multiple_store_numbers_in_description']+=1
 names=('multiple_store_numbers_in_description','carried_account_header_mismatch','positive_purchase_without_credit_marker')
 result={'llm_examples':n,'gates':{k:{'violations':bad[k],'pass':bad[k]==0,'examples':samples[k]} for k in names}};dump(ROOT/'reports/v33b_new_gates.json',result);print(json.dumps(result),flush=True)
 return result

def report():
 r=read(ROOT/'reports/v33b_results.json');p=read(ROOT/'reports/filter_receipt.json');a=read(ROOT/'reports/population_gates.json');index=read(ROOT/'reports/review_sample_index.json')
 if index['seed']!=2026102851 or len(index['examples'])!=30 or index['sha256']!=sha(ROOT/'reports/review_sample.md'):raise ValueError('review identity')
 parent={(x['input_format'],x['task_type']) for x in read(SOURCE/'reports/review_sample_index.json')['examples']};selected={(x['input_format'],x['task_type']) for x in index['examples']};missing=sorted(parent-selected)
 for g in r['gates']:
  if g['gate']=='G4 matcher coverage':g['detail']=f"Minimum {a['minimum_links_per_household']}; {len(a['households_below_12'])}/1000 households below 12; full counts in population_gates.json."
 r['gates'].append({'gate':'Review strata coverage','result':'PASS' if not missing else 'FAIL','detail':'All parent task/format strata present' if not missing else 'Unavailable after requested filters: '+str(missing)})
 r.update(by_task=p['by_task'],by_format_and_task=p['by_format_and_task'],review_seed=index['seed'],missing_review_strata=missing,parent='v3.3a-full',messages_unchanged=True,exact_parent_token_counts_reused=True)
 dump(ROOT/'reports/v33b_results.json',r)
 m=read(ROOT/'reports/matcher_filter.json');m.update(minimum_genuine_links=a['minimum_links_per_household'],households_below_12=a['households_below_12'],households_at_least_12=1000-len(a['households_below_12']));dump(ROOT/'reports/matcher_filter.json',m)
 tasks=('full_extraction','summary_only','question_answering','reconciliation');matrix={(x['format'],x['task']):x['examples'] for x in p['by_format_and_task']}
 lines=['# v3.3b requested filter results','',f"Completed {datetime.now(timezone.utc).isoformat()}. Frozen parent: v3.3a-full. Retained {r['retained_examples']:,}/{r['source_examples']:,}; dropped {r['dropped_examples']:,}.",'','Only the three requested drop rules were applied. No labels, inputs, worlds, renders or OCR were changed. Exact parent chat token counts remain valid. No training, hosted inference or additional fixes.','','| Format | Full extraction | Summary | QA | Reconciliation | Total |','| --- | ---: | ---: | ---: | ---: | ---: |']
 for f,n in p['by_format'].items():lines.append('| '+f+' | '+' | '.join(f'{matrix.get((f,t),0):,}' for t in tasks)+f' | {n:,} |')
 lines.append('| Total | '+' | '.join(f"{p['by_task'].get(t,0):,}" for t in tasks)+f" | {r['retained_examples']:,} |")
 lines+=['','| Gate | Result | Measurement |','| --- | --- | --- |']+[f"| {g['gate']} | {g['result']} | {g['detail']} |" for g in r['gates']]
 lines+=['','## Requested exclusions','','Counts overlap when one example violates more than one requested rule.','','| Rule | LLM examples excluded |','| --- | ---: |']+[f'| {k} | {v:,} |' for k,v in p['drop_classes'].items()]
 lines += ['',f"Matcher pairs excluded for multiple store numbers: {p['matcher_multiple_store_pairs_dropped']:,}. Matcher links were not replenished and hardness proportions were not adjusted.",'',f"Review sample: 30 complete examples; new seed {index['seed']}; same task/format strata, split coverage and hash-min fill. No self-grading. Missing strata: {missing}.",'The source-world 34/34 result is inherited, not a fresh claim about the filtered release distribution. Cached capture metrics were re-aggregated without OCR execution. Independent review remains pending.','No plan publication, commits, source-label repairs or other work was performed for this filter-only request.']
 (ROOT/'reports/full_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 (ROOT/'README.md').write_text('# v3.3b filter-only candidate\n\nCurrent tasks and messages-only exports are under tasks and export/llm. Parent v3.3a-full and source media v3.2-full remain frozen. See reports/full_report.md and reports/review_sample.md. Independent review pending.\n')
 dump(ROOT/'reports/handoff.json',{'completed_utc':datetime.now(timezone.utc).isoformat(),'retained_examples':r['retained_examples'],'by_format':p['by_format'],'by_task':p['by_task'],'matcher_minimum_links':a['minimum_links_per_household'],'matcher_households_below_12':len(a['households_below_12']),'review_sha256':sha(ROOT/'reports/review_sample.md'),'report_sha256':sha(ROOT/'reports/full_report.md'),'failed_gates':[g for g in r['gates'] if g['result']=='FAIL'],'independent_review':'pending'})
 print(json.dumps({'retained':r['retained_examples'],'formats':p['by_format'],'tasks':p['by_task'],'matrix':p['by_format_and_task'],'drops':p['drop_classes'],'matcher_minimum_links':a['minimum_links_per_household'],'matcher_households_below_12':len(a['households_below_12']),'households':a['population']['households'],'missing_strata':missing,'failed_gates':[g for g in r['gates'] if g['result']=='FAIL']}),flush=True)
if __name__=='__main__':audit_new();report()
