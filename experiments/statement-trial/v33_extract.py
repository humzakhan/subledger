"""Local deterministic statement extraction. Never print content or exception messages.

Private artifacts contain verbatim evidence. Console output is an allowlisted
count/ID channel. Only work files are processed unless --split holdout is explicit.
No network, OCR, or model calls. Coordinates: PDF points, top-left, pages 1-based.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
import sys
import unicodedata
import warnings
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any

VERSION = 'v32-fictional-layout-extractor-1'
ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
MAX_BYTES = 80 * 1024 * 1024
MAX_PAGES = 100
MAX_WORDS = 500000
MAX_CSV_ROWS = 100000
MONTHS = {name: i for i, names in enumerate((
    ('jan', 'january', 'janv', 'janvier'), ('feb', 'february', 'fev', 'fevr', 'fevrier'),
    ('mar', 'march', 'mars'), ('apr', 'april', 'avr', 'avril'), ('may', 'mai'),
    ('jun', 'june', 'juin'), ('jul', 'july', 'juil', 'juillet'), ('aug', 'august', 'aout'),
    ('sep', 'sept', 'september', 'septembre'), ('oct', 'october', 'octobre'),
    ('nov', 'november', 'novembre'), ('dec', 'december', 'decembre')), 1) for name in names}
MONEY = re.compile(r'^[+−–-]?\(?\$?\s*\d[\d, .\u00a0\u202f]*[.,]\d{2}\)?(?:\s*(?:CR|DR|[−-]))?$', re.I)
DATE_TOKEN = re.compile(r'(?:\d{1,2}[- /]?[A-Za-zÀ-ÿ]{3,10}[- /]?\d{0,4}|[A-Za-zÀ-ÿ]{3,10}\.?\s*\d{1,2}(?:,?\s*\d{4})?)', re.I)
SUMMARY_FIELDS = ('previous_balance', 'opening_balance', 'payments', 'credits', 'payments_and_credits',
                  'purchases', 'cash_advances', 'adjustments', 'interest', 'fees', 'closing_balance',
                  'credit_limit', 'available_credit', 'cash_advance_limit', 'cash_advance_available',
                  'minimum_payment', 'due_date', 'interest_rate', 'rewards', 'points', 'other_summary')


def fold(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))


def money(raw: str) -> str:
    """Decimal from the original string; explicit EN/FR grouping, no float path."""
    s = raw.strip().replace('−', '-').replace('–', '-')
    if not re.fullmatch(r'[+-]?\s*\(?\s*[$€£]?\s*[+-]?\s*\d[\d,.\s\u00a0\u202f]*%?\s*\)?\s*(?:CR|DR|[-+])?', s, re.I):
        raise ValueError('amount_parse')
    if ('(' in s) != (')' in s):
        raise ValueError('amount_parentheses')
    neg = '-' in s or s.upper().endswith('CR') or ('(' in s and ')' in s)
    s = re.sub(r'(?:CR|DR)$', '', s, flags=re.I)
    s = re.sub(r'[$€£%()+\-\s\u00a0\u202f]', '', s)
    if not re.fullmatch(r'\d[\d.,]*', s):
        raise ValueError('amount_parse')
    if ',' in s and '.' in s:
        decimal = ',' if s.rfind(',') > s.rfind('.') else '.'
        grouping = '.' if decimal == ',' else ','
        left, right = s.rsplit(decimal, 1)
        if grouping in left and not re.fullmatch(r'\d{1,3}(?:' + re.escape(grouping) + r'\d{3})+', left):
            raise ValueError('amount_grouping')
        s = left.replace(grouping, '') + '.' + right
    elif ',' in s:
        # Two decimal places means FR decimal; a three-digit group is EN grouping.
        if len(s.rsplit(',', 1)[1]) == 2:
            left, right = s.rsplit(',', 1)
            if ',' in left:
                raise ValueError('amount_ambiguous')
            s = left + '.' + right
        elif re.fullmatch(r'\d{1,3}(?:,\d{3})+', s):
            s = s.replace(',', '')
        else:
            raise ValueError('amount_ambiguous')
    if s.count('.') > 1:
        raise ValueError('amount_ambiguous')
    with localcontext() as ctx:
        ctx.prec = 50
        value = Decimal(s)
        return format(value.copy_negate() if neg else value, 'f')


def parse_date(raw: str, start: str | None, end: str | None, tolerance: int = 7) -> str | None:
    s = fold(raw).replace('*', '').strip().replace('.', '')
    # ISO is unambiguous; numeric slash dates in reward details are not assumed.
    try:
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
            return date.fromisoformat(s).isoformat()
    except ValueError:
        return None
    m = re.fullmatch(r'(\d{1,2})[\s-]*([a-z]+)[\s,-]*(\d{4})?', s)
    if m:
        day, month, year = m.group(1), MONTHS.get(m.group(2)), m.group(3)
    else:
        m = re.fullmatch(r'([a-z]+)[\s-]*(\d{1,2})[\s,-]*(\d{4})?', s)
        if not m:
            return None
        month, day, year = MONTHS.get(m.group(1)), m.group(2), m.group(3)
    if not month:
        return None
    if year:
        try:
            return date(int(year), month, int(day)).isoformat()
        except ValueError:
            return None
    if not start or not end:
        return None
    lo, hi = date.fromisoformat(start), date.fromisoformat(end)
    candidates = []
    for y in range(lo.year - 1, hi.year + 2):
        try:
            d = date(y, month, int(day))
            if lo - timedelta(days=tolerance) <= d <= hi + timedelta(days=tolerance):
                candidates.append(d)
        except ValueError:
            continue
    return candidates[0].isoformat() if len(candidates) == 1 else None


def text(words: list[dict[str, Any]]) -> str:
    return ' '.join(w['text'] for w in sorted(words, key=lambda w: w['x0']))


def bbox(words: list[dict[str, Any]]) -> list[float] | None:
    if not words:
        return None
    return [min(w['x0'] for w in words), min(w['top'] for w in words),
            max(w['x1'] for w in words), max(w['bottom'] for w in words)]


def lines(words: list[dict[str, Any]], tolerance: float = 2.2) -> list[list[dict[str, Any]]]:
    result: list[list[dict[str, Any]]] = []
    for w in sorted(words, key=lambda w: (w.get('page', 0), w['top'], w['x0'])):
        target = next((line for line in reversed(result[-5:]) if line[0].get('page') == w.get('page') and abs(line[0]['top'] - w['top']) <= tolerance), None)
        if target is None:
            result.append([w])
        else:
            target.append(w)
    return [sorted(line, key=lambda w: w['x0']) for line in result]


def evidence(words: list[dict[str, Any]]) -> dict[str, Any]:
    return {'page': words[0]['page'] if words else None, 'bbox': bbox(words),
            'word_ids': [w['id'] for w in words]}


def load_manifest(root: Path) -> list[dict[str, Any]]:
    records = [json.loads(line) for line in (root / 'manifest.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(records) > 1000 or len({r['id'] for r in records}) != len(records):
        raise ValueError('manifest_count')
    for r in records:
        if not re.fullmatch('[0-9a-f]{12}', r['id']) or r.get('split') not in {'work', 'holdout'}:
            raise ValueError('manifest_contract')
        if r['bank'] not in {'amex', 'tangerine'} or r['account'] not in {'credit-card', 'chequing'}:
            raise ValueError('manifest_account')
    return records


def input_path(root: Path, r: dict[str, Any]) -> Path:
    path = (root / r['raw_path']).resolve()
    if not path.is_relative_to((root / 'raw').resolve()) or path.stat().st_size > MAX_BYTES:
        raise ValueError('input_boundary')
    return path


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read_pdf(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    import pdfplumber
    all_words, pages = [], []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ValueError('page_limit')
        for n, pg in enumerate(pdf.pages, 1):
            ws = pg.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False)
            for i, w in enumerate(ws):
                all_words.append({'id': f'p{n}w{i}', 'page': n, 'text': w['text'],
                                  **{k: w[k] for k in ('x0', 'x1', 'top', 'bottom', 'fontname', 'size')}})
            pages.append({'page': n, 'width': pg.width, 'height': pg.height, 'word_count': len(ws)})
            pg.close()
            if len(all_words) > MAX_WORDS:
                raise ValueError('word_limit')
    return all_words, pages


def base(r: dict[str, Any], parser: str) -> dict[str, Any]:
    return {'schema': 'real-statement-1', 'parser': parser, 'parser_version': VERSION, 'id': r['id'],
            'parser_source_sha256': digest(Path(__file__)),
            'input_sha256': r['sha256'], 'split': r['split'], 'bank': r['bank'], 'account': r['account'],
            'statement': {'institution': 'FICTIVA',
                          'product': r['account'], 'statement_date': r.get('statement_date') or r.get('cycle_close'),
                          'period_start': r.get('period_start'), 'period_end': r.get('period_end'),
                          'account_number': None, 'currency': None, 'page_count': r.get('pages'),
                          'currency_raw': None, 'currency_status': 'unresolved',
                          'field_evidence': {}, 'metadata_source': 'manifest'},
            'summary': [], 'transactions': [], 'account_sections': [], 'other_text': [],
            'evidence': {'coordinate_system': 'pdf-points-top-left', 'pages': [], 'words': []},
            'issues': []}


def summary_field(label: str) -> str:
    s = fold(label)
    rules = [('payments_and_credits', r'payments?\s*&\s*other credits'),
             ('previous_balance', r'previous balance'), ('opening_balance', r'opening balance'),
             ('closing_balance', r'(?:new|closing) balance'), ('minimum_payment', r'minimum.*(?:payment|due)|minimum due'),
             ('cash_advance_available', r'cash advance available|available cash limit'), ('cash_advance_limit', r'cash advance limit'),
             ('available_credit', r'(?:available.*credit|credit available|available credit)'),
             ('credit_limit', r'credit limit'), ('cash_advances', r'funds advance|cash advance|credit advance'),
             ('rewards', r'reward|money.back'), ('points', r'point'), ('interest_rate', r'rate'),
             ('interest', r'interest'), ('fees', r'fee'), ('payments', r'payment'), ('credits', r'credit'),
             ('purchases', r'purchase|transaction'), ('adjustments', r'adjustment|other charge')]
    return next((field for field, pattern in rules if re.search(pattern, s)), 'other_summary')


def add_summary(out: dict[str, Any], ws: list[dict[str, Any]], field: str | None = None,
                value_ws: list[dict[str, Any]] | None = None, section: str | None = None) -> None:
    if not ws:
        return
    amounts = value_ws if value_ws is not None else [w for w in ws if MONEY.fullmatch(w['text']) or re.fullmatch(r'[\d,.]+%', w['text'])]
    if not amounts:
        return
    amount_ids = {w['id'] for w in amounts}
    label = ' '.join(text(part) for part in lines([w for w in ws if w['id'] not in amount_ids]))
    for value in amounts:
        raw = value['text']
        try:
            parsed = money(raw)
        except (ValueError, InvalidOperation):
            parsed = None
        out['summary'].append({'field': 'annual_interest_rate' if (field or summary_field(label)) == 'interest_rate' else field or summary_field(label), 'label': label, 'raw': raw,
                               'value': parsed, 'unit': 'percent' if '%' in raw else 'amount',
                               'rate_type': 'annual' if (field or summary_field(label)) == 'interest_rate' else None,
                               'section': section, 'value_evidence': evidence([value]), **evidence(ws)})


def tx_kind(description: str, amount: str | None) -> str:
    s = fold(description)
    if re.match(r'purchase interest|interest\b|debit interest', s):
        return 'interest'
    if re.match(r'(?:annual |monthly |membership |overlimit |late )?fee\b|card fee', s):
        return 'fees'
    # Some bank exports attach a numeric posting reference without a space.
    if re.match(r'(?:payment|paiement|online card payment)(?:\b|(?=\d))', s):
        return 'payments'
    if re.match(r'money.back reward|pay (?:balance|payment) with points', s):
        return 'rewards'
    if amount and Decimal(amount) < 0:
        return 'credits'
    return 'purchases'


def make_tx(out: dict[str, Any], ws: list[dict[str, Any]], dw: list[dict[str, Any]],
            tw: list[dict[str, Any]], pw: list[dict[str, Any]], aw: list[dict[str, Any]],
            section: str | None = None, signed: str | None = None, convention: str = 'card-debit-positive-credit-negative') -> dict[str, Any]:
    st = out['statement']
    raw_amount = text(aw)
    try:
        parsed = money(raw_amount)
    except (ValueError, InvalidOperation):
        parsed = None
    desc_lines = [{'text': text(line), **evidence(line)} for line in lines(dw)]
    description = '\n'.join(line['text'] for line in desc_lines)
    row = {'transaction_date': parse_date(text(tw), st['period_start'], st['period_end']),
           'posting_date': parse_date(text(pw), st['period_start'], st['period_end']) if pw else None,
           'raw_transaction_date': text(tw), 'raw_posting_date': text(pw) if pw else None,
           'description': ' '.join(line['text'] for line in desc_lines), 'lines': desc_lines,
           'raw_amount': raw_amount, 'amount': signed if signed is not None else parsed,
           'sign_convention': convention, 'currency': st['currency'], 'foreign_currency': [],
           'section': section, 'row_index': len(out['transactions']), 'kind': tx_kind(description, parsed),
           'amount_evidence': evidence(aw), 'date_evidence': evidence(tw + pw), **evidence(ws)}
    # Preserve printed original currency/rate; never infer exchange rates from arithmetic.
    for line in desc_lines:
        m = re.search(r'([A-Za-z .]+?)\s*([+−-]?\d[\d,]*\.\d{2})\s*@\s*(\d+\.\d+)', line['text'])
        if m:
            currency_raw = m.group(1).strip()
            code = {'united states dollar': 'USD', 'united states dollars': 'USD', 'us dollars': 'USD',
                    'euro': 'EUR', 'euros': 'EUR', 'pound sterling': 'GBP'}.get(fold(currency_raw))
            row['foreign_currency'].append({'raw': line['text'], 'currency_raw': currency_raw, 'currency': code,
                                            'raw_amount': m.group(2), 'amount': money(m.group(2)),
                                            'raw_rate': m.group(3), 'rate': format(Decimal(m.group(3)), 'f'),
                                            'page': line['page'], 'bbox': line['bbox']})
    out['transactions'].append(row)
    return row


def claim(out: dict[str, Any], ws: list[dict[str, Any]], owner: str) -> None:
    for w in ws:
        if w.get('owner') is None:
            w['owner'] = owner


def classify_other(ws: list[dict[str, Any]], height: float) -> str:
    s = fold(text(ws))
    if ws[0]['top'] < 140:
        return 'header'
    if ws[0]['top'] > height - 50:
        return 'footer'
    if re.search(r'privacy|agreement|calculation|interest is|billing errors|terms|conditions|liability', s):
        return 'legal'
    if re.search(r'apt\b|\brue\b|\bstreet\b|\bmontreal\b|\bqc\b|\bpostal\b', s):
        return 'address'
    if re.search(r'offer|enjoy|earn|reward|membership|learn|visit|grocery', s):
        return 'marketing'
    if re.search(r'please|important|notice|contact|payment|pay\b', s):
        return 'notice'
    return 'other'


def finish(out: dict[str, Any], words: list[dict[str, Any]], pages: list[dict[str, Any]]) -> dict[str, Any]:
    # Capture all remaining words verbatim as geometric line fragments. No discard filter.
    for pg in pages:
        residual = [w for w in words if w['page'] == pg['page'] and w.get('owner') is None]
        for line in lines(residual):
            fragments: list[list[dict[str, Any]]] = [[]]
            for w in line:
                if fragments[-1] and w['x0'] - fragments[-1][-1]['x1'] > 55:
                    fragments.append([])
                fragments[-1].append(w)
            for block in fragments:
                idx = len(out['other_text'])
                out['other_text'].append({'text': text(block), 'type': classify_other(block, pg['height']), **evidence(block)})
                claim(out, block, f'other_text:{idx}')
    out['evidence']['pages'] = pages
    out['evidence']['words'] = words
    out['statement']['page_count'] = len(pages)
    out['statement']['unresolved_fields'] = [field for field in ('account_number', 'currency') if out['statement'][field] is None]
    return out


def statement_field(out: dict[str, Any], field: str, value: Any, ws: list[dict[str, Any]]) -> None:
    out['statement'][field] = value
    out['statement']['field_evidence'][field] = {'raw': text(ws), **evidence(ws)}
    claim(out, ws, f'statement:{field}')


def common_metadata(out: dict[str, Any], words: list[dict[str, Any]], parser: str) -> None:
    st = out['statement']
    first = [w for w in words if w['page'] == 1]
    if parser == 'amex_cc_pdf':
        header = [w for w in first if 132 <= w['top'] <= 145]
        account = [w for w in header if 270 <= w['x0'] < 393]
        opening = [w for w in header if 393 <= w['x0'] < 465]
        closing = [w for w in header if w['x0'] >= 465]
        if account:
            statement_field(out, 'account_number', text(account), account)
        for field, ws in [('period_start', opening), ('period_end', closing), ('statement_date', closing)]:
            value = parse_date(text(ws), st['period_start'], st['period_end'])
            if value:
                statement_field(out, field, value, ws)
                if field in ('period_start','period_end'):st[field+'_raw']=text(ws)
        product = [w for w in first if w['x0'] < 410 and w['top'] < 52]
        if product:
            statement_field(out, 'product', ' '.join(text(l) for l in lines(product)), product)
    elif parser == 'tangerine_cc_pdf':
        for line in lines(first):
            right = [w for w in line if w['x0'] >= 386]
            s = text(right)
            if re.match(r'Account number', s, re.I) and st['account_number'] is None:
                values = [w for w in right if w['x0'] >= 490]
                statement_field(out, 'account_number', text(values), values)
            if 292 < line[0]['top'] < 315 and right:
                values = [w for w in right if w['x0'] >= 490]
                ds = text(values)
                m = re.fullmatch(r'(.+?)\s+to\s+(.+)', ds, re.I)
                if m:
                    closing = parse_date(m.group(2), st['period_start'], st['period_end'])
                    opening = parse_date(m.group(1), st['period_start'], st['period_end'])
                    if closing:
                        statement_field(out, 'period_end', closing, values)
                        st['period_end_raw']=m.group(2)
                        statement_field(out, 'statement_date', closing, values)
                    if opening:
                        statement_field(out, 'period_start', opening, values)
                        st['period_start_raw']=m.group(1)
        product_words = [w for w in first if 315 <= w['top'] <= 347 and w['x0'] < 380]
        # Keep the printed product sentence as evidence while the normalized
        # product category stays in the top-level account field.
        if product_words:
            statement_field(out, 'product', ' '.join(text(part) for part in lines(product_words)), product_words)
    elif parser == 'tangerine_chq_pdf':
        product_words=[w for w in first if 370 < w['top'] < 385 and w['x0'] < 250]
        if product_words:statement_field(out,'product',text(product_words),product_words)
        period_words = [w for w in first if 167 < w['top'] < 180 and w['x0'] > 380]
        m = re.fullmatch(r'(.+?)\s+to\s+(.+)', text(period_words), re.I)
        if m:
            for field, raw in [('period_start', m.group(1)), ('period_end', m.group(2)), ('statement_date', m.group(2))]:
                value = parse_date(raw, st['period_start'], st['period_end'])
                if value:
                    statement_field(out, field, value, period_words)
                    if field in ('period_start','period_end'):st[field+'_raw']=raw
    # Explicit textual currency evidence only. '$' alone remains unresolved.
    for line in lines(words):
        s = fold(text(line))
        if 'canadian dollars' in s or 'canadian dollar' in s or re.search(r'\bcad\b', s):
            statement_field(out, 'currency', 'CAD', line)
            st['currency_raw'] = text(line)
            st['currency_status'] = 'explicit_text'
            break
    if st['currency'] is None:
        symbol = next((w for w in words if '$' in w['text']), None)
        if symbol:
            st['currency_raw'] = '$'
            st['currency_status'] = 'unresolved_dollar_symbol'
            st['field_evidence']['currency'] = {'raw': symbol['text'], **evidence([symbol])}


def amex_cc_pdf(r: dict[str, Any], words: list[dict[str, Any]], pages: list[dict[str, Any]]) -> dict[str, Any]:
    out = base(r, 'amex_cc_pdf')
    common_metadata(out, words, 'amex_cc_pdf')
    section = None
    current = None
    for pg in pages:
        ws = [w for w in words if w['page'] == pg['page']]
        ls = lines(ws)
        table = any('Transaction' in text(line) and 'Posting' in text(line) and line[0]['top'] < 195 for line in ls)
        if table:
            for line in ls:
                y = line[0]['top']
                if y < 190:
                    continue
                tw = [w for w in line if w['x0'] < 55]
                pw = [w for w in line if 55 <= w['x0'] < 94]
                aw = [w for w in line if w['x0'] > 460 and MONEY.fullmatch(w['text'])]
                dw = [w for w in line if 94 <= w['x0'] < 460]
                txdate = parse_date(text(tw), out['statement']['period_start'], out['statement']['period_end'])
                if txdate and aw:
                    current = make_tx(out, line, dw, tw, pw, aw, section)
                    # Merchant refunds in the purchase section reduce purchases;
                    # the separate other-activity section supplies summary credits.
                    if current['kind'] == 'credits' and section and re.match(r'New Transactions', section, re.I):
                        current['kind'] = 'purchases'
                    claim(out, line, f'transactions:{current["row_index"]}')
                elif tw:
                    current = None
                    if re.search(r'new (?:transactions|payments)|other activity|cardmember', text(line), re.I):
                        section = text(line)
                elif current and dw and not aw and min(w['x0'] for w in line) >= 94:
                    # Continuations are always confined to the description column.
                    current['lines'].append({'text': text(dw), **evidence(dw)})
                    current['description'] = ' '.join(item['text'] for item in current['lines'])
                    current['word_ids'].extend(w['id'] for w in dw)
                    old = current['bbox']
                    box = bbox(dw)
                    if current['page'] == pg['page']:
                        current['bbox'] = [min(old[0], box[0]), min(old[1], box[1]), max(old[2], box[2]), max(old[3], box[3])]
                    else:
                        current.setdefault('continuation_fragments', []).append(evidence(dw))
                    claim(out, dw, f'transactions:{current["row_index"]}')
                    # The row builder handles FX for initial lines; continuations use the same grammar.
                    m = re.search(r'([A-Za-z .]+?)\s*(\d[\d,]*\.\d{2})\s*@\s*(\d+\.\d+)', text(dw))
                    if m:
                        raw_currency = m.group(1).strip()
                        code = {'united states dollar': 'USD', 'united states dollars': 'USD',
                                'euro': 'EUR', 'euros': 'EUR'}.get(fold(raw_currency))
                        current['foreign_currency'].append({'raw': text(dw), 'currency_raw': raw_currency,
                            'currency': code, 'raw_amount': m.group(2), 'amount': money(m.group(2)),
                            'raw_rate': m.group(3), 'rate': format(Decimal(m.group(3)), 'f'), **evidence(dw)})
        else:
            current = None
        # Primary summary: two independent columns; never mix values across them.
        if pg['page'] == 1:
            for line in ls:
                y = line[0]['top']
                if 155 <= y < 275:
                    for lo, hi in [(0, 270), (275, 550)]:
                        part = [w for w in line if lo <= w['x0'] < hi]
                        before = len(out['summary'])
                        add_summary(out, part)
                        if len(out['summary']) > before:
                            claim(out, part, f'summary:{before}')
                            # Due date is embedded in the minimum-payment label.
                            if out['summary'][before]['field'] == 'minimum_payment':
                                date_ws = [w for w in part if 115 <= w['x0'] < 200]
                                due = parse_date(text(date_ws), out['statement']['period_end'],
                                                 (date.fromisoformat(out['statement']['period_end']) + timedelta(days=50)).isoformat())
                                if due:
                                    out['summary'].append({'field': 'due_date', 'label': 'Payment due date',
                                        'raw': text(date_ws), 'value': None, 'date': due, **evidence(date_ws)})
                if 540 < y < 580:
                    remittance = [w for w in line if w['x0'] >= 350]
                    before = len(out['summary'])
                    add_summary(out, remittance)
                    if len(out['summary']) > before:
                        out['summary'][-1]['box'] = 'remittance'
                        claim(out, remittance, f'summary:{before}')
                    if re.search(r'Due Date', text(remittance), re.I):
                        dws = [w for w in remittance if w['x0'] >= 475]
                        due = parse_date(text(dws), out['statement']['period_end'],
                                         (date.fromisoformat(out['statement']['period_end']) + timedelta(days=50)).isoformat())
                        if due:
                            out['summary'].append({'field': 'due_date', 'label': text([w for w in remittance if w not in dws]),
                                'raw': text(dws), 'value': None, 'date': due, 'box': 'remittance', **evidence(remittance)})
                            claim(out, remittance, f'summary:{len(out["summary"])-1}')
        # Rate tables and points boxes remain numeric fields with verbatim labels/evidence.
        page_text = ' '.join(text(line) for line in ls)
        if 'About Your Interest Rates' in page_text:
            rate_category = None
            for line in ls:
                if 275 < line[0]['top'] < 360:
                    label_words = [w for w in line if w['x0'] < 140]
                    if label_words:
                        rate_category = text(label_words)
                    before = len(out['summary'])
                    add_summary(out, line, 'interest_rate' if '%' in text(line) else 'interest')
                    for item in out['summary'][before:]:
                        item['rate_category'] = rate_category
                        # Identify each printed rate column independently.
                        value_word = next((w for w in line if w['id'] in item['value_evidence']['word_ids']), None)
                        if value_word:
                            x = value_word['x0']
                            item['rate_type'] = ('daily_periodic' if x < 200 else 'interest_charged' if x < 260 else
                                'current_annual' if x < 350 else 'preferred_annual' if x < 445 else
                                'standard_annual' if x < 490 else 'basic_annual')
                            kind = item['rate_type']
                            item['field'] = 'interest_charged' if kind == 'interest_charged' else 'daily_periodic_rate' if kind == 'daily_periodic' else 'annual_interest_rate'
                            item['unit'] = 'amount' if kind == 'interest_charged' else 'percent'
                    if len(out['summary']) > before:
                        claim(out, line, f'summary:{before}')
        if 'Membership Rewards' in page_text:
            for line in ls:
                y = line[0]['top']
                if 220 < y < 245:
                    for w in line:
                        if re.fullmatch(r'[\d,]+', w['text']):
                            point_field = ('previous_balance' if w['x0'] < 90 else 'earned' if w['x0'] < 155 else
                                'bonus' if w['x0'] < 230 else 'adjustments' if w['x0'] < 300 else
                                'redeemed' if w['x0'] < 365 else 'closing_balance')
                            lo, hi = {'previous_balance': (14, 90), 'earned': (90, 155), 'bonus': (155, 230),
                                      'adjustments': (230, 300), 'redeemed': (300, 365), 'closing_balance': (365, 450)}[point_field]
                            label_ws = [v for v in ws if 202 < v['top'] < 224 and lo <= v['x0'] < hi]
                            out['summary'].append({'field': 'points', 'name': point_field,
                                'label': ' '.join(text(part) for part in lines(label_ws)),
                                'raw': w['text'], 'value': money(w['text']), 'unit': 'points',
                                'value_evidence': evidence([w]), **evidence(label_ws + [w])})
                            claim(out, [w], f'summary:{len(out["summary"])-1}')
    return finish(out, words, pages)


def tangerine_cc_pdf(r: dict[str, Any], words: list[dict[str, Any]], pages: list[dict[str, Any]]) -> dict[str, Any]:
    out = base(r, 'tangerine_cc_pdf')
    common_metadata(out, words, 'tangerine_cc_pdf')
    for pg in pages:
        ws = [w for w in words if w['page'] == pg['page']]
        ls = lines(ws)
        if pg['page'] == 1:
            for line in lines([w for w in ws if w['x0'] >= 386]):
                y = line[0]['top']
                if 329 < y < 730 or 809 < y < 850:
                    before = len(out['summary'])
                    add_summary(out, line, 'rewards' if 490 < y < 560 else None)
                    if len(out['summary']) > before:
                        claim(out, line, f'summary:{before}')
                    if re.search(r'Minimum payment due by', text(line), re.I):
                        dws = [w for w in line if 485 <= w['x0'] < 535] if y < 730 else [w for w in line if w['x0'] >= 530]
                        # Date can include the year at x513, the amount starts at x540+.
                        due = parse_date(text(dws), out['statement']['period_end'],
                                         (date.fromisoformat(out['statement']['period_end']) + timedelta(days=50)).isoformat())
                        if due:
                            out['summary'].append({'field': 'due_date', 'label': 'Minimum payment due by',
                                'raw': text(dws), 'date': due, 'value': None, **evidence(dws)})
                elif 180 < y < 195:
                    before = len(out['summary'])
                    add_summary(out, line, 'rewards')
                    if len(out['summary']) > before:
                        claim(out, line, f'summary:{before}')
        left = [w for w in ws if w['x0'] < 590]
        left_lines = lines(left)
        table = any('Transaction' in text(line) and 'Posted' in text(line) for line in left_lines)
        if table:
            anchors = []
            for line in left_lines:
                tw = [w for w in line if 38 <= w['x0'] < 93]
                pw = [w for w in line if 93 <= w['x0'] < 148]
                aw = [w for w in line if 445 <= w['x0'] < 520 and MONEY.fullmatch(w['text'])]
                if aw and parse_date(text(tw), out['statement']['period_start'], out['statement']['period_end']):
                    anchors.append((line, tw, pw, aw))
            for i, (line, tw, pw, aw) in enumerate(anchors):
                y = line[0]['top']
                # v3.2 continuations follow the anchor, within this row's band.
                lower = y - 2.2
                upper = anchors[i+1][0][0]['top'] - 2.3 if i+1 < len(anchors) else y + 22
                dw = [w for w in left if 148 <= w['x0'] < 395 and lower <= w['top'] <= upper]
                extras = [w for w in left if 400 <= w['x0'] < 590 and abs(w['top'] - y) < 2.2]
                row_ws = list({w['id']: w for w in tw + pw + dw + extras}.values())
                row = make_tx(out, row_ws, dw, tw, pw, aw)
                # Tangerine includes debit balance transfers in cash advances.
                # Keep refunds/credits under the existing signed-amount rule.
                if row['kind'] == 'purchases' and re.match(
                        r'(?:balance transfer|cash advance|funds advance|credit advance)\b',
                        fold(row['description'])):
                    row['kind'] = 'cash_advances'
                row['reward'] = text([w for w in extras if w['x0'] >= 535])
                row['reward_category'] = text([w for w in extras if 400 <= w['x0'] < 445])
                claim(out, row_ws, f'transactions:{row["row_index"]}')
            # Previous balance is repeated above the transaction table.
            for line in left_lines:
                if text(line).startswith('Previous Balance'):
                    before = len(out['summary'])
                    add_summary(out, line, 'previous_balance')
                    claim(out, line, f'summary:{before}')
        # Right-side interest table uses fixed independent columns.
        for line in lines(ws if pg['page'] == 2 else []):
            if 90 < line[0]['top'] < 125 and any('%' in w['text'] for w in line):
                before = len(out['summary'])
                rate = [w for w in line if '%' in w['text']]
                interest = [w for w in line if MONEY.fullmatch(w['text'])]
                add_summary(out, line, 'interest_rate', rate)
                add_summary(out, line, 'interest', interest)
                claim(out, line, f'summary:{before}')
    return finish(out, words, pages)


def tangerine_chq_pdf(r: dict[str, Any], words: list[dict[str, Any]], pages: list[dict[str, Any]]) -> dict[str, Any]:
    out = base(r, 'tangerine_chq_pdf')
    common_metadata(out, words, 'tangerine_chq_pdf')
    section = None
    section_id = None
    for pg in pages:
        ws = [w for w in words if w['page'] == pg['page']]
        ls = lines(ws)
        for line in ls:
            s = text(line)
            if s.startswith('The Details -'):
                section = s
                section_id = f'section-{len(out["account_sections"])}'
                account_ws = [w for w in line if w['x0'] >= 290]
                out['account_sections'].append({'id': section_id, 'heading': section,
                    'account_number': text(account_ws), 'product': s.split(' - ')[1] if ' - ' in s else s,
                    **evidence(line)})
                if out['statement']['account_number'] is None:
                    statement_field(out, 'account_number', text(account_ws), account_ws)
                claim(out, line, f'account_sections:{section_id}')
            tw = [w for w in line if w['x0'] < 150]
            aw = [w for w in line if 425 <= w['x0'] < 500 and MONEY.fullmatch(w['text'])]
            bw = [w for w in line if w['x0'] >= 510 and MONEY.fullmatch(w['text'])]
            d = parse_date(text(tw), out['statement']['period_start'], out['statement']['period_end'])
            if not d or not aw or not bw or section_id is None:
                continue
            y = line[0]['top']
            dw = [w for w in ws if 200 <= w['x0'] < 425 and y - 6.1 <= w['top'] <= y + 6.1]
            desc = ' '.join(text(part) for part in lines(dw))
            if desc in {'Opening Balance', 'Closing Balance'}:
                before = len(out['summary'])
                add_summary(out, tw + dw + aw + bw, 'opening_balance' if desc.startswith('Opening') else 'closing_balance', bw, section_id)
                claim(out, line + dw, f'summary:{before}')
                continue
            try:
                amount = Decimal(money(text(aw)))
                ds = fold(desc)
                # Match the bank's transaction prefix; recipient/merchant names
                # cannot choose direction. Refunds are explicit credits.
                if re.match(r'(?:internet |eft |atm |abm |cheque-in )?deposit\b|interest paid\b|interac e-transfer from\b|(?:visa debit|interac)\s*-\s*(?:refund|reversal)\b', ds):
                    signed = abs(amount)
                elif re.match(r'(?:internet |eft |atm |abm )?withdrawal\b|bill payment\b|tangerine credit card payment\b|visa debit\s*-\s*(?:purchase|funds transfer)\b|interac\s*-\s*purchase\b|interac e-transfer to\b', ds):
                    signed = -abs(amount)
                else:
                    signed = None
            except (ValueError, InvalidOperation):
                signed = None
            row_ws = list({w['id']: w for w in line + dw}.values())
            row = make_tx(out, row_ws, dw, tw, [], aw, section_id,
                          format(signed, 'f') if signed is not None else None,
                          'chequing-credit-positive-debit-negative-description-rule')
            if signed is None:
                row['amount'] = None
                out['issues'].append({'label': 'sign_unresolved', 'page': pg['page'], 'row_index': row['row_index']})
            else:
                row['kind'] = 'interest' if ds.startswith('interest paid') else 'deposits' if signed >= 0 else 'withdrawals'
            row['running_balance_raw'] = text(bw)
            row['running_balance'] = money(text(bw))
            row['running_balance_evidence'] = evidence(bw)
            claim(out, row_ws, f'transactions:{row["row_index"]}')
        for line in ls:
            if re.search(r'\d[.,]\d+%', text(line)):
                before = len(out['summary'])
                # Resolve the enclosing account section by geometry, not by the
                # last section visited on a multi-account page.
                preceding = [s for s in out['account_sections'] if s['page'] < pg['page'] or
                             (s['page'] == pg['page'] and s['bbox'][1] < line[0]['top'])]
                rate_section = preceding[-1]['id'] if preceding else None
                rate_words = [w for w in line if '%' in w['text']]
                ytd_words = [w for w in line if MONEY.fullmatch(w['text'])]
                add_summary(out, line, 'interest_rate', rate_words, rate_section)
                add_summary(out, line, 'interest_earned_year_to_date', ytd_words, rate_section)
                if len(out['summary']) > before:
                    claim(out, line, f'summary:{before}')
            if pg['page'] == 1 and 370 < line[0]['top'] < 400:
                values = [w for w in line if w['x0'] >= 510 and MONEY.fullmatch(w['text'])]
                if values:
                    before = len(out['summary'])
                    add_summary(out, line, 'account_balance', values)
                    claim(out, line, f'summary:{before}')
    return finish(out, words, pages)


def amex_csv(r: dict[str, Any], path: Path) -> dict[str, Any]:
    out = base(r, 'amex_csv')
    out['statement']['page_count'] = 0
    out['statement']['metadata_source'] = 'manifest-csv-cycle'
    out['statement']['unresolved_fields'] = ['account_number', 'currency']
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != ('Date', 'Date Processed', 'Description', 'Amount'):
            raise ValueError('csv_header')
        for index, raw in enumerate(reader):
            if index >= MAX_CSV_ROWS:
                raise ValueError('csv_row_limit')
            if None in raw or any(v is None for v in raw.values()):
                raise ValueError('csv_columns')
            try:
                amount = money(raw['Amount'])
            except (ValueError, InvalidOperation):
                amount = None
            out['transactions'].append({'transaction_date': parse_date(raw['Date'], None, None),
                'posting_date': parse_date(raw['Date Processed'], None, None),
                'raw_transaction_date': raw['Date'], 'raw_posting_date': raw['Date Processed'],
                'description': raw['Description'], 'lines': [{'text': raw['Description'], 'page': None, 'bbox': None, 'word_ids': []}],
                'raw_amount': raw['Amount'], 'amount': amount, 'sign_convention': 'card-debit-positive-credit-negative',
                'currency': None, 'foreign_currency': [], 'section': None, 'page': None, 'bbox': None,
                'row_index': index, 'word_ids': [], 'kind': tx_kind(raw['Description'], amount)})
    out['evidence']['csv_rows'] = len(out['transactions'])
    out['evidence']['csv_columns'] = list(reader.fieldnames or ())
    return out


PARSERS = {('amex', 'credit-card'): amex_cc_pdf, ('tangerine', 'credit-card'): tangerine_cc_pdf,
           ('tangerine', 'chequing'): tangerine_chq_pdf}


def write_output(root: Path, r: dict[str, Any], out: dict[str, Any]) -> None:
    folder = root / 'extracted' / r['bank'] / r['account']
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / (r['id'] + '.json')
    tmp = destination.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(out, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    tmp.replace(destination)
    columns = ['transaction_date', 'posting_date', 'description', 'raw_amount', 'amount', 'sign_convention',
               'currency', 'kind', 'section', 'page', 'bbox', 'row_index', 'lines', 'foreign_currency']
    csv_path = folder / (r['id'] + '.transactions.csv')
    tmp = csv_path.with_suffix('.csv.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in out['transactions']:
            writer.writerow({key: json.dumps(row[key], ensure_ascii=False) if isinstance(row.get(key), (list, dict)) else row.get(key) for key in columns})
    tmp.replace(csv_path)


def run(root: Path, split: str) -> int:
    logging.disable(logging.CRITICAL)
    warnings.filterwarnings('ignore')
    manifest_hash = digest(root / 'manifest.jsonl')
    records = load_manifest(root)  # Re-read assignment every invocation.
    if split == 'holdout':
        # Exclusive receipt intentionally prevents an accidental second holdout run.
        with (root / 'holdout-extraction-run.json').open('x', encoding='utf-8') as stream:
            json.dump({'schema': 'real-holdout-run-1', 'manifest_sha256': manifest_hash,
                       'extractor_sha256': digest(Path(__file__)),
                       'validator_sha256': digest(Path(__file__).with_name('validate.py'))}, stream)
    counts: Counter[tuple[str, str, str]] = Counter()
    failed = 0
    for r in records:
        if r['split'] != split:
            continue
        if r['kind'] == 'csv' and r['bank'] != 'amex':
            continue
        try:
            path = input_path(root, r)
            if digest(path) != r['sha256']:
                raise ValueError('input_hash')
            if r['kind'] == 'csv':
                out = amex_csv(r, path)
            else:
                words, pages = read_pdf(path)
                out = PARSERS[(r['bank'], r['account'])](r, words, pages)
                if any(p['word_count'] == 0 for p in pages):
                    out['issues'].append({'label': 'no_text_layer'})
            write_output(root, r, out)
            counts[(r['bank'], r['account'], r['kind'])] += 1
        except Exception as exc:
            # Exception messages and tracebacks may embed source content.
            print(f'fail\t{type(exc).__name__}\t{r["id"]}\tpage-unknown\tline-unknown', file=sys.stderr)
            failed += 1
    if digest(root / 'manifest.jsonl') != manifest_hash:
        print('failure\tmanifest_changed_during_run')
        failed += 1
    for key, count in sorted(counts.items()):
        print('extracted', split, *key, count, sep='\t')
    return int(failed > 0)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--split', choices=('work', 'holdout'), default='work')
    args = p.parse_args()
    try:
        return run(args.root, args.split)
    except Exception as exc:
        print(f'fail\t{type(exc).__name__}\tunknown\tpage-unknown\tline-unknown', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
