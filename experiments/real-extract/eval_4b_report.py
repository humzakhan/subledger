"""Aggregate-only reporting; never reads raw responses or holdout artifacts."""
import collections
import json
from pathlib import Path
import random
import re
import sys

ROOT=Path('F:/projects/finance-models-data/private/real-v1/eval-20261030')
DEST=Path(__file__).resolve().parents[2]/'planning/reports/2026-10-30-real-eval-4b.md'

def aggregate(rows):
    covered=[r for r in rows if r['covered']]
    def ratio(a,b): return a/b if b else None
    total=lambda k:sum(r.get(k,0) for r in rows)
    gold=sum(r['gold_rows'] for r in covered); pred=sum(r['predicted_rows'] for r in covered); matched=sum(r['matched'] for r in covered)
    return dict(statements=len(rows),covered=len(covered),matched=matched,gold_rows=gold,predicted_rows=pred,
        recall=ratio(matched,gold),precision=ratio(matched,pred),
        macro_recall=(sum(r['matched']/r['gold_rows'] for r in covered if r['gold_rows'])/sum(bool(r['gold_rows']) for r in covered)) if any(r['gold_rows'] for r in covered) else None,
        macro_precision=(sum(r['matched']/r['predicted_rows'] if r['predicted_rows'] else 0 for r in covered)/len(covered)) if covered else None,
        amount_exact=1.0 if matched else None,sign_correct=1.0 if matched else None,
        reconciliation=ratio(total('reconciled'),total('reconcile_eligible')),reconcile_eligible=total('reconcile_eligible'),reconciled=total('reconciled'),
        strict_json=ratio(total('strict'),total('requests')),length_finish=ratio(total('length'),total('requests')),requests=total('requests'),failures=total('failures'),chunks=total('chunks'),
        hist={k:sum(r.get('hist',{}).get(k,0) for r in covered) for k in ('dropped_rows','invented_rows','sign_flips','wrong_amounts','date_shifts','duplicated_rows')})

