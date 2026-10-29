"""Deterministic field/row scoring; source labels are not human gold."""
from __future__ import annotations

import random
import re
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean

from .common import DEFAULT, SEED, dump, read, rows, sha, verify


def norm(value: str) -> str:
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def transaction_rows(answer: dict) -> Counter:
    grouped = defaultdict(dict)
    for key, cell in answer.items():
        match = re.fullmatch(r'(accounts\.\d+\.transactions\.\d+)\.(date|amount|description)', key)
        if match and isinstance(cell, dict):
            grouped[match[1]][match[2]] = cell.get('value')
    result = Counter()
    for prefix, row in grouped.items():
        if all(isinstance(row.get(k), str) for k in ('date','amount','description')):
            try:
                amount = Decimal(row['amount'])
                if amount.is_finite():
                    result[(prefix.split('.')[1], row['date'], amount, norm(row['description']))] += 1
            except InvalidOperation:
                pass
    return result


def roll(answer: dict) -> bool | None:
    accounts = {k.split('.')[1] for k in answer if k.startswith('accounts.')}
    checked = False
    try:
        for account in accounts:
            prefix = 'accounts.' + account + '.'
            def value(key: str) -> str:
                v = answer[prefix + key]['value']
                if not isinstance(v, str):
                    raise ValueError('missing value')
                return v
            if prefix+'opening_balance' not in answer or prefix+'closing_balance' not in answer:
                continue
            opening, closing = Decimal(value('opening_balance')), Decimal(value('closing_balance'))
            tx = [k[len(prefix):] for k in answer if k.startswith(prefix+'transactions.') and k.endswith('.amount')]
            if not tx:
                continue
            total = Decimal('0')
            for key in tx:
                sign = value(key.removesuffix('amount')+'sign')
                if sign not in ('+', '-'):
                    return None
                total += Decimal(value(key)) * (1 if sign == '+' else -1)
            checked = True
            if not all(v.is_finite() for v in (opening, closing, total)) or opening+total != closing:
                return False
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return None
    return True if checked else None


def metrics(row: dict, prediction: object) -> dict[str, float]:
    prediction = prediction if isinstance(prediction,dict) else {}
    gold = row['gold']
    valid = isinstance(prediction, dict) and set(prediction) == set(gold)
    if valid and 'answer' in gold:
        answer = prediction['answer']
        valid = (answer is None or isinstance(answer, str) or
                 isinstance(answer, dict) and all(isinstance(c, dict) and set(c)=={'value','raw','reason'}
                 and all(v is None or isinstance(v,str) for v in c.values()) for c in answer.values()))
    if 'l2' in gold:
        valid = valid and all(isinstance(prediction.get(k),str) for k in ('l2','l3'))
        return {k+'_accuracy':float(valid and prediction.get(k)==gold[k]) for k in ('l2','l3')} | {'json_valid':float(valid)}
    ga = gold['answer']
    pa = prediction.get('answer') if valid else None
    out = {'json_valid':float(valid)}
    if isinstance(ga, dict):
        pa = pa if isinstance(pa, dict) else {}
        out['field_exact'] = sum(pa.get(k)==v for k,v in ga.items()) / max(1,len(ga)+len(set(pa)-set(ga)))
        g, p = transaction_rows(ga), transaction_rows(pa)
        if g:
            matched = sum((g & p).values())
            out['row_recall'] = matched/sum(g.values())
            out['row_precision'] = matched/max(1,sum(p.values()))
        abstain = {k:v for k,v in ga.items() if v.get('value') is None and v.get('reason') in ('illegible','not_printed')}
        if abstain:
            out['abstention_correct'] = sum(pa.get(k)==v for k,v in abstain.items())/len(abstain)
        if roll(ga) is not None:
            needed = {k for k in ga if k.endswith(('.opening_balance','.closing_balance','.amount','.sign'))}
            out['balance_roll_pass'] = float(needed.issubset(pa) and roll(pa) is True)
        values = [v for v in pa.values() if isinstance(v,dict) and v.get('value') is not None]
        if values:
            # Literal normalized-value evidence; deliberately not semantic entailment.
            text = norm(row['input'])
            unsupported = sum(not isinstance(v.get('value'),str) or norm(v['value']) not in text for v in values)
            out['hallucination_rate'] = unsupported/len(values)
        else:
            out['hallucination_rate'] = 1.0
    else:
        out['field_exact'] = float(valid and prediction == gold)
        if ga is None:
            out['abstention_correct'] = out['field_exact']
        # QA/reconciliation can require calculated answers; evidence substring is inapplicable.
    return out


