"""Code-only local checks. Prints counts, IDs and fixed reason labels only.

Reads private extraction artifacts inside this process; never expose their text.
Reconciliation does not use running balances to choose signs or adjust amounts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

API = runpy.run_path(str(Path(__file__).with_name('extract.py')))
ROOT = API['ROOT']
POSTING_TOLERANCE = 7
TRANSACTION_TOLERANCE = 7  # Transaction can precede cycle start; posting determines booking.


def check(status: bool | None, *reasons: str, **counts: int) -> dict[str, Any]:
    return {'pass': status, 'reasons': list(reasons), 'counts': counts}


def decimal(value: str | None) -> Decimal | None:
    try:
        d = Decimal(value) if value is not None else None
        return d if d is None or d.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def summary(out: dict[str, Any], field: str, section: str | None = None) -> Decimal | None:
    candidates = [s for s in out['summary'] if s['field'] == field and s.get('section') == section]
    return next((d for s in candidates if (d := decimal(s.get('value'))) is not None), None)


def reconcile(out: dict[str, Any]) -> dict[str, Any]:
    if out['parser'] == 'amex_csv':
        return check(None, 'not_applicable_csv')
    sections = [s['id'] for s in out['account_sections']] if out['account_sections'] else [None]
    reasons = []
    passed = 0
    running_bad = 0
    for section in sections:
        opening = summary(out, 'opening_balance', section)
        if opening is None:
            opening = summary(out, 'previous_balance', section)
        closing = summary(out, 'closing_balance', section)
        rows = [t for t in out['transactions'] if t.get('section') == section] if section else out['transactions']
        amounts = [decimal(t.get('amount')) for t in rows]
        if opening is None or closing is None:
            reasons.append('balance_missing')
            continue
        if any(a is None for a in amounts):
            reasons.append('amount_unparsed')
            continue
        if opening + sum(amounts, Decimal(0)) != closing:
            reasons.append('balance_mismatch')
        else:
            passed += 1
        # Independent check of each printed running balance (chequing).
        running = opening
        for row, amount in zip(rows, amounts):
            running += amount
            if 'running_balance' in row and running != decimal(row['running_balance']):
                running_bad += 1
    if running_bad:
        reasons.append('running_balance_mismatch')
    return check(not reasons, *sorted(set(reasons)), sections=len(sections), sections_passing=passed,
                 running_balance_failures=running_bad)


def components(out: dict[str, Any]) -> dict[str, Any]:
    if out['parser'] in {'amex_csv', 'tangerine_chq_pdf'}:
        return check(None, 'not_applicable_components')
    rules = {'payments': {'payments'}, 'credits': {'credits', 'rewards'},
             'payments_and_credits': {'payments', 'credits'}, 'purchases': {'purchases'},
             'interest': {'interest'}, 'fees': {'fees'}, 'cash_advances': {'cash_advances'},
             'adjustments': {'adjustments'}}
    # Tangerine lists reward redemption separately from payments/other credits.
    if out['parser'] == 'tangerine_cc_pdf':
        rules['rewards'] = {'rewards'}
    reasons, results = [], {}
    for field, kinds in rules.items():
        candidates = [s for s in out['summary'] if s['field'] == field and s.get('page') == 1]
        if field == 'rewards':
            candidates = [s for s in candidates if 'redeemed' in s['label'].casefold()]
        if not candidates:
            continue
        expected = decimal(candidates[0].get('value'))
        values = [decimal(t.get('amount')) for t in out['transactions'] if t['kind'] in kinds]
        actual = sum((v for v in values if v is not None), Decimal(0))
        if expected is not None and field in {'payments', 'credits', 'payments_and_credits', 'rewards'}:
            expected = -abs(expected)
        ok = expected is not None and all(v is not None for v in values) and actual == expected
        results[field] = ok
        if not ok:
            reasons.append('component_' + field + '_mismatch')
    return {**check(bool(results) and not reasons, *reasons, checked=len(results), passing=sum(results.values())),
            'fields': results}


def coverage(out: dict[str, Any]) -> dict[str, Any]:
    words = out['evidence']['words']
    if out['parser'] == 'amex_csv':
        expected = out['evidence']['csv_rows']
        return check(len(out['transactions']) == expected, rows=expected, unassigned_words=0)
    known = {w['id']: w for w in words}
    refs: set[str] = set()
    for e in out['statement']['field_evidence'].values():
        refs.update(e['word_ids'])
    for group in ('summary', 'transactions', 'other_text', 'account_sections'):
        for item in out[group]:
            refs.update(item['word_ids'])
    unassigned = len(known.keys() - refs)
    unknown = len(refs - known.keys())
    ownerless = sum(w.get('owner') is None for w in words)
    pages_ok = all(p['word_count'] == sum(w['page'] == p['page'] for w in words) for p in out['evidence']['pages'])
    # Reconstruct residual blocks from their word evidence, checking verbatim retention.
    bad_text = 0
    for block in out['other_text']:
        ws = [known[i] for i in block['word_ids'] if i in known]
        if API['text'](ws) != block['text']:
            bad_text += 1
    reasons = []
    if unassigned or ownerless:
        reasons.append('words_unassigned')
    if unknown or len(known) != len(words) or not pages_ok:
        reasons.append('evidence_inventory_mismatch')
    if bad_text:
        reasons.append('verbatim_mismatch')
    if any(p['word_count'] == 0 for p in out['evidence']['pages']):
        reasons.append('no_text_layer')
    return check(not reasons, *reasons, words=len(words), unassigned_words=unassigned, ownerless_words=ownerless,
                 unknown_references=unknown, verbatim_failures=bad_text)


def table_rows(out: dict[str, Any]) -> dict[str, Any]:
    """Independently flag date+amount anchors hidden by residual-text coverage."""
    if out['parser'] == 'amex_csv':
        return check(None, 'not_applicable_csv')
    detected = missing = 0
    transaction_refs = {wid for t in out['transactions'] for wid in t['date_evidence']['word_ids']}
    summary_refs = {wid for s in out['summary'] if s['field'] in {'opening_balance', 'closing_balance'} for wid in s['word_ids']}
    for pg in out['evidence']['pages']:
        words = [w for w in out['evidence']['words'] if w['page'] == pg['page']]
        for line in API['lines'](words):
            if out['parser'] == 'amex_cc_pdf':
                tw = [w for w in line if w['x0'] < 55]
                aw = [w for w in line if w['x0'] > 460 and API['MONEY'].fullmatch(w['text'])]
            elif out['parser'] == 'tangerine_cc_pdf':
                tw = [w for w in line if 38 <= w['x0'] < 88]
                aw = [w for w in line if 282 <= w['x0'] < 333 and API['MONEY'].fullmatch(w['text'])]
            else:
                tw = [w for w in line if w['x0'] < 150]
                aw = [w for w in line if 425 <= w['x0'] < 500 and API['MONEY'].fullmatch(w['text'])]
            if aw and API['DATE_TOKEN'].fullmatch(API['text'](tw)):
                detected += 1
                if not {w['id'] for w in tw}.issubset(transaction_refs | summary_refs):
                    missing += 1
    return check(missing == 0, *(['unparsed_table_row'] if missing else []), detected_rows=detected, unparsed_rows=missing)


def row_sanity(out: dict[str, Any]) -> dict[str, Any]:
    st = out['statement']
    lo = date.fromisoformat(st['period_start']) if st['period_start'] else None
    hi = date.fromisoformat(st['period_end']) if st['period_end'] else None
    bad_amount = bad_date = bad_posting = 0
    for row in out['transactions']:
        parsed = decimal(row.get('amount'))
        try:
            raw = decimal(API['money'](row['raw_amount']))
        except (ValueError, InvalidOperation):
            raw = None
        if parsed is None or raw is None or abs(parsed) != abs(raw):
            bad_amount += 1
        d = date.fromisoformat(row['transaction_date']) if row['transaction_date'] else None
        p = date.fromisoformat(row['posting_date']) if row['posting_date'] else None
        if not d or not lo or not hi or not lo - timedelta(days=TRANSACTION_TOLERANCE) <= d <= hi:
            bad_date += 1
        if out['parser'] != 'tangerine_chq_pdf' and (not p or not lo or not hi or not lo - timedelta(days=POSTING_TOLERANCE) <= p <= hi + timedelta(days=POSTING_TOLERANCE)):
            bad_posting += 1
    reasons = []
    if bad_amount:
        reasons.append('amount_unparsed')
    if bad_date:
        reasons.append('transaction_date_outside_period')
    if bad_posting:
        reasons.append('posting_date_outside_tolerance')
    return check(not reasons, *reasons, rows=len(out['transactions']), bad_amount=bad_amount,
                 bad_date=bad_date, bad_posting=bad_posting)


def field_integrity(out: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    reasons = []
    expected_date = record.get('statement_date') or record.get('cycle_close')
    for field, expected in [('statement_date', expected_date), ('period_start', record['period_start']), ('period_end', record['period_end'])]:
        if expected and out['statement'][field] != expected:
            reasons.append(field + '_manifest_mismatch')
    summary_bad = 0
    for item in out['summary']:
        if item.get('date') is not None:
            continue
        try:
            parsed = API['money'](item['raw'])
        except (ValueError, InvalidOperation):
            parsed = None
        if parsed is None or decimal(parsed) != decimal(item.get('value')):
            summary_bad += 1
    if summary_bad:
        reasons.append('summary_amount_unparsed')
    bad_descriptions = sum(not row['description'].strip() or row['description'] != ' '.join(line['text'] for line in row['lines']) for row in out['transactions'])
    if bad_descriptions:
        reasons.append('description_incomplete')
    return check(not reasons, *reasons, summary_amount_failures=summary_bad, description_failures=bad_descriptions)


def continuity(ordered: list[dict[str, Any]], results: dict[str, Any]) -> None:
    for i, current in enumerate(ordered):
        if current['id'] not in results:
            continue
        result = results[current['id']]
        result['continuity'] = check(None, 'no_prior_statement')
        if not i:
            continue
        previous = ordered[i - 1]
        a, b = previous['statement'], current['statement']
        if date.fromisoformat(b['period_start']) != date.fromisoformat(a['period_end']) + timedelta(days=1):
            result['continuity'] = check(None, 'missing_period_gap')
            continue
        if current['account_sections']:
            pairs = []
            for c in current['account_sections']:
                p = next((s for s in previous['account_sections'] if s['account_number'] == c['account_number']), None)
                if p:
                    pairs.append((summary(previous, 'closing_balance', p['id']), summary(current, 'opening_balance', c['id'])))
            expected = len(current['account_sections'])
        else:
            opening = summary(current, 'opening_balance')
            if opening is None:
                opening = summary(current, 'previous_balance')
            pairs = [(summary(previous, 'closing_balance'), opening)]
            expected = 1
        passed = sum(a is not None and b is not None and a == b for a, b in pairs)
        ok = passed == expected
        result['continuity'] = check(ok, *([] if ok else ['continuity_mismatch']), links=expected, passing=passed)
        result['continuity']['previous_id'] = previous['id']


def csv_crosscheck(pdfs: list[dict[str, Any]], csvs: list[dict[str, Any]], results: dict[str, Any]) -> None:
    for pdf in pdfs:
        result = results[pdf['id']]
        result['csv_crosscheck'] = check(None, 'no_matching_csv_cycle')
        if pdf['bank'] != 'amex':
            result['csv_crosscheck'] = check(None, 'not_applicable_csv_crosscheck')
            continue
        st = pdf['statement']
        matching = [c for c in csvs if c['statement']['statement_date'] == st['statement_date']]
        if not matching:
            continue
        if len(matching) != 1:
            result['csv_crosscheck'] = check(False, 'duplicate_csv_cycle')
            continue
        c = matching[0]
        # Multiset comparison: duplicates remain duplicates, descriptions are not consulted.
        def keys(out: dict[str, Any]) -> Counter:
            return Counter((t['transaction_date'], decimal(t['amount'])) for t in out['transactions'])
        pkeys, ckeys = keys(pdf), keys(c)
        matched = sum((pkeys & ckeys).values())
        csv_only = sum((ckeys - pkeys).values())
        pdf_only = sum((pkeys - ckeys).values())
        # Denominator includes either-side unmatched rows; cannot conceal PDF extras.
        denominator = matched + csv_only + pdf_only
        ok = denominator > 0 and matched * 100 >= denominator * 99
        counts = {'matched': matched, 'csv_only': csv_only, 'pdf_only': pdf_only, 'denominator': denominator}
        result['csv_crosscheck'] = check(ok, *([] if ok else ['csv_match_below_99_percent']), **counts)
        result['csv_crosscheck']['csv_id'] = c['id']
        results[c['id']]['csv_crosscheck'] = dict(result['csv_crosscheck'])


def run(root: Path, split: str, diagnostics: bool = False) -> int:
    manifest_hash = API['digest'](root / 'manifest.jsonl')
    records = API['load_manifest'](root)
    if split in ('holdout', 'fresh'):
        receipt = json.loads((root / API['receipt_name'](split, manifest_hash, 'extraction')).read_text(encoding='utf-8'))
        if receipt['manifest_sha256'] != manifest_hash or receipt['validator_sha256'] != API['digest'](Path(__file__)) or receipt['extractor_sha256'] != API['digest'](Path(__file__).with_name('extract.py')):
            raise ValueError('holdout_freeze_changed')
        with (root / API['receipt_name'](split, manifest_hash, 'validation')).open('x', encoding='utf-8') as stream:
            json.dump(receipt, stream)
    selected = [r for r in records if r['split'] == split and (r['kind'] == 'pdf' or r['bank'] == 'amex')]
    results, documents = {}, []
    folder = root / 'validation'
    folder.mkdir(parents=True, exist_ok=True)
    for r in selected:
        try:
            source = root / 'extracted' / r['bank'] / r['account'] / (r['id'] + '.json')
            out = json.loads(source.read_text(encoding='utf-8'))
            if out['input_sha256'] != r['sha256'] or out['split'] != r['split'] or out.get('parser_source_sha256') != API['digest'](Path(__file__).with_name('extract.py')):
                raise ValueError('stale_extraction')
            documents.append(out)
            results[r['id']] = {'schema': 'real-statement-validation-1', 'id': r['id'], 'split': split,
                'bank': r['bank'], 'account': r['account'], 'kind': r['kind'],
                'parser_version': out['parser_version'], 'reconcile': reconcile(out), 'components': components(out),
                'coverage': coverage(out), 'row_sanity': row_sanity(out),
                'table_rows': table_rows(out),
                'field_integrity': field_integrity(out, r),
                'continuity': check(None, 'not_applicable_csv'), 'csv_crosscheck': check(None, 'no_matching_pdf_cycle'),
                'unresolved_fields': out['statement'].get('unresolved_fields', []),
                'rows': len(out['transactions'])}
        except Exception as exc:
            print(f'fail\t{type(exc).__name__}\t{r["id"]}\tpage-unknown\tline-unknown', file=sys.stderr)
            results[r['id']] = {'id': r['id'], 'split': split, 'bank': r['bank'], 'account': r['account'],
                                'kind': r['kind'], 'rows': 0, 'extraction': check(False, 'extraction_unavailable')}
    pdfs = [o for o in documents if o['parser'] != 'amex_csv']
    csvs = [o for o in documents if o['parser'] == 'amex_csv']
    accounts = defaultdict(list)
    for out in pdfs:
        accounts[(out['bank'], out['account'])].append(out)
    if split in ('holdout', 'fresh'):
        # Read only already-extracted work predecessors; no holdout-dependent reruns.
        for r in records:
            if r['split'] != 'work' or r['kind'] != 'pdf':
                continue
            path = root / 'extracted' / r['bank'] / r['account'] / (r['id'] + '.json')
            prior = json.loads(path.read_text(encoding='utf-8'))
            if prior['parser_source_sha256'] != API['digest'](Path(__file__).with_name('extract.py')):
                raise ValueError('stale_work_context')
            accounts[(r['bank'], r['account'])].append(prior)
    for group in accounts.values():
        continuity(sorted(group, key=lambda o: o['statement']['period_start']), results)
    csv_crosscheck(pdfs, csvs, results)
    aggregates = []
    keys = sorted({(r['bank'], r['account'], r['kind']) for r in selected})
    for bank, account, kind in keys:
        group = [v for v in results.values() if (v['bank'], v['account'], v['kind']) == (bank, account, kind)]
        agg = {'bank': bank, 'account': account, 'kind': kind, 'statements': len(group), 'rows': sum(v['rows'] for v in group)}
        for name in ('reconcile', 'components', 'coverage', 'row_sanity', 'table_rows', 'field_integrity', 'continuity', 'csv_crosscheck'):
            checks = [v.get(name, check(False, 'extraction_unavailable')) for v in group]
            agg[name] = {'passing': sum(c['pass'] is True for c in checks), 'failing': sum(c['pass'] is False for c in checks),
                         'not_applicable': sum(c['pass'] is None for c in checks)}
        agg['unassigned_words'] = sum(v.get('coverage', {}).get('counts', {}).get('unassigned_words', 0) for v in group)
        agg['csv_counts'] = {k: sum(v.get('csv_crosscheck', {}).get('counts', {}).get(k, 0) for v in group)
                             for k in ('matched', 'csv_only', 'pdf_only', 'denominator')}
        aggregates.append(agg)
        print('aggregate', split, bank, account, kind, 'statements', agg['statements'], 'rows', agg['rows'], sep='\t')
        for name in ('reconcile', 'components', 'coverage', 'row_sanity', 'table_rows', 'field_integrity', 'continuity', 'csv_crosscheck'):
            c = agg[name]
            print('check', split, bank, account, kind, name, 'pass', c['passing'], 'fail', c['failing'], 'na', c['not_applicable'], sep='\t')
        print('coverage', split, bank, account, kind, 'unassigned_words', agg['unassigned_words'], sep='\t')
        print('csv_counts', split, bank, account, kind, *[f'{k}={v}' for k, v in agg['csv_counts'].items()], sep='\t')
    failures = []
    unresolved = []
    for file_id, result in results.items():
        for name, value in result.items():
            if isinstance(value, dict) and value.get('pass') is False:
                for reason in value['reasons']:
                    failures.append({'id': file_id, 'check': name, 'reason': reason})
                    print('failure', split, file_id, name, reason, sep='\t')
        for field in result.get('unresolved_fields', []):
            unresolved.append({'id': file_id, 'field': field, 'reason': field + '_unresolved'})
            print('unresolved', split, file_id, field + '_unresolved', sep='\t')
        (folder / (file_id + '.json')).write_text(json.dumps(result, sort_keys=True) + '\n', encoding='utf-8')
    if diagnostics:
        # Only fixed field names, counts and row indices; no real text or numeric amounts.
        for out in documents:
            result = results[out['id']]
            if any(isinstance(v, dict) and v.get('pass') is False for v in result.values()):
                fields = Counter(s['field'] for s in out['summary'])
                kinds = Counter(t['kind'] for t in out['transactions'])
                print('diagnostic_fields', out['id'], *[f'{k}={v}' for k, v in sorted(fields.items())], sep='\t')
                print('diagnostic_kinds', out['id'], *[f'{k}={v}' for k, v in sorted(kinds.items())], sep='\t')
                for issue in out['issues']:
                    print('diagnostic_issue', out['id'], issue['label'], issue.get('page', 0), issue.get('row_index', 0), sep='\t')
    # Keep independent split reports and merge metadata/counts only into report.json.
    report = {'schema': 'real-statement-report-1', 'split': split, 'aggregates': aggregates, 'failures': failures,
              'unresolved': unresolved,
              'tolerances': {'posting_days': POSTING_TOLERANCE, 'transaction_lookback_days': TRANSACTION_TOLERANCE},
              'manifest_sha256': manifest_hash,
              'extractor_sha256': API['digest'](Path(__file__).with_name('extract.py')),
              'validator_sha256': API['digest'](Path(__file__))}
    if API['digest'](root / 'manifest.jsonl') != manifest_hash:
        raise ValueError('manifest_changed_during_run')
    (folder / f'report-{split}.json').write_text(json.dumps(report, sort_keys=True) + '\n', encoding='utf-8')
    combined = {'schema': 'real-statement-reports-1', 'splits': {}}
    for name in ('work', 'holdout', 'fresh'):
        path = folder / f'report-{name}.json'
        if path.exists():
            combined['splits'][name] = json.loads(path.read_text(encoding='utf-8'))
    (folder / 'report.json').write_text(json.dumps(combined, sort_keys=True) + '\n', encoding='utf-8')
    return int(bool(failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--split', choices=('work', 'holdout', 'fresh'), default='work')
    parser.add_argument('--diagnostics', action='store_true')
    args = parser.parse_args()
    if args.diagnostics and args.split != 'work':
        return 2
    try:
        return run(args.root, args.split, args.diagnostics)
    except Exception as exc:
        print(f'fail\t{type(exc).__name__}\tunknown\tpage-unknown\tline-unknown', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
