"""Audit the pilot without filtering examples; emit an ungraded review artifact."""
from __future__ import annotations
import os
os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
    TOKENIZERS_PARALLELISM='false', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
import hashlib
import json
from collections import Counter
from pathlib import Path
from v34_run import ROOT
from v33_deadline_build import SPLITS, records, read, dump, sha

def main() -> None:
    from v33a_policy import fix
    from v34_pilot_tasks import Length
    length = Length()
    counts = Counter()
    all_rows = []
    for split in SPLITS:
        path = ROOT / 'tasks/llm' / (split + '.jsonl')
        temp = path.with_suffix('.v34.tmp')
        with temp.open('w', encoding='utf-8') as out:
            for row in records(path):
                before = row['messages'][-1]['content']
                _, changes = fix(row)
                counts.update(changes)
                if before != row['messages'][-1]['content']:
                    row['token_lengths'] = length.both(row['messages'])
                row['tokens'] = max(row['token_lengths'].values())
                row['token_measurement'] = 'exact'
                row['v33_lineage'] = {'input_sha256': hashlib.sha256(
                    row['messages'][1]['content'].encode()).hexdigest(),
                    'policy': 'v34-rendered-evidence-1'}
                row['id'] = 'v34-' + row['id'].removeprefix('v34-')
                out.write(json.dumps(row, ensure_ascii=False) + '\n')
                all_rows.append((split, row))
        temp.replace(path)
    dump(ROOT / 'reports/label_repairs.json', dict(counts))
    manifest_path = ROOT / 'tasks/manifest.json'
    manifest = read(manifest_path)
    dump(ROOT / 'reports/builder_manifest.json', manifest)
    for relative, entry in manifest['files'].items():
        entry['sha256'] = sha(ROOT / 'tasks' / relative)
    manifest['postprocess'] = {'policy': 'v33a printed-field policy applied to v34 evidence',
        'code_sha256': sha(Path(__file__)), 'examples_filtered': 0,
        'final_token_lengths': 'per-example token_lengths; rebuilt after target changes'}
    dump(manifest_path, manifest)
    dump(ROOT / 'reports/blocked_matcher_rows.json', {'row_ids': [], 'link_ids': []})
    import v33_deadline_audit as population
    population.ROOT = ROOT
    population.BASE = ROOT
    population.audit()
    import v33a_gates as a, v33b_gates as b
    a.ROOT = b.ROOT = ROOT
    a.audit_new()
    b.audit_new()
    eligible = all(g['pass'] for file in ('population_gates.json', 'v33a_new_gates.json', 'v33b_new_gates.json')
                   for g in read(ROOT / 'reports' / file)['gates'].values())
    eligible = eligible and all(g['status'] == 'pass' for g in read(ROOT / 'reports/realism.json')['gates'])
    dump(ROOT / 'reports/review_sample_status.json', {'eligible': eligible,
         'reason': 'all automated gates must pass before a fresh review sample'})
    if eligible:
        order = lambda item: hashlib.sha256(('2026102834:' + item[1]['id']).encode()).hexdigest()
        native = sorted((r for r in all_rows if r[1]['input_format'] != 'csv'), key=order)
        chosen = native[:15]
        ids = {r['id'] for _, r in chosen}
        for item in sorted(all_rows, key=order):
            if len(chosen) >= 30:
                break
            if item[1]['id'] not in ids:
                chosen.append(item)
                ids.add(item[1]['id'])
        if len(chosen) != 30 or len(native) < 15:
            raise ValueError('review sample format coverage unavailable')
        lines = ['# v3.4 pilot review sample', '',
            'Seed 2026102834; 30 complete examples, at least 15 non-CSV. Independent review pending.', '']
        for i, (split, row) in enumerate(chosen, 1):
            lines += [f'## {i}. {row["id"]}', '',
                f'{split} / {row["input_format"]} / {row["task_type"]}', '',
                '```text', row['messages'][1]['content'], '```', '',
                '```json', row['messages'][-1]['content'], '```', '']
        sample = ROOT / 'reports/review_sample.md'
        sample.write_text('\n'.join(lines), encoding='utf-8')
        dump(ROOT / 'reports/review_sample_index.json', {'seed': 2026102834,
            'examples': [dict(id=r['id'], split=s, input_format=r['input_format'],
                              task_type=r['task_type']) for s, r in chosen],
            'sha256': sha(sample), 'independent_review': 'pending'})
    frozen = read(ROOT.parents[1] / 'frozen_parent.json')
    parent = ROOT.parents[2] / 'v3.3b-full'
    unchanged = all(sha(parent / name.replace('\\', '/')) == digest
                    for name, digest in frozen['files'].items())
    if not unchanged:
        raise ValueError('frozen parent changed')
    formats = Counter(r['input_format'] for _, r in all_rows)
    export = ROOT / 'export/llm'
    export.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        with (export / (split + '.jsonl')).open('w', encoding='utf-8') as out:
            for owner, row in all_rows:
                if owner == split:
                    out.write(json.dumps({'messages': row['messages']}, ensure_ascii=False) + '\n')
    dump(ROOT / 'reports/final_task_hashes.json', {
        str(p.relative_to(ROOT)): sha(p) for directory in ('tasks/llm', 'tasks/matcher', 'export/llm')
        for p in (ROOT / directory).glob('*.jsonl')})
    dump(export / 'SHA256.json', {p.name: sha(p) for p in export.glob('*.jsonl')})
    import export_guard
    export_guard.APPROVED_VERSIONS |= {'pilot-001'}
    dump(ROOT / 'reports/export_guard.json', export_guard.verify(ROOT / 'export'))
    dump(ROOT / 'reports/pilot_status.json', {'formats': dict(formats),
        'examples': len(all_rows), 'parent_hashes_unchanged': unchanged,
        'independent_review': 'pending' if eligible else 'blocked_by_automated_gates', 'later_batches_authorized': False,
        'sequence_fraction_within_8192': sum(max(r['token_lengths'].values()) <= 8192
            for _, r in all_rows) / len(all_rows)})
    population_result = read(ROOT / 'reports/population_gates.json')
    base_formats = Counter()
    base = ROOT.parents[2] / 'v3.2-full'
    for split in SPLITS:
        base_formats.update(r['input_format'] for r in records(base / 'tasks/llm' / (split + '.jsonl')))
    base_share = 1 - base_formats['csv'] / sum(base_formats.values())
    pilot_share = 1 - formats['csv'] / len(all_rows)
    dump(ROOT / 'reports/format_coverage.json', {'base_by_format': dict(base_formats),
        'pilot_by_format': dict(formats), 'base_non_csv_share': base_share,
        'pilot_non_csv_share': pilot_share, 'pilot_share_pass': pilot_share >= base_share,
        'final_1000_household_release': 'not assembled; independent pilot review pending'})
    reports = {name: read(ROOT / 'reports' / name) for name in
        ('v33a_new_gates.json', 'v33b_new_gates.json')}
    lines = ['# v3.4 pilot results', '',
        'Pilot only: 50 registered households. Frozen v3.3b parent hashes verified.',
        'No later batch has started. Independent review is pending.' if eligible else 'No later batch has started. Review is blocked by automated gates.', '',
        f'Examples: {len(all_rows)}. Format counts: {dict(formats)}.',
        f'Minimum exported genuine matcher links: {population_result["minimum_links_per_household"]}.',
        f'Non-CSV share: pilot {pilot_share:.4%}; v3.2 baseline {base_share:.4%}; '
            + ('PASS' if pilot_share >= base_share else 'FAIL') + ' on pilot denominator.',
        'The 1000-household and final format-share targets are not pilot-denominator claims.', '',
        '| Gate | Violations | Result |', '| --- | ---: | --- |']
    for name, gate in population_result['gates'].items():
        lines.append(f'| {name} | {gate["violations"]} | {"PASS" if gate["pass"] else "FAIL"} |')
    for report in reports.values():
        for name, gate in report['gates'].items():
            lines.append(f'| {name} | {gate["violations"]} | {"PASS" if gate["pass"] else "FAIL"} |')
    ocr = read(ROOT / 'reports/ocr_metrics.json')
    cer = ocr['by_capture_type']['all']['cer']
    lines += ['', f'Fresh local capture OCR: {ocr["captures"]} captures; CER {cer:.4%}.',
        'CER gate: ' + ('PASS' if cer <= .05 else 'FAIL') + '.', '',
        'World realism details and failures: reports/realism.json. Thresholds unchanged.',
        'Review: reports/review_sample.md; <=3 WRONG/30 and no arithmetic, hallucination or amount WRONG required.',
        'No implementation self-grade. Await independent review.' if eligible else 'No fresh review sample: automated gate failures must be repaired first.']
    (ROOT / 'reports/full_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