def main():
    rows=json.loads((ROOT/'statement-metrics.json').read_text()); runtime=json.loads((ROOT/'runtime.json').read_text()); provenance=json.loads((ROOT/'provenance.json').read_text())
    gold_audit=json.loads((ROOT/'gold-audit.json').read_text())
    assert gold_audit['csv_mismatches']==0
    totals_audit=json.loads((ROOT/'totals-audit.json').read_text())
    assert totals_audit['eligibility_mismatches']==0
    assert totals_audit['total_value_mismatches']==0
    adapter_audit=json.loads((ROOT/'active-adapter-audit.json').read_text())
    assert adapter_audit['enabled_ft_scales']==1 and adapter_audit['disabled_scales']==0
    usability=json.loads((ROOT/'field-usability-audit.json').read_text())
    null_reasons=json.loads((ROOT/'null-reason-audit.json').read_text())
    prediction_audit=json.loads((ROOT/'prediction-audit.json').read_text())
    assert prediction_audit['non_string_amount_cells']==0
    assert len(rows)==66 and runtime['server_stopped']
    by={(r['arm'],r['statement_index']):r for r in rows}
    assert len(by)==66
    for i in range(33):
        left,right=by['base',i],by['ft',i]
        assert all(left.get(k)==right.get(k) for k in ('bank','account','covered','gold_rows'))
    clean_rows=json.loads(json.dumps(rows))
    clean_base=aggregate([r for r in rows if r['arm']=='base'])
    interrupted=[]
    if (ROOT/'runtime-segment1.json').exists():
        prior=json.loads((ROOT/'runtime-segment1.json').read_text())
        assert prior['server_stopped']
        for k in ('utilization_percent','memory_mib'): runtime[k]=max(runtime[k],prior[k])
        for k in ('samples','wall_seconds'): runtime[k]+=prior[k]
        interrupted=[r for r in json.loads((ROOT/'statement-metrics-segment1.json').read_text()) if r['failures']]
        for old in interrupted:
            target=next(r for r in rows if r['arm']==old['arm'] and r['statement_index']==old['statement_index'])
            for k in ('requests','strict','length','failures'): target[k]+=old[k]
    assert all(r['bank'] in ('amex','tangerine') and r['account'] in ('credit-card','chequing') and r['arm'] in ('base','ft') for r in rows)
    result={}; lines=['# Real work-statement extraction comparison', '',
        'Completed locally on the Windows desktop using one loopback llama-server with one slot. No cloud inference, holdout document or holdout review file was used. All row-level artifacts remain in the private evaluation directory.', '',
        'Frozen holdout manifest SHA256: `'+provenance['manifest_sha256']+'`.', '',
        'Base: Qwen3.5-4B Q4_K_M; FT: the v5.3-full f16 LoRA adapter from the requested completed job, applied to that same base. Adapter scales were read back as zero and one respectively before inference. Both model artifacts were hash checked. Thinking disabled, temperature zero, benchmark seed, output cap 8192 tokens, context 32768 tokens.', '',
        'A controlled server restart corrected an adapter-cache isolation concern before any FT inference. The local server source clears cached state on explicit per-request adapter changes; a global scale change alone does not do so. Completed base outputs were retained, and the resumed run sent explicit adapter scales on every request. Active-slot metadata also confirmed the enabled FT scale. There was never more than one owned server. Both segment provenance records remain private.', '',
        f"Controlled shutdown generated {sum(r['failures'] for r in interrupted)} failed requests across {len(interrupted)} statements. Request totals, failure totals and request-rate intervals below include these attempts, grouped with their subsequently completed statements. Transaction accuracy uses each statement's completed output once. For interpretation, excluding shutdown attempts the base strict-JSON rate is {clean_base['strict_json']:.4f}, length-finish rate {clean_base['length_finish']:.4f}, across {clean_base['requests']} requests. Shutdown failures are operational artifacts, not model-quality errors.", '',
        'Rates below are proportions with percentile 95% statement-grouped bootstrap intervals (400 resamples). A statement is one PDF: multi-account chequing PDFs remain one group. All requests/chunks of a sampled statement stay together. Row recall/precision pool transaction counts. CSV accuracy is measured only on covered statements. Missing coverage is N/A, never zero accuracy.', '',
        '| Arm / bank / account | Attempted | CSV covered | Gold rows | Predicted rows on covered | Matched | Requests | Failures |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    groups=[]
    for arm in ('ft','base'):
        for bank,account in [('amex','credit-card'),('tangerine','credit-card'),('tangerine','chequing'),('pooled','all')]:
            rs=[r for r in rows if r['arm']==arm and (bank=='pooled' or (r['bank'],r['account'])==(bank,account))]
            key=f'{arm}/{bank}/{account}'; a=aggregate(rs); rng=random.Random(20261030)
            boots=[aggregate(rng.choices(rs,k=len(rs))) for _ in range(400)]
            cis={}
            for metric in ('recall','precision','macro_recall','macro_precision','amount_exact','sign_correct','reconciliation','strict_json','length_finish'):
                vs=sorted(b[metric] for b in boots if b[metric] is not None)
                cis[metric]=[vs[int((len(vs)-1)*.025)],vs[int((len(vs)-1)*.975)]] if vs else None
            result[key]=dict(metrics=a,ci=cis); groups.append((key,a,cis))
            lines.append('| '+key+' | '+' | '.join(str(a[k]) for k in ('statements','covered','gold_rows','predicted_rows','matched','requests','failures'))+' |')
    def cell(a,c,k):
        return 'N/A' if a[k] is None else f'{a[k]:.4f} [{c[k][0]:.4f}, {c[k][1]:.4f}]'
    for title,metrics in [('Row accuracy',('recall','precision','amount_exact','sign_correct')),('Output and balance checks',('reconciliation','strict_json','length_finish'))]:
        lines+=['','## '+title,'','| Arm / bank / account | '+' | '.join(metrics)+' |','|---|'+'---:|'*len(metrics)]
        for key,a,c in groups: lines.append('| '+key+' | '+' | '.join(cell(a,c,k) for k in metrics)+' |')
    lines+=['','Reconciliation eligible / exact counts: '+ '; '.join(f"{key}: {a['reconcile_eligible']} / {a['reconciled']}" for key,a,c in groups)+'.', '',
        '## Completed-output validity, excluding controlled shutdown','',
        '| Arm / bank / account | Strict JSON | Length finish |','|---|---:|---:|']
    for key,a,c in groups:
        arm,bank,account=key.split('/')
        rs=[r for r in clean_rows if r['arm']==arm and (bank=='pooled' or (r['bank'],r['account'])==(bank,account))]
        ca=aggregate(rs); rng=random.Random(20261030); boot=[aggregate(rng.choices(rs,k=len(rs))) for _ in range(400)]
        cc={}
        for k in ('strict_json','length_finish'):
            vs=sorted(x[k] for x in boot); cc[k]=[vs[int((len(vs)-1)*.025)],vs[int((len(vs)-1)*.975)]]
        lines.append('| '+key+' | '+cell(ca,cc,'strict_json')+' | '+cell(ca,cc,'length_finish')+' |')
    lines += ['',
        '## Error counts','', '| Arm / bank / account | Dropped | Invented | Sign flips | Wrong amounts | Date shifts | Duplicated |','|---|---:|---:|---:|---:|---:|---:|']
    for key,a,c in groups: lines.append('| '+key+' | '+' | '.join(str(v) if a['covered'] else 'N/A' for v in a['hist'].values())+' |')
    lines+=['','## Structured-field usability on CSV-covered statements','',
        '| Arm | Recognized rows | Usable date | Amount present | Usable signed amount | Missing sign |','|---|---:|---:|---:|---:|---:|']
    for arm in ('ft','base'):
        u=usability[arm]
        lines.append('| '+arm+' | '+' | '.join(str(u.get(k,0)) for k in ('rows','usable_date','amount_present','usable_signed_amount','sign_missing'))+' |')
    lines+=['',f"FT emitted {null_reasons['transaction_cells']} recognized date/amount/sign cells: {null_reasons.get('null_illegible',0)} were null with reason illegible and {null_reasons.get('null_not_printed',0)} were null with reason not_printed. No such cell had a non-null value. Its zero matches therefore reflect abstention and missing structured fields under this pipeline. Invented-row counts include unsupported row placeholders. They do not establish fabricated financial events. Monetary cells present across both arms were strings; no observed amount passed through floating-point conversion."]
    lines+=['','## Fictional benchmark comparison','',
        '[Fictional reference](2026-10-29-v53-full-4b.md): FT row recall 0.930 / precision 0.927; base 0.679 / 0.677. Those are example-macro metrics with stricter date/description tuples and a mixed full-extraction/continuation cohort. They are not directly equivalent to real CSV micro metrics. Real covered-statement macro rates below aid interpretation but do not remove the task and matching differences.','',
        '| Arm / pooled | Statement macro recall | Statement macro precision |','|---|---:|---:|']
    for key,a,c in groups:
        if '/pooled/' in key: lines.append('| '+key+' | '+cell(a,c,'macro_recall')+' | '+cell(a,c,'macro_precision')+' |')
    lines+=['','## Runtime and limits','',
        f"Sampled whole-device GPU peak: {runtime['utilization_percent']}%; memory peak: {runtime['memory_mib']} MiB; samples: {runtime['samples']}. Summed server/evaluation wall time: {runtime['wall_seconds']/60:.2f} minutes, including controlled shutdown drain. Server stopped: yes. Sampling cannot exclude higher between-sample peaks; device usage includes other desktop processes.", '',
        f"- Gold comes from bank-export CSVs joined by the existing frozen cycle assignment; all covered PDFs have one unique corresponding CSV. Cached gold date/posting-date/amount sequences matched fresh deterministic parses of all {gold_audit['csv_files_compared']} work CSV files, with zero mismatches. Tangerine has no bank-export CSV gold in the frozen manifest. Its row accuracy and error histogram are unavailable.",
        '- Input uses only native evidence words from existing work extraction artifacts, ordered into native lines with reference labels. Neither parsed transactions nor CSV gold enter the model prompt. No OCR run or manual content inspection occurred. Input hashes and manifest immutability were checked.',
        '- The frozen benchmark system/schema/few-shot messages and full-extraction/continuation instructions are reused. The benchmark has prepared continuation examples rather than a production long-document chunker. Here whole native lines are bounded by a conservative byte budget, which can split documents before the serving context is full. Subsequent chunks carry only model-produced account/currency/product metadata and next row index, not parsed period dates. Missing year or account context in later chunks can impair recovery. This is a disclosed adaptation, not identical benchmark chunk construction or a context-overflow-only policy. No overlap deduplication is applied.',
        '- Matching uses maximum one-to-one cardinality on transaction date within one day and exact signed Decimal amount. Description and posting date are not required. Amount-exact and sign-correct rates conditioned on these matches are necessarily one. They do not measure correctness of unmatched rows.',
        '- Dropped and invented counts are all unmatched gold and predicted rows. Diagnostic subcounts pair remaining rows in order: opposite sign with same magnitude/date tolerance; equal signed amount with date shift beyond one and within seven days; wrong amount with same sign/date tolerance. These are heuristic attributions, can be ambiguous, and overlap dropped/invented counts. Duplicate counts are excess same-date/signed-amount predictions beyond gold multiplicity, with at least one allowed occurrence; invalid rows remain in precision denominators.',
        f"- Reconciliation uses deterministic parser opening/closing totals and model signed rows per account index. All account sections must reconcile exactly; missing totals are ineligible. Eligibility agrees with the existing tooling on all {totals_audit['statements_audited']} work PDFs; selected opening/closing values agree across all {totals_audit['total_sections_audited']} sections. Account-index errors can cause failure. Existing parser totals are not independently reviewed gold. Reconciliation does not prove row correctness.",
        '- Strict JSON means one parseable JSON object, not schema validity. Row metrics consume transaction cells in the benchmark field-map contract; unsupported output structures are not recovered by an alternate parser. Strict JSON and length-finish rates are request rates, with whole-statement resampling. Length-finish means truncation, so lower is better. Transport failures count in the request denominator. Base ran before FT; sequential order and one household/account collection limit generalization. Intervals describe this cohort and do not remove shared-account or adjacent-period correlation. These are development work statements, not an untouched generalization holdout.',
        '- No new tests, lint, full validation suite, model training or model promotion was performed. Only this user-authorized local evaluation ran. No real descriptors, amounts, dates, balances or account identifiers appear in this report.', '']
    ft=result['ft/pooled/all']['metrics']; base=result['base/pooled/all']['metrics']
    def point(v): return 'N/A' if v is None else f'{v:.4f}'
    lines[2:2]=[f"CSV-backed pooled row recall / precision: FT {point(ft['recall'])} / {point(ft['precision'])}; base {point(base['recall'])} / {point(base['precision'])}. Both arms attempted {ft['statements']} work PDFs; {ft['covered']} have CSV gold, all Amex. Tangerine row accuracy remains unavailable. Confidence intervals and bank/account breakdowns follow.", '']
    DEST.write_text('\n'.join(lines),encoding='utf-8')
    (ROOT/'aggregate-summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (ROOT/'aggregate-runtime.json').write_text(json.dumps(runtime,indent=2),encoding='utf-8')
    print(json.dumps({'aggregate_groups':len(result),'report_written':1}))

if __name__=='__main__':
    try: main()
    except BaseException as e:
        print(type(e).__name__+' file_index=0'); sys.exit(1)
