"""Re-run the universal gate over saved pilot evidence, without OCR or rendering."""
import hashlib,json,statistics,time,sys
from pathlib import Path
from collections import Counter
from build import ROOT,write,continuation
from gate import check
from release import messages
import tiktoken


def audit() -> dict:
    enc=tiktoken.get_encoding('cl100k_base'); errors=Counter(); tokens=[]; signs=Counter(); nulls=Counter()
    examples=[json.loads(line) for line in (ROOT/'examples.jsonl').read_text(encoding='utf-8').splitlines()]
    for ex in examples:
        folder=ROOT/'statements'/f'{ex["statement_id"]:04}'
        fields=json.loads((folder/'truth.json').read_text()); manifest=json.loads((folder/'manifest.json').read_text())
        if ex['task']=='continuation':
            pages=json.loads((folder/'pages.json').read_text()); _,manifest=continuation(fields,manifest,pages,ex['format'],ex['statement_id'])
        errors.update(check(ex,fields,manifest))
        tokens.append(sum(len(enc.encode(m['content']))+4 for m in messages(ex))+3)
        for k,cell in ex['target'].items():
            if cell['value'] is None: nulls[cell['reason']]+=1
            if ex['format']=='capture' and ex['task']=='full_extraction' and k.endswith('.sign'):
                signs['labelled' if cell['value'] is not None else cell['reason']]+=1
    total=sum(signs.values()); signs['total']=total
    sign_report={**signs,'labelled_share':signs['labelled']/total,'illegible_share':signs['illegible']/total}
    report=json.loads((ROOT/'reports/pilot.json').read_text())
    report['strict_row_local']=True
    report.update(violation_count=sum(errors.values()),violations=dict(errors),tokenizer='cl100k_base',chat_tokens={'min':min(tokens),'median':statistics.median(tokens),'max':max(tokens)},null_fields=dict(nulls),capture_signs=sign_report)
    here=Path(__file__).parent; sources=list(here.rglob('*.py'))
    report['source_lines']=sum(len(p.read_text(encoding='utf-8-sig').splitlines()) for p in sources)
    report['source_sha256']={str(p.relative_to(here)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    write(ROOT/'reports/pilot.json',report)
    print(json.dumps(report),flush=True)
    if errors: raise SystemExit(1)
    return report

if __name__=='__main__': audit()
