"""Assemble measured gates, baseline comparisons and local datasheet."""
from catv42_common import *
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
    lookup=read('lookup.json');metrics=('accuracy_l1','accuracy_l2','accuracy_l3','macro_l3')
    complete=all(s in lookup and all(k in lookup[s] for k in metrics) for s in SPLITS) and all(s in b['char_logistic'] and all(k in b['char_logistic'][s] for k in metrics) for s in SPLITS[1:])
    lookup_rows=sum(lookup[s]['n'] for s in SPLITS)
    gate('Q5',complete and lookup_rows==a['rows'] and len(b['label_shuffle'])==5 and all(v['pass'] for v in b['label_shuffle'].values()),'full lookup; capped character/shuffle row/macro L3 and L2; shuffle<=2x majority',{'lookup_rows':lookup_rows,'char_splits':len(b['char_logistic']),'shuffle_passes':sum(v['pass'] for v in b['label_shuffle'].values()),'majority':b['majority']})
    gate('Q6',selfreview['sample_rows']==240 and selfreview.get('agent_read_complete') and all(n==40 for n in selfreview['per_split'].values()),'240 actually read informational self-review rows',{'rows':selfreview['sample_rows'],'unrealistic':len(selfreview['unrealistic']),'rate':selfreview['unrealistic_rate']})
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
    g['R6b']={'pass':False,'status':'pending independent review','target':'<=5% wrong in independent 300 merchant row review',
      'value':{'sample_rows':sample['rows'],'per_split':sample['per_split'],'sha256':sample['sha256'],'wrong_rate':None}}
    r7=p['violations'].get('nonbusiness_name',0)+p['violations'].get('biller_outside_authored_list',0)
    gate('R7',r7==0,'zero address/intersection names and unlisted billers',r7)
    counts=read('counts.json');out={'seed':SEED,'overall_pass':False,'gates':g,'rows_per_split':counts['split_rows'],
      'acceptance_path_rows':p['acceptance_path_rows'],'coverage':cov,'precision_sample':'reports/precision_sample.jsonl'}
    write(OUT/'reports/quality.json',out)
    rows=[]
    oldb=json.loads((V41/'reports/baselines.json').read_text());oldl=json.loads((V41/'reports/lookup.json').read_text());newl=read('lookup.json')
    for s in SPLITS:
        for model,old,new in [('lookup',oldl,newl),('char_logistic',oldb['char_logistic'],b['char_logistic'])]:
            if s not in old or s not in new:continue
            row={'split':s,'model':model}
            for version,results in [('v41',old),('v42',new)]:
                for metric in ('accuracy_l1','accuracy_l2','accuracy_l3','macro_l3','macro_l2'):
                    row[version+'_'+metric]=results[s].get(metric)
            rows.append(row)
    write_csv(OUT/'reports/baseline_comparison.csv',rows)
    lines=['# Categorizer v4.2 measured gates','','Overall not accepted; independent precision review pending.','',
      '| Gate | Measurement | Verdict |','|---|---|---|']
    for k,v in g.items():lines.append('| '+k+' | '+json.dumps(v['value'],ensure_ascii=False).replace('|','/')+' | '+v['status']+' |')
    lines+=['','## Baseline comparison','','| Split | Model | v4.1 L3 row / macro / L2 row | v4.2 L3 row / macro / L2 row |','|---|---|---|---|']
    for r in rows:
        def scores(v: str) -> str:return ' / '.join(f"{r[v+'_'+m]:.6f}" for m in ('accuracy_l3','macro_l3','accuracy_l2'))
        lines.append(f"| {r['split']} | {r['model']} | {scores('v41')} | {scores('v42')} |")
    (OUT/'reports/quality.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    ds='''# Categorizer v4.2 datasheet

Local public merchant names with fictional transactions; precision-first weak
supervision, not reviewed statement gold. No private statement, real transaction,
credentials, PDF/OCR or production model used. Parent v4.1 source candidates only;
source sampling scarcity is not proof of absent business categories.

Seed 202610276; original identity assignment lineage 202610274. Physical parents
retain their split. New biller families stay in one split; combined gas/electric
families remain together. Digital/fare provider and household lineage inherited.
Ten descriptor designs, <=1000 events/place, <=2000 events/physical chain or new
biller family. Repeated events/texts are not independent merchants. Geography and
French gates concern physical merchants, as in v4.1; R1 includes explicit remote
merchant recipes and billers. Generic financial descriptor overlaps are disclosed.

Acceptance: consistent explicit NSI chain tags, authored EN/FR confirming phrases,
or Overture confidence >=0.999 plus primary/all alternate categories mapped to the
same L2. Unknown alternate mappings fail. Every path is subject to contradiction
and nonbusiness-name vetoes. Same L2 does not independently prove a fine L3 label.
Billers are authored from public consumer-service/payment pages, with names,
country, service, URL and retrieval date in contracts/consumer_billers.json.
Public names are factual identifiers; no website prose/tariffs reproduced.
Inherited Overture/NSI/Wikidata receipts/licenses remain in sources.json.

Inherited spending aggregates/ticket/frequency weights and 338 uncertain/contextual
bookkeeping routes are unchanged. They are authored assumptions, not transaction
frequency or tax advice. Per-L3 amount bounds and chauffeur overrides are fictional
sanity bands. No seed guarantees OCR/model/PDF reproducibility.

Intended use: local synthetic categorizer diagnostics, independent precision
review and controlled baseline comparisons. Not approved for production training
or real-bank accuracy claims. No public dataset upload performed. Missing gates
fail; R6b remains pending independent review. The implementation agent does not
read or judge the independent sample. Informational self-review is separate.

Reports: counts.json (all marginal/joint dimensions); selection.json and
event_allocation.json (acceptance, source scarcity and bounded floor allocation);
precision_audit.json (amounts, accepted-source/absent/thin L3, path/L3 counts);
readback_audit.json (every emitted row, hashes, leakage, weighted targets);
tokens.json (before/after top20 identifiers and structural tokens); lookup.json
and baselines.json (complete lookup, fixed capped models, sample hashes and
resource measurements); baseline_comparison.csv (v4.1/v4.2); self_review.json
(informational); precision_sample.jsonl and receipt (independent draw).

The inherited 'before' token report compares v4; the measured v4.1 after-token
report is also preserved as comparison_v41_tokens.json. Registered section 5 is
immutable; no test-error-informed rule adjustments after rendering/scoring.
'''
    (OUT/'reports/datasheet.md').write_text(ds,encoding='utf-8')
    # Floors are measured in source-available train strata, not claimed as new businesses.
    allocation=read('event_allocation.json');weights={r['l3']:r for r in csv.DictReader((OUT/'contracts/l3_weights.csv').open())}
    floors=Counter();unfloored=Counter();requested=Counter();actual=Counter()
    for key,v in allocation['allocated'].items():
        split,geo,leaf=key.split('|')
        if split!='train':continue
        raw=round(100000*{'QC':.2,'CA':.3,'US':.5}[geo]*10*float(weights[leaf]['frequency_weight']))
        unfloored[leaf]+=raw;requested[leaf]+=v['target'];actual[leaf]+=v['actual'];floors[leaf]+=max(0,v['target']-raw)
    write_csv(OUT/'reports/floor_effect.csv',[{'l3':k,'unfloored_train_target':unfloored[k],'floored_train_target':requested[k],
      'floor_added_target_rows':floors[k],'allocated_before_collision':actual[k],'final_train_rows':a['coverage']['train_l3'].get(k,0)} for k in sorted(actual)])
    import shutil
    shutil.copyfile(V41/'reports/tokens.json',OUT/'reports/comparison_v41_tokens.json')
    write(OUT/'reports/artifact_hashes.json',{str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.glob('reports/*')) if p.is_file() and p.name!='artifact_hashes.json'})
    print('GATES',json.dumps({k:v['status'] for k,v in g.items()}),flush=True)
    print('ROWS',counts['split_rows'],'COVERAGE',cov['at_200'],'/',cov['accepted_source_l3'],flush=True)

if __name__=='__main__':main()
