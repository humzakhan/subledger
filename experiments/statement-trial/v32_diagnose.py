"""Read-only v3.1 fictional artifact diagnosis; aggregate output only."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-full')
OUT = ROOT.parent / 'v3.2-diagnosis'


def main() -> None:
    import ocr_align
    manifest = json.loads((ROOT / 'ocr/manifest.json').read_text())
    groups = defaultdict(Counter)
    samples = defaultdict(list)
    # Sidecars are fictional renderer metadata, not private calibration input.
    metadata = {}
    for path in (ROOT / 'docs').glob('*/*/*.capture.pdf.json'):
        item = json.loads(path.read_text())
        metadata[item['sha256']] = item
    print(json.dumps({'sidecars': len(metadata), 'captures': len(manifest['captures'])}), flush=True)
    for index, (digest, receipt) in enumerate(manifest['captures'].items()):
        paths = [(ROOT / receipt['paths'][key]).resolve() for key in ('aligned','reference')]
        if any(not path.is_relative_to(ROOT) for path in paths):
            raise ValueError('baseline receipt escapes fictional source root')
        aligned = json.loads(paths[0].read_text())
        reference = json.loads(paths[1].read_text())
        side = metadata.get(digest, {})
        capture = side.get('capture') or {}
        kind = aligned['capture_type']
        keys = [('profile', kind), ('family', aligned['family']),
                ('dpi', str(capture.get('dpi'))), ('fonts', str(side.get('fonts')))]
        for axis, value in keys:
            c = groups[(axis, value)]
            c['captures'] += 1
            for key in ('cer_errors', 'cer_reference_characters', 'amount_total', 'amount_exact', 'unmatched_reference_lines', 'reference_lines'):
                c[key] += aligned['metrics'][key]
        observed = {line['id']: line['text'] for page in aligned['pages'] for line in page['lines']}
        refs = {line['id']: line['text'] for page in reference['pages'] for line in page['lines']}
        for mapping in aligned['line_alignment']:
            text = refs[mapping['reference_ref']]
            actual = ' '.join(observed[r] for r in mapping['evidence_refs'])
            # Diagnostic slices only; headline CER continues to use the frozen whole-document metric.
            category = 'dated_transaction' if re.search(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{2}/\d{2}', text) else 'other_content'
            left, right = ocr_align.content_text(text), ocr_align.content_text(actual)
            c = groups[('line_slice', category)]
            c['characters'] += len(left)
            c['errors'] += ocr_align.edit_distance(left, right)
            c['lines'] += 1
        samples[kind].append((aligned['metrics']['cer'], aligned['document_id'], digest))
        if index % 500 == 0:
            print(json.dumps({'processed': index}), flush=True)
    gates = json.loads((ROOT / 'reports/realism-desc-final.json').read_text())
    failed = [{k: v for k, v in gate.items() if k != 'household_results'}
              for gate in gates['gates'] if gate['status'] != 'pass']
    result = {'source': str(ROOT), 'groups': [{'axis': a, 'value': v, **dict(c)} for (a, v), c in groups.items()],
              'fixed_sample': {k: sorted(v)[::max(1, len(v)//8)][:8] for k, v in samples.items()},
              'realism_nonpasses': failed}
    OUT.mkdir(exist_ok=True)
    (OUT / 'baseline.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output': str(OUT / 'baseline.json')}))


if __name__ == '__main__':
    main()
