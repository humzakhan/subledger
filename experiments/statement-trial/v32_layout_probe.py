"""Check the four already-rendered fictional layout probe artifacts."""
from __future__ import annotations
import json
import runpy
from collections import Counter
from pathlib import Path
from v32_build import install
install()
import v32_extract as extract
import v32_reallike_render as renderer


def main() -> None:
    here = Path(__file__).resolve().parent
    root = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-diagnosis/ocr-probe-2')
    compare = runpy.run_path(str(here / 'reallike_trial.py'))['compare']
    results = []
    for path in sorted(root.glob('*.truth.json')):
        receipt = json.loads(path.read_text())
        if receipt['render']['family'] != 'tangerine_cc':
            continue
        pdf = path.with_name(path.name.replace('.truth.json', '.pdf'))
        words, pages = extract.read_pdf(pdf)
        record = {'id': pdf.stem, 'bank': 'tangerine', 'account': 'credit-card', 'path': str(pdf), 'sha256': receipt['render']['pdf_sha256'], 'pages': len(pages), 'split': 'work', 'period_start': receipt['truth']['period_start'], 'period_end': receipt['truth']['period_end'], 'statement_date': receipt['truth']['period_end']}
        output = extract.tangerine_cc_pdf(record, words, pages)
        layout = renderer.Layout('tangerine_cc', receipt['truth'])
        layout.build()
        expected = {**layout.expected, 'summary': [{k:v for k,v in s.items() if k not in ('label_word_refs','value_word_refs')} for s in layout.expected['summary']]}
        compared = compare(expected, output)
        result = {'id': pdf.stem, 'rows': len(output['transactions']), 'expected_rows': len(expected['transactions']), 'mismatches': {k:v for k,v in compared.items() if k.startswith('mismatch:')}, 'issues': [x['label'] for x in output['issues']]}
        results.append(result)
        print(json.dumps(result), flush=True)
    (root.parent / 'layout-parser-probe.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
