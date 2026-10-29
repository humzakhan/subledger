"""Hash the local report bundle and its immutable measured inputs; no private IO."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
BASE = ROOT.parent / 'v3.1-full'
HERE = Path(__file__).resolve().parent


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def main() -> None:
    plan = json.loads((ROOT / 'plan.json').read_text())
    registration = HERE.parents[1] / 'planning/plans/2026-10-28-llm-dataset-v3-2.md'
    section = registration.read_text().split('## 5.')[1].split('## 6.')[0]
    section_hash = hashlib.sha256(section.encode()).hexdigest()
    if section_hash != 'cfdd7bde0484ce1f5828fba0a12032b5457a0ed6d6e62df91718aab654222155':
        raise ValueError('registered expected-outcomes section changed')
    inputs = ['plan.json', 'build_receipt.json', 'tasks/manifest.json', 'ocr/manifest.json',
              'reports/realism.json', 'reports/render.json', 'reports/split_audit.json', 'reports/export_guard.json',
              'reports/household_acceptance.json', 'reports/ocr_metrics.json', 'export/llm/SHA256.json',
              'reports/source-freeze-final.json', 'reports/realism-post-task-receipt.json',
              'reports/task_reference_guard.json', 'reports/render_verify.json']
    outputs = ['full_report.md', 'v32_results.json', 'capture_quality_flags.json', 'token_length_distribution.json',
               'review_sample.md', 'review_sample_index.json', 'matcher_link_inventory.json', 'matcher_emitted_links.json',
               'task_source_compatibility.json', 'media_selection_lineage.json']
    report = {'schema': 'v32-report-bundle-provenance-1',
              'input_sha256': {name: sha(ROOT / name) for name in inputs},
              'baseline_input_sha256': {name: sha(BASE / name) for name in ('plan.json','reports/ocr_metrics.json','reports/realism-desc-final.json','reports/full_report.md')},
              'report_output_sha256': {name: sha(ROOT / 'reports' / name) for name in outputs},
              'paired_field_diagnostic_sha256': sha(ROOT.parent / 'v3.2-diagnosis/field_error_diagnosis.json'),
              'report_and_adapter_source_sha256': {p.name: sha(p) for p in sorted(HERE.glob('v32_*.py'))},
              'frozen_generator_source_sha256': plan['code_sha256'],
              'rules': {'CER': 'unchanged content-separators-1', 'installments': 'statement-window-2',
                        'empty_account_audit': 'v32-explicit-opening-carry-forward-1', 'schema': 'tickmark-extract-2',
                        'seed': plan['v32_generation_seed'], 'sample_seed': 2026102830},
              'realism_threshold_file_sha256': sha(HERE / 'realism_gates.yaml'),
              'realism_thresholds_unchanged': sha(HERE / 'realism_gates.yaml') == plan['code_sha256']['realism_gates.yaml'],
              'registered_section_5_sha256': section_hash,
              'independent_parent_review': 'pending', 'no_unit_tests_added': True, 'full_project_validation': False}
    path = ROOT / 'reports/report_provenance.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'report': str(path), 'sha256': sha(path), 'thresholds_unchanged': report['realism_thresholds_unchanged']}))


if __name__ == '__main__':
    main()
