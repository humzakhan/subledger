"""Bounded v3.2 release receipts and fixed-seed independent-review sample."""
from __future__ import annotations
import argparse
import hashlib
import heapq
import json
import math
import random
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from v32_build import install
install()
from v32_recipe import eligible_links

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
BASE = ROOT.parent / 'v3.1-full'
SEED = 2026102830


def read(path: Path) -> dict:
    if not any(path.resolve().is_relative_to(root) for root in (ROOT, BASE)):
        raise ValueError('report input escapes fictional release roots')
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('report JSON bound')
    return json.loads(path.read_text(encoding='utf-8'))


def records(path: Path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if len(line) > 4 * 1024 * 1024:
                raise ValueError('report JSONL row bound')
            yield json.loads(line)


def atomic(path: Path, value: object) -> None:
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def link_inventory() -> dict:
    counts = {}
    for spec in read(ROOT / 'plan.json')['households']:
        hp = ROOT / 'households' / spec['hid']
        house = SimpleNamespace(accounts=read(hp / 'world.json')['accounts'], rows=list(records(hp / 'ledger.jsonl')), links=list(records(hp / 'links.jsonl')))
        counts[spec['hid']] = eligible_links(house)
    result = {'households': len(counts), 'minimum': min(counts.values()), 'below_12': {k:v for k,v in counts.items() if v < 12}, 'counts': counts}
    atomic(ROOT / 'reports/matcher_link_inventory.json', result)
    return result


def capture_flags() -> dict:
    manifest = read(ROOT / 'ocr/manifest.json')
    flagged = []
    groups = Counter()
    profiles = Counter()
    for digest, receipt in manifest['captures'].items():
        item = read(ROOT / receipt['paths']['aligned'])
        metric = item['metrics']
        profiles[item['capture_type']] += 1
        if metric['amount_exact'] < metric['amount_total']:
            groups[item['capture_type']] += 1
            flagged.append({'document': item['document_id'], 'capture_sha256': digest,
                            'profile': item['capture_type'], 'unresolved_printed_amounts': metric['amount_total'] - metric['amount_exact'],
                            'reason': 'ocr_error_or_unreviewed_image; targets remain null, not proof of image illegibility'})
    total = len(manifest['captures'])
    expected = read(ROOT / 'reports/render.json')['capture_count']
    dropped = max(0, expected - total)
    result = {'captures': total, 'flagged': len(flagged), 'flagged_fraction': len(flagged)/total if total else None,
              'flagged_by_profile': dict(groups), 'dropped': dropped, 'dropped_fraction': dropped/expected if expected else None,
              'all_profiles_included_in_headline_CER': total == expected and set(profiles) == {'scan','photo','fax','rotated'},
              'measured_profile_counts': dict(profiles), 'flags': flagged}
    atomic(ROOT / 'reports/capture_quality_flags.json', result)
    return result


def review_and_lengths() -> tuple[dict, dict]:
    # One deterministic hash-min example per format/task combination, then
    # split coverage, then hash-min fill. Selection never uses target quality.
    best = {}
    top = []
    lengths = {'4b': [], '9b': []}
    counts = Counter()
    for split in ('train', 'val', 'test', 'ood_test'):
        for row in records(ROOT / 'tasks/llm' / (split + '.jsonl')):
            score = int.from_bytes(hashlib.sha256(f'{SEED}:{row["id"]}'.encode()).digest(), 'big')
            counts[split] += 1
            for model in lengths:
                lengths[model].append(row['token_lengths'][model])
            for group in (('task_format', row['task_type'], row['input_format']), ('split', split)):
                if group not in best or score < best[group][0]:
                    best[group] = score, split, row
            item = (-score, row['id'], split, row)
            if len(top) < 30:
                heapq.heappush(top, item)
            elif item[0] > top[0][0]:
                heapq.heapreplace(top, item)
    chosen = {}
    for score, split, row in sorted(best.values(), key=lambda x: x[0]):
        chosen[row['id']] = (score, split, row)
    if len(chosen) > 30:
        raise ValueError('review stratum count exceeds preregistered sample size')
    for neg, _, split, row in sorted(top, reverse=True):
        if len(chosen) == 30:
            break
        chosen.setdefault(row['id'], (-neg, split, row))
    if len(chosen) != 30:
        raise ValueError('review sample is not 30')
    lines = ['# v3.2 fixed-seed LLM review sample', '', f'Seed: {SEED}. Thirty task/format-stratified hash-selected examples. Selection does not use quality.',
             'Input is an excerpt (first 3500 characters); the assistant target is complete. Full source rows are retained in tasks/llm/<split>.jsonl.',
             'Fictional simulation labels; independent parent review pending. This report does not certify realism.', '']
    index = []
    for number, (_, split, row) in enumerate(sorted(chosen.values()), 1):
        messages = row['messages']
        user = next(m['content'] for m in messages if m['role'] == 'user')
        assistant = next(m['content'] for m in messages if m['role'] == 'assistant')
        identity = {'id': row['id'], 'split': split, 'format': row['input_format'], 'task': row['task_type'],
                    'source_sha256': row['source_sha256'], 'target_sha256': hashlib.sha256(assistant.encode()).hexdigest()}
        index.append(identity)
        lines += [f'## {number}. {row["id"]}', '', f'{split} / {row["input_format"]} / {row["task_type"]}; tokens {row["token_lengths"]}',
                  '', 'Input excerpt:', '', '```text', user[:3500], '```', '', 'Complete target:', '', '```json', assistant, '```', '']
    path = ROOT / 'reports/review_sample.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    atomic(ROOT / 'reports/review_sample_index.json', {'seed': SEED, 'examples': index, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    token_report = {'recommended_sequence_length': 8192, 'counts': dict(counts), 'models': {}}
    for model, values in lengths.items():
        values.sort()
        if not values:
            raise ValueError('missing lengths')
        token_report['models'][model] = {'examples': len(values), 'within_8192': sum(n <= 8192 for n in values),
            'fraction_within_8192': sum(n <= 8192 for n in values)/len(values),
            **{key: values[max(0, math.ceil(len(values) * p)-1)] for key,p in [('p50',.5),('p95',.95),('p99',.99)]}, 'max': values[-1]}
    atomic(ROOT / 'reports/token_length_distribution.json', token_report)
    return {'count': 30, 'path': str(path)}, token_report


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument('--inventory-only', action='store_true')
    args = p.parse_args()
    links = link_inventory()
    if args.inventory_only:
        print(json.dumps({k:v for k,v in links.items() if k != 'counts'}))
        return
    flags = capture_flags()
    emitted = read(ROOT / 'reports/matcher_emitted_links.json')
    sample, tokens = review_and_lengths()
    acceptance = read(ROOT / 'reports/household_acceptance.json')
    realism = read(ROOT / 'reports/realism.json')
    ocr = read(ROOT / 'reports/ocr_metrics.json')['by_capture_type']
    baseline_ocr = read(BASE / 'reports/ocr_metrics.json')['by_capture_type']
    split = read(ROOT / 'reports/split_audit.json')
    guard = read(ROOT / 'reports/export_guard.json')
    task_guard = read(ROOT / 'reports/task_reference_guard.json')
    tasks = read(ROOT / 'tasks/manifest.json')
    render = read(ROOT / 'reports/render.json')
    import v32_pilot_render
    plan = read(ROOT / 'plan.json')
    selected = set(plan['render_pdf_ids'])
    plan['_render_pdf_set'] = selected
    expected_profiles = Counter(v32_pilot_render.statement_capture(doc, plan) for doc in plan['documents'] if doc['id'] in selected)
    expected_profiles.pop('none', None)
    baseline_plan = read(BASE / 'plan.json')
    old_selection = set(baseline_plan['render_pdf_ids'])
    old_docs = {d['id']:d for d in baseline_plan['documents']}
    new_docs = {d['id']:d for d in plan['documents']}
    removed, restored = old_selection - selected, selected - old_selection
    old_captures = Counter(v32_pilot_render.statement_capture(old_docs[i], baseline_plan) for i in removed)
    new_captures = Counter(v32_pilot_render.statement_capture(new_docs[i], plan) for i in restored)
    old_captures.pop('none', None)
    new_captures.pop('none', None)
    selection_lineage = {'v31_backfill_PDFs_replaced':len(removed), 'original_PDFs_restored':len(restored),
        'restored_households':sorted({new_docs[i]['household'] for i in restored}),
        'old_seeded_captures':dict(old_captures), 'restored_seeded_captures':dict(new_captures),
        'policy':plan['render_selection_policy'],
        'plan_sha256':hashlib.sha256((ROOT / 'plan.json').read_bytes()).hexdigest(),
        'v31_plan_sha256':hashlib.sha256((BASE / 'plan.json').read_bytes()).hexdigest()}
    atomic(ROOT / 'reports/media_selection_lineage.json', selection_lineage)
    capture_coverage = (sum(expected_profiles.values()) == render['capture_count'] == flags['captures'] == ocr['all']['captures']
        and all(ocr.get(kind, {}).get('captures') == count for kind,count in expected_profiles.items())
        and set(expected_profiles) == {'scan','photo','fax','rotated'})
    stats = tasks['stats']
    gates = {
        'G1': capture_coverage and ocr['all']['cer'] <= .05 and ocr['all']['amount_exact_match'] >= baseline_ocr['all']['amount_exact_match'] and ocr['all']['ocr_wrong_resolved'] == 0,
        'G2': len(realism['gates']) == 34 and all(g['status'] == 'pass' for g in realism['gates']),
        'G3': acceptance['accepted'] == acceptance['frozen'] == 1000 and not acceptance['rejected'],
        'G4': links['households'] == 1000 and links['minimum'] >= 12 and emitted['pass'] is True,
        'G5': split.get('pass') is True and all(tasks['leakage'].values()),
        'G6': guard.get('pass', guard.get('passed')) is True and task_guard['pass'] is True and task_guard['forbidden_reference_matches'] == 0 and task_guard['files'] == 12,
        'G7': all(g['fraction_within_8192'] >= .99 for g in tokens['models'].values()),
        'G8': sample['count'] == 30,
    }
    result = {'gates': gates, 'all_automated_gates_pass': all(gates.values()), 'independent_parent_review': 'pending',
              'counts': {'households': acceptance['accepted'], **{task:sum(counts.values()) for task,counts in tasks['counts'].items()},
                         'pdfs': render['clean_pdf_count'], 'captures': render['capture_count']},
              'before_ocr': baseline_ocr, 'after_ocr': ocr, 'capture_flags': {k:v for k,v in flags.items() if k != 'flags'},
              'expected_seeded_capture_profiles': dict(expected_profiles), 'all_seeded_captures_measured': capture_coverage,
              'media_selection_lineage':selection_lineage,
              'realism': realism['summary'], 'matcher_minimum_links': links['minimum'], 'matcher_minimum_emitted_links': emitted['minimum_emitted_genuine_links'], 'tokens': tokens,
              'review_sample': sample, 'export_guard': guard, 'task_reference_guard': task_guard, 'split_audit': split,
              'tokenizer_4b_sha256': tasks['tokenizer_sha256'], 'tokenizer_9b_sha256': tasks['secondary_tokenizer_sha256'],
              'native_amount_exact': [stats.get('native_amount_exact'), stats.get('native_amount_total')],
              'seed': read(ROOT / 'plan.json')['v32_generation_seed']}
    atomic(ROOT / 'reports/v32_results.json', result)
    print(json.dumps({'gates': gates, 'counts': result['counts'], 'minimum_links': links['minimum']}))


if __name__ == '__main__':
    main()
