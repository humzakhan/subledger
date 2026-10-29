"""CPU-only fictional v5.1 rebalance. No network, model loading or uploads.

Run with Python 3.12, transformers and jinja2; USE_TORCH=0.
Outputs are exclusively under the public fictional training root.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

os.environ['USE_TORCH'] = '0'
os.environ['USE_TF'] = '0'
os.environ['CUDA_VISIBLE_DEVICES'] = ''
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

BASE = Path('F:/projects/finance-models-data')
SOURCE = BASE / 'training/together-v51-20261029'
BENCH = BASE / 'bench/bench-v1'
OUT = BASE / 'training/v52-20261029-r4'
SEED = 20261029


def safe(path: Path) -> Path:
    resolved = path.resolve()
    if 'private' in (p.casefold() for p in resolved.parts):
        raise ValueError('private path forbidden')
    if not any(resolved.is_relative_to((BASE/p).resolve()) for p in ('synthetic','bench','training')):
        raise ValueError('input outside fictional roots')
    return resolved


def sha(path: Path) -> str:
    with safe(path).open('rb') as stream:
        h = hashlib.file_digest(stream, 'sha256')
    return h.hexdigest()


def read(path: Path) -> Any:
    return json.loads(safe(path).read_text(encoding='utf-8-sig'))


def rows(path: Path) -> list[dict]:
    with safe(path).open(encoding='utf-8-sig') as stream:
        result = []
        for line in stream:
            if len(line) > 2_000_000:
                raise ValueError('oversized row')
            result.append(json.loads(line))
        return result


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def norm(value: Any) -> str:
    import unicodedata
    text = unicodedata.normalize('NFKD', str(value)).casefold()
    return re.sub(r'[^a-z0-9]+', '', text)


def cat_components(inputs: dict, bench_rows: list[dict]) -> tuple[dict[str,str], set[str]]:
    """Union original alias/identity keys before filtering any derived views."""
    root = BASE/'synthetic/categorizer-v4.5'
    ready = read(root/'RELEASE_READY.json')
    inputs[str(root/'RELEASE_READY.json')] = sha(root/'RELEASE_READY.json')
    parent: dict[str,str] = {}

    def find(key: str) -> str:
        parent.setdefault(key,key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    fields = ('repetition_group','merchant_name','source_id','place_id','chain_id','audit_identity')
    for path in sorted((root/'data').glob('*/*.jsonl')):
        h = sha(path)
        if h != ready['shards'][path.relative_to(root/'data').as_posix()]:
            raise ValueError('categorizer identity source hash mismatch')
        inputs[str(path)] = h
        for row in rows(path):
            keys = ['id:'+row['id'], 'descriptor:'+norm(row['descriptor'])]
            keys.extend(f+':'+norm(row[f]) for f in fields if row.get(f) is not None and norm(row[f]))
            representative = find(keys[0])
            for key in keys[1:]: parent[find(key)] = representative
    descriptors = {k[11:]:find(k) for k in list(parent) if k.startswith('descriptor:')}
    blocked = set()
    for row in bench_rows:
        if 'l2' in row['gold']:
            descriptor = norm(json.loads(row['input'])['descriptor'])
            if descriptor not in descriptors: raise ValueError('unbound benchmark descriptor')
            blocked.add(descriptors[descriptor])
    return descriptors, blocked


def correlation(text: str) -> str:
    """Cat descriptors: ignore case, accents, numbers and punctuation.

    Deliberately conservative; shared descriptors are excluded even when
    amounts, dates, cities or currencies differ. Not semantic deduplication.
    """
    import unicodedata
    value = json.loads(text)
    descriptor = value['descriptor']
    normalized = unicodedata.normalize('NFKD', descriptor).casefold()
    return re.sub(r'[^a-z]+', '', normalized)


def kind(messages: list[dict]) -> str:
    answer = json.loads(messages[-1]['content'])
    if 'l2' in answer:
        return 'cat_full' if len(messages[0]['content']) > 2000 else 'cat_compact'
    question = messages[1]['content'].split('\n')[0]
    if question.startswith('What currency'): return 'qa_currency'
    if question.startswith('What is the closing'): return 'qa_closing'
    if question.startswith('Apply the signed'): return 'reconciliation'
    if question.startswith('Extract every'): return 'full_extraction'
    if question.startswith('Extract the visible account'): return 'summary'
    if question.startswith('Extract the visible continuation'): return 'continuation'
    raise ValueError('unknown question kind')


def main() -> None:
    from transformers import AutoTokenizer
    from importlib.metadata import version
    with Path(__file__).open('rb') as stream:
        build_hash = hashlib.file_digest(stream,'sha256').hexdigest()
    if OUT.exists(): raise ValueError('refuse overwrite')
    # Tokenizer artifacts only: local_files_only prohibits all downloads.
    tokenizer_dir = SOURCE / 'hf-851bf6e'
    expected = read(SOURCE / 'manifest.json')
    for name, expected_hash in expected['tokenizers']['4B'].items():
        if sha(tokenizer_dir / name) != expected_hash: raise ValueError('tokenizer hash mismatch')
    if expected['tokenizers']['4B'] != expected['tokenizers']['9B']:
        raise ValueError('4B/9B pinned tokenizer contracts differ')
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_dir, local_files_only=True)
    length_cache: dict[str, int] = {}

    def count(messages: list[dict]) -> int:
        key = digest(json.dumps(messages, ensure_ascii=False))
        if key not in length_cache:
            length_cache[key] = len(tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                add_generation_prompt=False, enable_thinking=False))
            if length_cache[key] < 10: raise ValueError('implausible chat token count')
        return length_cache[key]

    inputs = {str(SOURCE / n): sha(SOURCE / n) for n in
              ('train.jsonl', 'val.jsonl', 'source-ids.json', 'manifest.json', 'train.pilot.jsonl', 'val.pilot.jsonl')}
    for name in ('train.jsonl', 'val.jsonl', 'train.pilot.jsonl', 'val.pilot.jsonl'):
        if inputs[str(SOURCE/name)] != expected['files'][name]['sha256']:
            raise ValueError('source identity mismatch')
    if sha(SOURCE/'source-ids.json') != expected['files']['source-ids.json']['sha256']:
        raise ValueError('source sidecar identity mismatch')
    pack = read(BENCH / 'prompt.json')
    bm = read(BENCH / 'manifest.json')
    statement_table = (BASE/'synthetic/llm-v4-full/splits.json').resolve()
    source_tables = {Path(p).resolve():h for p,h in expected['inputs'].items()}
    bench_tables = {Path(p).resolve():h for p,h in bm['sources'].items()}
    if source_tables.get(statement_table) != bench_tables.get(statement_table) or statement_table not in source_tables:
        raise ValueError('benchmark/source statement namespace provenance mismatch')
    if sha(statement_table) != source_tables[statement_table]: raise ValueError('statement table hash mismatch')
    inputs[str(statement_table)] = sha(statement_table)
    for name, h in bm['files'].items():
        if sha(BENCH/name) != h: raise ValueError('bench identity mismatch')
        inputs[str(BENCH/name)] = h
    bench_rows = rows(BENCH/'full.jsonl') + rows(BENCH/'cat.jsonl') + pack['few_shot']
    bench_kinds = sorted({kind([{'content':pack['cat_system'] if 'l2' in r['gold'] else pack['system']},
                               {'content':r['input']},{'content':json.dumps(r['gold'])}]) for r in bench_rows})
    blocked_inputs = {digest(r['input']) for r in bench_rows}
    blocked_groups = {str(r['group']) for r in bench_rows if 'l2' not in r['gold']}
    blocked_cat = {correlation(r['input']) for r in bench_rows if 'l2' in r['gold']}
    components, blocked_components = cat_components(inputs, bench_rows)
    taxonomy = json.loads(pack['cat_system'].split('\n',1)[1])
    ids = read(SOURCE/'source-ids.json')
    lookup = {(r['split'], r['row']): r for r in ids}
    # freeze.py writes str(statement_id) as group for extraction benchmarks.
    # Require the corresponding integer namespace in both source contracts.
    if any(not g.isdecimal() for g in blocked_groups): raise ValueError('benchmark statement namespace')
    if any(r['statement_id'] is not None and (not isinstance(r['statement_id'], int) or isinstance(r['statement_id'],bool)) for r in ids):
        raise ValueError('source statement namespace')
    before: dict[str, Counter] = defaultdict(Counter)
    exclusions = Counter()
    pools: dict[str, dict[str, list]] = {}
    schema_system = pack['system'] + '\nOutput JSON schema: ' + json.dumps(pack['schema'])
    # Keep existing statement split groups; never resplit rows independently.
    group_sets: dict[str, set] = defaultdict(set)
    for split in ('train', 'val'):
        buckets: dict[str, list] = defaultdict(list)
        seen = set()
        source_rows = rows(SOURCE/f'{split}.jsonl')
        if len(source_rows) != sum(1 for s,_ in lookup if s == split): raise ValueError('sidecar cardinality mismatch')
        for index, row in enumerate(source_rows):
            messages = row['messages']
            if [m['role'] for m in messages] != ['system','user','assistant']:
                raise ValueError('expected one terminal assistant')
            k = kind(messages)
            if split == 'train':
                stat = before[k+'|'+digest(messages[0]['content'])[:12]]
                stat['rows'] += 1; stat['tokens'] += count(messages)
            meta = lookup[(split, index)]
            user = messages[1]['content']
            component = None
            if k.startswith('cat'):
                descriptor = norm(json.loads(user)['descriptor'])
                if descriptor not in components: raise ValueError('unbound training descriptor')
                component = components[descriptor]
            group = 'cat:'+component if component is not None else str(meta['statement_id'])
            guards = {'benchmark_input_hash': digest(user) in blocked_inputs,
                      'benchmark_statement_id': group in blocked_groups,
                      'benchmark_cat_descriptor': k.startswith('cat') and correlation(user) in blocked_cat,
                      'benchmark_cat_identity_closure': component in blocked_components}
            for guard, hit in guards.items():
                if hit: exclusions[split+'|'+guard] += 1
            if any(guards.values()): continue
            key = digest(user)
            if key in seen: exclusions[split+'|duplicate_input'] += 1; continue
            seen.add(key)
            if split == 'val' and group in group_sets['train']:
                exclusions[split+'|train_correlation'] += 1; continue
            answer = json.loads(messages[-1]['content'])
            if k.startswith('cat'):
                if set(answer) != {'l2','l3'} or any(not isinstance(v,str) for v in answer.values()):
                    raise ValueError('invalid cat schema')
                if taxonomy['l3'][answer['l3']]['l2'] != answer['l2']: raise ValueError('cat parent mismatch')
            else:
                if set(answer) != {'answer','answer_reason'}: raise ValueError('invalid answer schema')
                if k in ('qa_currency','qa_closing','reconciliation') and not isinstance(answer['answer'], (str,type(None))):
                    raise ValueError('scalar emitted map')
                if not isinstance(answer['answer_reason'], (str,type(None))): raise ValueError('invalid reason')
                if k in ('full_extraction','summary','continuation') and not isinstance(answer['answer'],dict):
                    raise ValueError('field-map task requires object')
                if isinstance(answer['answer'],dict):
                    for cell in answer['answer'].values():
                        if set(cell) != {'value','raw','reason'} or any(not isinstance(v,(str,type(None))) for v in cell.values()):
                            raise ValueError('invalid field cell')
            messages[-1]['content'] = json.dumps(answer, ensure_ascii=False, separators=(',',':'))
            if k in ('cat_full','cat_compact','qa_currency','qa_closing','reconciliation') and len(messages[-1]['content']) > 2000:
                raise ValueError('scalar/category answer too long')
            if k.startswith('cat'):
                # Full and compact are separate views of the same parent, kept in one split.
                messages[0]['content'] = pack['cat_system'] if k == 'cat_full' else messages[0]['content']
            else: messages[0]['content'] = schema_system
            buckets[k].append((messages, group, index))
            group_sets[split].add(group)
        pools[split] = buckets
    rng = random.Random(SEED)
    quotas = {'cat_full':400, 'cat_compact':4000, 'qa_currency':2400,
              'qa_closing':2400, 'reconciliation':1600, 'full_extraction':2400,
              'summary':1600, 'continuation':1600}
    val_quotas = {'cat_full':40,'cat_compact':200,'qa_currency':160,'qa_closing':160,
                  'reconciliation':100,'full_extraction':160,'summary':90,'continuation':90}
    stats = {}; provenance = []
    staging = OUT.with_name(OUT.name+'.staging')
    staging.mkdir()
    for split, targets in (('train',quotas),('val',val_quotas)):
        buckets = pools[split]
        # Source has only 300 full-prefix rows: promote distinct compact parents.
        full_count = len(buckets['cat_full'])
        promote = max(0, targets['cat_full'] - full_count)
        rng.shuffle(buckets['cat_compact'])
        for _ in range(promote):
            messages, group, index = buckets['cat_compact'].pop()
            messages[0]['content'] = pack['cat_system']
            buckets['cat_full'].append((messages,group,index))
        selected = []; table = {}
        for k, n in targets.items():
            if len(buckets[k]) < n: raise ValueError(f'insufficient {split} {k}: {len(buckets[k])} < {n}')
            sample = rng.sample(buckets[k],n)
            lengths = [count(m) for m,_,_ in sample]
            table[k] = {'rows':n,'tokens':sum(lengths),'max_tokens':max(lengths)}
            if max(lengths) > 16384: raise ValueError('sequence limit')
            selected.extend((k,*r) for r in sample)
        rng.shuffle(selected)
        with (staging/f'{split}.jsonl').open('x',encoding='utf8',newline='\n') as stream:
            for k,m,g,index in selected:
                stream.write(json.dumps({'messages':m},ensure_ascii=False)+'\n')
                provenance.append({'split':split,'source_row':index,'group_hash':digest(g),'kind':k})
        stats[split] = table
    pilot = {}
    for split in ('train','val'):
        vals = rows(SOURCE/f'{split}.pilot.jsonl')
        local = sum(count(r['messages']) for r in vals)
        remote = 2771734 if split == 'train' else 4240766
        pilot[split] = {'rows':len(vals),'local_tokens':local,'together_tokens':remote,'remote_over_local':remote/local}
    totals = {s:sum(v['tokens'] for v in table.values()) for s,table in stats.items()}
    projection = max(4, .34*(2*totals['train']+2*totals['val'])/1e6)
    calibrated = max(4, .34*sum(2*totals[s]*pilot[s]['remote_over_local'] for s in totals)/1e6)
    if max(projection,calibrated) > 25: raise ValueError('budget target exceeded')
    manifest = {'version':'v5.2','seed':SEED,'status':'LOCAL_CANDIDATE_NOT_LAUNCH_APPROVED',
        'build_script_sha256':build_hash,
        'dependencies':{p:version(p) for p in ('transformers','tokenizers','jinja2')},
        'benchmark_kinds':bench_kinds,'benchmark_cat_rows':sum('l2' in r['gold'] for r in bench_rows),
        'statement_namespace_evidence':'Identical hash-bound llm-v4-full/splits.json in source and benchmark manifests.',
        'inputs':inputs,'before':dict(before),'after':stats,'tokens':totals,'pilot_calibration':pilot,
        'exclusions':dict(exclusions),'projection_usd_each_model':projection,
        'pilot_calibrated_projection_usd_each_model':calibrated,
        'pricing_basis':'User requested USD0.34/M and USD4 minimum for both models; exact quotes deferred. Pilot remote counts from launch-review.json notes and user instruction.',
        'full_prefix_tokens_per_100_rows':len(tokenizer.encode(pack['cat_system'],add_special_tokens=False))*100,
        'config':{'n_epochs':2,'n_evals':2,'n_checkpoints':2,'learning_rate':1e-4,'lora':True,'lora_r':32,'lora_alpha':64,'lora_dropout':.05,'lora_trainable_modules':'all-linear','max_seq_length':16384,'packing':True,'batch_size':8,'gradient_accumulation_steps':1,'warmup_ratio':.03,'weight_decay':0,'max_grad_norm':1,'early_stopping_enabled':False,'train_on_inputs':'auto','training_method':'sft','random_seed':SEED,'train_vision':False},
        'limitations':['No semantic near-duplicate guarantee; original cat alias/identity connected closure, normalized descriptors and statement grouping enforced.',
            'No model evaluation or human label adjudication; inherited fictional source defects remain.',
            'Exact Together quotes deferred: no uploads authorized.',
            'Extraction system/schema matches bench but few-shot demonstrations omitted for cost.'],
        'files':{f'{s}.jsonl':sha(staging/f'{s}.jsonl') for s in ('train','val')}}
    (staging/'source-rows.json').write_text(json.dumps(provenance),encoding='utf8')
    manifest['files']['source-rows.json'] = sha(staging/'source-rows.json')
    (staging/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    with Path(__file__).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest() != build_hash: raise ValueError('builder changed during run')
    staging.rename(OUT)
    print(json.dumps(manifest,indent=2))


if __name__ == '__main__':
    main()
