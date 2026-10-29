"""Deterministic relabeling exclusively from each serialized model input."""
from __future__ import annotations
import csv
import io
import json
import re
from copy import deepcopy
from v33_evidence import numeric_date, CURRENCIES

LINE = re.compile(r'^\[(p\d+l\d+)\] (.*)$', re.M)
DATE = re.compile(r'\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}[- ](?:[A-Za-zéû]+)[- ]\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4})\b', re.I)

def relabel(example: dict) -> tuple[dict, int]:
    row = deepcopy(example)
    user = next(m['content'] for m in row['messages'] if m['role'] == 'user')
    message = next(m for m in row['messages'] if m['role'] == 'assistant')
    target = json.loads(message['content'])
    before = json.dumps(target, sort_keys=True)
    lines = dict(LINE.findall(user))
    state_match = re.search(r'<state>(.*?)</state>', user, re.S)
    state = json.loads(state_match[1]) if state_match else {}
    conventions = set()
    for a, b in re.findall(r'(\d{1,2})/(\d{1,2})/\d{4}', user):
        if int(a) > 12: conventions.add('DMY')
        if int(b) > 12: conventions.add('MDY')
    convention = next(iter(conventions)) if len(conventions) == 1 else state.get('date_convention')
    currencies = {code: [ref for ref, text in lines.items() if re.search(pattern,text,re.I)] for code, pattern in CURRENCIES.items()}
    codes = [code for code, refs in currencies.items() if refs]
    if target['metadata'].get('currency') is None and len(codes) == 1:
        target['metadata']['currency'] = codes[0]
        target['metadata']['evidence_refs'] = sorted(set(target['metadata'].get('evidence_refs',[]) + currencies[codes[0]][:1]))
    # Metadata values must be complete printed lines, with no tagline joining.
    metadata = target['metadata']
    for key, pattern in [('institution',r'^(?:BANQUE |BANK |.*\bBANK$|FICTIVA EXAMPLE CREDIT CARD$)'),
                         ('product',r'^(?:.*(?:ACCOUNT STATEMENT|CREDIT CARD STATEMENT|RELEV[E?] DE COMPTE)|FICTIVA EXAMPLE CREDIT CARD)$')]:
        matches = [(ref,text.strip()) for ref,text in lines.items() if re.search(pattern,text.strip(),re.I)]
        values = {text for _,text in matches}
        if metadata.get(key) is None and len(values) == 1:
            metadata[key] = matches[0][1]
            metadata['evidence_refs'] = sorted(set(metadata.get('evidence_refs',[]) + [matches[0][0]]))
    for ref,text in lines.items():
        if re.search(r'period|p[e?]riode|statement period',text,re.I):
            dates = DATE.findall(text)
            if len(dates) == 2:
                values = [numeric_date(raw,convention) for raw in dates]
                if all(values):
                    for key,value in zip(('period_start','period_end'),values):
                        if metadata.get(key) is None: metadata[key] = value
                    metadata['evidence_refs'] = sorted(set(metadata.get('evidence_refs',[]) + [ref]))
    header = next((text for text in lines.values() if 'post_date' in text or 'Date comptable' in text), None)
    lookup = {}
    if header:
        delimiter = max(',;\t|',key=header.count)
        columns = next(csv.reader([header], delimiter=delimiter))
        for ref,text in lines.items():
            cells = next(csv.reader([text],delimiter=delimiter))
            if len(cells) == len(columns) and cells != columns:
                lookup[ref] = dict(zip(columns,cells))
    for txn in target.get('transactions') or []:
        refs = txn['evidence_refs']
        texts = [lines[ref] for ref in refs if ref in lines]
        cells = next((lookup[ref] for ref in refs if ref in lookup),{})
        for key, names in [('posting_date',('post_date','Date comptable')),('transaction_date',('trans_date','Date opération'))]:
            raw = next((cells[name] for name in names if name in cells),None)
            if raw:
                resolved = numeric_date(raw,convention)
                if resolved:
                    txn[key] = resolved
        # Non-CSV: preserve the distinction between posting and transaction columns.
        # A sole printed date resolves transaction date only; no posting-date invention.
        if not cells and txn.get('transaction_date') is None:
            tokens = DATE.findall(' '.join(texts))
            if len(tokens) == 1:
                resolved = numeric_date(tokens[0],convention)
                if resolved and txn.get('posting_date') is None: txn['posting_date'] = resolved
        if txn.get('account') is None:
            txn['account'] = cells.get('account') or cells.get('Compte') or state.get('account_section')
        if txn.get('currency') is None:
            txn['currency'] = cells.get('currency') or cells.get('Devise') or (codes[0] if len(codes) == 1 else None)
    # Prune only reasons whose fields are now resolved; retain task-level abstentions.
    def resolved(path: str) -> bool:
        keys = re.findall(r'[^.\[\]]+',path)
        value = target
        try:
            for key in keys:
                value = value[int(key)] if isinstance(value,list) else value[key]
            return value is not None
        except (KeyError,IndexError,ValueError,TypeError):
            return False
    target['unresolved'] = [item for item in target.get('unresolved',[]) if not resolved(item['field'])]
    message['content'] = json.dumps(target,ensure_ascii=False,separators=(',',':'))
    return row, int(before != json.dumps(target,sort_keys=True))
