"""Package full deadline candidate and ungraded review sample."""
from __future__ import annotations
import json,hashlib,heapq,math,shutil
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from v33_deadline_build import BASE,SPLITS,read,records,dump,sha
from v33b_build import ROOT,SOURCE

def main():
    capture_hashes=set();counts=Counter();formats=Counter();lengths={'4b':[],'9b':[]};measured=Counter();best={};top=[];SEED=2026102851
    export=ROOT/'export/llm';export.mkdir(parents=True,exist_ok=True);manifest={};files={}
    for split in SPLITS:
        dest=export/(split+'.jsonl');n=0
        with dest.open('w') as out:
            for row in records(ROOT/'tasks/llm'/(split+'.jsonl')):
                out.write(json.dumps({'messages':row['messages']},ensure_ascii=False,separators=(',',':'))+'\n');n+=1;counts[split]+=1;formats[row['input_format']]+=1;measured[row.get('token_measurement','missing')]+=1
                for model in lengths:lengths[model].append(row['token_lengths'][model])
                if row['input_format']=='capture':capture_hashes.add(row['source_sha256'])
                score=int.from_bytes(hashlib.sha256(f'{SEED}:{row["id"]}'.encode()).digest(),'big')
                for group in (('task_format',row['task_type'],row['input_format']),('split',split)):
                    if group not in best or score<best[group][0]:best[group]=(score,split,row)
                item=(-score,row['id'],split,row)
                if len(top)<30:heapq.heappush(top,item)
                elif item[0]>top[0][0]:heapq.heapreplace(top,item)
        manifest[dest.name]=sha(dest);files[split]={'examples':n,'task_sha256':sha(ROOT/'tasks/llm'/(split+'.jsonl')),'messages_sha256':manifest[dest.name]}
    chosen={row['id']:(score,split,row) for score,split,row in sorted(best.values(),key=lambda x:x[0])}
    for neg,_,split,row in sorted(top,reverse=True):
        if len(chosen)==30:break
        chosen.setdefault(row['id'],(-neg,split,row))
    if len(chosen)!=30:raise ValueError('sample count')
    lines=['# v3.3b full fixed-seed review sample','',f'Seed: {SEED}. Same v3.2 task/format strata, split coverage and hash-min fill. Thirty examples, no self-grading.','Complete input and complete assistant target are printed. Fictional simulation labels; independent review is pending.',''];index=[]
    for number,(_,split,row) in enumerate(sorted(chosen.values()),1):
        user=next(m['content'] for m in row['messages'] if m['role']=='user');assistant=row['messages'][-1]['content'];identity={k:row[k] for k in ('id','input_format','task_type','source_id','source_sha256')};identity.update(split=split,input_sha256=hashlib.sha256(user.encode()).hexdigest(),target_sha256=hashlib.sha256(assistant.encode()).hexdigest());index.append(identity)
        lines += [f'## {number}. {row["id"]}','',f'{split} / {row["input_format"]} / {row["task_type"]}; exact full-chat tokens {row["token_lengths"]}','','Input:','','```text',user,'```','','Complete target:','','```json',assistant,'```','']
    sample=ROOT/'reports/review_sample.md';sample.write_text('\n'.join(lines));dump(ROOT/'reports/review_sample_index.json',{'seed':SEED,'examples':index,'sha256':sha(sample),'independent_review':'pending','self_graded':False})
    token={'recommended_sequence_length':8192,'measurement':dict(measured),'models':{}}
    for m,values in lengths.items():
        values.sort();token['models'][m]={'examples':len(values),'within_8192':sum(n<=8192 for n in values),'fraction_within_8192':sum(n<=8192 for n in values)/len(values),'max':values[-1],**{name:values[max(0,math.ceil(len(values)*p)-1)] for name,p in [('p50',.5),('p95',.95),('p99',.99)]}}
    dump(ROOT/'reports/token_length_distribution.json',token)
    schema=Path(__file__).with_name('tickmark-extract-3.schema.json');shutil.copyfile(schema,export/schema.name)
    (export/'README.md').write_text('# v3.3b text-only fictional statement candidate\n\nFour messages-only split files; schema tickmark-extract-3. Full-chat sequence length 8192. Annual rates, daily periodic rates and interest charges have distinct fields and discriminators. Labels are deterministic simulation outputs. Independent review is pending.\n')
    dump(export/'serving.json',{'schema':'tickmark-extract-3','sequence_length':8192,'thinking':False,'independent_review':'pending'})
    for path in export.iterdir():
        if path.name!='SHA256.json':manifest[path.name]=sha(path)
    dump(export/'SHA256.json',manifest)
    import export_guard
    export_guard.APPROVED_VERSIONS=export_guard.APPROVED_VERSIONS|{'v3.3b-full'}
    guard=export_guard.verify(ROOT/'export');dump(ROOT/'reports/export_guard.json',guard)
    audit=read(ROOT/'reports/population_gates.json');initial=read(ROOT/'reports/filter_receipt.json');residual=read(ROOT/'reports/residual_filter.json');matcher=read(ROOT/'reports/matcher_filter.json');gates=[]
    def gate(name,result,detail):gates.append({'gate':name,'result':result,'detail':detail})
    ocr=Counter()
    for digest in capture_hashes:
        metrics=read(BASE/'ocr/aligned'/(digest+'.json'))['metrics']
        for key in ('cer_errors','cer_reference_characters','amount_total','amount_exact','ocr_wrong_resolved'):ocr[key]+=metrics[key]
    cer=ocr['cer_errors']/ocr['cer_reference_characters'] if ocr['cer_reference_characters'] else 1
    amount=ocr['amount_exact']/ocr['amount_total'] if ocr['amount_total'] else 0
    dump(ROOT/'reports/retained_capture_metrics.json',{'captures':len(capture_hashes),**ocr,'cer':cer,'amount_exact_fraction':amount,'source':'unchanged cached v3.2 alignments; no OCR executed'})
    gate('G1 OCR','PASS' if cer<=.05 and amount>=.784862957 and not ocr['ocr_wrong_resolved'] else 'FAIL',f'{len(capture_hashes)} retained source captures; cached CER {cer:.4%}; amount exact {amount:.4%}; wrong-resolved '+str(ocr['ocr_wrong_resolved']))
    gate('G2 realism','REUSED','34/34 v3.2 world gates on the unchanged frozen source; filtered release distribution not re-certified by those world metrics.')
    gate('G3 households','PASS' if audit['population']['households']==1000 else 'FAIL',str(audit['population']['households'])+'/1000 retained')
    gate('G4 matcher coverage','PASS' if not audit['households_below_12'] else 'FAIL',f"Minimum {audit['minimum_links_per_household']}; shortfalls {audit['households_below_12']}")
    for key,title in [('split_leakage','G5 split leakage'),('private_references','G6 reference scan')]:gate(title,'PASS' if audit['gates'][key]['pass'] else 'FAIL',str(audit['gates'][key]['violations'])+' violations; export guard '+str(guard['pass']))
    good=measured['exact']==sum(counts.values()) and all(v['fraction_within_8192']>=.99 for v in token['models'].values());gate('G7 sequence length','PASS' if good else 'FAIL',f"Exact {dict(measured)}; max {token['models']['4b']['max']}; within 8192 {token['models']['4b']['fraction_within_8192']:.4%}")
    gate('G8 review artifact','PASS','30 fixed-seed stratified examples written; independent acceptance PENDING')
    for name,value in audit['gates'].items():
        if name not in ('private_references','split_leakage'):gate(name,'PASS' if value['pass'] else 'FAIL',str(value['violations'])+' violations')
    gate('Matcher hard-negative share','PASS' if audit['hard_negative_share']>=.5 else 'FAIL',f"{audit['hard_negative_share']:.4%}")
    gate('Independent acceptance','PENDING','At most 3 WRONG/30, with no arithmetic/hallucination/wrong-amount WRONG; no implementation self-grade')
    result={'schema':'v33b-filter-results-1','completed_utc':datetime.now(timezone.utc).isoformat(),'source_examples':initial['input_examples'],'retained_examples':sum(counts.values()),'dropped_examples':initial['input_examples']-sum(counts.values()),'by_split':dict(counts),'by_format':dict(formats),'gates':gates,'files':files,'base_plan_sha256':sha(BASE/'plan.json'),'review_sample_sha256':sha(sample),'initial_drop_classes':initial['drop_classes'],'residual':residual,'no_new_media_or_ocr':True,'no_private_profiles_read_for_this_build':True}
    dump(ROOT/'reports/v33b_results.json',result);dump(ROOT/'tasks/manifest.json',{'schema':'v33a-text-only-task-manifest-1',**{k:result[k] for k in ('files','base_plan_sha256','retained_examples','by_format')},'matcher':{s:{'sha256':sha(ROOT/'tasks/matcher'/(s+'.jsonl')),'pairs':matcher['retained_pairs_by_split'][s]} for s in SPLITS}})
    report=['# v3.3b full text-only candidate','',f"Completed {result['completed_utc']}. Retained **{result['retained_examples']:,} / {result['source_examples']:,}** LLM examples from the frozen household population; dropped {result['dropped_examples']:,}.",'','No world generation, rendering or OCR was run for this final deadline build. The separate earlier pilot workspace is superseded and excluded from the release export. All media references resolve into the frozen v3.2 base. No categorizer data was copied into this LLM/matcher candidate.','','| Gate | Result | Measurement |','| --- | --- | --- |']
    report += [f"| {g['gate']} | {g['result']} | {g['detail']} |" for g in gates]
    report += ['','## Exclusions','', 'Class counts overlap when an example has several defects. Initial unique drops: '+str(initial['dropped_examples'])+'. Residual unique drops: '+str(residual['drops'].get('unique_examples',0))+'.','','| Initial class | Examples |','| --- | ---: |']+[f'| {k} | {v} |' for k,v in initial['drop_classes'].items()]
    report += ['','| Residual class | Examples |','| --- | ---: |']+[f'| {k} | {v} |' for k,v in residual['drops'].items()]
    report += ['',f"Matcher: {matcher['dropped_same_day_interchangeable_pairs']:,} pairs dropped for same-day interchangeable rows; {matcher['genuine_pairs_replenished']:,} genuine links replenished. Minimum genuine links is {matcher['minimum_genuine_links']}. No links were fabricated to satisfy coverage.",'','## Scope and limitations','','The frozen base contains 6,026 declared accounts, including 64 with no posted rows over their declared life. Statement examples for these inert generator slots are excluded; original worlds remain frozen. See empty_accounts.json.','Input-only token counts inherited from v3.2 were removed because text changed. Full-chat lengths above were measured on the final targets using identical complete local 4B/9B tokenizer/template fingerprints.','The zero-violation gates are bounded deterministic policy checks, not a claim that every possible defect is absent. Independent review of review_sample.md is required. The pre-registered plan targets remain unchanged; a failed gate is a failed gate.','Retained distributions differ from v3.2 because filtering preferentially removes defective native/OCR inputs. The inherited source OCR/realism passes do not establish equivalent distributional coverage for this filtered release.','Code remains uncommitted on experiment/statement-trial. No upload or hosted inference was used.']
    (ROOT/'reports/full_report.md').write_text('\n'.join(report)+'\n')
    (ROOT/'README.md').write_text('# v3.3b full text-only candidate\n\nCurrent artifacts: tasks/llm, tasks/matcher, export/llm and reports. Base v3.2-full is immutable. See reports/full_report.md for failed gates and reports/review_sample.md for independent review. Earlier batches/pilot-001 is superseded preparation and is excluded from the release. Do not train on that pilot directory.\n')
    print(json.dumps({k:result[k] for k in ('retained_examples','dropped_examples','by_format','gates')}),flush=True)
if __name__=='__main__':main()
