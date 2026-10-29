"""Assemble measured gates, baseline comparisons and local datasheet."""
from catv46_common import *
from collections import Counter

def read(name: str) -> dict:
    return json.loads((OUT/'reports'/name).read_text(encoding='utf-8'))

def main() -> None:
    a=read('readback_audit.json');p=read('precision_audit.json');b=read('baselines.json');t=read('tokens.json')
    rep=read('reproducibility.json');selfreview=read('self_review.json');sample=read('precision_sample_receipt.json')
    cov=p['coverage'];g={}
    def gate(k: str, passed: bool, target: str, value: object) -> None:
        g[k]={'pass':bool(passed),'target':target,'value':value,'status':'PASS' if passed else 'FAIL'}
    gate('Q1',cov['fraction']>=.95,'>=95% accepted-source L3 reach 200 train rows',{'at_200':cov['at_200'],'accepted':cov['accepted_source_l3'],'fraction':cov['fraction'],'thin':cov['thin']})
    overlap=sum(n for v in a['train_eval_group_overlaps'].values() for n in v.values());desc=sum(a['merchant_descriptor_overlaps'].values())
    gate('Q2',overlap==desc==0,'zero identity and merchant descriptor overlap',{'groups':overlap,'merchant_descriptors':desc,'generic':a['generic_descriptor_overlaps']})
    errors=sum(a['violations'].values())+sum(p['violations'].values())+sum(p['parent_violations'].values())
    gate('Q3',errors==0,'zero full-population integrity and per-L3 amount errors',{'rows':a['rows'],'violations':a['violations'],'precision_violations':p['violations'],'parent_violations':p['parent_violations']})
    sh=a['shares'];gate('Q4',sh['CA_merchant']>=.4 and sh['QC_merchant']>=.15 and sh['FR_of_CA']>=.15 and sh['FR_of_QC']>=.5,'CA40%, QC15%, French CA15%/QC50%',sh)
    lookup=read('lookup.json');metrics=('accuracy_l1','accuracy_l2','accuracy_l3','macro_l3','macro_l2')
    complete=all(s in lookup and all(k in lookup[s] for k in metrics) for s in SPLITS) and all(s in b['char_logistic'] and all(k in b['char_logistic'][s] for k in metrics) for s in SPLITS[1:])
    lookup_rows=sum(lookup[s]['n'] for s in SPLITS)
    gate('Q5',complete and lookup_rows==a['rows'] and len(b['label_shuffle'])==5 and all(v['pass'] for v in b['label_shuffle'].values()),'full lookup; capped character/shuffle row/macro L3 and L2; shuffle<=2x majority',{'lookup_rows':lookup_rows,'char_splits':len(b['char_logistic']),'shuffle_passes':sum(v['pass'] for v in b['label_shuffle'].values()),'majority':b['majority']})
    gate('Q6',selfreview['sample_rows']==240 and (selfreview.get('agent_read_complete') or selfreview.get('local_model_read_complete')) and all(n==40 for n in selfreview['per_split'].values()),'240 actually read informational self-review rows; local-only model review under v4.6 data constraint',{'rows':selfreview['sample_rows'],'unrealistic':len(selfreview['unrealistic']),'rate':selfreview['unrealistic_rate'],'reviewer':selfreview.get('reviewer')})
    gate('Q7',rep['identical'],'independent deterministic 1% rerender identical',{'subset_rows':sum(rep['subset_counts'].values()),'shards':len(rep['first']),'identical':rep['identical']})
    source=json.loads((OUT/'sources.json').read_text())
    gate('Q8',bool(source.get('public_aggregates')) and bool(a['counts']) and bool(p['per_l3_acceptance']) and bool(json.loads((OUT/'contracts/consumer_billers.json').read_text())['entries']),'datasheet, receipts, count dimensions, per-path/per-L3 acceptance, assumptions and limitations',{'counts':'reports/counts.json','acceptance':'reports/precision_audit.json','datasheet':'reports/datasheet.md','sources_sha256':sha(OUT/'sources.json')})
    gate('R1',all(v['pass'] for v in a['frequency_top10'].values()),'top10 L2 shares within +/-30% inherited targets',a['frequency_top10'])
    implaus=sum(n for k,n in a['violations'].items() if 'processor' in k or k=='denylisted_category')+p['violations'].get('implausible_recurring_leaf',0)
    gate('R2',implaus==0,'zero denylist/processor/recurring violations',implaus)
    tax=taxonomy();gate('R3',a['bookkeeping_rule_rows']==a['rows'] and len(tax['l3'])==338,'all rows with rule, all 338 contracts retained',{'rows_with_rule':a['bookkeeping_rule_rows'],'contracts':len(tax['l3']),'uncertain':len(a['uncertain_bookkeeping_l3'])})
    gate('R4',t['after']['max_identifier_share']<=.001,'store/terminal maximum <=0.1%',{'max_rows':t['after']['max_identifier_rows'],'share':t['after']['max_identifier_share']})
    gov=a['government'];needed=['CA-federal','CA-QC','CA-ON','CA-BC','CA-AB','US-federal','US-CA','US-NY','US-MA']
    gate('R5',gov.get('all',0)>=5000 and all(gov.get(k,0)>0 for k in needed),'5000 govt events; required jurisdictions',gov)
    g['R6b']={'pass':False,'status':'pending independent review','target':'<=2% WRONG and <=3% MINOR in independent 300 merchant row review',
      'value':{'sample_rows':sample['rows'],'per_split':sample['per_split'],'sha256':sample['sha256'],'wrong_rate':None,'minor_rate':None}}
    r7=p['violations'].get('nonbusiness_name',0)+p['violations'].get('biller_outside_authored_list',0)
    gate('R7',r7==0,'zero address/intersection names and unlisted billers',r7)
    extra=read('v45_audit.json')
    gate('R8',extra['conflicting_identities']==0,'zero brand/chain identities with multiple L3',{'conflicts':extra['conflicting_identities'],'identities':extra['identities_checked']})
    gate('R9',extra['subscription_rows']>0 and extra['subscription_off_point']==0 and extra['delivery_below_minimum']==0,'all subscriptions on recorded points; no below-floor delivery', {k:extra[k] for k in ('subscription_rows','subscription_off_point','delivery_rows','delivery_below_minimum')})
    gate('R10',extra['veto_surviving_rows']==0 and extra['veto_rules_reported']>=19,'all veto rules counted; zero applicable surviving veto patterns',{'rules_reported':extra['veto_rules_reported'],'surviving_rows':extra['veto_surviving_rows'],'counts':'reports/v45_audit.json'})
    if extra['render_violations']:
        g['Q3']['pass']=False;g['Q3']['status']='FAIL'
    g['Q3']['value']['render_violations']=extra['render_violations']
    new=read('v45_new_gates.json');g.update(new['gates'])
    g.update(read('v46_gates.json')['gates'])
    g['V46-9']=read('regression_diagnosis.json')['gate']
    source_drops=Counter(read('corrections.json')['drops']);source_drops.update(read('llm_audit.json')['drops'])
    source_drops['raw_business_multilabel']+=read('business_conflict_rejections.json')['removed_parents']
    source_drops['alcohol_source_not_groceries']+=read('budget_source_rejections.json')['removed_parents']+len(read('budget_name_rejections.json')['removed_parent_ids'])
    final_repairs=read('final_contract_repairs.json')
    source_drops['mixed_market_without_food_evidence']+=len(final_repairs['market_rejected_ids'])
    source_drops['canonical_operator_repetition']+=final_repairs['presto_before']-final_repairs['presto_after']
    source_drops['canonical_city_overlap_components']+=len(read('borough_refresh.json')['dropped_canonical_city_overlap'])
    catalog=('unreliable_name','no_sourced_consumer_admission','unsupported_furnishings_sibling','dominant_brand_collision','brand_country','ambiguous_identity_components','canonical_city_overlap_components','authored_country_region','audit_disagrees_with_frozen_purpose','audit_nonpayable','raw_business_multilabel','alcohol_source_not_groceries','mixed_market_without_food_evidence','canonical_operator_repetition','nonleaf')
    structural=all(v['pass'] for k,v in g.items() if k.startswith('V46-') and k!='V46-9') and extra['veto_surviving_rows']==0
    ledger={k:{'dropped_parent_recipes':source_drops[k],'surviving_rows':0 if structural else None} for k in sorted(set(catalog)|set(source_drops))}
    write(OUT/'reports/v46_veto_ledger.json',{'rules':ledger,'scope':'v4.6 source and audit phases only; raw pre-v4.6 counts remain separate in v45_audit.json; one-row authored recipes count as parents','survival_evidence':'full emitted population: v46_gates.json plus source_veto checks in v45_audit.json'})
    g['R10']['pass']=g['R10']['pass'] and structural
    g['R10']['status']='PASS' if g['R10']['pass'] else 'FAIL'
    g['R10']['value'].update(v46_rules_reported=len(ledger),v46_counts='reports/v46_veto_ledger.json')
    if new['violations'].get('ticket_range',0):g['Q3']['pass']=False;g['Q3']['status']='FAIL'
    g['R6b']['status']='FAIL (independent measurement missing)'
    counts=read('counts.json');out={'seed':SEED,'overall_pass':False,'gates':g,'rows_per_split':counts['split_rows'],
      'acceptance_path_rows':p['acceptance_path_rows'],'coverage':cov,'precision_sample':'reports/precision_sample.jsonl'}
    write(OUT/'reports/quality.json',out)
    rows=[]
    oldb=json.loads((V42/'reports/baselines.json').read_text());oldl=json.loads((V42/'reports/lookup.json').read_text());newl=read('lookup.json')
    for s in SPLITS:
        for model,old,new in [('lookup',oldl,newl),('char_logistic',oldb['char_logistic'],b['char_logistic'])]:
            if s not in old or s not in new:continue
            row={'split':s,'model':model}
            for version,results in [('v43',old),('v46',new)]:
                for metric in ('accuracy_l1','accuracy_l2','accuracy_l3','macro_l3','macro_l2'):
                    row[version+'_'+metric]=results[s].get(metric)
            rows.append(row)
    write_csv(OUT/'reports/baseline_comparison.csv',rows)
    lines=['# Categorizer v4.6 measured gates','','Overall not accepted; independent precision review pending. Evaluation slices are content-informed development diagnostics, not untouched final holdouts.','',
      '| Gate | Measurement | Verdict |','|---|---|---|']
    for k,v in g.items():lines.append('| '+k+' | '+json.dumps(v['value'],ensure_ascii=False).replace('|','/')+' | '+v['status']+' |')
    lines+=['','## Baseline comparison','','| Split | Model | v4.3 L3 row / macro; L2 row / macro | v4.6 L3 row / macro; L2 row / macro |','|---|---|---|---|']
    for r in rows:
        def scores(v: str) -> str:return ' / '.join(f"{r[v+'_'+m]:.6f}" for m in ('accuracy_l3','macro_l3'))+'; '+' / '.join(f"{r[v+'_'+m]:.6f}" for m in ('accuracy_l2','macro_l2'))
        lines.append(f"| {r['split']} | {r['model']} | {scores('v43')} | {scores('v46')} |")
    (OUT/'reports/quality.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    ds="# Categorizer v4.6 datasheet\n\nPublic business identities plus fictional transactions are weak supervision, not human gold or real-bank evidence. V4.3 frozen parents and contracts are the sole parent pool. No places rescan or private data. V4.4 explicit_l3_contract was not reused. Retained pieces: operating-region evidence, nonconsumer veto, listing cleanup, chain diversity and region-correct fare products.\n\nSeed 202610279, assignment lineage 202610274. Whole chain/business/name components remain disjoint; extra held chains selected solely from source metadata. Prior review content informed this revision: evaluation slices are development diagnostics, not untouched final holdouts. Public source URLs, licenses, attribution and retrieval dates remain in sources.json and inherited contracts. Audit taxonomy YAML copied from main, model SHA256/prompt/version in audit/model.json, identity-level JSON decisions in audit/cache. No exemptions. Local Qwen decisions are not independent reviewed gold. Name edits only accepted as original token subsequences; invented edits rejected.\n\nFictional Decimal amount intervals are per L3 plus luxury/furniture tiers, scaled by low/med/high judgments within recorded bounds. Subscription/provider price contracts and transport fares remain separate. All currencies explicit; no implicit FX. Typical ticket is a heuristic, not empirical spending. Ten whole-name descriptor designs per source. Evaluation repetition <=1% per place and <=3% per chain, with conservative margins in other slices and capacity-checked exact quotas in the French and held-chain physical slices; scarcity and drops are disclosed. Repeated fictional events are not independent businesses.\n\nFull lookup and unchanged capped character/shuffle baselines are report-only; 120k train, 10k/evaluation, character 3-5, 20k features, liblinear one-vs-rest, four native threads. Compared populations differ. No model search or saved production model. Q6 is a separate actual informational read and cannot satisfy the parent's independent R6b review. precision_sample.jsonl was not read or judged by the implementation agent.\n\nSee quality.json/quality.md for measured gate values, baseline_comparison.csv for v4.3 comparison, counts.json for all dimensions, precision_audit.json for per-path/per-L3 acceptance and coverage, llm_audit.json/v45_new_gates.json for verdict counts/coverage, and audit/pilot*.json/run.json for measured throughput. Missing measurements fail. No unit tests or full-project validation were run.\n"
    (OUT/'reports/datasheet.md').write_text(ds,encoding='utf-8')
    write(OUT/'reports/source_shortfalls.json',read('event_allocation.json'))
    print('QUALITY',{k:v['status'] for k,v in g.items()},flush=True)
    print('ROWS',counts['split_rows'],flush=True)

if __name__=='__main__':main()
