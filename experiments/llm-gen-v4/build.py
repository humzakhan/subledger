"""Bounded local pilot. Sequential renderer and a single locked GPU OCR reader."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from collections import Counter
from random import Random
import time
from decimal import Decimal
from truth import statement, VERSION
from names import load_pool
from labels import label
from gate import check
from layouts import render
import csvx

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/llm-v4-pilot')

def write(path: Path, value) -> None:
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def deny_fetch(url, *args, **kwargs):
    raise ValueError('external assets forbidden')

def tasks(fields: dict, manifest: dict, text: str, fmt: str, sid: int) -> list[dict]:
    base={'schema':'llm-v4-field-map-1','statement_id':sid,'format':fmt}
    def example(task,prompt,keys):
        cells=label(fields,manifest,text,fmt=='capture',keys)
        return {**base,'task':task,'prompt':prompt,'prior_state':None,'input':text,
                'target':cells,'answer':cells,'answer_reason':None}
    p='accounts.0.'
    account=fields[p+'account']
    name=f'account {account}'
    examples=[example('full_extraction','Extract every visible statement field.',list(fields)),
              example('summary_only','Extract the visible account summaries.',[k for k in fields if '.transactions.' not in k]),
              example('qa',f'What is the closing balance of {name}?',[p+'closing_balance']),
              example('qa',f'What currency is used by {name}?',[p+'currency'])]
    for ex in examples[2:]:
        cell=next(iter(ex['target'].values())); ex['answer']=cell['value']; ex['answer_reason']=cell['reason']
    operands=[p+'opening_balance']+[k for k in fields if k.startswith(p+'transactions.') and k.endswith(('.amount','.sign'))]+[p+'closing_balance']
    rec=example('reconciliation',f'Apply the signed transactions to the opening balance of {name}. What is its closing balance? If operands are illegible, report the printed closing balance when legible.',operands)
    closing=rec['target'][p+'closing_balance']
    rec['answer']=closing['value']; rec['answer_reason']=closing['reason']
    ready=all(c['value'] is not None for c in rec['target'].values())
    rec['answer_basis']='computed_and_printed' if ready else 'printed_closing' if closing['value'] is not None else 'unresolved'
    if ready:
        total=Decimal(fields[p+'opening_balance'])+sum(Decimal(fields[k])*(1 if fields[k[:-6]+'sign']=='+' else -1) for k in operands if k.endswith('.amount'))
        assert total==Decimal(rec['answer'])
    examples.append(rec)
    return examples


def continuation(fields: dict, manifest: dict, pages: list, fmt: str, sid: int) -> tuple[dict,dict]:
    last=max(int(k.split('.')[1]) for k in fields if k.startswith('accounts.'))
    p=f'accounts.{last}.'
    last_row=max(int(k.split('.')[3]) for k in fields if k.startswith(p+'transactions.'))
    start=6*(last_row//6)
    keys=[p+k for k in ('account','currency','product')]
    state={k:fields[k] for k in keys}; state.update(date_convention='YYYY-MM-DD',start_index=start)
    mf={k:v for k,v in manifest.items() if k.startswith(p+'transactions.') and int(k.split('.')[3])>=start}
    mf.update({k:{'value':fields[k],'literal':fields[k],'row_ref':'__state__'} for k in keys})
    chunk=json.dumps(state,ensure_ascii=False)+'\n'+(csvx.continuation(pages[-1],sid%3,last_row%6+1) if fmt=='csv' else pages[-1])
    cells=label(fields,mf,chunk,fmt=='capture')
    return {'schema':'llm-v4-field-map-1','statement_id':sid,'format':fmt,'task':'continuation',
            'prompt':'Extract the visible continuation using the explicit prior state.','prior_state':state,'input':chunk,
            'target':cells,'answer':cells,'answer_reason':None},mf


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--count',type=int,default=300)
    args=parser.parse_args()
    if args.count != 300: raise ValueError('pilot is fixed at 300 statements')
    ROOT.mkdir(parents=True,exist_ok=True)
    artifacts=ROOT/'statements'; artifacts.mkdir(exist_ok=True)
    reports=ROOT/'reports'; reports.mkdir(exist_ok=True)
    pool=load_pool('/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite')
    write(reports/'name_pool.json',pool)
    from weasyprint import HTML
    import pdfplumber
    import ocr_backend
    from capture import scan_pdf
    started=time.perf_counter()
    counts={k:Counter() for k in ('format','layout','language','currency','product','task','capture')}
    errors=Counter(); examples=[]; timings=[]; reader=None
    with ocr_backend.gpu_lock():
        for sid in range(300):
            tick=time.perf_counter(); folder=artifacts/f'{sid:04}'; folder.mkdir(exist_ok=True)
            fields=statement(41000+sid,pool)
            fmt='pdf' if sid<120 else 'capture' if sid<195 else 'csv'
            layout=sid%12
            if fmt=='csv':
                text,manifest=csvx.render(fields,sid%3)
                (folder/'statement.csv').write_text(text,encoding='utf-8')
                pages=[text]
            else:
                html,manifest=render(fields,layout)
                (folder/'statement.html').write_text(html,encoding='utf-8')
                HTML(string=html,url_fetcher=deny_fetch).write_pdf(folder/'native.pdf')
                with pdfplumber.open(folder/'native.pdf') as pdf:
                    pages=[p.extract_text() or '' for p in pdf.pages]
                if fmt=='capture':
                    kind=('scan','photo','fax','rotated')[sid%4]
                    params=scan_pdf(folder/'native.pdf',folder/'capture.pdf',41000+sid,kind)
                    write(folder/'capture.json',params)
                    if reader is None:
                        reader,engine=ocr_backend.make_reader(backend='rapidocr',device='cuda')
                        write(reports/'ocr_engine.json',engine)
                    observed=ocr_backend.ocr_capture(folder/'capture.pdf',reader=reader,turn=params.get('turn',0),capture_type=kind)
                    write(folder/'ocr.json',observed)
                    pages=['\n'.join(line['text'] for line in page['lines']) for page in observed['pages']]
                    counts['capture'][kind]+=1
                text='\n\f\n'.join(pages)
            write(folder/'truth.json',fields); write(folder/'manifest.json',manifest)
            (folder/'input.txt').write_text(text,encoding='utf-8')
            batch=tasks(fields,manifest,text,fmt,sid)
            chunk,chunk_manifest=continuation(fields,manifest,pages,fmt,sid)
            batch.append(chunk)
            write(folder/'pages.json',pages)
            for ex in batch:
                mf=chunk_manifest if ex['task']=='continuation' else manifest
                failures=check(ex,fields,mf)
                errors.update(failures)
                if failures: ex['gate_violations']=failures
                counts['task'][ex['task']]+=1
            examples.extend(batch)
            counts['format'][fmt]+=1; counts['layout'][str(layout)]+=1
            counts['language'][fields['language']]+=1
            for key,value in fields.items():
                if key.endswith('.currency'): counts['currency'][value]+=1
                if key.endswith('.product'): counts['product'][value]+=1
            hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file() and p.name!='provenance.json'}
            write(folder/'provenance.json',{'seed':41000+sid,'version':VERSION,'layout':layout,'format':fmt,'sha256':hashes})
            timings.append(time.perf_counter()-tick)
            print(json.dumps({'completed':sid+1,'seconds':round(timings[-1],2),'violations':sum(errors.values())}),flush=True)
    with (ROOT/'examples.jsonl').open('w',encoding='utf-8') as stream:
        for ex in examples: stream.write(json.dumps(ex,ensure_ascii=False)+'\n')
    from release import review_sample
    review_sample(ROOT,examples)
    report={'statements':300,'examples':len(examples),'violations':dict(errors),'violation_count':sum(errors.values()),
            'distribution':counts,'elapsed_seconds':time.perf_counter()-started,'mean_seconds_per_statement':sum(timings)/300,
            'max_seconds_per_statement':max(timings),'status':'pending_independent_review_fix1'}
    write(reports/'pilot.json',report)
    print(json.dumps(report),flush=True)

if __name__=='__main__': main()




