"""Deterministic field/row scoring; source labels are not human gold."""
from __future__ import annotations

import random
import re
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

from .common import DEFAULT, SEED, guard, dump, read, rows, sha, verify, select_rows, prediction_rows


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
            except ArithmeticError:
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
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
    return True if checked else None


def canonical_decimal(value: object) -> Decimal | None:
    if not isinstance(value,str) or not re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?',value):
        return None
    try:
        number = Decimal(value)
        return number if number.is_finite() else None
    except ArithmeticError:
        return None


def answer_equal(gold: object, predicted: object) -> bool:
    g, p = canonical_decimal(gold), canonical_decimal(predicted)
    return g == p if g is not None and p is not None else gold == predicted


def metrics(row: dict, prediction: object) -> dict[str, float | None]:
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
            out['hallucination_rate'] = None
    else:
        out['field_exact'] = float(valid and answer_equal(ga,pa))
        out['answer_reason_exact'] = float(valid and prediction.get('answer_reason') == gold['answer_reason'])
        if ga is None:
            out['abstention_correct'] = float(valid and prediction == gold)
        # QA/reconciliation can require calculated answers; evidence substring is inapplicable.
    return out


def interval(values: list, groups: list[str], iterations: int = 400,
             *, statistic=None, seed: int = SEED) -> dict:
    """Whole-group percentile bootstrap; optional statistic recomputes ratios.

    Undefined replicates are counted and excluded from percentiles. Identical
    groups/order/seed give identical draws for paired comparisons.
    """
    if len(values) != len(groups) or iterations < 40:
        raise ValueError('bootstrap_contract')
    statistic = statistic or mean
    by_group = defaultdict(list)
    for v, g in zip(values, groups):
        by_group[g].append(v)
    keys = sorted(by_group)
    rng = random.Random(seed)
    draws = []
    for _ in range(iterations) if keys else ():
        selected = rng.choices(keys, k=len(keys))
        value = statistic([v for k in selected for v in by_group[k]])
        if value is not None:
            draws.append(value)
    draws.sort()
    return {'value': statistic(values) if values else None,
            'ci95': [draws[int(.025*len(draws))], draws[min(len(draws)-1, int(.975*len(draws)))]] if draws else None,
            'n': len(values), 'groups': len(keys), 'iterations': iterations,
            'seed': seed, 'undefined_replicates': iterations-len(draws)}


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
            if val is not None: buckets[name].append((val,row['group']))
    result = {name:interval([v for v,g in vals],[g for v,g in vals]) for name,vals in buckets.items()}
    if items and 'answer' in items[0][0]['gold']:
        result.setdefault('hallucination_rate', {'value':None,'ci95':None,'n':0,'groups':0})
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
        data = list(rows(guard(root/(name+'.jsonl'))))
        baselines = {}
        for label in ('gold','empty','null_everywhere'):
            buckets = defaultdict(list)
            items = []
            for row in data:
                gold = row['gold']
                if label=='gold': pred = gold
                elif label=='empty': pred = {}
                elif isinstance(gold.get('answer'),dict):
                    pred = {'answer':{k:{'value':None,'raw':None,'reason':None} for k in gold['answer']},'answer_reason':None}
                else: pred = {k:None for k in gold}
                items.append((row,pred))
                for k,v in metrics(row,pred).items():
                    if v is not None: buckets[k].append(v)
            baselines[label] = {k:mean(v) for k,v in buckets.items()}
            baselines[label].setdefault('hallucination_rate',None)
            if name=='cat':
                for level in ('l2','l3'): baselines[label][level+'_macro_f1'] = macro(items,level)
        result[name] = baselines
    result['accuracy_endpoints_pass'] = all(
        all(v is None or v == (0 if k=='hallucination_rate' else 1) for k,v in r['gold'].items())
        and all(v is None or v == 0 for k,v in r['empty'].items())
        for r in result.values())
    dump(guard(root/'sanity.json'),result)
    return result


