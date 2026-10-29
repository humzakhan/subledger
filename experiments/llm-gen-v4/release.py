"""Frozen seed partitions and local training export; never starts generation."""
import hashlib
import json
from pathlib import Path
from collections import Counter
from random import Random
import statistics

FULL = Path('/mnt/f/projects/finance-models-data/synthetic/llm-v4-full')
SYSTEM = ('Return JSON with one canonical answer field and answer_reason. For full extraction, summary and continuation, '
          'answer is a field map; for QA/reconciliation it is the requested string or null. Use schema llm-v4-field-map-1: '
          'field paths identify account and transaction indices. Each cell has string value and exact raw literal, '
          'or null value/raw with reason not_printed or illegible. Amounts are unsigned decimal strings with a separate '
          'balance-effect sign. Use only input and explicit prior state; never recover lost values from a balance.')


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def freeze() -> None:
    FULL.mkdir(parents=True,exist_ok=True)
    path=FULL/'splits.json'
    records=[]
    for i in range(6000):
        seed=51000+i
        layout=i%12
        records.append({'id':i,'seed':seed,'layout':layout,'language':'FR' if seed%3==0 else 'EN',
                        'format': 'pdf' if i%20<8 else 'capture' if i%20<13 else 'csv',
                        'batch':i//1000,'split':'test_unseen_layout' if layout in (0,1) else None})
    remaining=[r for r in records if r['split'] is None]
    Random(20261028).shuffle(remaining)
    for j,r in enumerate(remaining): r['split']='train' if j<4000 else 'val' if j<4500 else 'test'
    plan={'version':'llm-v4-splits-1','unseen_layouts':{'0':'FR','1':'EN'},'statements':records,
          'note':'Frozen before full generation. Pilot seeds 41000..41299 excluded. Pilot review is not a holdout evaluation.'}
    if path.exists():
        if json.loads(path.read_text()) != plan: raise ValueError('refuse changing frozen splits')
    else: dump(path,plan)

def messages(ex: dict) -> list:
    answer={'answer':ex['answer'],'answer_reason':ex['answer_reason']}
    return [{'role':'system','content':SYSTEM},
            {'role':'user','content':ex['prompt']+'\nPrior state: '+json.dumps(ex['prior_state'],ensure_ascii=False)+'\n'+ex['input']},
            {'role':'assistant','content':json.dumps(answer,ensure_ascii=False,separators=(',',':'))}]

def export(root: Path=FULL) -> dict:
    import tiktoken
    enc=tiktoken.get_encoding('cl100k_base')
    plan=json.loads((root/'splits.json').read_text())
    by_id={r['id']:r for r in plan['statements']}
    output=root/'export.staging'
    output.mkdir(exist_ok=False)
    counts=Counter(); slices={k:Counter() for k in ('format','task','layout','language','split')}; tokens=[]; examples=[]
    handles={s:(output/(s+'.jsonl')).open('w',encoding='utf-8') for s in ('train','val','test','test_unseen_layout')}
    try:
        for batch in sorted((root/'batches').glob('[0-9][0-9][0-9]')):
            report=json.loads((batch/'reports/pilot.json').read_text())
            if report['violation_count'] != 0: raise ValueError('published batch failed gate')
            for line in (batch/'examples.jsonl').open(encoding='utf-8'):
                ex=json.loads(line); record=by_id[ex['statement_id']]
                row={'messages':messages(ex)}
                n=sum(len(enc.encode(m['content']))+4 for m in row['messages'])+3
                if n>8192: raise ValueError('training chat exceeds 8192 tokens')
                split=record['split']; handles[split].write(json.dumps(row,ensure_ascii=False)+'\n')
                counts[split]+=1; tokens.append(n); examples.append(ex)
                for k,v in {'format':ex['format'],'task':ex['task'],'layout':str(record['layout']),'language':record['language'],'split':split}.items(): slices[k][v]+=1
    finally:
        for h in handles.values(): h.close()
    if not tokens: raise ValueError('no completed batches')
    report={'files':{p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'examples':counts[p.stem]} for p in output.glob('*.jsonl')},
            'counts':slices,'tokenizer':'cl100k_base','tokens':{'min':min(tokens),'median':statistics.median(tokens),'max':max(tokens),'p95':sorted(tokens)[int(.95*(len(tokens)-1))],'histogram':dict(Counter(str((n//512)*512)+'-'+str((n//512+1)*512-1) for n in tokens)),'total':sum(tokens)},
            'splits_sha256':hashlib.sha256((root/'splits.json').read_bytes()).hexdigest(),'status':'pending_independent_review'}
    dump(output/'manifest.json',report)
    review_sample(root,examples)
    output.rename(root/'export')
    return report

def review_sample(root: Path, examples: list) -> None:
    rng=Random(20261029); selected=[]
    for fmt in ('pdf','capture','csv'):
        for task in ('full_extraction','summary_only','qa','reconciliation','continuation'):
            selected.extend(rng.sample([e for e in examples if e['format']==fmt and e['task']==task],2))
    content=['# Seeded full-set review sample','Seed 20261029. Thirty input/target pairs; no implementation self-grade.']
    for i,ex in enumerate(selected):
        content.extend([f'## {i+1}. {ex["statement_id"]}: {ex["format"]}, {ex["task"]}',ex['prompt'],'```text',ex['input'],'```','```json',json.dumps({'answer':ex['answer'],'answer_reason':ex['answer_reason']},ensure_ascii=False,indent=2),'```'])
    (root/'reports').mkdir(exist_ok=True)
    (root/'reports/review_sample.md').write_text('\n\n'.join(content),encoding='utf-8')

if __name__=='__main__': freeze()

