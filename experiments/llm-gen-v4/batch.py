"""Bounded six-batch pipeline, authorized after the corrected pilot gate."""
import json
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from decimal import Decimal
import os
from build import write, tasks, deny_fetch, continuation
from labels import label
from gate import check
from truth import statement, VERSION
from names import load_pool
from layouts import render
import csvx
from release import FULL


def source_snapshot() -> dict:
    import hashlib
    here=Path(__file__).parent
    return {str(p.relative_to(here)):hashlib.sha256(p.read_bytes()).hexdigest() for p in here.rglob('*.py')}

def cpu_batch(records: list, stage: Path, pool: dict) -> float:
    from weasyprint import HTML
    import pdfplumber
    start=time.perf_counter()
    artifacts=stage/'statements'; artifacts.mkdir(parents=True,exist_ok=True)
    for r in records:
        folder=artifacts/f'{r["id"]:04}'; folder.mkdir(exist_ok=True)
        fields=statement(r['seed'],pool)
        if fields['language'] != r['language']: raise ValueError('frozen language mismatch')
        if r['format']=='csv':
            text,manifest=csvx.render(fields,r['id']%3)
            (folder/'statement.csv').write_text(text,encoding='utf-8'); pages=[text]
        else:
            html,manifest=render(fields,r['layout'])
            (folder/'statement.html').write_text(html,encoding='utf-8')
            HTML(string=html,url_fetcher=deny_fetch).write_pdf(folder/'native.pdf')
            with pdfplumber.open(folder/'native.pdf') as pdf: pages=[p.extract_text() or '' for p in pdf.pages]
            text='\n\f\n'.join(pages)
        write(folder/'truth.json',fields); write(folder/'manifest.json',manifest); write(folder/'pages.json',pages)
        (folder/'input.txt').write_text(text,encoding='utf-8')
    return time.perf_counter()-start


def gpu_finalize(records: list, stage: Path, reader) -> dict:
    import hashlib
    import ocr_backend
    from capture import scan_pdf
    from release import messages
    import tiktoken
    enc=tiktoken.get_encoding('cl100k_base')
    start=time.perf_counter(); violations=Counter(); counts={k:Counter() for k in ('format','task','layout','language')}
    reports=stage/'reports'; reports.mkdir(exist_ok=True)
    with (stage/'examples.jsonl').open('w',encoding='utf-8') as out:
        for done,r in enumerate(records,1):
            folder=stage/'statements'/f'{r["id"]:04}'
            fields=json.loads((folder/'truth.json').read_text()); manifest=json.loads((folder/'manifest.json').read_text())
            pages=json.loads((folder/'pages.json').read_text())
            if r['format']=='capture':
                kind=('scan','photo','fax','rotated')[r['id']%4]
                params=scan_pdf(folder/'native.pdf',folder/'capture.pdf',r['seed'],kind)
                observed=ocr_backend.ocr_capture(folder/'capture.pdf',reader=reader,turn=params.get('turn',0),capture_type=kind)
                write(folder/'capture.json',params); write(folder/'ocr.json',observed)
                pages=['\n'.join(line['text'] for line in page['lines']) for page in observed['pages']]
                write(folder/'pages.json',pages)
            text='\n\f\n'.join(pages); (folder/'input.txt').write_text(text,encoding='utf-8')
            batch=tasks(fields,manifest,text,r['format'],r['id'])
            chunk,cm=continuation(fields,manifest,pages,r['format'],r['id']); batch.append(chunk)
            for ex in batch:
                errors=check(ex,fields,cm if ex['task']=='continuation' else manifest)
                n=sum(len(enc.encode(m['content']))+4 for m in messages(ex))+3
                if n>8192: errors.append('chat_token_limit')
                violations.update(errors)
                if errors: ex['gate_violations']=errors
                out.write(json.dumps(ex,ensure_ascii=False)+'\n'); counts['task'][ex['task']]+=1
            for k in ('format','layout','language'): counts[k][str(r[k])]+=1
            if done%50==0: print(json.dumps({'batch':r['batch'],'processed':done,'violations':sum(violations.values())}),flush=True)
            write(folder/'provenance.json',{'record':r,'version':VERSION,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file() and p.name!='provenance.json'}})
    report={'statements':len(records),'examples':len(records)*6,'violation_count':sum(violations.values()),'violations':violations,'distribution':counts,'gpu_finalize_seconds':time.perf_counter()-start}
    write(reports/'pilot.json',report)
    return report


def run() -> None:
    import ocr_backend
    from multiprocessing import get_context
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--regenerate',type=int,action='append',default=[])
    args=parser.parse_args()
    for index in args.regenerate:
        if not 0<=index<6: raise ValueError('batch index outside frozen plan')
        if (FULL/'batches'/f'{index:03}').exists(): raise ValueError('refuse replacing published batch')
        stale=FULL/f'batch-{index:03}.staging'
        if stale.exists(): stale.rename(FULL/f'batch-{index:03}.failed-{time.time_ns()}')
    plan=json.loads((FULL/'splits.json').read_text())
    records=plan['statements']
    pool=load_pool('/mnt/f/projects/finance-models-data/reference/places/places_v1.sqlite')
    batches=FULL/'batches'; batches.mkdir(exist_ok=True)
    # Measured pilot estimate is overridden only by completed batch evidence.
    estimate=900.0
    def remaining():
        now=datetime.now(ZoneInfo('America/Toronto'))
        deadline=now.replace(hour=19,minute=45,second=0,microsecond=0)
        return (deadline-now).total_seconds()
    def prepare(index,limit=1000):
        stage=FULL/f'batch-{index:03}.staging'
        if stage.exists(): raise ValueError('failed/stale staging must be reviewed before regeneration')
        stage.mkdir(); write(stage/'source.json',source_snapshot()); selected=[r for r in records if r['batch']==index][:limit]
        return stage,selected
    with ocr_backend.gpu_lock(), ProcessPoolExecutor(max_workers=1,mp_context=get_context('spawn')) as cpu:
        reader,engine=ocr_backend.make_reader(backend='rapidocr',device='cuda'); write(FULL/'ocr_engine.json',engine)
        pending=None
        for index in range(6):
            target=batches/f'{index:03}'
            if target.exists(): continue
            if pending is None:
                limit=1000 if remaining()>=estimate else 500 if remaining()>=estimate*.5+30 else 0
                if not limit: break
                stage,selected=prepare(index,limit); pending=cpu.submit(cpu_batch,selected,stage,pool)
            cpu_seconds=pending.result(); pending=None
            # Reserve time for current batch plus a prospective following batch.
            next_info=None
            if index<5 and remaining()>2*estimate and not (batches/f'{index+1:03}').exists():
                ns,nr=prepare(index+1); pending=cpu.submit(cpu_batch,nr,ns,pool); next_info=(ns,nr)
            report=gpu_finalize(selected,stage,reader); report['cpu_seconds']=cpu_seconds
            write(stage/'reports/pilot.json',report)
            if json.loads((stage/'source.json').read_text()) != source_snapshot():
                report['violation_count']+=1; report['violations']['source_changed']=1
                write(stage/'reports/pilot.json',report)
            if report['violation_count']:
                # No publication; wait for any already launched CPU work to stop cleanly.
                if pending: pending.result()
                raise ValueError('batch gate failed; staging retained for repair, no filtering')
            stage.rename(target)
            estimate=max(estimate,report['gpu_finalize_seconds']+cpu_seconds)
            print(json.dumps({'published':str(target),'report':report}),flush=True)
            if next_info: stage,selected=next_info

if __name__=='__main__': run()



