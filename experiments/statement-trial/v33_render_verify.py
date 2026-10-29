"""Independent rendered-output gate 1/5 checks on fictional v3 pilot artifacts.

No extractor CLI/default root is invoked. OCR and human text judging are deferred.
The CSV reader below is independent of csvx's parsing/number conversion functions.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import multiprocessing
import codecs
import csv
import gc
import json
import random
import re
import resource
import runpy
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v33_pilot_render as render

VERSION = 'pilot-render-verify-1'


def norm(text: str) -> str:
    text = ' '.join(unicodedata.normalize('NFKC', text).casefold().split())
    # Existing descriptor hyphens can be followed by a PDF line wrap.
    return re.sub(r'(?<=[^\W\d_])-\s+(?=[^\W\d_])', '-', text)


def pdf_words(path: Path) -> tuple[str, list[dict], int]:
    import pdfplumber
    texts, geometry = [], []
    with pdfplumber.open(path) as doc:
        if not 1 <= len(doc.pages) <= render.MAX_PAGES:
            raise ValueError('verification page bound')
        total = 0
        for n, page in enumerate(doc.pages, 1):
            words = page.extract_words(use_text_flow=True, keep_blank_chars=False)
            total += len(words)
            if total > 500_000:
                raise ValueError('verification word bound')
            texts.append(' '.join(w['text'] for w in words))
            for w in words:
                if w['x0'] < -1 or w['top'] < -1 or w['x1'] > float(page.width) + 1 or w['bottom'] > float(page.height) + 1:
                    geometry.append({'page': n, 'reason': 'word_outside_page'})
                    break
            page.close()
        return '\n'.join(texts), geometry, len(doc.pages)


def count_lex(text: str, lexeme: str) -> int:
    return len(re.findall(r'(?<![\w.,])' + re.escape(norm(lexeme)) + r'(?![\w.,])', text))


def text_roundtrip(t: dict, meta: dict, text: str, plan: dict) -> dict:
    """Check complete ordered row lexemes, not a bag of leading descriptor words."""
    canonical = {r['id']: r for a in t.get('accounts', [t]) for r in a['rows']}
    misses: Counter = Counter()
    details = []
    text = norm(text)
    cursor, matched = 0, 0
    if t['layout_family'] in render.REAL:
        import reallike_render
        adapted = render.adapter_truth(t)
        layout = reallike_render.Layout(t['layout_family'], adapted)
        layout.build()
        expected = layout.expected
        for index, row in enumerate(expected['transactions']):
            parts = [row['raw_transaction_date']]
            if row['raw_posting_date']:
                parts.append(row['raw_posting_date'])
            # Positioned real-like spans are emitted in row order, preserving
            # every descriptor continuation before the amount cell.
            parts.extend(row['lines'])
            if t['layout_family'] == 'tangerine_cc':
                parts.append(row['reward_category'])
            parts.append(row['raw_amount'])
            if t['layout_family'] == 'tangerine_cc':
                parts.append(row['reward'])
            if 'running_balance_raw' in row:
                parts.append(row['running_balance_raw'])
            start = text.find(norm(' '.join(parts)), cursor)
            if start < 0:
                misses['row_order_or_field'] += 1
                details.append({'row': index, 'reason': 'ordered_date_descriptor_amount_missing'})
            else:
                matched += 1
                cursor = start + len(norm(' '.join(parts)))
        # Summary repetition, dates, opening and closing values are checked.
        need = Counter(norm(s['raw']) for s in expected['summary'])
        for value, n in need.items():
            if count_lex(text, value) < n:
                misses['summary_lexeme'] += 1
        rows_expected = len(expected['transactions'])
    else:
        _, view, fam, _ = render.synthetic_view(t, plan)
        rows = [r for r in view['rows'] if r.get('row_id')]
        if Counter(r['row_id'] for r in rows) != Counter(canonical.keys()):
            misses['canonical_row_coverage'] += 1
        for row in rows:
            source = canonical[row['row_id']]
            desc = row['printed']['description']
            if norm(source['description']) not in norm(desc):
                misses['descriptor_loss'] += 1
            cols = view['columns'] if not view.get('combined') else view['subs'][row['account']]['view']['columns']
            cells = row['cells']
            if view.get('ledger_pages'):
                lines = cells['desc'].split('\n')
                parts = [lines[0] if c == 'desc' else cells.get(c, '') for c in cols]
                parts += lines[1:]
            else:
                parts = [cells.get(c, '') for c in cols]
            lex = norm(' '.join(parts))
            start = text.find(lex, cursor)
            if start < 0:
                misses['row_order_or_field'] += 1
                details.append({'row_id': row['row_id'], 'reason': 'ordered_row_cells_missing'})
            else:
                matched += 1
                cursor = start + len(lex)
        for field, value in view['fields'].items():
            found = norm(value) in text if field.split('.')[-1] == 'currency_evidence' else bool(count_lex(text, value))
            if value and not found:
                misses['summary_lexeme'] += 1
                details.append({'field': field, 'reason': 'summary_or_header_missing'})
        rows_expected = len(rows)
    return {'pass': not misses, 'rows': rows_expected, 'rows_exact': matched,
            'misses': dict(misses), 'details': details[:100]}


def number(raw: str, *, comma: bool, mode: str, minor: int) -> Decimal:
    sep = ',' if comma else '.'
    unsigned = rf'(?:0|[1-9][0-9]*){re.escape(sep)}[0-9]{{{minor}}}'
    pattern = rf'(?:{unsigned}|\({unsigned}\))' if mode == 'parentheses' else rf'-?{unsigned}'
    if not re.fullmatch(pattern, raw):
        raise ValueError('invalid strict CSV monetary lexeme')
    negative = raw.startswith(('(', '-')) or raw.endswith('-')
    result = Decimal(raw.strip('()-').replace(',', '.') if comma else raw.strip('()-'))
    return -result if negative else result


def strict_csv(path: Path, spec: dict, account: dict, minor: int) -> list[dict[str, str]]:
    """Decode each fixed dialect independently; reject extra columns and summaries."""
    if path.stat().st_size > render.MAX_BYTES:
        raise ValueError('CSV byte bound')
    match = re.fullmatch('csv(0[0-9]|1[01])', spec['id'])
    if not match:
        raise ValueError('unsupported strict CSV dialect')
    i = int(match[1])
    comma = i in (2, 5, 8, 11)
    mode = 'columns' if i in (1, 4, 7, 10) else 'parentheses' if i == 9 else 'signed'
    delimiter = ',' if i == 3 else ';' if i == 5 else (',', ';', '\t', '|')[i % 4]
    encoding = 'utf-8-sig' if i == 0 else 'latin-1' if i == 8 else 'utf-8'
    date_format = '%d/%m/%Y' if comma else ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y')[i % 3]
    keys = ['id', 'account', 'post_date', 'trans_date', 'currency', 'description']
    keys += ['debit', 'credit'] if mode == 'columns' else ['amount']
    french = {'id': 'Identifiant', 'account': 'Compte', 'post_date': 'Date comptable',
        'trans_date': 'Date opération', 'currency': 'Devise', 'description': 'Libellé',
        'debit': 'Débit', 'credit': 'Crédit', 'amount': 'Montant'}
    header = [french[k] if comma else k for k in keys]
    if any(spec[k] != v for k, v in {'delimiter': delimiter, 'encoding': encoding, 'date_format': date_format,
                                    'amount_mode': mode, 'decimal_comma': comma}.items()):
        raise ValueError('dialect metadata differs from independent specification')
    parsed = []
    summary = False
    csv.field_size_limit(1024 * 1024)
    with path.open(encoding=encoding, newline='') as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        if next(reader) != header:
            raise ValueError('strict CSV header mismatch')
        for values in reader:
            if len(values) != len(keys) or len(parsed) > 1000:
                raise ValueError('strict CSV row shape/bound')
            row = dict(zip(keys, values))
            if row['id'] == 'SUMMARY':
                if i != 6 or summary or row['description'] != 'Closing balance':
                    raise ValueError('unexpected summary')
                if any(row[k] for k in keys if k not in ('id', 'description', 'amount')):
                    raise ValueError('summary populated unrelated fields')
                closing = Decimal(account['closing']) * (-1 if account['product'] in render.DEBT else 1)
                if number(row['amount'], comma=comma, mode=mode, minor=minor) != closing:
                    raise ValueError('CSV closing differs from truth')
                summary = True
                continue
            if summary:
                raise ValueError('transaction after summary')
            if row['account'] != account['account'] or row['currency'] != account['currency']:
                raise ValueError('CSV account/currency differs from truth')
            for key in ('post_date', 'trans_date'):
                day = datetime.strptime(row[key], date_format)
                if day.strftime(date_format) != row[key]:
                    raise ValueError('noncanonical CSV date')
                row[key] = day.date().isoformat()
            if mode == 'columns':
                debit, credit = row.pop('debit'), row.pop('credit')
                if bool(debit) == bool(credit):
                    raise ValueError('exactly one credit/debit required')
                value = number(credit or debit, comma=comma, mode='signed', minor=minor)
                if value < 0:
                    raise ValueError('negative debit/credit column')
                value *= 1 if credit else -1
            else:
                value = number(row['amount'], comma=comma, mode=mode, minor=minor)
            row['amount'] = f'{value:.{minor}f}'
            if i == 8:
                escaped = row['description']
                row['description'] = codecs.decode(escaped.encode('ascii'), 'unicode_escape', errors='strict')
                if row['description'].encode('unicode_escape').decode('ascii') != escaped:
                    raise ValueError('noncanonical Latin-1 transport escape')
            parsed.append(row)
    if (i == 6) != summary:
        raise ValueError('missing CSV summary')
    return parsed


def real_record(t: dict, path: Path, pages: int) -> dict:
    return {'id': t['id'], 'sha256': render.sha(path), 'split': 'work',
            'bank': 'amex' if t['layout_family'] == 'amex_cc' else 'tangerine',
            'account': 'chequing' if t['layout_family'] == 'tangerine_chq' else 'credit-card',
            'period_start': t['period_start'], 'period_end': t['period_end'],
            'statement_date': t['statement_date'], 'pages': pages}


def canonical_gate(t: dict, extracted: dict) -> dict:
    """Compare canonical financial truth directly, separately from layout receipts."""
    family = t['layout_family']
    source = [r for a in t.get('accounts', [t]) for r in a['rows']]
    if family == 'amex_cc':
        # Neutral zero rows retain their printed card-member section; the
        # adapter places only nonzero payment rows in the payments section.
        payments = [r for r in source if r['kind'] == 'card_payment' and Decimal(r['amount']) != 0]
        source = payments + [r for i in range(len(t['cards'])) for r in source
                             if (r['kind'] != 'card_payment' or Decimal(r['amount']) == 0) and r.get('card', 0) == i]
    mismatches: Counter = Counter()
    row_exact = 0
    row_flags = []
    actual = extracted['transactions']
    if len(source) != len(actual):
        mismatches['row_count'] += abs(len(source) - len(actual))
    for row, got in zip(source, actual):
        wrong = False
        amount = Decimal(row['signed_amount']) * (1 if family == 'tangerine_chq' else -1)
        fields = {'amount': amount, 'transaction_date': row['trans_date'], 'currency': row['currency']}
        if family != 'tangerine_chq':
            fields['posting_date'] = row['post_date']
        else:
            fields['running_balance'] = Decimal(row['balance'])
        for field, want in fields.items():
            value = got.get(field)
            equal = value is not None and Decimal(value) == want if isinstance(want, Decimal) else value == want
            if not equal:
                mismatches['canonical.' + field] += 1
                wrong = True
        if norm(row['description']) not in norm(got['description']):
            mismatches['canonical.description'] += 1
            wrong = True
        fx = row.get('fx')
        foreign = got.get('foreign_currency', [])
        if bool(fx) != bool(foreign) or len(foreign) > 1:
            mismatches['canonical.fx_count'] += 1
            wrong = True
        elif fx:
            for k in ('amount', 'currency', 'rate'):
                value = foreign[0].get(k)
                if value is None or (Decimal(value) != Decimal(fx[k]) if k != 'currency' else value != fx[k]):
                    mismatches['canonical.fx_' + k] += 1
                    wrong = True
        row_exact += not wrong
        row_flags.append(not wrong)
    # Compare the truth's monetary summary directly. Amex prints refunds net
    # against purchases; its other-credits box is distinct from those refunds.
    for index, account in enumerate(t.get('accounts', [t])):
        section = f'section-{index}' if family == 'tangerine_chq' else None
        mapping = {'opening_balance': 'opening', 'closing_balance': 'closing'} if section else {
            'previous_balance': 'previous', 'closing_balance': 'new_balance', 'minimum_payment': 'minimum',
            'credit_limit': 'credit_limit', 'available_credit': 'available', 'cash_advance_limit': 'cash_limit',
            'payments': 'payments', 'fees': 'fees', 'interest': 'interest', 'cash_advances': 'cash_advances'}
        if family == 'tangerine_cc':
            mapping.pop('payments')
            mapping.update(purchases='purchases', cash_advance_available='available_cash')
            values = [s for s in extracted['summary'] if s['field'] == 'payments_and_credits' and s.get('page') == 1]
            want = -(Decimal(account['payments']) + Decimal(account['credits']))
            if not values or Decimal(values[0]['value']) != want:
                mismatches['canonical.summary.payments_and_credits'] += 1
        for field, key in mapping.items():
            values = [s for s in extracted['summary'] if s['field'] == field and s.get('section') == section
                      and s.get('value') is not None and (s.get('page') == 1 or section)]
            # Some primary amounts (previous balance on Tangerine) repeat on p2.
            if not values:
                values = [s for s in extracted['summary'] if s['field'] == field and s.get('section') == section
                          and s.get('value') is not None]
            if not values or Decimal(values[0]['value']) != Decimal(account[key]):
                mismatches['canonical.summary.' + field] += 1
        if family == 'amex_cc':
            want = Decimal(account['purchases']) - Decimal(account['credits'])
            values = [s for s in extracted['summary'] if s['field'] == 'purchases' and s.get('page') == 1]
            if not values or Decimal(values[0]['value']) != want:
                mismatches['canonical.summary.purchases_net_refunds'] += 1
    return {'rows': len(source), 'rows_exact': row_exact, 'row_flags': row_flags, 'field_mismatches': dict(mismatches)}


def same_projection(expected: Any, actual: Any, key: str = '') -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and same_projection(v, actual[k], k) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(expected) == len(actual) and all(same_projection(a, b, key) for a, b in zip(expected, actual))
    if key in ('amount', 'value', 'running_balance', 'rate') and expected is not None and actual is not None:
        return Decimal(expected) == Decimal(actual)
    return expected == actual


def gate5(t: dict, meta: dict, path: Path, extract: dict, validate: dict, compare: Any) -> dict:
    words, pages = extract['read_pdf'](path)
    output = extract[t['layout_family'] + '_pdf'](real_record(t, path, len(pages)), words, pages)
    # Renderer word identities belong to summary evidence provenance. They are
    # retained in the sidecar, but are not fields the PDF extractor returns.
    expected = {**meta['expected_extraction'], 'summary': [
        {key: value for key, value in item.items()
         if key not in ('label_word_refs', 'value_word_refs')}
        for item in meta['expected_extraction']['summary']]}
    compared = compare(expected, output)
    mismatches = {k.removeprefix('mismatch:'): v for k, v in compared.items() if k.startswith('mismatch:')}
    canonical = canonical_gate(t, output)
    flags = canonical.pop('row_flags')
    canonical['rows_exact'] = sum(ok and same_projection(expected, {**got, 'lines': [line['text'] for line in got['lines']]})
        for ok, expected, got in zip(flags, meta['expected_extraction']['transactions'], output['transactions']))
    reconciliation = validate['reconcile'](output)
    components = validate['components'](output)
    coverage = validate['coverage'](output)
    unassigned = coverage['counts']['unassigned_words']
    # coverage's word ownership check also checks unassigned evidence explicitly.
    good = not mismatches and not canonical['field_mismatches'] and reconciliation['pass'] is True
    good = good and components['pass'] is not False and coverage['pass'] is True and not output['issues']
    return {'pass': good, **canonical, 'projection_mismatches': mismatches,
            'reconciliation': reconciliation, 'components': components, 'coverage': coverage,
            'unassigned_words': unassigned, 'issues': [x['label'] for x in output['issues']]}


def verify_capture(path: Path, meta: dict, root: Path) -> dict:
    import pdfplumber
    clean = render.confined(root, meta['clean_source']['path'])
    if render.sha(clean) != meta['clean_source']['sha256']:
        raise ValueError('capture clean-source hash mismatch')
    clean_info = render.pdf_info(clean)
    params = meta['capture']
    total_pixels = 0
    dimensions = []
    with pdfplumber.open(path) as doc:
        if len(doc.pages) != clean_info['pages'] or len(params['pages']) != len(doc.pages):
            raise ValueError('capture page count differs from source')
        for page, expected in zip(doc.pages, params['pages']):
            if page.chars or len(page.images) != 1:
                raise ValueError('capture must have one image and no text per page')
            w, h = page.images[0]['srcsize']
            if [w, h] != [expected['width'], expected['height']] or w * h > render.MAX_PIXELS_PAGE:
                raise ValueError('capture image dimensions mismatch/bound')
            total_pixels += w * h
            dimensions.append([w, h])
            page.close()
    if total_pixels > render.MAX_PIXELS_TOTAL or params['seed'] != meta['capture_seed']:
        raise ValueError('capture total pixels/seed mismatch')
    return {'pass': True, 'kind': params['kind'], 'pages': len(dimensions),
            'dimensions_px': dimensions, 'OCR': 'deferred; existence and geometry only'}


_VERIFY_CONTEXT: tuple | None = None


def verify_batch(paths: list[Path], worker_index: int) -> dict:
    if _VERIFY_CONTEXT is None:
        raise RuntimeError('verification worker context absent')
    root, plan, prov, extract, validate, compare = _VERIFY_CONTEXT
    start = time.monotonic()
    families: dict[str, Counter] = defaultdict(Counter)
    gate_families: dict[str, Counter] = defaultdict(Counter)
    field_mismatches: dict[str, Counter] = defaultdict(Counter)
    miss_families: dict[str, Counter] = defaultdict(Counter)
    kinds, by_split, capture_types, csv_dialects = Counter(), Counter(), Counter(), Counter()
    results, failures, clean_paths = [], [], []
    plan_sha256 = render.plan_hash(root)
    progress_path = root / 'reports' / f'render_verify_worker_{worker_index}.json'
    render.atomic_json(progress_path, {'verified': 0, 'total': len(paths), 'failures': 0})
    for index, truth_path in enumerate(paths, 1):
        t = render.load_truth(truth_path, root)
        family = t['layout_family']
        base = root / 'docs' / t['split'] / t['household'] / t['id']
        families[family]['truths'] += 1
        result: dict[str, Any] = {'id': t['id'], 'family': family, 'split': t['split'], 'pass': True}
        try:
            record_path = base.with_name(base.name + '.json')
            record = json.loads(record_path.read_text(encoding='utf-8'))
            identity = render.object_hash({'truth': render.sha(truth_path), 'plan': plan_sha256,
                'provenance': prov['sha256'], 'limits': [render.MAX_PAGES, render.MAX_PIXELS_PAGE, render.MAX_PIXELS_TOTAL]})
            if not render.matching_receipt(record_path, identity, root):
                raise ValueError('receipt identity or output/sidecar hash mismatch')
            kinds_here = Counter(a['kind'] for a in record['artifacts'])
            expected_assignment = render.statement_capture(t, plan)
            expected_captures = int(expected_assignment != 'none')
            if record['assigned_capture'] != expected_assignment:
                raise ValueError('statement capture assignment mismatch')
            pdf_selected = not t['csv_only'] and ('render_pdf_ids' not in plan or t['id'] in plan['_render_pdf_set'])
            if kinds_here['pdf'] != int(pdf_selected) or kinds_here['capture'] != expected_captures:
                raise ValueError('assigned PDF/capture presence mismatch')
            if kinds_here['csv'] != len(t.get('accounts', [t])):
                raise ValueError('missing per-account CSV export')
            for artifact in record['artifacts']:
                path = render.confined(root, artifact['path'])
                meta = json.loads(render.confined(root, artifact['sidecar']).read_text(encoding='utf-8'))
                if meta['truth_sha256'] != render.sha(truth_path) or meta['sha256'] != artifact['sha256']:
                    raise ValueError('artifact provenance differs from truth/output')
                kind = artifact['kind']
                kinds[kind] += 1
                families[family][kind] += 1
                by_split[(t['split'], kind)] += 1
                if kind == 'pdf':
                    text, geometry, pages = pdf_words(path)
                    roundtrip = text_roundtrip(t, meta, text, plan)
                    result['text_roundtrip'] = roundtrip
                    miss_families[family].update(roundtrip['misses'])
                    families[family]['text_statements_exact'] += roundtrip['pass']
                    families[family]['text_rows'] += roundtrip['rows']
                    families[family]['text_rows_exact'] += roundtrip['rows_exact']
                    result['geometry'] = geometry
                    result['pass'] &= roundtrip['pass'] and not geometry
                    clean_paths.append((truth_path, path))
                    if family in render.REAL:
                        gate = gate5(t, meta, path, extract, validate, compare)
                        result['gate5'] = gate
                        c = gate_families[family]
                        c['statements'] += 1
                        c['statements_exact'] += gate['pass']
                        c['rows'] += gate['rows']
                        c['rows_exact'] += gate['rows_exact']
                        c['reconciliations_exact'] += gate['reconciliation']['pass'] is True
                        c['unassigned_words'] += gate['unassigned_words']
                        field_mismatches[family].update(gate['field_mismatches'])
                        field_mismatches[family].update(gate['projection_mismatches'])
                        result['pass'] &= gate['pass']
                elif kind == 'csv':
                    a = t.get('accounts', [t])[meta['account_index']]
                    if meta['dialect']['id'] == 'amex_csv':
                        parsed = extract['amex_csv'](real_record(t, path, 0), path)
                        expected = [{'transaction_date': r['trans_date'], 'posting_date': r['post_date'],
                                     'description': r['description'], 'amount': str(-Decimal(r['signed_amount']))} for r in a['rows']]
                        csv_ok = [{k: row[k] for k in expected[0]} for row in parsed['transactions']] == expected if expected else not parsed['transactions']
                    else:
                        parsed = strict_csv(path, meta['dialect'], a, plan['minor_units'][a['currency']])
                        csv_ok = parsed == render.canonical_csv_rows(a)
                    families[family]['csv_exact'] += csv_ok
                    csv_dialects[(meta['dialect']['id'], 'total')] += 1
                    csv_dialects[(meta['dialect']['id'], 'exact')] += csv_ok
                    if not csv_ok:
                        result.setdefault('csv_mismatches', []).append(artifact['path'])
                    result['pass'] &= csv_ok
                elif kind == 'capture':
                    expected_noise = t['id'] in plan.get('_ocr_noise_ids', [])
                    if ('OCR-NOISE' in meta.get('edge_ids', [])) != expected_noise:
                        raise ValueError('capture OCR edge assignment mismatch')
                    if expected_noise and (meta.get('ocr_noise', {}).get('maximum_edits') != 1
                                           or meta['ocr_noise'].get('scope') != 'simulated_capture_transcript_only'):
                        raise ValueError('capture OCR edge contract mismatch')
                    capture = verify_capture(path, meta, root)
                    capture_types[capture['kind']] += 1
                    families[family]['captures_exact'] += 1
                elif kind == 'package':
                    render.pdf_info(path)
                    source = render.confined(root, meta['clean_source']['path'])
                    if render.sha(source) != meta['clean_source']['sha256']:
                        raise ValueError('package clean-source link mismatch')
            if not result['pass']:
                failures.append({'id': t['id'], 'reason': 'rendered_output_mismatch'})
        except Exception as exc:
            result.update({'pass': False, 'error': type(exc).__name__ + ': ' + str(exc)})
            failures.append({'id': t['id'], 'reason': result['error']})
        results.append(result)
        if index % 25 == 0 or index == len(paths):
            print(json.dumps({'verified': index, 'total': len(paths), 'failures': len(failures),
                              'wall_seconds': round(time.monotonic() - start, 1)}), flush=True)
            gc.collect()
        if index % 250 == 0 or index == len(paths):
            render.atomic_json(progress_path, {'verified': index, 'total': len(paths),
                'failures': len(failures), 'wall_seconds': round(time.monotonic() - start, 1)})
    if render.plan_hash(root) != plan_sha256:
        raise ValueError('frozen plan changed during verification')
    return {name: value for name, value in locals().items() if name in (
        'families', 'gate_families', 'field_mismatches', 'miss_families', 'kinds',
        'by_split', 'capture_types', 'csv_dialects', 'results', 'failures', 'clean_paths')} | {
        'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=render.DEFAULT_ROOT)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--family')
    args = parser.parse_args()
    root = render.safe_root(args.root)
    render.setup_fonts()
    start = time.monotonic()
    plan = json.loads((root / 'plan.json').read_text(encoding='utf-8'))
    plan['_render_pdf_set'] = set(plan.get('render_pdf_ids', []))
    plan['_ocr_noise_ids'] = render.capture_ocr_noise_ids(plan)
    paths = render.inventory(root)
    if args.family:
        ids = {d['id'] for d in plan['documents'] if d['layout_family'] == args.family}
        paths = [p for p in paths if p.name.removesuffix('.truth.json') in ids]
    if args.limit:
        paths = paths[:args.limit]
    current_prov = render.provenance()
    # Verification addresses the published render, whose source hashes are
    # frozen in its receipts. Concurrent code edits must not rewrite history.
    prov = json.loads((root / 'reports/render_provenance.json').read_text(encoding='utf-8'))
    if render.object_hash({k: v for k, v in prov.items() if k != 'sha256'}) != prov['sha256']:
        raise ValueError('published renderer provenance hash mismatch')
    source_changes = {name: {'rendered': old, 'current': current_prov['source_sha256'].get(name)}
                      for name, old in prov['source_sha256'].items()
                      if current_prov['source_sha256'].get(name) != old}
    extractor_path = HERE / 'v33_extract.py'
    validator_path = HERE.parent / 'real-extract/validate.py'
    code_hashes = {p.name: render.sha(p) for p in (extractor_path, validator_path)}
    extract = runpy.run_path(str(extractor_path))
    validate = runpy.run_path(str(validator_path))
    compare = runpy.run_path(str(HERE / 'reallike_trial.py'))['compare']
    families: dict[str, Counter] = defaultdict(Counter)
    gate_families: dict[str, Counter] = defaultdict(Counter)
    field_mismatches: dict[str, Counter] = defaultdict(Counter)
    miss_families: dict[str, Counter] = defaultdict(Counter)
    kinds, by_split, capture_types, csv_dialects = Counter(), Counter(), Counter(), Counter()
    results, failures, clean_paths = [], [], []
    global _VERIFY_CONTEXT
    _VERIFY_CONTEXT = (root, plan, prov, extract, validate, compare)
    grouped = ('families', 'gate_families', 'field_mismatches', 'miss_families')
    counters = ('kinds', 'by_split', 'capture_types', 'csv_dialects')
    lists = ('results', 'failures', 'clean_paths')
    state = dict(families=families, gate_families=gate_families,
        field_mismatches=field_mismatches, miss_families=miss_families,
        kinds=kinds, by_split=by_split, capture_types=capture_types,
        csv_dialects=csv_dialects, results=results, failures=failures, clean_paths=clean_paths)
    peak_tree_rss = render.current_tree_rss_kib()
    peak_worker_rss = 0
    # User budget: two heavy processes per child, four across both builds.
    with cf.ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context('fork')) as pool:
        pending = {pool.submit(verify_batch, paths[i::2], i) for i in range(2)}
        while pending:
            done, pending = cf.wait(pending, timeout=1, return_when=cf.FIRST_COMPLETED)
            peak_tree_rss = max(peak_tree_rss, render.current_tree_rss_kib())
            for future in done:
                part = future.result()
                peak_worker_rss = max(peak_worker_rss, part['peak_rss_kib'])
                for name in grouped:
                    for key, value in part[name].items():
                        state[name][key].update(value)
                for name in counters:
                    state[name].update(part[name])
                for name in lists:
                    state[name].extend(part[name])
    results.sort(key=lambda item: (item['split'], item['id']))
    clean_paths.sort()
    rerender = []
    rng = random.Random(20261025)
    selection = rng.sample(clean_paths, min(20, len(clean_paths)))
    with tempfile.TemporaryDirectory(dir=root / 'reports', prefix='.rerender-') as td:
        temp = Path(td)
        for truth_path, existing in selection:
            t = render.load_truth(truth_path, root)
            one, two = temp / 'one.pdf', temp / 'two.pdf'
            render.render_clean(t, plan, one)
            render.render_clean(t, plan, two)
            # Compare raw extracted text, including case/whitespace/page boundaries.
            original_text = pdf_words(existing)[0]
            ok = original_text == pdf_words(one)[0] == pdf_words(two)[0]
            rerender.append({'id': t['id'], 'family': t['layout_family'], 'pass': ok})
    if not all(x['pass'] for x in rerender) or len(selection) != min(20, sum(c['pdf'] for c in families.values())):
        failures.append({'id': 'deterministic_rerender', 'reason': 'extracted text differs'})
    if code_hashes != {p.name: render.sha(p) for p in (extractor_path, validator_path)}:
        raise ValueError('extractor/validator changed during verification')
    report = {'schema': 'pilot-render-verification-1', 'version': VERSION,
        'render_provenance_sha256': prov['sha256'],
        'current_renderer_provenance_sha256': current_prov['sha256'],
        'source_changes_since_render': source_changes,
        'verifier_source_sha256': render.sha(Path(__file__)),
        'comparison_source_sha256': render.sha(HERE / 'reallike_trial.py'),
        'scope': 'full' if not args.limit and not args.family else 'development_subset',
        'pass': not failures, 'truths': len(paths), 'documents_by_kind': dict(kinds),
        'families': {k: dict(v) for k, v in sorted(families.items())},
        'splits': {s: {k: n for (sp, k), n in by_split.items() if sp == s} for s in ('train', 'val', 'test', 'ood_test')},
        'text_roundtrip_misses': {k: dict(miss_families[k]) for k in families},
        'gate5': {f: {**dict(v), 'field_mismatches': dict(field_mismatches[f])} for f, v in sorted(gate_families.items())},
        'csv': {d: {k: n for (di, k), n in csv_dialects.items() if di == d} for d in sorted({d for d, _ in csv_dialects})},
        'capture_counts_by_type': dict(capture_types), 'deterministic_rerender': {'seed': 20261025, 'selected': len(selection), 'results': rerender},
        'failures': failures, 'documents': results, 'extractor_code_sha256': code_hashes,
        'wall_seconds': time.monotonic() - start,
        'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'peak_worker_rss_kib': peak_worker_rss,
        'peak_process_tree_rss_kib': peak_tree_rss,
        'rss_method': 'Linux ru_maxrss per worker; 1-second process-tree RSS sampling',
        'disk_bytes': sum(p.stat().st_size for p in (root / 'docs').rglob('*') if p.is_file()),
        'deferred': ['capture OCR evaluation (no OCR accuracy claimed)', 'human rendered-text judge',
            'nonstatement rendering (retained outside statement-truth-3 inventory)',
            'unprinted generator fields and separate chequing posting dates',
            'Amex CSV parser transfer: not assigned by this frozen pilot (csv00..csv11 only)',
            'model smoke, private variants, real holdout and gates 6-8']}
    report['wall_seconds'] = time.monotonic() - start
    render.atomic_json(root / 'reports/render_verify.json', report)
    lines = ['| Family | PDF | Capture | CSV exact/total | Text rows exact/total | Gate 5 statements exact/total |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for f, v in sorted(families.items()):
        g = gate_families[f]
        lines.append(f"| {f} | {v['pdf']} | {v['capture']} | {v['csv_exact']}/{v['csv']} | {v['text_rows_exact']}/{v['text_rows']} | "
                     + (f"{g['statements_exact']}/{g['statements']}" if f in render.REAL else 'n/a') + ' |')
    (root / 'reports/render_summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines), flush=True)
    print(json.dumps({k: report[k] for k in ('pass', 'documents_by_kind', 'gate5', 'wall_seconds', 'peak_rss_kib', 'disk_bytes')}), flush=True)
    return not report['pass']


if __name__ == '__main__':
    raise SystemExit(main())