def _token_stats(records: list[dict], field: str) -> dict:
    values = sorted(r[field] for r in records if isinstance(r.get(field), int)
                    and not isinstance(r[field], bool) and r[field] >= 0)
    return {'known_examples': len(values), 'missing_examples': len(records) - len(values),
            'total': sum(values), 'mean': mean(values) if values else None,
            'median': median(values) if values else None,
            'p95': values[(95 * len(values) + 99) // 100 - 1] if values else None,
            'min': min(values) if values else None, 'max': max(values) if values else None}


def score(root: Path = DEFAULT) -> dict:
    verify(root)
    if not (root/'sanity.json').exists(): sanity(root)
    outputs = {}
    for path in sorted(guard(root/'runs').glob('*.jsonl')):
        path = guard(path)
        if path.name.endswith('.cost.jsonl'): continue
        records = list(prediction_rows(path))
        if not records: continue
        name = records[0]['set']
        predictions = {r['id']:r for r in records}
        # Last attempt wins when --retry-errors appends a replacement.
        successful_ids = [r['id'] for r in records if not r.get('error')]
        if len(successful_ids)!=len(set(successful_ids)): raise ValueError('duplicate successful IDs')
        identity = read(guard(path.with_suffix('.meta.json')))
        if identity['manifest_sha256'] != sha(root/'manifest.json'):
            raise ValueError('run manifest mismatch')
        data, selection = select_rows(root, name, identity.get('config', {}))
        if not set(predictions) <= {row['id'] for row in data}:
            raise ValueError('predictions contain IDs outside the recorded subset')
        views = [(path.stem, name, records, data, selection)]
        if name=='full' and records[0]['model'] in ('qwen3.5-4b-instruct','qwen3.5-9b-instruct','qwen3.5-4b-ft','qwen3.5-9b-ft'):
            core, core_selection = select_rows(root, 'core300', {})
            full_by_id = {row['id']:row for row in data}
            if any(row['id'] not in full_by_id or any(row[k]!=full_by_id[row['id']][k] for k in ('input','gold','slice','group')) for row in core):
                raise ValueError('core300 is not an identical subset of the full source run')
            core_ids = {row['id'] for row in core}
            reused = [record for record in records if record['id'] in core_ids]
            if reused:
                views.append((records[0]['model']+'-core300-matched','core300',reused,core,{**core_selection,'label':'core300 (matched from full)'}))
        for result_key, name, records, data, selection in views:
            predictions = {record['id']:record for record in records}
            buckets = defaultdict(list)
            for row in data:
                pred = predictions.get(row['id'],{}).get('prediction',{})
                if not isinstance(pred,dict): pred = {}
                if set(pred)!=set(row['gold']) or not metrics(row,pred)['json_valid']: pred = {}
                buckets['all'].append((row,pred))
                buckets['joint:'+'|'.join(f'{k}={v}' for k,v in sorted(row['slice'].items()))].append((row,pred))
                for k,v in row['slice'].items(): buckets[f'{k}={v}'].append((row,pred))
            slices = {k:summarize(v) for k,v in buckets.items()}
            for label,items in buckets.items():
                for metric in ('strict_json_valid','extracted_json_valid'):
                    slices[label][metric] = interval([float(predictions.get(r['id'],{}).get(metric,False)) for r,p in items], [r['group'] for r,p in items])
            split_values = [slices[k]['field_exact']['value'] for k in ('split=test','split=test_unseen_layout') if k in slices]
            outputs[result_key] = {'model':records[0]['model'],'set':name,'completed':sum(not r.get('error') for r in predictions.values()),
                'errors':sum(bool(r.get('error')) for r in predictions.values()),
                'headline_split_macro':mean(split_values) if len(split_values)==2 else None,
                'headline_split_macro_interval':headline_interval(buckets['all']) if name!='cat' else None,
                'headline_cat_l3_interval':slices['all'].get('l3_accuracy') if name=='cat' else None,
                'total':len(data), **selection, 'latency_s':sum(r['latency_s'] for r in records)/len(predictions),
                'token_usage': {field: _token_stats(list(predictions.values()), field)
                                for field in ('tokens_in', 'tokens_out', 'cached_tokens', 'cache_write_tokens', 'reasoning_tokens')},
                'cost_usd':str(sum((Decimal(a['cost_usd']) for r in records for a in r.get('attempts', []) if a.get('cost_usd') is not None), Decimal(0))),
                'unknown_cost_examples':sum(r.get('cost_usd') is None for r in records),
                'slices':slices}
            if result_key!=path.stem:
                outputs[result_key]['source_run'] = path.stem
                outputs[result_key]['derived_from'] = {'run':path.stem,'prediction_sha256':sha(path),
                    'selection_sha256':sha(root/'core300.jsonl'),'method':'filter existing full predictions by frozen core300 IDs','new_inference':False}
    dump(guard(root/'scores.json'),outputs)
    return {'scored':list(outputs)}


def headline_interval(items: list[tuple[dict,dict]]) -> dict:
    """Equal split macro, resampling whole statements jointly across splits."""
    groups = defaultdict(list)
    for row,pred in items:
        if row['slice'].get('split') in ('test','test_unseen_layout'):
            groups[row['group']].append((row['slice']['split'],metrics(row,pred)['field_exact']))
    def value(selected: list[str]) -> float | None:
        buckets = defaultdict(list)
        for key in selected:
            for split,v in groups[key]: buckets[split].append(v)
        return mean(mean(buckets[s]) for s in ('test','test_unseen_layout')) if len(buckets)==2 else None
    keys = sorted(groups)
    rng = random.Random(SEED)
    draws = [value(rng.choices(keys,k=len(keys))) for _ in range(400)] if keys else []
    valid = sorted(v for v in draws if v is not None)
    return {'value':value(keys),'ci95':[valid[10],valid[390]] if len(valid)==400 else None,
            'groups':len(keys),'iterations':400,'seed':SEED}
