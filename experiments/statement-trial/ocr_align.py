"""Align actual OCR to rendered printed evidence; never accept canonical truth.

Fuzzy similarity locates lines only. Resolved fields require exact character
evidence; no digit substitutions, balancing or ledger recovery are performed.
"""
from __future__ import annotations

import argparse
import difflib
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any

VERSION = 'tickmark-ocr-aligned-1'
# Audit printed decimal amounts, including FR grouping, signs and CR/DR suffixes.
# Integers/dates are deliberately not guessed to be financial amounts. INT may
# pass explicit targets for zero-decimal currencies and every other schema field.
AMOUNT = re.compile(r'(?<![\w.,])(?:[-+−]\s*|\(\s*)?'
                    r'(?:\d{1,3}(?:[,\u00a0\u202f ]\d{3})+|\d+)'
                    r'[.,]\d{2,3}(?:\s*(?:CR|DR|cr|dr)|\))?(?![\w.,])')
CONTENT_SEPARATORS = re.compile(r'(?:[.\u2026\u00b7\u2022_=\-\u2500\u2501\u2014\u2013|+][ \t]*){3,}')
INTEGER_AMOUNT = re.compile(r'(?:[A-Z]{3}\s+)?[-+\u2212]?\s*[$\u20ac\u00a3\u00a5]?\s*'
                            r'(?:\d{1,3}(?:[, \u00a0\u202f]\d{3})+|\d+)'
                            r'(?:\s*(?:CR|DR|[A-Z]{3}))?\Z')
NUMERIC_EVIDENCE = re.compile(r'[-+\u2212]?\d+(?:[.,]\d+)*')


def content_text(text: str) -> str:
    return metric_text(CONTENT_SEPARATORS.sub(' ', text))


def metric_text(text: str) -> str:
    """Metrics only: NFC and whitespace collapse; model input stays untouched."""
    return ' '.join(unicodedata.normalize('NFC', text).split())


def exact_text(text: str) -> str:
    # No case folding, glyph confusion correction or decimal separator changes.
    return metric_text(text)


def edit_distance(reference: str, observed: str) -> int:
    """Exact Levenshtein distance, bit-parallel, bounded by artifact limits."""
    if len(reference) > 200_000 or len(observed) > 200_000:
        raise ValueError('CER character bound')
    if not reference:
        return len(observed)
    masks: dict[str, int] = {}
    for index, char in enumerate(reference):
        masks[char] = masks.get(char, 0) | (1 << index)
    positive, negative, score = ~0, 0, len(reference)
    high = 1 << (len(reference) - 1)
    for char in observed:
        equal = masks.get(char, 0)
        xv = equal | negative
        xh = (((equal & positive) + positive) ^ positive) | equal
        ph = negative | ~(xh | positive)
        mh = positive & xh
        score += bool(ph & high)
        score -= bool(mh & high)
        ph = (ph << 1) | 1
        mh <<= 1
        positive = mh | ~(xv | ph)
        negative = ph & xv
    return score


def index_lines(document: dict) -> dict[str, dict]:
    result = {}
    pages = document.get('pages', [])
    if not 1 <= len(pages) <= 32:
        raise ValueError('alignment page bound')
    for page_index, page in enumerate(pages, 1):
        if page.get('page') != page_index or len(page['lines']) > 4000:
            raise ValueError('alignment line/page identity bound')
        for line_index, line in enumerate(page['lines'], 1):
            identity = f'p{page_index}l{line_index}'
            if line['id'] != identity or len(line['text']) > 20_000:
                raise ValueError('invalid line identity/text bound')
            result[identity] = line
    return result


