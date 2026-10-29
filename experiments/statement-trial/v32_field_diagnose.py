"""Bounded field exactness diagnosis on the already fixed train-only OCR probe."""
from __future__ import annotations
import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from v32_build import install
install()
import pilot_tasks as tasks
import ocr_align

DATA = Path('/mnt/f/projects/finance-models-data/synthetic')
BASE = DATA / 'v3.1-full'
PROBE = DATA / 'v3.2-diagnosis/ocr-probe-2'


def main() -> None:
    selected = {r['id']:r for r in tasks.read(PROBE / 'results.json')['examples']}
    original = {}
    manifest = tasks.read(BASE / 'ocr/manifest.json')
    for receipt in manifest['captures'].values():
        item = tasks.read(tasks.confined(BASE, receipt['paths']['aligned']))
        identity = item['document_id']
        if identity in selected:
            original[identity] = receipt
        if len(original) == len(selected):
            break
    if set(original) != set(selected):
        raise ValueError('paired OCR source is missing')
    plan = tasks.read(BASE / 'plan.json')
    groups = defaultdict(Counter)
    inputs = {str(path.relative_to(DATA)):hashlib.sha256(path.read_bytes()).hexdigest()
              for path in (BASE / 'plan.json', BASE / 'ocr/manifest.json', PROBE / 'results.json')}
    keys = ('amount','transaction_date','posting_date','description')
    for identity, example in selected.items():
        hid = identity.split('-')[0]
        truth_path = BASE / 'statements/train' / (identity + '.truth.json')
        meta_path = BASE / 'docs/train' / hid / (identity + '.pdf.json')
        truth = tasks.read(truth_path)
        before_meta = tasks.read(meta_path)
        for path in (truth_path, meta_path):
            inputs[str(path.relative_to(DATA))] = hashlib.sha256(path.read_bytes()).hexdigest()
        after_meta = dict(before_meta)
        import v32_pilot_render as render
        if truth['layout_family'] in render.REAL:
            # The probe moved the Tangerine table to later pages. Reconstruct
            # its exact new layout plan, then locate each field in the actual
            # new native reference; never reuse old page-number expectations.
            from v32_reallike_render import Layout
            layout = Layout(truth['layout_family'], render.adapter_truth(truth))
            layout.build()
            after_meta['expected_extraction'] = layout.expected
            after_meta.pop('summary_provenance', None)
        for mode, meta, ref_path, obs_path in (
            ('before', before_meta, tasks.confined(BASE, original[identity]['paths']['reference']), tasks.confined(BASE, original[identity]['paths']['ocr'])),
            ('after', after_meta, PROBE / (identity + '.reference.json'), PROBE / (identity + '.ocr.json'))):
            reference, observed = tasks.read(ref_path), tasks.read(obs_path)
            for path in (ref_path, obs_path):
                inputs[str(path.relative_to(DATA))] = hashlib.sha256(path.read_bytes()).hexdigest()
            grounded = tasks.ground_bundle(tasks.evidence_bundle(truth, meta, plan), reference['pages'])
            from chunking import line_index
            reference_lines = line_index(reference['pages'])
            requests = []
            for index, row in enumerate(grounded['rows']):
                for key in keys:
                    evidence = row['_field_evidence'].get(key, {})
                    group = groups[(mode, key)]
                    if (evidence.get('status') != 'read' or not evidence.get('raw') or not evidence.get('refs')
                            or not ocr_align.contains_exact(' '.join(reference_lines[r]['text'] for r in evidence['refs']), evidence['raw'])):
                        group['not_located_in_native_reference'] += 1
                        continue
                    requests.append({'target_id': f'row:{index}:{key}', 'field': key,
                                     'printed_text': evidence['raw'], 'reference_refs': evidence['refs']})
            detailed = ocr_align.align_capture(observed, reference, targets=requests)
            for field in detailed['fields']:
                count = groups[(mode, field['field'])]
                count['printed_evaluable'] += 1
                count['exact'] += field['status'] in ('read', 'recoverable')
                count['unresolved'] += field['status'] not in ('read', 'recoverable')
    result = {'schema': 'v32-paired-field-diagnosis-1', 'captures': len(selected),
              'scope': 'same fixed train-only paired OCR probe; exact printed field decisions; native-unlocated fields separate',
              'headline_CER_definition_unchanged': True,
              'input_sha256':inputs,
              'source_sha256':{name:hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                  for name in ('v32_field_diagnose.py','ocr_align.py','pilot_tasks.py','v32_reallike_render.py','v32_pilot_render.py')},
              'groups': [{'mode':mode,'field':field,**dict(count)} for (mode,field),count in groups.items()]}
    path = DATA / 'v3.2-diagnosis/field_error_diagnosis.json'
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
