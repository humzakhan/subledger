"""Shared Tickmark line serialization, evidence blocks and bounded continuation.

No model, PDF renderer or network imports at startup. Source row identities and
canonical values are never serialized into the serving state.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable
from typing import Any

VERSION = 'tickmark-lines-1'
INPUT_BUDGET = 3072
MAX_ROWS_PER_CHUNK = 12
SEQUENCE_LENGTH = 8192
PAGE_JOINER = '\n\f\n'
LINE_ID = re.compile(r'^p[1-9][0-9]*l[1-9][0-9]*$')


def resolve_summary_cells(pages: list[dict], sources: dict[str, dict]) -> dict:
    """Resolve renderer-assigned cells to actual native words, never equal values elsewhere."""
    def key(text: str) -> str:
        return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text)).casefold()
    by_page = {page['page']: page for page in pages}
    def resolve(cells: list[dict]) -> tuple[list[str], list[dict], str | None]:
        refs, evidence = [], []
        for cell in cells:
            page = by_page.get(cell['page'])
            if page is None:
                return [], [], 'rendered_page_absent'
            x0, y0, x1, y1 = cell['bbox']
            selected = []
            for line in page['lines']:
                for word in line.get('words', []):
                    wx0, wy0, wx1, wy1 = word['bbox']
                    if x0-1.5 <= (wx0+wx1)/2 <= x1+1.5 and y0-2 <= (wy0+wy1)/2 <= y1+2:
                        selected.append((line['id'], word))
            if not selected or key(' '.join(w['text'] for _, w in selected)) != key(cell['text']):
                return [], [], 'render_cell_native_text_mismatch'
            refs.extend(ref for ref, _ in selected)
            evidence.extend({'line_ref': ref, 'text': word['text'], 'bbox': word['bbox']}
                            for ref, word in selected)
        return list(dict.fromkeys(refs)), evidence, None
    fields = {}
    for identity, source in sources.items():
        labels, label_words, label_error = resolve(source.get('label_cells', []))
        values, value_words, value_error = resolve(source.get('value_cells', []))
        reason = source.get('reason') or label_error or value_error
        if not source.get('value_cells'):
            reason = reason or 'summary_value_not_printed'
        if not source.get('label_cells'):
            reason = reason or 'summary_label_or_header_not_printed'
        fields[identity] = {**source, 'label_line_refs': labels, 'value_line_refs': values,
            'evidence_refs': list(dict.fromkeys(labels+values)) if reason is None else [],
            'native_label_words': label_words, 'native_value_words': value_words,
            'status': 'printed' if reason is None else 'unresolved', 'reason': reason}
    return enrich_summary_offsets({'schema': 'tickmark-summary-provenance-1', 'coordinates': 'page1/top-left/points',
            'method': 'renderer-assigned label/value cells verified against native PDF words', 'fields': fields}, pages)


def enrich_summary_offsets(provenance: dict, pages: list[dict]) -> dict:
    """Bind cell words to exact character spans in the preserved visual line."""
    offsets = {}
    for page in pages:
        for line in page['lines']:
            cursor = 0
            for word in line.get('words', []):
                start = line['text'].find(word['text'], cursor)
                if start >= 0:
                    end = start+len(word['text'])
                    offsets[line['id'], tuple(word['bbox'])] = (start,end)
                    cursor = end
    for field in provenance.get('fields', {}).values():
        for kind in ('native_label_words','native_value_words'):
            for word in field.get(kind, []):
                span = offsets.get((word['line_ref'],tuple(word['bbox'])))
                if span:
                    word['start'],word['end'] = span
    return provenance


def shift_summary_provenance(provenance: dict, page_offset: int) -> dict:
    result = copy.deepcopy(provenance)
    def shifted(ref: str) -> str:
        page, line = map(int, re.fullmatch(r'p(\d+)l(\d+)', ref).groups())
        return f'p{page+page_offset}l{line}'
    for field in result.get('fields', {}).values():
        for key in ('label_line_refs','value_line_refs','evidence_refs'):
            field[key] = [shifted(ref) for ref in field.get(key, [])]
        for key in ('label_cells','value_cells'):
            # Shared table-header cells can occur in several fields. Replacing
            # each cell avoids shifting an aliased object more than once.
            field[key] = [{**cell, 'page': cell['page']+page_offset}
                          for cell in field.get(key, [])]
        for key in ('native_label_words','native_value_words'):
            field[key] = [{**word, 'line_ref': shifted(word['line_ref'])}
                          for word in field.get(key, [])]
    return result


def line_index(pages: list[dict]) -> dict[str, dict]:
    result = {}
    if len(pages) > 100:
        raise ValueError('page_bound')
    for page in pages:
        if not isinstance(page['page'], int) or page['page'] < 1:
            raise ValueError('page_number')
        for line in page['lines']:
            ref = line['id']
            if not LINE_ID.fullmatch(ref) or ref in result:
                raise ValueError('line_id_or_duplicate')
            if not isinstance(line['text'], str) or len(line['text']) > 100_000:
                raise ValueError('line_text_bound')
            result[ref] = {**line, 'page': page['page']}
            if len(result) > 200_000:
                raise ValueError('line_count_bound')
    return result


def serialize(pages: list[dict], refs: Iterable[str] | None = None) -> str:
    """Preserve input text and line/page ordering; never renumber excerpts."""
    index = line_index(pages)
    wanted = set(refs) if refs is not None else set(index)
    if not wanted <= index.keys():
        raise ValueError('unknown_line_ref')
    groups = []
    for page in pages:
        lines = [f'[{line["id"]}] {line["text"]}' for line in page['lines'] if line['id'] in wanted]
        if lines:
            groups.append('\n'.join(lines))
    return PAGE_JOINER.join(groups)


def native_pages(path: Any) -> list[dict]:
    """The same pinned pdfplumber visual-line adapter as OCR reference."""
    from ocr_stage import printed_reference
    return printed_reference(path)['pages']


def text_pages(text: str) -> list[dict]:
    pages = []
    for pi, part in enumerate(text.split('\f'), 1):
        pages.append({'page': pi, 'lines': [
            {'id': f'p{pi}l{li}', 'text': line} for li, line in enumerate(part.splitlines(), 1)]})
    line_index(pages)
    return pages


def output_cap(input_tokens: int) -> int:
    if input_tokens < 0:
        raise ValueError('negative_token_count')
    if input_tokens >= SEQUENCE_LENGTH:
        raise ValueError('input_exhausts_sequence_budget')
    return min(SEQUENCE_LENGTH-input_tokens, 12288, max(1024, 4 * input_tokens))


def row_blocks(pages: list[dict], rows: list[dict]) -> list[dict]:
    """Coalesce all lines of each row; transitively merge overlapping spans.

    Each row supplies evidence_refs from printed/OCR alignment. Unassigned
    headers and footers remain in the stream as individual blocks.
    """
    index = line_index(pages)
    refs = list(index)
    positions = {ref: i for i, ref in enumerate(refs)}
    intervals = []
    for row in rows:
        evidence = row.get('evidence_refs', [])
        if not evidence:
            continue  # Full truth still counts this row in the scoring sidecar.
        if not set(evidence) <= index.keys():
            raise ValueError('row_evidence_not_in_document')
        points = [positions[r] for r in evidence]
        intervals.append((min(points), max(points)))
    intervals.sort()
    merged: list[tuple[int, int]] = []
    for start, end in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    ends = dict(merged)
    blocks, i = [], 0
    while i < len(refs):
        end = ends.get(i, i)
        block_refs = refs[i:end + 1]
        blocks.append({'refs': block_refs, 'page': index[refs[i]]['page']})
        i = end + 1
    return blocks


def header_context(pages: list[dict], rows: list[dict], maximum_lines: int = 12) -> list[str]:
    """Copy only actual first-page header lines preceding transaction evidence."""
    refs = list(line_index(pages))
    positions = {r: i for i, r in enumerate(refs)}
    first = min((positions[r] for row in rows for r in row.get('evidence_refs', [])), default=0)
    return refs[:min(first, maximum_lines)]


def _state(pages: list[dict], prior_refs: list[str], current_page: int,
           seen: list[str], source_id: str, part: int, training: bool) -> tuple[dict, str]:
    index = line_index(pages)
    account = None
    for ref in prior_refs:
        text = index[ref]['text']
        match = re.search(r'(?:account|compte|card|carte)\s*(?:number|no\.?|n[o\u00b0]|#)?[\s:\uFF1A#-]*([*xX0-9][*xX0-9 -]{3,30})', text, re.I)
        if match:
            account = match.group(1).strip()
            seen = []
    state = {'account_section': account, 'page_index': current_page,
             'last_row_ref': seen[-1] if seen else None, 'seen_row_refs': seen[-8:]}
    rank = int(hashlib.sha256(f'{source_id}:{part}:header'.encode()).hexdigest()[:8], 16) % 100
    mode = 'current'
    if training and rank < 15:
        if rank % 2 or part == 0:
            state.update(account_section=None, last_row_ref=None, seen_row_refs=[])
            mode = 'incomplete'
        else:
            state.update(page_index=max(1, current_page - 1),
                         last_row_ref=seen[-3] if len(seen) >= 3 else None,
                         seen_row_refs=seen[-8:-2])
            mode = 'stale'
    return state, mode


def chunk_document(pages: list[dict], rows: list[dict], *, source_id: str,
                   input_length: Callable[[str, dict, str], int],
                   budget: int = INPUT_BUDGET, training: bool = True,
                   evidence_blocks: Iterable[list[str]] = ()) -> list[dict]:
    """Greedily pack row blocks against the *complete* chat input budget.

    input_length(text, state, context) includes prompt/system/template overhead
    for the document's already assigned task, and takes the max of tokenizers.
    """
    index = line_index(pages)
    context_refs = header_context(pages, rows)
    context = serialize(pages, context_refs)
    # Excessive headers cannot crowd out an indivisible row. Trim real lines,
    # never characters, and keep the same context for all document chunks.
    while context_refs and input_length('', {}, context) > budget // 3:
        context_refs.pop()
        context = serialize(pages, context_refs)
    blocks = row_blocks(pages, rows+[{'evidence_refs':refs} for refs in evidence_blocks if refs])
    chunks, prior_refs, seen = [], [], []
    def text_for(refs: list[str]) -> str:
        parts, last_page = [], None
        for ref in refs:
            page = index[ref]['page']
            if parts:
                parts.append(PAGE_JOINER if page != last_page else '\n')
            parts.append(f'[{ref}] {index[ref]["text"]}')
            last_page = page
        return ''.join(parts)
    start = 0
    while start < len(blocks):
        state, mode = _state(pages, context_refs+prior_refs, blocks[start]['page'], seen, source_id, len(chunks), training)
        low, high, best = start+1, len(blocks), start
        while low <= high:
            end = (low+high)//2
            refs = [r for block in blocks[start:end] for r in block['refs']]
            owned = set(refs)
            row_count = sum(bool(row.get('evidence_refs')) and set(row['evidence_refs']) <= owned for row in rows)
            if row_count <= MAX_ROWS_PER_CHUNK and input_length(text_for(refs), state, context) <= budget:
                best, low = end, end+1
            else:
                high = end-1
        if best == start:
            raise ValueError('indivisible_row_exceeds_input_budget')
        owned_refs = [r for block in blocks[start:best] for r in block['refs']]
        text = text_for(owned_refs)
        tokens = input_length(text, state, context)
        if tokens > budget:
            raise ValueError('chunk_input_budget')
        chunks.append({'text': text, 'state': dict(state), 'context': context,
                       'line_refs': owned_refs, 'context_refs': list(context_refs),
                       'input_tokens': tokens, 'header_mode': mode})
        prior_refs.extend(owned_refs)
        owned = set(owned_refs)
        seen.extend(row['evidence_refs'][0] for row in rows
                    if row.get('evidence_refs') and set(row['evidence_refs']) <= owned)
        start = best
    actual = [r for c in chunks for r in c['line_refs']]
    if Counter(actual) != Counter(index.keys()):
        raise ValueError('chunk_line_loss_or_duplication')
    return chunks


def merge_rows(chunks: Iterable[list[dict]], expected: list[dict] | None = None) -> list[dict]:
    """Deduplicate overlaps by source evidence, never by financial row values."""
    result, seen = [], {}
    for rows in chunks:
        for row in rows:
            refs = tuple(row.get('evidence_refs', []))
            if not refs:
                raise ValueError('merge_row_without_evidence')
            key = (row.get('account'), refs)
            if key in seen:
                if seen[key] != row:
                    raise ValueError('conflicting_overlap_row')
                continue
            seen[key] = row
            result.append(copy.deepcopy(row))
    if expected is not None:
        key = lambda r: (r.get('account'), tuple(r['evidence_refs']))
        if Counter(map(key, expected)) != Counter(map(key, result)):
            raise ValueError('chunk_merge_loss_or_duplicate')
    return result


def reconcile_printed(rows: list[dict], summary: list[dict], *, debt: bool,
                      complete: bool = True) -> dict:
    """Exact code-owned arithmetic; model targets contain printed fields only."""
    from decimal import Decimal
    groups = {(s['account'], s.get('currency')) for s in summary if s.get('account') and s.get('currency')}
    results = []
    for account, currency in sorted(groups):
        values = {s['field']: s['value'] for s in summary
                  if (s['account'], s.get('currency')) == (account, currency) and s['value'] is not None}
        opening = next((values[k] for k in ('opening', 'previous', 'opening_balance', 'previous_balance') if k in values), None)
        closing = next((values[k] for k in ('closing', 'new_balance', 'closing_balance', 'new_balance_amount') if k in values), None)
        selected = [r for r in rows if (r.get('account'), r.get('currency')) == (account, currency)]
        if not complete or opening is None or closing is None or any(r['amount'] is None for r in selected):
            results.append({'account': account, 'currency': currency, 'status': 'unresolved', 'difference': None})
            continue
        delta = sum((Decimal(r['amount']) for r in selected), Decimal('0'))
        calculated = Decimal(opening) + (-delta if debt else delta)
        difference = calculated - Decimal(closing)
        results.append({'account': account, 'currency': currency,
                        'status': 'balanced' if difference == 0 else 'mismatch',
                        'calculated_closing': format(calculated, 'f'), 'difference': format(difference, 'f')})
    return {'schema': 'tickmark-reconciliation-1', 'accounts': results}