def align_gap(ref_keys: list[str], obs_keys: list[str], r0: int, r1: int,
              o0: int, o1: int) -> dict[int, tuple[list[int], float]]:
    """Optimize a bounded monotone gap rather than consuming rows greedily."""
    n, m = r1 - r0, o1 - o0
    if n > 160 or m > 160:
        return {}
    scores = [[float('-inf')] * (m + 1) for _ in range(n + 1)]
    steps: dict[tuple[int, int], tuple[int, int, float]] = {}
    scores[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            current = scores[i][j]
            options = []
            if i < n:
                options.append((i + 1, j, current - .45, 0.0))
            if j < m:
                options.append((i, j + 1, current - .45, 0.0))
            if i < n:
                for span in (1, 2):
                    if j + span > m:
                        continue
                    candidate = ' '.join(obs_keys[o0 + j:o0 + j + span])
                    ratio = difflib.SequenceMatcher(None, ref_keys[r0 + i], candidate, autojunk=False).ratio()
                    if ratio >= .35:
                        options.append((i + 1, j + span, current + 2 * ratio - .6 - .15 * (span - 1), ratio))
            for ni, nj, score, similarity in options:
                if score > scores[ni][nj]:
                    scores[ni][nj] = score
                    steps[ni, nj] = i, j, similarity
    mapping = {}
    i, j = n, m
    while i or j:
        pi, pj, ratio = steps[i, j]
        if ratio:
            mapping[r0 + pi] = list(range(o0 + pj, o0 + j)), ratio
        i, j = pi, pj
    return mapping


def line_alignment(ocr: dict, reference: dict) -> list[dict]:
    """Monotone exact anchors, then bounded fuzzy matching inside gaps."""
    result = []
    for page_index, page in enumerate(reference['pages']):
        refs = page['lines']
        obs = ocr['pages'][page_index]['lines'] if page_index < len(ocr['pages']) else []
        # These transformations locate lines only; field exactness still uses
        # the original printed and OCR characters, including every digit/sign.
        ref_keys = [content_text(line['text']).casefold() for line in refs]
        obs_keys = [content_text(line['text']).casefold() for line in obs]
        matcher = difflib.SequenceMatcher(None, ref_keys, obs_keys, autojunk=False)
        for kind, r0, r1, o0, o1 in matcher.get_opcodes():
            cursor = o0
            optimized = align_gap(ref_keys, obs_keys, r0, r1, o0, o1) if kind == 'replace' else {}
            for ri in range(r0, r1):
                selected, similarity = [], 0.0
                if kind == 'equal':
                    oi = o0 + ri - r0
                    selected, similarity = [obs[oi]['id']], 1.0
                elif ri in optimized:
                    indices, similarity = optimized[ri]
                    selected = [obs[oi]['id'] for oi in indices]
                elif kind == 'replace' and (r1 - r0 > 160 or o1 - o0 > 160) and cursor < o1:
                    expected = o0 + round((ri - r0) * (o1 - o0) / max(1, r1 - r0))
                    low, high = max(cursor, expected - 12), min(o1, expected + 13)
                    best = None
                    for oi in range(low, high):
                        for span in (1, 2):
                            if oi + span > o1:
                                continue
                            candidate = ' '.join(obs_keys[oi:oi + span])
                            score = difflib.SequenceMatcher(None, ref_keys[ri], candidate, autojunk=False).ratio()
                            adjusted = score - .005 * abs(oi - expected) - .015 * (span - 1)
                            if best is None or adjusted > best[0]:
                                best = adjusted, score, oi, span
                    if best is not None and best[1] >= .35:
                        _, similarity, oi, span = best
                        selected = [line['id'] for line in obs[oi:oi + span]]
                        cursor = oi + span
                result.append(dict(reference_ref=refs[ri]['id'], evidence_refs=selected,
                                   similarity=similarity, status='matched' if selected else 'missing'))
    return result


def amount_targets(reference: dict) -> list[dict]:
    result = []
    for page in reference['pages']:
        for line in page['lines']:
            for ordinal, match in enumerate(AMOUNT.finditer(line['text'])):
                result.append(dict(target_id=f"{line['id']}:amount:{ordinal}", field='amount',
                                   reference_refs=[line['id']], printed_text=match.group(),
                                   amount_ordinal=ordinal, printed_span=list(match.span())))
    return result


def contains_exact(text: str, needle: str) -> bool:
    # Digit and word boundaries prevent 12.34 matching 112.34 or an account ID.
    return re.search(r'(?<!\w)' + re.escape(exact_text(needle)) + r'(?!\w)', exact_text(text)) is not None


def amount_sequence_matches(reference_text: str, observed_text: str, printed: str) -> bool:
    """Exact integer targets need no decimal separator (e.g. printed JPY).

    Require the complete numeric-token sequence on the aligned evidence to
    remain identical, so an account/date number or an extra correct occurrence
    cannot conceal an OCR-wrong integer amount. No numeric repair or parsing.
    Decimal-target behavior is unchanged.
    """
    if INTEGER_AMOUNT.fullmatch(exact_text(printed)):
        original = NUMERIC_EVIDENCE.findall(reference_text)
        actual = NUMERIC_EVIDENCE.findall(observed_text)
    else:
        original = [exact_text(m.group()) for m in AMOUNT.finditer(reference_text)]
        actual = [exact_text(m.group()) for m in AMOUNT.finditer(observed_text)]
    return bool(original) and original == actual


def align_capture(ocr: dict, reference: dict, *, targets: list[dict] | None = None,
                  image_reviews: list[dict] | None = None) -> dict:
    refs, obs = index_lines(reference), index_lines(ocr)
    mappings = line_alignment(ocr, reference)
    mapped = {item['reference_ref']: item['evidence_refs'] for item in mappings}
    targets = amount_targets(reference) if targets is None else targets
    if len(targets) > 100_000 or len({t['target_id'] for t in targets}) != len(targets):
        raise ValueError('target count/identity bound')
    reviews = image_reviews or []
    for review in reviews:
        if review['reference_ref'] not in refs or not review.get('reviewer') or not review.get('reason'):
            raise ValueError('image illegibility requires a referenced human review')
    fields = []

    def evidence(reference_ids: list[str]) -> tuple[list[str], str]:
        ids = list(dict.fromkeys(identity for ref in reference_ids for identity in mapped.get(ref, [])))
        return ids, ' '.join(obs[identity]['text'] for identity in ids)

    for target in targets:
        locations = target['reference_refs']
        if not locations or any(identity not in refs for identity in locations):
            raise ValueError('target must reference actual printed lines')
        printed = str(target['printed_text'])
        if not printed or not contains_exact(' '.join(refs[identity]['text'] for identity in locations), printed):
            raise ValueError('target value absent from declared printed reference')
        if 'value' in target and target['value'] != printed:
            raise ValueError('aligner accepts printed values only; normalize signs/currency downstream with printed context')
        ids, observed = evidence(locations)
        is_amount = target['field'] in ('amount', 'posted_amount', 'original_amount', 'raw_amount') or target['field'].endswith('_balance')
        ordinal = target.get('amount_ordinal')
        if ordinal is not None:
            ref_tokens = [m.group() for m in AMOUNT.finditer(' '.join(refs[r]['text'] for r in locations))]
            if ordinal >= len(ref_tokens) or exact_text(ref_tokens[ordinal]) != exact_text(printed):
                raise ValueError('amount ordinal does not identify the printed token')
            seen_tokens = [m.group() for m in AMOUNT.finditer(observed)]
            matched = (len(seen_tokens) == len(ref_tokens) and ordinal < len(seen_tokens)
                       and exact_text(seen_tokens[ordinal]) == exact_text(printed))
            direct_observation = seen_tokens[ordinal] if ordinal < len(seen_tokens) else ''
        else:
            matched = bool(ids) and contains_exact(observed, printed)
            direct_observation = printed if matched else observed
            # With duplicated amounts on one line, unindexed targets cannot
            # distinguish columns. Require the complete printed amount sequence.
            if is_amount and matched:
                matched = amount_sequence_matches(' '.join(refs[r]['text'] for r in locations), observed, printed)
        status, reason, value = 'illegible', 'ocr_error_or_unreviewed_image', None
        used_refs, used_evidence, resolved_observation = list(locations), ids, direct_observation
        if matched:
            status, reason, value = 'read', None, target.get('value', printed)
        else:
            for recovery in target.get('recovery_refs', []):
                recovery_ids = [recovery] if isinstance(recovery, str) else recovery
                if not recovery_ids or any(r not in refs for r in recovery_ids):
                    raise ValueError('recovery must reference actual printed lines')
                alt_ref = ' '.join(refs[r]['text'] for r in recovery_ids)
                alt_ids, alt_text = evidence(recovery_ids)
                if contains_exact(alt_ref, printed) and contains_exact(alt_text, printed):
                    # Recovery is only a verbatim repeated printed value, and
                    # ambiguous multi-amount columns require every amount exact.
                    if is_amount and not amount_sequence_matches(alt_ref, alt_text, printed):
                        continue
                    status, reason, value = 'recoverable', 'repeated_printed_evidence', target.get('value', printed)
                    used_refs, used_evidence, resolved_observation = recovery_ids, alt_ids, printed
                    break
        reviewed = [r for r in reviews if r['reference_ref'] in locations and r.get('field', target['field']) == target['field']]
        if reviewed:
            # Human-confirmed invisible image evidence overrides coincidental OCR.
            status, reason, value = 'illegible', 'image_illegible', None
        if status in ('read', 'recoverable'):
            if not used_evidence or (is_amount and exact_text(resolved_observation) != exact_text(printed)):
                raise AssertionError('OCR-wrong amount cannot be labelled resolved')
        fields.append(dict(target_id=target['target_id'], field=target['field'], status=status,
                           value=value, reason=reason, evidence_refs=used_evidence,
                           reference_refs=used_refs, observed_text=observed,
                           printed_text=printed, direct_match=matched and not reviewed))
    reference_text = metric_text('\n'.join(line['text'] for line in refs.values()))
    observed_text = metric_text('\n'.join(line['text'] for line in obs.values()))
    inclusive_errors = edit_distance(reference_text, observed_text)
    content_reference, content_observed = content_text(reference_text), content_text(observed_text)
    errors = edit_distance(content_reference, content_observed)
    amounts = [f for f in fields if f['field'] in ('amount', 'posted_amount', 'original_amount', 'raw_amount') or f['field'].endswith('_balance')]
    counts = Counter(f['reason'] for f in amounts if f['status'] == 'illegible')
    metrics = dict(cer_errors=errors, cer_reference_characters=len(content_reference),
                   cer=errors / len(content_reference) if content_reference else None,
                   inclusive_cer_errors=inclusive_errors, inclusive_cer_reference_characters=len(reference_text),
                   inclusive_cer=inclusive_errors / len(reference_text) if reference_text else None,
                   cer_normalization='content-separators-1 regex equally applied; NFC; collapse whitespace; preserve case',
                   content_separator_regex=CONTENT_SEPARATORS.pattern,
                   amount_total=len(amounts), amount_exact=sum(bool(f['direct_match']) for f in amounts),
                   amount_resolved=sum(f['status'] in ('read', 'recoverable') for f in amounts),
                   image_illegible=counts['image_illegible'],
                   ocr_error_or_unreviewed_image=counts['ocr_error_or_unreviewed_image'],
                   confirmed_image_illegibility=bool(reviews),
                   ocr_wrong_resolved=0, reference_lines=len(refs), ocr_lines=len(obs),
                   unmatched_reference_lines=sum(not m['evidence_refs'] for m in mappings),
                   all_reference_targets_retained=len(fields) == len(targets))
    return dict(schema=VERSION, input_sha256=ocr['input_sha256'],
                reference_sha256=reference['input_sha256'], pages=ocr['pages'],
                line_alignment=mappings, fields=fields, metrics=metrics)


def summarize_metrics(aligned: list[dict]) -> dict:
    groups: dict[str, Counter] = defaultdict(Counter)
    for item in aligned:
        metric = item['metrics']
        if metric['ocr_wrong_resolved'] != 0 or not metric['all_reference_targets_retained']:
            raise AssertionError('wrong resolved amount or dropped printed target')
        for kind in ('all', item.get('capture_type', 'unknown')):
            count = groups[kind]
            count['captures'] += 1
            for key in ('cer_errors', 'cer_reference_characters', 'inclusive_cer_errors', 'inclusive_cer_reference_characters', 'amount_total', 'amount_exact',
                        'amount_resolved', 'image_illegible', 'ocr_error_or_unreviewed_image',
                        'ocr_wrong_resolved', 'unmatched_reference_lines', 'reference_lines', 'ocr_lines'):
                count[key] += metric[key]
            if not metric['confirmed_image_illegibility']:
                count['cer_unreviewed_or_legible_errors'] += metric['cer_errors']
                count['cer_unreviewed_or_legible_characters'] += metric['cer_reference_characters']
    slices = {}
    for kind, count in groups.items():
        slices[kind] = dict(count)
        slices[kind].update(cer=count['cer_errors'] / count['cer_reference_characters'] if count['cer_reference_characters'] else None,
                            inclusive_cer=count['inclusive_cer_errors'] / count['inclusive_cer_reference_characters'] if count['inclusive_cer_reference_characters'] else None,
                            amount_exact_match=count['amount_exact'] / count['amount_total'] if count['amount_total'] else None,
                            cer_unreviewed_or_legible=count['cer_unreviewed_or_legible_errors'] / count['cer_unreviewed_or_legible_characters'] if count['cer_unreviewed_or_legible_characters'] else None)
    return dict(by_capture_type=slices, zero_ocr_wrong_resolved=True,
                image_review_policy='Unreviewed OCR failures are not assumed image-illegible; no post-hoc threshold exclusions',
                target_scope='printed-reference targets only; hidden truth retained separately for missed-row scoring')


def main() -> int:
    from pathlib import Path
    from ocr_stage import atomic_json, read_json, synthetic_root
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ocr', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--targets', type=Path)
    parser.add_argument('--image-reviews', type=Path)
    args = parser.parse_args()
    for path in (args.ocr, args.reference, args.targets, args.image_reviews):
        if path is not None:
            synthetic_root(path.parent)
    synthetic_root(args.output.parent, writable=True)
    result = align_capture(read_json(args.ocr), read_json(args.reference),
                           targets=read_json(args.targets) if args.targets else None,
                           image_reviews=read_json(args.image_reviews) if args.image_reviews else None)
    atomic_json(args.output, result)
    print(__import__('json').dumps(result['metrics']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