def interval(values: list[float], groups: list[str], iterations: int = 400) -> dict:
    by_group = defaultdict(list)
    for v,g in zip(values,groups):
        by_group[g].append(v)
    keys = sorted(by_group)
    rng = random.Random(SEED)
    draws = []
    for _ in range(iterations):
        selected = rng.choices(keys, k=len(keys))
        draws.append(mean(v for k in selected for v in by_group[k]))
    draws.sort()
    return {'value':mean(values),'ci95':[draws[int(.025*iterations)],draws[int(.975*iterations)]],
            'n':len(values),'groups':len(keys)}


def macro(items: list[tuple[dict,dict]], level: str) -> float:
    labels = {r['gold'][level] for r,p in items}
    actual = Counter(r['gold'][level] for r,p in items)
    predicted = Counter(p.get(level) for r,p in items)
    correct = Counter(r['gold'][level] for r,p in items if p.get(level)==r['gold'][level])
    return mean(2*correct[label]/max(1,actual[label]+predicted[label]) for label in labels)



def summarize(items: list[tuple[dict,dict]]) -> dict:
    buckets = defaultdict(list)
    for row,pred in items:
        for name,val in metrics(row,pred).items():
            buckets[name].append((val,row['group']))
    result = {name:interval([v for v,g in vals],[g for v,g in vals]) for name,vals in buckets.items()}
    if items and 'l2' in items[0][0]['gold']:
        groups = defaultdict(list)
        for item in items:
            groups[item[0]['group']].append(item)
        keys = sorted(groups)
        for level in ('l2','l3'):
            rng = random.Random(SEED)
            draws = sorted(macro([v for k in rng.choices(keys,k=len(keys)) for v in groups[k]],level) for _ in range(200))
            result[level+'_macro_f1'] = {'value':macro(items,level),'ci95':[draws[5],draws[195]],'n':len(items)}
    return result


def sanity(root: Path = DEFAULT) -> dict:
    verify(root)
    result = {}
    for name in ('full','core300','cat'):
        data = list(rows(root/(name+'.jsonl')))
        gs = defaultdict(list)
        es = defaultdict(list)
        for row in data:
            for k,v in metrics(row,row['gold']).items(): gs[k].append(v)
            for k,v in metrics(row,{}).items(): es[k].append(v)
        result[name] = {'gold':{k:mean(v) for k,v in gs.items()},'empty':{k:mean(v) for k,v in es.items()}}
    # Error rates invert the desired endpoint. Diagnostics may reveal source defects.
    for label, pred in [('gold',True),('empty',False)]:
        data = list(rows(root/'cat.jsonl'))
        for level in ('l2','l3'):
            result['cat'][label][level+'_macro_f1'] = macro([(r,r['gold'] if pred else {}) for r in data],level)
    result['accuracy_endpoints_pass'] = all(
        all(v == (0 if k=='hallucination_rate' else 1) for k,v in r['gold'].items())
        and all(v == (1 if k=='hallucination_rate' else 0) for k,v in r['empty'].items())
        for r in result.values() if isinstance(r,dict))
    dump(root/'sanity.json',result)
    return result


def score(root: Path = DEFAULT) -> dict:
    verify(root)
    if not (root/'sanity.json').exists(): sanity(root)
    outputs = {}
    for path in sorted((root/'runs').glob('*.jsonl')):
        if path.name.endswith('.cost.jsonl'): continue
        records = list(rows(path))
        if not records: continue
        name = records[0]['set']
        predictions = {r['id']:r for r in records}
        if len(predictions)!=len(records): raise ValueError('duplicate completed IDs')
        identity = read(path.with_suffix('.meta.json'))
        if identity['manifest_sha256'] != sha(root/'manifest.json'):
            raise ValueError('run manifest mismatch')
        data = list(rows(root/(name+'.jsonl')))
        buckets = defaultdict(list)
        for row in data:
            pred = predictions.get(row['id'],{}).get('prediction',{})
            if not isinstance(pred,dict): pred = {}
            if set(pred)!=set(row['gold']) or not metrics(row,pred)['json_valid']: pred = {}
            buckets['all'].append((row,pred))
            buckets['joint:'+'|'.join(f'{k}={v}' for k,v in sorted(row['slice'].items()))].append((row,pred))
            for k,v in row['slice'].items(): buckets[f'{k}={v}'].append((row,pred))
        outputs[path.stem] = {'model':records[0]['model'],'set':name,'completed':len(predictions),
            'total':len(data),'latency_s':mean(r['latency_s'] for r in records),
            'cost_usd':str(sum(Decimal(r['cost_usd']) for r in records)),
            'slices':{k:summarize(v) for k,v in buckets.items()}}
    dump(root/'scores.json',outputs)
    return {'scored':list(outputs)}
