"""Paired actual OCR diagnostic on fixed fictional v3.1 sources, new outputs only."""
from __future__ import annotations
import argparse
import json
from collections import Counter
from pathlib import Path
from v32_build import install
install()
import v32_ocr_stage as stage
import v32_pilot_render as render
import v32_scan as scan
import ocr_align

DATA = Path('/mnt/f/projects/finance-models-data/synthetic')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--name', default='ocr-probe-1')
    parser.add_argument('--limit', type=int, default=32)
    args = parser.parse_args()
    if not args.name.replace('-', '').isalnum() or not 1 <= args.limit <= 64:
        raise ValueError('bounded probe arguments')
    root = DATA / 'v3.1-full'
    out = DATA / 'v3.2-diagnosis' / args.name
    out.mkdir(parents=True, exist_ok=True)
    manifest = stage.read_json(root / 'ocr/manifest.json', 64 * 1024 * 1024)
    plan = stage.read_json(root / 'plan.json', 64 * 1024 * 1024)
    docs = {d['id']: d for d in plan['documents']}
    # Deterministic train-only sample: first two captures per profile/family,
    # cycling families so the high-error Tangerine-card family cannot disappear.
    groups = {}
    for digest, receipt in manifest['captures'].items():
        aligned = stage.read_json(stage.confined(root, receipt['paths']['aligned']))
        doc = docs[aligned['document_id']]
        if doc['split'] != 'train':
            continue
        key = aligned['capture_type'], aligned['family']
        if len(groups.setdefault(key, [])) < 2:
            groups[key].append((digest, receipt, aligned, doc))
        if len(groups) >= 24 and all(len(v) == 2 for v in groups.values()):
            break
    selected = []
    for index in range(2):
        for key in sorted(groups, key=lambda k: (k[1] != 'tangerine_cc', k[1], k[0])):
            if len(groups[key]) > index:
                selected.append(groups[key][index])
    selected = selected[:args.limit]
    render.setup_fonts()
    reader, engine = stage.make_rapid_reader(device='cuda')
    results, before, after = [], [], []
    for digest, receipt, old, doc in selected:
        identity = doc['id']
        truth_path = root / 'statements' / doc['split'] / (identity + '.truth.json')
        truth = render.load_truth(truth_path, root)
        clean = out / (identity + '.pdf')
        capture = out / (identity + '.capture.pdf')
        render.render_clean(truth, plan, clean)
        kind = old['capture_type']
        params = scan.scan_pdf(clean, capture, render.seed_for(plan['seed'], identity, 'capture'), kind,
                               max_pixels_page=6_400_000, max_pixels_total=96_000_000)
        ocr = stage.ocr_capture(capture, reader=reader, turn=params.get('turn', 0), capture_type=kind,
                                 fax_preprocess='median3')
        reference = stage.printed_reference(clean)
        aligned = ocr_align.align_capture(ocr, reference)
        aligned.update(capture_type=kind, document_id=identity, family=doc['layout_family'])
        stage.atomic_json(out / (identity + '.ocr.json'), ocr)
        stage.atomic_json(out / (identity + '.aligned.json'), aligned)
        stage.atomic_json(out / (identity + '.reference.json'), reference)
        old_dates = Counter()
        new_dates = Counter()
        import re
        def date_counts(ref: dict, obs: dict) -> dict:
            dates = [s for p in ref['pages'] for line in p['lines'] for s in re.findall(r'\b\d{2}-[A-Za-z]{3}-\d{4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}/\d{4}\b', line['text'])]
            text = ' '.join(line['text'] for p in obs['pages'] for line in p['lines'])
            seen = Counter(re.findall(r'\b\d{2}-[A-Za-z]{3}-\d{4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}/\d{4}\b', text))
            expected = Counter(dates)
            return {'total': len(dates), 'exact': sum((seen & expected).values())}
        old_ref = stage.read_json(stage.confined(root, receipt['paths']['reference']))
        row = {'id': identity, 'type': kind, 'family': doc['layout_family'], 'before': old['metrics'], 'after': aligned['metrics'],
               'date_before': date_counts(old_ref, old), 'date_after': date_counts(reference, ocr),
               'capture_parameters': params, 'engine': engine}
        results.append(row)
        before.append(old)
        after.append(aligned)
        stage.atomic_json(out / 'results.json', {'examples': results, 'before': ocr_align.summarize_metrics(before), 'after': ocr_align.summarize_metrics(after)})
        print(json.dumps({'id': identity, 'type': kind, 'family': doc['layout_family'], 'before_cer': old['metrics']['cer'], 'after_cer': aligned['metrics']['cer'], 'amount_exact': aligned['metrics']['amount_exact_match'] if 'amount_exact_match' in aligned['metrics'] else [aligned['metrics']['amount_exact'], aligned['metrics']['amount_total']]}), flush=True)


if __name__ == '__main__':
    main()
